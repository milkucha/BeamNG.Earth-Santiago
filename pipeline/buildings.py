"""Step 3: building footprints in the corridor from Overture Maps, enriched with OSM tags.

Output: data/buildings/buildings.parquet (one row per building, geometry as WKB in WGS84).

Overture release and file index come from the BeamNG.Earth pin (upstream/server/overture_stac_<release>.json.gz,
read only). DuckDB reads the one or two GeoParquet files that touch the corridor over HTTPS with a bbox filter on the
row-group statistics, so only a few tens of MB cross the wire. The raw rows are cached in data/raw/overture/.
"""
from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

import duckdb
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import shapely
from shapely.strtree import STRtree

import area as the_area
import corridor
import geo
import zones
from common import DATA, RAW, UPSTREAM, ensure, overpass, read_json, write_json

OUT = DATA / "buildings"
STAC_BUNDLE = UPSTREAM / "server" / "overture_stac_2026-10-21.0.json.gz"


def raw_overture(bounds) -> Path:
    return RAW / "overture" / ("buildings_corridor_bbox.parquet" if the_area.mode() == "corridor" else
                               "buildings_bbox_" + "_".join(f"{v:.3f}" for v in bounds) + ".parquet")


RAW_OVERTURE = raw_overture(the_area.bounds())

OSM_TAGS = {  # output column -> OSM tag
    "osm_building": "building", "osm_levels": "building:levels", "osm_height": "height",
    "osm_start_date": "start_date", "osm_material": "building:material", "osm_colour": "building:colour",
    "osm_roof_shape": "roof:shape", "osm_roof_material": "roof:material", "osm_name": "name",
    "osm_amenity": "amenity", "osm_shop": "shop", "osm_tourism": "tourism", "osm_historic": "historic",
    "osm_heritage": "heritage", "osm_wikidata": "wikidata", "osm_wikipedia": "wikipedia",
    "osm_architect": "architect", "osm_architecture": "building:architecture",
}


# --- Overture --------------------------------------------------------------------------------------------------

def overture_files(bounds: tuple[float, float, float, float]) -> tuple[str, list[str]]:
    """(release, https urls) of the building files whose bbox touches bounds (minx, miny, maxx, maxy)."""
    with gzip.open(STAC_BUNDLE, "rt", encoding="utf-8") as f:
        idx = json.load(f)
    minx, miny, maxx, maxy = bounds
    urls = []
    for name, bb, srcs, _size in idx["collections"]["buildings/building"]["files"]:
        if bb[0] <= maxx and bb[2] >= minx and bb[1] <= maxy and bb[3] >= miny:
            urls.append(srcs[0])
    return idx["release"], urls


def fetch_overture(bounds: tuple[float, float, float, float]) -> Path:
    RAW_OVERTURE = raw_overture(bounds)
    if RAW_OVERTURE.exists():
        return RAW_OVERTURE
    release, urls = overture_files(bounds)
    minx, miny, maxx, maxy = bounds
    print(f"Overture {release}: {len(urls)} file(s)")
    ensure(RAW_OVERTURE)
    con = duckdb.connect()
    con.execute("SET threads=2; SET memory_limit='3GB'")
    con.execute("INSTALL httpfs; LOAD httpfs")
    files = ", ".join(f"'{u}'" for u in urls)
    tmp = RAW_OVERTURE.with_suffix(".tmp.parquet")
    con.execute(f"""
        COPY (
          SELECT id, ST_AsWKB(geometry) AS geometry, names."primary" AS name, sources, class, subtype, height,
                 min_height, num_floors, num_floors_underground, roof_shape, roof_material, roof_color,
                 facade_color, facade_material, has_parts, version
          FROM read_parquet([{files}])
          WHERE bbox.xmin <= {maxx} AND bbox.xmax >= {minx} AND bbox.ymin <= {maxy} AND bbox.ymax >= {miny}
        ) TO '{tmp.as_posix()}' (FORMAT parquet, COMPRESSION zstd)
    """)
    con.close()
    tmp.replace(RAW_OVERTURE)
    (RAW_OVERTURE.parent / "release.txt").write_text(release + "\n", encoding="utf-8")
    return RAW_OVERTURE


# --- OSM tags --------------------------------------------------------------------------------------------------

def fetch_osm_building_tags(bounds: tuple[float, float, float, float], step: float = 0.03) -> dict[tuple[str, int], dict]:
    """{('way', id): tags} for every OSM building (ways and relations) in the bbox, fetched in longitude slices."""
    minx, miny, maxx, maxy = bounds
    out: dict[tuple[str, int], dict] = {}
    x = minx
    while x < maxx:
        x2 = min(x + step, maxx)
        q = (f'[out:json][timeout:300];(way["building"]({miny},{x:.5f},{maxy},{x2:.5f});'
             f'relation["building"]({miny},{x:.5f},{maxy},{x2:.5f}););out tags;')
        for el in overpass(q, f"osm_buildings_{x:.3f}")["elements"]:
            out[(el["type"], el["id"])] = el.get("tags", {})
        x = x2
    return out


def parse_number(s: str | None) -> float | None:
    """First number in a tag value such as '12', '12.5 m' or '12,5'; None if there is none."""
    if not s:
        return None
    m = re.search(r"-?\d+(?:[.,]\d+)?", s)
    return float(m.group(0).replace(",", ".")) if m else None


# --- assembly --------------------------------------------------------------------------------------------------

def assign_polygon_names(points: np.ndarray, polys: list[tuple[str, object]]) -> list[str | None]:
    """Name of the first polygon containing each point (an array of shapely Points); None when none does."""
    tree = STRtree([g for _, g in polys])
    out: list[str | None] = [None] * len(points)
    idx_pt, idx_poly = tree.query(points, predicate="within")
    for p, g in zip(idx_pt.tolist(), idx_poly.tolist()):
        if out[p] is None:
            out[p] = polys[g][0]
    return out


def build(only: list[str] | None = None) -> Path:
    """buildings.parquet of the area, or (only) buildings_<comunas>.parquet of the named comunas alone: a comuna added to
    an area that exists is read from Overture and OSM by itself, the area's own table is not rebuilt."""
    if only:
        from shapely.ops import unary_union
        corr_wgs = unary_union([g for n, g in zones.load_comunas() if n in only])
    else:
        corr_wgs = the_area.load_area_wgs()
    bounds = tuple(corr_wgs.bounds)
    raw = pq.read_table(fetch_overture(bounds))
    print("raw Overture rows in bbox:", raw.num_rows)

    geoms = shapely.from_wkb(raw["geometry"].to_numpy(zero_copy_only=False))
    shapely.prepare(corr_wgs)
    keep = shapely.intersects(geoms, corr_wgs)
    raw = raw.filter(pa.array(keep))
    geoms = geoms[keep]
    n = len(geoms)
    print("buildings intersecting the area:", n)

    # metric geometry: area, centroid, chainage and offset
    to_xy = lambda c: np.column_stack(geo.lonlat_to_xy(c[:, 0], c[:, 1]))
    gxy = shapely.transform(geoms, to_xy)
    area = shapely.area(gxy)
    cxy = shapely.get_coordinates(shapely.centroid(gxy))
    lon, lat = geo.xy_to_lonlat(cxy[:, 0], cxy[:, 1])
    chain, offset = geo.project_points(corridor.load_axis_xy(), cxy, chunk=1500)

    # comuna by a representative point that is guaranteed to be inside the footprint
    pts = shapely.point_on_surface(geoms)
    comuna = assign_polygon_names(pts, zones.load_comunas())

    # sources -> OSM element
    sources = raw["sources"].to_pylist()
    osm_ref = [geo.osm_id_from_sources(s) for s in sources]
    tags = fetch_osm_building_tags(bounds)
    osm_cols: dict[str, list] = {c: [] for c in OSM_TAGS}
    matched = []
    for ref in osm_ref:
        t = tags.get(ref) if ref else None
        matched.append(t is not None)
        for col, key in OSM_TAGS.items():
            osm_cols[col].append(t.get(key) if t else None)
    print(f"Overture buildings with an OSM source: {sum(r is not None for r in osm_ref)}, "
          f"found in the OSM building download: {sum(matched)}")

    cols: dict[str, pa.Array] = {
        "id": raw["id"],
        "geometry": pa.array(list(shapely.to_wkb(geoms)), type=pa.binary()),
        "lat": pa.array(lat), "lon": pa.array(lon), "area_m2": pa.array(area),
        "class": raw["class"], "subtype": raw["subtype"], "height": raw["height"], "min_height": raw["min_height"],
        "num_floors": raw["num_floors"], "num_floors_underground": raw["num_floors_underground"],
        "roof_shape": raw["roof_shape"], "roof_material": raw["roof_material"], "roof_color": raw["roof_color"],
        "facade_color": raw["facade_color"], "facade_material": raw["facade_material"],
        "name": raw["name"], "has_parts": raw["has_parts"],
        "sources": pa.array([json.dumps(s, ensure_ascii=False, default=str) for s in sources]),
        "osm_type": pa.array([r[0] if r else None for r in osm_ref]),
        "osm_id": pa.array([r[1] if r else None for r in osm_ref], type=pa.int64()),
        "osm_matched": pa.array(matched),
        "chainage_m": pa.array(np.round(chain, 1)), "offset_m": pa.array(np.round(offset, 1)),
        "comuna": pa.array(comuna),
    }
    for c, v in osm_cols.items():
        cols[c] = pa.array(v, type=pa.string())
    cols["osm_levels_num"] = pa.array([parse_number(v) for v in osm_cols["osm_levels"]], type=pa.float64())
    cols["osm_height_num"] = pa.array([parse_number(v) for v in osm_cols["osm_height"]], type=pa.float64())
    table = pa.table(cols)
    tag = "_" + "_".join(re.sub(r"\W+", "_", c.lower()) for c in only) if only else ""
    out = ensure(OUT / f"buildings{tag}.parquet")
    pq.write_table(table, out, compression="zstd")
    write_json(OUT / f"buildings{tag}_meta.json", {
        "rows": n, "overture_release": (RAW / "overture" / "release.txt").read_text().strip(),
        "area_note": "area_m2 and chainage/offset use EPSG:32719 (UTM 19S); area is within ~0.1 % of true area",
        "attribution": "© OpenStreetMap contributors, Overture Maps Foundation",
    })
    return out


def run(only: list[str] | None = None) -> None:
    p = build(only)
    print("wrote", p)


def load_table() -> pa.Table:
    return pq.read_table(OUT / "buildings.parquet")


if __name__ == "__main__":
    import sys
    run(sys.argv[2:] if sys.argv[1:2] == ["--only"] else None)
