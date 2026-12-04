"""The pipeline's outputs in the small files the generator reads at run time (packs/scl/).

    .venv\\Scripts\\python.exe -m pipeline.runtime          (SCL_DATA=<data root>, default MAIN\\data)

axis.json           the axis and its reference points (from OSM, ODbL): committed.
area.json           the union of area.yaml's comunas (OSM, ODbL): committed.
zones_corridor.json the corridor's zones (from axis.json): committed.
heritage_osm.json   OSM heritage polygons (ODbL), the open setup's heritage: committed.
open_heights.json   per-footprint floors band and tower flag from Google Open Buildings (CC BY 4.0): committed. Built through the
                    source plug-ins and sources.yaml; `merge_sources` also writes source_coverage.json (counts only).
zones_open.json     the area's cells typed from open data (pipeline/zoning.py): committed.
"""
import json
import sys
from pathlib import Path

import duckdb
import shapely
from shapely.geometry import mapping, shape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))          # (the pipeline steps import each other by bare name)
import common  # noqa: E402

DATA, ASSETS = common.DATA, ROOT / "packs" / "scl"
RENAME = {"Av. Brasil / Los Héroes": "Los Héroes", "Plaza Baquedano": "Baquedano"}


def axis() -> None:
    line = json.loads((DATA / "corridor/axis.geojson").read_text(encoding="utf-8"))["features"][0]["geometry"]
    pts = json.loads((DATA / "corridor/chainage.json").read_text(encoding="utf-8"))["points"]
    refs = {RENAME.get(k, k): round(v["chainage_m"], 1) for k, v in pts.items()}
    coords = [[round(x, 7), round(y, 7)] for x, y, *_ in line["coordinates"]]
    (ASSETS / "axis.json").write_text(json.dumps({"axis": coords, "buffer_m": 600, "refs": refs}, ensure_ascii=False),
                                      encoding="utf-8")


def area_json() -> None:
    """area.json: the union of the area's comunas (data/zones/comunas.geojson, OSM), as urbiq/area.py reads it."""
    import area
    g = area.comunas_wgs()
    fc = {"type": "FeatureCollection", "attribution": common.ATTRIBUTION_OSM,
          "comunas": list(area.config()["comunas"]),
          "features": [{"type": "Feature", "properties": {"name": "Santiago area"},
                        "geometry": mapping(shapely.set_precision(g, 1e-7))}]}
    (ASSETS / "area.json").write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def heritage_osm() -> int:
    """heritage_osm.json ({"zones": [{name, category, ring}]}): the OSM heritage polygons of the area (open_data.load_heritage),
    SCL_DATA=<data>/area after `python -m pipeline.open_data` fetched them."""
    import open_data
    zones = []
    for h in open_data.load_heritage():
        g = h["geom"].simplify(0.00002)
        for poly in getattr(g, "geoms", [g]):
            if poly.geom_type == "Polygon" and not poly.is_empty:
                zones.append({"name": h["name"] or h["title"], "category": h["title"],
                              "ring": [[round(x, 7), round(y, 7)] for x, y in list(poly.exterior.coords)[:-1]]})
    (ASSETS / "heritage_osm.json").write_text(json.dumps({"attribution": common.ATTRIBUTION_OSM, "zones": zones},
                                                         ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(zones)


MIN_AREA_M2 = 25.0


TOWER_M = 45.0              # a footprint whose tallest part reaches this is flagged a tower (about 15 floors)


def _height_points(buildings: str, heights: list[str]) -> list[tuple]:
    """(lat, lon, floors, tower floors) per footprint of `buildings` that has Open Buildings floors in one of the
    `heights` tables. Goes through the source plug-ins and the pack's ranking (packs/<id>/sources.yaml): the run-time
    file holds the sources the engine does not read itself (not `upstream`), the first in each field's order."""
    import tempfile
    from open_buildings_height import floors_from_height
    import sources
    from sources import merge
    rank, upstream = merge.load_ranking(ASSETS)
    with tempfile.TemporaryDirectory() as tmp:
        ob = Path(tmp) / "open_buildings.parquet"
        sources.get("open_buildings").build(buildings, ob.as_posix(), heights=heights)
        m = merge.merged_sql(rank, {"open_buildings": ob}, skip=upstream)
        rows = duckdb.sql(f"""
            select b.geometry, m.floors, m.height_max_m from '{buildings}' b join ({m}) m using (id)
            where b.area_m2 >= {MIN_AREA_M2} and m.floors is not null""").fetchall()
    pts = []
    for wkb, fl, hmax in rows:
        g = shapely.from_wkb(bytes(wkb))
        poly = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
        xs, ys = zip(*list(poly.exterior.coords)[:-1])
        tw = int(floors_from_height(hmax)) if hmax is not None and hmax >= TOWER_M else 0
        pts.append((round(sum(ys) / len(ys) * 1e6), round(sum(xs) / len(xs) * 1e6), int(fl), tw if tw > fl else 0))
    return pts


def _write_heights(pts: list[tuple]) -> dict:
    import numpy as np
    pts = sorted(pts)
    lat, lon, fl, tw = (np.array(c) for c in zip(*pts))
    doc = {"attribution": "Google Open Buildings 2.5D Temporal, CC BY 4.0 (https://sites.research.google/open-buildings/)",
           "scale": 1e6, "lat0": int(lat[0]), "lon0": int(lon.min()),
           "columns": {"dlat": np.diff(lat, prepend=lat[0]).tolist(), "lon": (lon - lon.min()).tolist(),
                       "floors": fl.tolist()},
           "tower": {str(i): int(f) for i, f in enumerate(tw) if f}}
    (ASSETS / "open_heights.json").write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    return {"records": len(pts), "tower": len(doc["tower"]), "bytes": (ASSETS / "open_heights.json").stat().st_size}


def open_heights_add(buildings: str, heights: str) -> dict:
    """Add a comuna to open_heights.json: the file's own records stay as they are, the footprints of `buildings`
    (buildings_<comuna>.parquet) with a row in `heights` (heights_<name>.parquet) are added. A footprint already in the
    file (same centre) is kept once."""
    import numpy as np
    old = json.loads((ASSETS / "open_heights.json").read_text(encoding="utf-8"))
    c = old["columns"]
    lat = old["lat0"] + np.cumsum(c["dlat"])
    lon = old["lon0"] + np.array(c["lon"])
    tw = {int(k): v for k, v in old["tower"].items()}
    pts = [(int(a), int(o), int(f), tw.get(i, 0)) for i, (a, o, f) in enumerate(zip(lat, lon, c["floors"]))]
    have = {(p[0], p[1]) for p in pts}
    return _write_heights(pts + [p for p in _height_points(buildings, [heights]) if p[:2] not in have])


def open_heights() -> dict:
    """open_heights.json: per footprint (of the area, 25 m2 and up) the floors band from the median Open Buildings
    height and, where its tallest part reaches TOWER_M, the floors of that height. The formula is the one
    open_buildings_height.floors_from_height: one rule for every building (round((h - 1) / 3)). Keyed by the
    footprint's centre as the server computes it; stored packed: records sorted by latitude, `dlat` the steps in 1e-6 degrees
    from `lat0`, `lon` the offsets from `lon0` in 1e-6 degrees; `tower` as {index: floors}."""
    ob = common.MAIN / "data/open_sources/open_buildings"
    return _write_heights(_height_points((DATA / "buildings/buildings.parquet").as_posix(),
                                         [(ob / "heights_corridor.parquet").as_posix(),
                                          (ob / "heights_area.parquet").as_posix()]))


def merge_sources() -> dict:
    """The merge step: every source plug-in writes its table for the area's footprints ($SCL_DATA/sources/<name>.parquet),
    they are combined by packs/<id>/sources.yaml into $SCL_DATA/sources/merged.parquet, and the share of footprints each
    source supplied per field goes to packs/<id>/source_coverage.json (counts only, no rows) and is printed."""
    import sources
    from sources import merge
    rank, upstream = merge.load_ranking(ASSETS)
    b = (DATA / "buildings/buildings.parquet").as_posix()
    out = DATA / "sources"
    tables, info = {}, {}
    for name in sorted({s for lst in rank.values() for s in lst}):
        src = sources.get(name)
        tables[name] = out / f"{name}.parquet"
        info[name] = {"rows": src.build(b, tables[name].as_posix()), "licence": src.licence, "attribution": src.attribution}
    con = duckdb.connect()
    merged = (out / "merged.parquet").as_posix()
    con.execute(f"copy ({merge.merged_sql(rank, tables)}) to '{merged}' (format parquet)")
    total = con.execute(f"select count(distinct id) from '{b}'").fetchone()[0]
    cov = merge.coverage(con, f"'{merged}'", total)
    doc = {"footprints": total, "upstream": upstream, "sources": info, "coverage": cov}
    (ASSETS / "source_coverage.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    cols = [*info, "none"]
    print(f"{'field':14}" + "".join(f"{k:>16}" for k in cols))
    for f, c in cov.items():
        print(f"{f:14}" + "".join(f"{100 * c.get(k, 0) / total:15.1f}%" for k in cols))
    return {"footprints": total, "sources": {k: v["rows"] for k, v in info.items()}}


if __name__ == "__main__":
    if sys.argv[1:] == ["merge_sources"]:              # (SCL_DATA=<data>/area)
        sys.exit(print("merge_sources:", merge_sources()))
    if sys.argv[1:] == ["open_heights"]:             # (SCL_DATA=<data>/area: the area's footprints)
        sys.exit(print("open_heights:", open_heights()))
    if sys.argv[1:2] == ["open_heights_add"]:         # <buildings_<comuna>.parquet> <heights_<name>.parquet>
        sys.exit(print("open_heights:", open_heights_add(*sys.argv[2:4])))
    if sys.argv[1:] == ["area_json"]:                # (SCL_DATA=<data root whose zones/comunas.geojson has the area's comunas>)
        sys.exit(print("area.json:", area_json()))
    if sys.argv[1:] == ["heritage_osm"]:
        sys.exit(print("heritage_osm zones:", heritage_osm()))
    from pipeline import zoning
    axis()
    area_json()
    zoning.write("zones_corridor.json", zoning.corridor_zones())
