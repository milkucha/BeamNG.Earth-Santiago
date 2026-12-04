"""The zone polygons (packs/scl/zoning.yaml): zones_corridor.json (the pilot corridor cut at its old chainages),
and zones_open.json (the rest of the area, by comuna and urban type, from open data only: committed). Run by
pipeline/runtime.py.

    .venv\\Scripts\\python.exe -m pipeline.zoning corridor
    .venv\\Scripts\\python.exe -m pipeline.zoning open [--png]      (SCL_DATA=<data root>; pipeline.open_data first)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import shapely
import yaml
from shapely.geometry import LineString, Point, mapping
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))          # (the pipeline steps import each other by bare name)
ASSETS = ROOT / "packs" / "scl"
ATTRIBUTION_OSM = "© OpenStreetMap contributors (ODbL 1.0, https://www.openstreetmap.org/copyright)"
ATTRIBUTION_OPEN = (ATTRIBUTION_OSM + "; Overture Maps Foundation (buildings: ODbL, CC BY 4.0 parts, see "
                    "pipeline/README.md)")


def scheme() -> dict:
    return yaml.safe_load((ASSETS / "zoning.yaml").read_text(encoding="utf-8"))


def _fc(feats: list[dict], **meta) -> dict:
    return {"type": "FeatureCollection", **meta, "features": feats}


def corridor_zones(step_m: float = 2.0) -> dict:
    """The corridor cut across the axis at the reference points, so a point's polygon is the zone its chainage gave.
    Made in urbiq.corridor's own frame (the one its locate() measures in): the axis sampled every step_m, each sample
    labelled with its stretch's zone, the samples' Voronoi cells joined per zone and clipped to the corridor. A
    point's nearest sample is next to its nearest point of the axis, so a cell's zone is the zone of the chainage
    locate() gives (also inside a bend at a cut, where two stretches are both within reach); the boundaries are
    off by about step_m^2 / (8 x distance from the axis), well under a millimetre."""
    from urbiq import corridor
    c = corridor.load()
    sch = scheme()
    r = c.buffer_m + float(sch.get("corridor_margin_m", 1.0))
    line = LineString(c.xy)
    cuts = [c.refs[z["to"]] for z in sch["corridor"][:-1]]
    s = np.unique(np.concatenate([np.arange(0.0, c.length, step_m), c._s0, cuts, np.asarray(cuts) - 1e-3, [c.length]]))
    s = s[(s >= 0) & (s <= c.length)]
    pts = shapely.line_interpolate_point(line, s)
    zone = np.searchsorted(cuts, s, side="right")       # (a cut's own point starts the next zone, as zone_at did)
    cells = shapely.voronoi_polygons(shapely.multipoints(pts), extend_to=line.buffer(4 * r), ordered=True)
    cells = np.asarray(cells.geoms)
    full = _buffer(list(line.coords), r)
    feats = []
    for k, z in enumerate(sch["corridor"]):
        g = shapely.union_all(cells[zone == k]).intersection(full)
        g = shapely.transform(g, lambda xy: np.column_stack((xy[:, 0] / c._kx + c.lon0, xy[:, 1] / c._ky + c.lat0)))
        feats.append({"type": "Feature", "geometry": mapping(g),
                      "properties": {"id": z["id"], "type": z["id"], "comuna": None}})
    return _fc(feats, attribution=ATTRIBUTION_OSM, note="made by pipeline/zoning.py from axis.json and zoning.yaml")


def _buffer(co: list, r: float):
    """The round-ended buffer of a polyline as the union of its segments' and vertices' own buffers: GEOS's buffer
    of a winding line this wide can drop pieces (its flat-capped one did at Baquedano)."""
    return unary_union([LineString(co[k:k + 2]).buffer(r, quad_segs=64, cap_style="flat") for k in range(len(co) - 1)]
                       + [Point(v).buffer(r, quad_segs=64) for v in co])


def _slug(s: str) -> str:
    import unicodedata
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace(" ", "_")


def cell_stats(f: dict, sel: np.ndarray, land_m2: float) -> dict:
    """The statistics of one cell's footprints (the `when` keys of zoning.yaml `open.types`)."""
    a = f["area"][sel]
    fl, yr, q = f["floors"][sel], f["year"][sel], f["quality"][sel]
    tot = float(a.sum()) or 1.0
    known_fl = ~np.isnan(fl)
    fa = a[known_fl].sum() or 1.0

    def wmed(v):
        ok = ~np.isnan(v)
        if ok.sum() < 3:
            return float("nan")
        o = np.argsort(v[ok])
        cw = np.cumsum(a[ok][o])
        return float(v[ok][o][np.searchsorted(cw, cw[-1] / 2)])
    return {
        "n": int(sel.sum()), "coverage": tot / max(land_m2, 1.0), "med_area": float(np.median(a)) if len(a) else 0.0,
        "year": wmed(yr), "quality": wmed(q),
        "big_low_share": float(a[(a >= 1500) & ~(fl > 3)].sum() / tot),
        "high_share": float(a[known_fl & (fl >= 8)].sum() / fa),
        "mid_share": float(a[known_fl & (fl >= 3) & (fl <= 5)].sum() / fa),
        "industry_share": float(a[np.isin(f["use"][sel], ["I", "L"])].sum() / tot),
    }


# Overture / OSM building classes (lower case) that mark a use
INDUSTRIAL_TAGS = ("industrial", "warehouse", "hangar", "factory", "manufacture", "storage_tank", "depot")
COMMERCIAL_TAGS = ("commercial", "retail", "office", "supermarket", "mall", "kiosk")
APARTMENT_TAGS = ("apartments", "dormitory")
APT_FLOORS = 8


def open_facts(parquet: Path | None = None) -> dict:
    """Per footprint of data/buildings/buildings.parquet, open attributes only:
    x, y, area, floors (Overture, OSM levels, heights / 3), the Overture class else the OSM building tag (lower case),
    whether the footprint is in an OSM heritage polygon (open_data.load_heritage), and the flags OSM land use and place names give (open_data.py):
    in landuse industrial, in commercial / retail, in a named estate."""
    import duckdb
    import common
    import geo
    import open_data
    rows = duckdb.sql(f"""
        select b.lon, b.lat, b.area_m2,
               coalesce(b.num_floors, b.osm_levels_num, round(b.height / 3.0), round(b.osm_height_num / 3.0)),
               lower(coalesce(b."class", b.osm_building, ''))
        from '{(parquet or common.DATA / "buildings/buildings.parquet").as_posix()}' b
        where b.area_m2 >= 25""").fetchnumpy()
    v = list(rows.values())
    x, y = geo.lonlat_to_xy(np.asarray(v[0], float), np.asarray(v[1], float))
    x, y = np.asarray(x), np.asarray(y)
    num = lambda a: np.asarray(np.ma.filled(np.ma.masked_invalid(np.ma.asarray(a, float)), np.nan), float)
    tag = np.asarray(np.ma.filled(np.ma.asarray(v[4], object), ""), object)
    nan = np.full(len(x), np.nan)
    f = {"x": x, "y": y, "area": num(v[2]), "floors": num(v[3]), "tag": tag,
         "year": nan, "quality": nan, "use": np.full(len(x), "", object)}
    f.update(landuse_flags(x, y, open_data.load_landuse(), open_data.load_places(), geo, heritage=open_data.load_heritage()))
    f["zt"] = f.pop("her")
    return f


def landuse_flags(x, y, landuse: list[dict], places: list[dict], geo=None, estate_place_m: float | None = None,
                  heritage: list[dict] = ()) -> dict:
    """{ind, com, estate, her}: boolean per point (metric x, y) from OSM land use polygons (lon/lat), place names and
    heritage polygons."""
    import open_data
    from shapely.ops import transform
    if geo is None:
        import geo
    estate_place_m = estate_place_m if estate_place_m is not None else float(scheme()["open"]["estate_place_m"])
    to_xy = lambda g: transform(lambda a, b, z=None: geo.lonlat_to_xy(a, b), g)
    kinds = {"ind": [], "com": [], "estate": [], "her": [to_xy(h["geom"]) for h in heritage]}
    for p in landuse:
        if p["landuse"] == "industrial":
            kinds["ind"].append(to_xy(p["geom"]))
        elif p["landuse"] in ("commercial", "retail"):
            kinds["com"].append(to_xy(p["geom"]))
        elif p["landuse"] == "residential" and open_data.is_estate_name(p["name"]):
            kinds["estate"].append(to_xy(p["geom"]))
    for pl in places:
        if open_data.is_estate_name(pl["name"]):
            px, py = geo.lonlat_to_xy(pl["x"], pl["y"])
            kinds["estate"].append(shapely.Point(px, py).buffer(estate_place_m))
    out = {}
    for k, gs in kinds.items():
        m = np.zeros(len(x), bool)
        if gs:
            u = shapely.union_all(gs)
            shapely.prepare(u)
            m = shapely.contains_xy(u, x, y)
        out[k] = m
    return out


def _plot_adjust(med_area: float, table: list) -> float:
    return next(add for hi, add in table if med_area <= hi)


def open_cell_stats(f: dict, sel: np.ndarray, land_m2: float, comuna: str, o: dict) -> dict:
    """cell_stats from open attributes, with `year` and `quality` estimated from the comuna's hand-written era and
    income and what the cell shows (the `open:` section of zoning.yaml)."""
    st = cell_stats(f, sel, land_m2)
    c = o["comunas"][comuna]
    a, tag = f["area"][sel], f["tag"][sel]
    tot = float(a.sum()) or 1.0
    n = max(int(sel.sum()), 1)
    fl = f["floors"][sel]
    st["industry_share"] = float(a[np.isin(tag, INDUSTRIAL_TAGS) | f["ind"][sel]].sum() / tot)
    st["comm_share"] = float(a[np.isin(tag, COMMERCIAL_TAGS) | f["com"][sel]].sum() / tot)
    st["apt_share"] = float(a[np.isin(tag, APARTMENT_TAGS) | (fl >= APT_FLOORS)].sum() / tot)
    st["estate_share"] = float(f["estate"][sel].sum() / n)
    st["heritage_share"] = float(f["zt"][sel].sum() / n)
    year = float(c["era"])
    if st["heritage_share"] >= 0.3:
        year = min(year, float(o["heritage_era"]))
    if st["apt_share"] >= 0.5:
        year += float(o["apartment_era_add"])
    q = float(c["income"]) + _plot_adjust(st["med_area"], o["plot_adjust"])
    if st["estate_share"] >= 0.5:
        year = min(max(year, o["estate_era"][0]), o["estate_era"][1])
        q += float(o["estate_quality_add"])
    st["year"], st["quality"] = year, min(5.0, max(1.0, q))
    return st


def _when(when: dict, st: dict, comuna: str) -> bool:
    for k, v in when.items():
        if k == "comuna":
            if comuna not in v:
                return False
        elif not (v[0] <= st[k] <= v[1]):      # (nan never matches)
            return False
    return True


def area_zones(png: Path | None = None, only: list[str] | None = None) -> dict:
    """zones_open.json: the area cut into cells of zoning.yaml `cells.size_m` (each cell split at comuna borders), each
    part typed by the first `types` row its buildings' statistics match, the parts joined per (comuna, type).
    From open data only (open_facts, open_cell_stats, the `open:` section).
    only: just these comunas, from their own table (data/buildings/buildings_<comuna>.parquet, made by
    `pipeline.buildings --only`); their features replace the ones in the zones_open.json that exists and every other
    comuna's are kept as they are. The partition into comunas is still the whole area's."""
    import area
    import zones as zmod
    from shapely.ops import transform
    import geo
    sch = scheme()
    size, nmin = float(sch["cells"]["size_m"]), int(sch["cells"]["min_buildings"])
    whole = area.comunas_xy()
    pieces, done = [], None
    for name, g in zmod.load_comunas():          # a gap-free partition of the area by comuna
        g = transform(lambda x, y, z=None: geo.lonlat_to_xy(x, y), g).buffer(area.CLOSE_M + 1.0).intersection(whole)
        if done is not None:
            g = g.difference(done)
        pieces.append((name, g))
        done = g if done is None else done.union(g)
    slug = "_".join(re.sub(r"\W+", "_", c.lower()) for c in only) if only else ""
    f = open_facts(common.DATA / "buildings" / f"buildings_{slug}.parquet" if only else None)
    rows = sch["open"]["types"]
    x0, y0, x1, y1 = whole.bounds
    ip, ic = shapely.STRtree([g for _, g in pieces]).query(shapely.points(f["x"], f["y"]), predicate="within")
    com = np.full(len(f["x"]), -1)
    com[ip] = ic
    bix, biy = ((f["x"] - x0) // size).astype(int), ((f["y"] - y0) // size).astype(int)
    members: dict[tuple[int, int, int], list[int]] = {}
    for i in np.flatnonzero(com >= 0):
        members.setdefault((int(com[i]), int(bix[i]), int(biy[i])), []).append(int(i))
    units = []                                   # [comuna, ix, iy, geometry, stats, type]
    for k, (name, g) in enumerate(pieces):
        if only and name not in only:
            continue
        shapely.prepare(g)
        bx0, by0, bx1, by1 = g.bounds
        for ix in range(int((bx0 - x0) // size), int((bx1 - x0) // size) + 1):
            for iy in range(int((by0 - y0) // size), int((by1 - y0) // size) + 1):
                box = shapely.box(x0 + ix * size, y0 + iy * size, x0 + (ix + 1) * size, y0 + (iy + 1) * size)
                if not g.intersects(box):
                    continue
                u = g.intersection(box)
                sel = np.zeros(len(f["x"]), bool)
                sel[members.get((k, ix, iy), [])] = True
                units.append([name, ix, iy, u, open_cell_stats(f, sel, u.area, name, sch["open"]), None])
    for u in units:
        if u[4]["n"] >= nmin:
            u[5] = next((t["type"] for t in rows if _when(t.get("when") or {}, u[4], u[0])), None)
    by_key = {(u[0], u[1], u[2]): u for u in units}
    for u in units:                              # sparse parts: their comuna neighbours' most common type
        if u[5] is None and u[4]["n"] > 0:
            near = [by_key[(u[0], u[1] + dx, u[2] + dy)][5] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (u[0], u[1] + dx, u[2] + dy) in by_key and by_key[(u[0], u[1] + dx, u[2] + dy)][5]]
            if near:
                u.append(max(set(near), key=near.count))
    groups: dict[tuple[str, str], list] = {}
    for u in units:
        t = u[6] if len(u) > 6 else u[5]
        if t:
            groups.setdefault((u[0], t), []).append(u[3])
    feats, counts = [], {}
    order = {t: k for k, t in enumerate(dict.fromkeys(t["type"] for t in rows))}
    for (name, t), gs in sorted(groups.items(), key=lambda kv: (kv[0][0], order[kv[0][1]])):
        g = shapely.union_all(gs).buffer(0)
        counts[f"{name}.{t}"] = round(g.area / 1e6, 2)
        gw = transform(lambda x, y, z=None: geo.xy_to_lonlat(x, y), g)
        feats.append({"type": "Feature", "geometry": mapping(shapely.set_precision(gw, 1e-7)),
                      "properties": {"id": f"{_slug(name)}.{t}", "type": t, "comuna": name}})
    if png:
        _png(units, png, order)
    if only:
        old = json.loads((ASSETS / "zones_open.json").read_text(encoding="utf-8"))
        feats = [f for f in old["features"] if f["properties"]["comuna"] not in only] + feats
    write("zones_open.json", _fc(feats, attribution=ATTRIBUTION_OPEN, note=(
        "made by pipeline/zoning.py `open_zones` from open data only (footprints and their attributes, OSM land "
        "use and place names, OSM heritage polygons, hand-written comuna character)")))
    return counts


def _png(units, path: Path, order: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    cmap = plt.get_cmap("tab10")
    fig, ax = plt.subplots(figsize=(14, 14))
    for u in units:
        t = u[6] if len(u) > 6 else u[5]
        for p in getattr(u[3], "geoms", [u[3]]):
            if p.geom_type == "Polygon":
                ax.fill(*p.exterior.xy, color=cmap(order[t] % 10) if t else "#eeeeee", lw=0)
    ax.legend(handles=[Patch(color=cmap(k % 10), label=t) for t, k in order.items()], loc="lower left")
    ax.set_aspect("equal")
    ax.set_axis_off()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=90, bbox_inches="tight")


def write(name: str, fc: dict) -> Path:
    import common
    p = ASSETS / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return p


if __name__ == "__main__":
    what = sys.argv[1:] or ["corridor"]
    if "corridor" in what:
        print("wrote", write("zones_corridor.json", corridor_zones()))
    if "open" in what:
        import common
        only = sys.argv[sys.argv.index("--only") + 1:] if "--only" in sys.argv else None
        print(area_zones(ROOT / "out" / "area" / "zones_open.png" if "--png" in what else None, only=only))
