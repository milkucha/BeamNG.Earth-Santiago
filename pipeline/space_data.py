"""Public-space data for the corridor: lawns, pedestrian streets and plazas, park paths, trees, street-kit positions.

Reads the scoping data in MAIN/data/public_space/ (spaces.geojson, raw/*.json: OSM via Overpass 2026-11-27, plus the
Overture points inside spaces.geojson) and the building footprints (data/buildings/buildings.parquet). Writes small
runtime files to packs/scl/space/ (see README there). All coordinates are metres in EPSG:32719 (pipeline.geo
lonlat_to_xy), rounded to 0.1 m. Deterministic: no network, no randomness.

    .venv\\Scripts\\python.exe -W ignore -m pipeline.space_data
"""
from __future__ import annotations

import glob
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import shapely
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.ops import substring, unary_union
from shapely.strtree import STRtree

from pipeline.geo import lonlat_to_xy, xy_to_lonlat

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))          # (the pipeline steps import each other by bare name)
import area as the_area                       # noqa: E402  (reads data/zones: run with SCL_DATA=<data>/area)
# a worktree has no data/: walk up to the checkout that has it
MAIN = next(p for p in HERE.parents if (p / "data" / "public_space" / "spaces.geojson").exists())
DATA = MAIN / "data"
OUT = HERE.parents[1] / "packs" / "scl" / "space"
AXIS = HERE.parents[1] / "packs" / "scl" / "axis.json"
MARGIN = 325.0
# flat or small memorials: drawn with the monument kit they would stand as 6-8 m statues
FLAT_OR_SMALL = {"plaque", "graffiti", "mural", "mosaic", "painting", "ghost_bike", "peace_pole", "stone", "cannon", "bust"}

PALMS = {"phoenix", "jubaea", "washingtonia", "trachycarpus", "syagrus", "butia", "chamaerops", "livistona", "cocos",
         "arecastrum", "howea", "archontophoenix", "chamaedorea", "brahea", "roystonea", "arecaceae"}
CYPRESS = {"cupressus", "cupressocyparis", "x cuprocyparis", "×cuprocyparis", "juniperus", "thuja", "platycladus",
           "chamaecyparis", "austrocedrus", "cupressaceae", "taxodium"}
PINES = {"pinus", "cedrus", "araucaria", "abies", "pseudotsuga", "picea", "casuarina", "podocarpus", "taxus", "larix"}
LIC = "Contains OpenStreetMap data (c) OpenStreetMap contributors, ODbL; Overture Maps Foundation (ODbL parts)."


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", (s or "").lower()) if unicodedata.category(c) != "Mn")


def to_m(g):
    return shapely.transform(g, lambda a: np.column_stack(lonlat_to_xy(a[:, 0], a[:, 1])))


def to_ll(g):
    return shapely.transform(g, lambda a: np.round(np.column_stack(xy_to_lonlat(a[:, 0], a[:, 1])), 6))


def ll(x, y):
    a, b = xy_to_lonlat(x, y)
    return round(float(a), 6), round(float(b), 6)


def polys(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [p for part in getattr(g, "geoms", []) for p in polys(part)]


def lines(g):
    if g.is_empty:
        return []
    if g.geom_type == "LineString":
        return [g]
    return [p for part in getattr(g, "geoms", []) for p in lines(part)]


def clean(g, min_area=4.0, simp=0.3):
    """Valid, simplified polygons of g on a 0.1 m grid, without slivers."""
    g = shapely.make_valid(g).simplify(simp)
    out = []
    for p in polys(g):
        p = shapely.set_precision(p, 0.1)
        out += [q for q in polys(p) if q.area >= min_area]
    return out


def num(v):
    try:
        return float(str(v).replace(",", ".").split()[0])
    except (ValueError, IndexError):
        return 0.0


def llc(g):
    return [list(ll(x, y)) for x, y in g.coords]


def gj(path, rows):
    feats = [dict(type="Feature", properties=p, geometry=mapping(to_ll(g))) for p, g in rows]
    doc = dict(type="FeatureCollection", crs="EPSG:4326 (lon, lat)", note=LIC, features=feats)
    path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def taxon(t):
    return t.get("genus") or t.get("species") or t.get("taxon") or t.get("leaf_type") or ""


def species_class(tags: dict) -> str:
    sp = norm(tags.get("species") or tags.get("species:es") or "")
    ge = norm(tags.get("genus") or sp.split(" ")[0])
    lt = tags.get("leaf_type")
    if "platanus" in ge or "platano" in sp:
        return "plane"
    if ge in PALMS or lt == "palm":
        return "palm"
    if "eucalypt" in ge or "eucalipto" in sp:
        return "eucalyptus"
    if ge in CYPRESS or "cipres" in sp:
        return "cypress"
    if ge in PINES or "pino" in sp or lt == "needleleaved":
        return "pine"
    return "other_broadleaf"


# --- inputs -----------------------------------------------------------------------------------------------------
def load_spaces():
    d = json.loads((DATA / "public_space" / "spaces.geojson").read_text(encoding="utf-8"))
    return [(f["properties"], to_m(shape(f["geometry"]))) for f in d["features"]]


def load_raw(name):
    els = {}
    for p in sorted(glob.glob(str(DATA / "public_space" / "raw" / f"{name}_*.json"))):
        for e in json.loads(Path(p).read_text(encoding="utf-8"))["elements"]:
            els[(e["type"], e["id"])] = e
    return [els[k] for k in sorted(els)]


def way_line(e):
    pts = [(n["lon"], n["lat"]) for n in e.get("geometry", [])]
    return to_m(LineString(pts)) if len(pts) >= 2 else None


def load_buildings(bbox):
    area_parquet = DATA / "area" / "buildings" / "buildings.parquet"      # the comunas' footprints (pipeline.buildings, SCL_DATA=data/area)
    t = pq.read_table(area_parquet if area_parquet.exists() else DATA / "buildings" / "buildings.parquet", columns=["geometry"])
    gs = to_m(shapely.from_wkb(t["geometry"].to_pylist()))
    x0, y0, x1, y1 = bbox
    return [g for g in gs if g.bounds[2] >= x0 and g.bounds[0] <= x1 and g.bounds[3] >= y0 and g.bounds[1] <= y1]


# --- pedestrian street widths -----------------------------------------------------------------------------------
def facade_width(line, tree, blds, maxr=20.0):
    """Median facade-to-facade gap across a street, from rays cast to both sides every ~4 m: (width, method, note)."""
    L = line.length
    ds = np.linspace(min(3.0, L / 2), L - min(3.0, L / 2), max(2, int(L // 4)))
    both, single = [], []
    for d in ds:
        p, a, b = line.interpolate(d), line.interpolate(max(d - 1, 0)), line.interpolate(min(d + 1, L))
        tx, ty = b.x - a.x, b.y - a.y
        h = np.hypot(tx, ty)
        if h == 0:
            continue
        nx, ny = -ty / h, tx / h
        hit = []
        for s in (1, -1):
            ray = LineString([(p.x, p.y), (p.x + s * nx * maxr, p.y + s * ny * maxr)])
            best = None
            for i in tree.query(ray):
                ix = ray.intersection(blds[i])
                if not ix.is_empty:
                    dd = p.distance(ix)
                    best = dd if best is None else min(best, dd)
            hit.append(best)
        if hit[0] is not None and hit[1] is not None:
            both.append(hit[0] + hit[1])
        elif hit[0] is not None or hit[1] is not None:
            single.append(2 * (hit[0] if hit[0] is not None else hit[1]))
    n = len(ds)
    if len(both) >= 3 and len(both) >= 0.25 * n:
        return float(np.median(both)), "facade_gap_median", f"{len(both)}/{n} samples with a facade on both sides"
    if len(single) + len(both) >= 3:
        return float(np.median(single + both)), "one_side_x2", f"{len(single)} one-sided, {len(both)} two-sided samples"
    return None, "default", f"{len(both) + len(single)}/{n} samples hit a facade"


def street_width(props, line, tree, blds):
    nm = norm(props.get("name", ""))
    try:
        w = float(str(props.get("tags", {}).get("width", "")).replace(",", "."))
        return float(np.clip(w, 3, 30)), "osm_width", "width tag"
    except ValueError:
        pass
    w, method, note = facade_width(line, tree, blds)
    if w is None:
        w = 5.0 if re.search(r"pasaje|callejon|escalera", nm) else 7.0
    if method != "default":  # footprints run facade to facade: take off an allowance for kerb/arcade/kiosk strips (calibrated on Paseo Ahumada, ~12 m)
        w -= min(6.0, 0.35 * w)
        note += "; minus facade allowance min(6, 0.35 gap)"
    lo, hi = (3.0, 8.0) if re.search(r"pasaje|callejon", nm) else (4.0, 20.0)
    c = float(np.clip(w, lo, hi))
    if c != w:
        note += f"; clamped {w:.1f} -> {c:.1f}"
    return c, method, note


# --- main -------------------------------------------------------------------------------------------------------
def build():
    OUT.mkdir(parents=True, exist_ok=True)
    cg = json.loads((DATA / "corridor" / "corridor.geojson").read_text(encoding="utf-8"))
    corridor = to_m(shape(cg["features"][0]["geometry"]))
    # the area (pipeline/area.py: the 14 comunas, 2 m simplified) plus the corridor's margin, as before the area
    area = unary_union([the_area.load_area_xy().simplify(2.0), corridor.buffer(MARGIN)])
    shapely.prepare(area)
    in_cor = lambda g: bool(corridor.intersects(g))
    blds = load_buildings(area.bounds)
    btree = STRtree(blds)
    cut_b = cutter(blds)
    spaces = [(p, g) for p, g in load_spaces() if area.intersects(g)]
    by = lambda *k: [(p, g) for p, g in spaces if p["kind"] in k]
    areal = lambda rows: [(p, g) for p, g in rows if g.geom_type in ("Polygon", "MultiPolygon")]

    print("loaded", len(blds), "buildings", len(spaces), "spaces", flush=True)
    # plazas and pedestrian areas
    plaza_rows = []
    for p, g in areal(by("square", "pedestrian_area")):
        for q in clean(cut_b(g.intersection(area))):
            plaza_rows.append((dict(id=p["id"], kind="plaza" if p["kind"] == "square" else "pedestrian_area", name=p["name"],
                                    area_m2=round(q.area), in_corridor=in_cor(q), source=p.get("source", "osm")), q))
    plaza_union = unary_union([g for _, g in plaza_rows] or [Polygon()])

    print("stage", 'pedestrian streets: lines', flush=True)
    # pedestrian streets: lines to polygons
    street_rows, street_report, paving_paths = [], [], []
    for p, g in sorted(by("pedestrian_street"), key=lambda r: r[0]["id"]):
        g = g.intersection(area)
        if g.is_empty or g.geom_type != "LineString" or g.length < 8:
            continue
        # plaza outlines are mapped as pedestrian lines too: the plaza polygon already covers them
        if g.intersection(plaza_union.buffer(3)).length > 0.7 * g.length:
            continue
        w, method, note = street_width(p, g, btree, blds)
        for q in clean(cut_b(g.buffer(w / 2, cap_style="flat", join_style="round"))):
            street_rows.append((dict(id=p["id"], kind="pedestrian_street", name=p["name"], width_m=round(w, 1), width_method=method,
                                     width_note=note, length_m=round(g.length), in_corridor=in_cor(q), source=p.get("source", "osm")), q))
        street_report.append((p["id"], p["name"], round(w, 1), method))
        paving_paths.append(["bne_urbiq_scl_paving_baldosa", round(w, 1), llc(g), p["id"]])
    street_union = unary_union([g for _, g in street_rows] or [Polygon()])

    print("stage", 'park paths:', flush=True)
    # park paths: footways and paths inside parks, gardens, squares
    green = areal(by("park", "garden", "square", "pedestrian_area", "recreation_ground", "grass"))
    gtree = STRtree([g for _, g in green])
    path_rows = []
    for e in load_raw("paths_furniture"):
        t = e.get("tags", {})
        if e["type"] != "way" or t.get("highway") not in ("footway", "path", "cycleway") or t.get("footway") in ("sidewalk", "crossing") or t.get("area") == "yes":
            continue
        ln = way_line(e)
        if ln is None:
            continue
        ln = ln.intersection(area)
        if ln.is_empty:
            continue
        inside = next((green[i][0] for i in gtree.query(ln) if ln.intersection(green[i][1]).length > 0.5 * ln.length), None)
        if inside is None:
            continue
        w = num(t.get("width")) or {"footway": 3.0, "path": 2.0, "cycleway": 3.0}[t["highway"]]
        w = float(np.clip(w, 2.0, 4.0))
        paving_paths += [["bne_urbiq_scl_paving_maicillo", w, llc(seg), f"w{e['id']}"] for seg in lines(ln)]
        for q in clean(cut_b(ln.buffer(w / 2, cap_style="flat"))):
            path_rows.append((dict(id=f"w{e['id']}", kind="path", highway=t["highway"], width_m=w, space=inside["name"] or inside["kind"],
                                   in_corridor=in_cor(q)), q))
    path_union = unary_union([g for _, g in path_rows] or [Polygon()])

    print("stage", 'lawns', flush=True)
    # lawns
    flower = areal(by("flowerbed"))
    flower_union = unary_union([g for _, g in flower] or [Polygon()])
    fl_rows = [(dict(id=p["id"], kind="flowerbed", name=p["name"], area_m2=round(q.area), in_corridor=in_cor(q)), q)
               for p, g in flower for q in clean(g.intersection(area), 1.0)]
    pools = unary_union([g for p, g in by("fountain") if g.geom_type == "Polygon"] or [Polygon()])
    grass = areal(by("grass"))
    grass_union = unary_union([g for _, g in grass] or [Polygon()])
    pieces = [g for _, g in plaza_rows + street_rows + path_rows] + blds + [g for _, g in flower] + polys(pools)
    cut_all, cut_all_g = cutter(pieces), cutter(pieces + [g for _, g in grass])
    lawn_rows = []
    for p, g in grass:
        for q in clean(cut_all(g.intersection(area))):
            lawn_rows.append((dict(id=p["id"], kind="grass", name=p["name"], median=bool(p.get("median")), inferred=False,
                                   area_m2=round(q.area), in_corridor=in_cor(q)), q))
    for p, g in areal(by("park", "garden", "recreation_ground")):
        if g.area < 100:
            continue
        # a park with mapped grass inside is covered by those polygons; paved plazas tagged as parks are not lawn
        if g.intersection(grass_union).area > 0.1 * g.area:
            continue
        if str(p.get("overture", "")).startswith("pedestrian") or norm(p["name"]).startswith("plaza"):
            continue
        for q in clean(cut_all_g(g.intersection(area))):
            lawn_rows.append((dict(id=p["id"], kind=p["kind"], name=p["name"], median=bool(p.get("median")), inferred=True,
                                   area_m2=round(q.area), in_corridor=in_cor(q)), q))

    print("stage", 'trees', flush=True)
    # trees
    tree_rows = []
    raw_trees = load_raw("trees")
    for e in raw_trees:
        t = e.get("tags", {})
        if t.get("natural") == "tree" and e["type"] == "node":
            x, y = lonlat_to_xy(e["lon"], e["lat"])
            if area.contains(Point(x, y)):
                tree_rows.append([round(x, 1), round(y, 1), species_class(t), num(t.get("height")), "osm_tree", taxon(t)])
    mapped = STRtree([Point(r[0], r[1]) for r in tree_rows])
    nrows = 0
    for e in raw_trees:
        t = e.get("tags", {})
        if t.get("natural") != "tree_row" or e["type"] != "way":
            continue
        ln = way_line(e)
        if ln is None:
            continue
        nrows += 1
        cls = species_class(t)
        sp = num(t.get("spacing")) or (8.0 if cls in ("palm", "plane") else 7.0)
        for seg in lines(ln.intersection(area)):
            n = max(1, round(seg.length / sp))
            for i in range(n):
                p = seg.interpolate((i + 0.5) * seg.length / n)
                if len(mapped.query(p.buffer(2.0), predicate="intersects")) == 0:
                    tree_rows.append([round(p.x, 1), round(p.y, 1), cls, num(t.get("height")), "tree_row", taxon(t)])
    tree_rows.sort()
    flagged = flag_avenues(spaces, tree_rows, corridor)
    kit = street_kit(spaces, area, in_cor, green)

    gj(OUT / "lawns.geojson", lawn_rows)
    gj(OUT / "flowerbeds.geojson", fl_rows)
    gj(OUT / "plazas.geojson", plaza_rows)
    gj(OUT / "pedestrian_streets.geojson", street_rows)
    gj(OUT / "paths.geojson", path_rows)
    dump = lambda name, doc: (OUT / name).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    dump("trees.json", dict(version=1, note=LIC, points=[[*ll(r[0], r[1]), r[3], r[5]] for r in tree_rows]))
    dump("trees_class.json", dict(version=1, note="species class of each point of trees.json, same order", classes=[r[2] for r in tree_rows],
                                  source=[r[4] for r in tree_rows]))
    dump("trees_flagged.json", dict(version=1, note="avenues known to be tree-lined where OSM maps few or no trees; no points invented", flagged=flagged))
    kp, kl, meta = [], [], {}
    for r in kit["points"]:
        yaw = round((90 - r["facing_deg"]) % 360) if r["facing_deg"] is not None else 0
        kp.append([r["group"], *ll(r["x"], r["y"]), yaw, r["id"]])
        meta[r["id"]] = dict(kind=r["kind"], subtype=r["subtype"], name=r["name"], source=r["source"], facing_known=r["facing_deg"] is not None, area_m2=r["area_m2"])
    for r in kit["railings"]:
        kl.append(["scl_railing_park", r["coords"], r["id"]])
        meta[r["id"]] = dict(kind="railing", fence_type=r["fence_type"], space=r["space"], length_m=r["length_m"])
    dump("kit.json", dict(version=1, note=LIC, points=sorted(kp, key=lambda r: (r[0], r[4], r[1], r[2])), lines=sorted(kl, key=lambda r: (r[2], r[1][0]))))
    dump("kit_meta.json", dict(version=1, note="names and details for the ids of kit.json", items=meta))
    ring = lambda r: [list(ll(*c)) for c in r.coords]
    areas = [["bne_urbiq_scl_paving_granite", [ring(q.exterior)] + [ring(h) for h in q.interiors], p["id"]] for p, q in plaza_rows]
    dump("paving.json", dict(version=1, note=LIC + " Materials: plazas and pedestrian areas granite, pedestrian streets baldosa, park paths maicillo.",
                             areas=areas, paths=sorted(paving_paths, key=lambda r: (r[3], r[2][0]))))
    counts = dict(lawns=len(lawn_rows), lawns_inferred=sum(1 for p, _ in lawn_rows if p["inferred"]), lawn_median=sum(1 for p, _ in lawn_rows if p["median"]),
                  flowerbeds=len(fl_rows), plazas=len(plaza_rows), pedestrian_streets=len(street_rows), street_lines=len(street_report), paths=len(path_rows),
                  trees=len(tree_rows), trees_by_class=dict(Counter(r[2] for r in tree_rows)), trees_by_source=dict(Counter(r[4] for r in tree_rows)),
                  tree_row_ways=nrows, flagged=len(flagged), kit_points=len(kit["points"]), **{k: len(v) for k, v in kit.items() if k != "points"})
    (OUT / "counts.json").write_text(json.dumps(counts, indent=1), encoding="utf-8")
    return counts, street_report


def cutter(pieces):
    """g -> g minus the pieces that touch it (a union of 26k footprints would be slow to difference against)."""
    tr = STRtree(pieces)

    def cut(g):
        idx = tr.query(g)
        return g.difference(unary_union([pieces[i] for i in idx])) if len(idx) else g
    return cut


def centerline(g):
    """Centreline of a thin polygon: between the midpoints of the two short sides of its rotated rectangle."""
    r = np.asarray(g.minimum_rotated_rectangle.exterior.coords)[:4]
    i = 0 if np.hypot(*(r[1] - r[0])) < np.hypot(*(r[2] - r[1])) else 1
    return LineString([tuple((r[i] + r[(i + 1) % 4]) / 2), tuple((r[(i + 2) % 4] + r[(i + 3) % 4]) / 2)])


def flag_avenues(spaces, trees, corridor):
    """Avenues known to be tree-lined where OSM has few or no tree points. Lines only: no tree points are invented."""
    ttree = STRtree([Point(r[0], r[1]) for r in trees])
    out = []

    def add(name, geom, why, expect):
        out.append(dict(name=name, reason=why, expect=expect, length_m=round(geom.length), coords=llc(geom),
                        mapped_trees_within_12m=len(ttree.query(geom.buffer(12), predicate="intersects"))))

    for p, g in sorted(spaces, key=lambda r: r[0]["id"]):
        if p.get("median") and p["kind"] in ("park", "grass", "garden") and g.geom_type == "Polygon":
            cl = centerline(g)
            if cl.length > 40 and corridor.intersects(cl):
                add(p["name"] or "Alameda median (unnamed strip)", cl, "median strip of the Alameda, planted; trees not mapped in OSM", "mixed: plane, palm, other_broadleaf")
    ax = shape(json.loads((MAIN / "data" / "corridor" / "axis.geojson").read_text(encoding="utf-8"))["features"][0]["geometry"])
    ax = to_m(ax)
    refs = {norm(k): v for k, v in json.loads(AXIS.read_text(encoding="utf-8"))["refs"].items()}
    start = next((v for k, v in refs.items() if "baquedano" in k or "italia" in k), None)
    end = next((v for k, v in refs.items() if "apoquindo" in k or "tobalaba" in k or "dominicos" in k), None)
    if start is not None and end is not None and start < end:
        seg = substring(ax, start, end)
        for side, name in (("left", "Providencia (north side)"), ("right", "Providencia (south side)")):
            add(name, seg.parallel_offset(9.0, side), "avenue lined with street trees along its sidewalks", "mixed: plane, other_broadleaf")
    for p, g in sorted(spaces, key=lambda r: r[0]["id"]):
        if "forestal" in norm(p["name"]) and p["kind"] in ("park", "garden") and g.geom_type == "Polygon" and g.area > 20000:
            add(p["name"] + " (edge)", g.exterior, "park edge lined with plane trees; few mapped", "plane")
    return out


def bearing(fx, fy, tx, ty):
    """Compass bearing, degrees clockwise from north."""
    return round(float(np.degrees(np.arctan2(tx - fx, ty - fy)) % 360))


def street_kit(spaces, area, in_cor, green):
    furn = load_raw("paths_furniture")
    # guide lines for facing: footways and pedestrian lines (sidewalks hug the streets)
    guides = [ln for ln in (way_line(e) for e in furn if e["type"] == "way" and e.get("tags", {}).get("highway") in ("footway", "path", "cycleway")) if ln is not None]
    guides += [g for p, g in spaces if p["kind"] == "pedestrian_street" and g.geom_type == "LineString"]
    gt = STRtree(guides)

    def face(pt, maxd):
        i = gt.nearest(pt)
        if i is None or guides[i].distance(pt) > maxd:
            return None
        q = guides[i].interpolate(guides[i].project(pt))
        return bearing(pt.x, pt.y, q.x, q.y)

    def row(i, kind, sub, name, pt, area_m2, source, yaw):
        return dict(id=i, kind=kind, subtype=sub, name=name, x=round(pt.x, 1), y=round(pt.y, 1), facing_deg=yaw, area_m2=area_m2,
                    source=source, in_corridor=in_cor(pt))

    fountains, monuments = [], []
    for p, g in sorted(spaces, key=lambda r: (r[0]["id"], r[0]["kind"])):
        k = p["kind"]
        if k not in ("fountain", "monument", "artwork", "bandstand", "ov_fountain", "ov_artwork"):
            continue
        pt = g if g.geom_type == "Point" else g.representative_point()
        if not area.contains(pt):
            continue
        t = p.get("tags", {})
        a = round(g.area) if g.geom_type == "Polygon" else 0
        src = "overture" if k.startswith("ov_") else "osm"
        if k.endswith("fountain"):
            fountains.append(row(p["id"], "fountain", "", p["name"], pt, a, src, None))
        else:
            sub = t.get("artwork_type") or t.get("memorial") or t.get("historic") or ""
            if sub in FLAT_OR_SMALL:
                continue
            monuments.append(row(p["id"], k.removeprefix("ov_"), sub, p["name"], pt, a, src, face(pt, 30.0)))

    def dedupe(rows):  # Overture duplicates of OSM objects within 15 m go: OSM has the names and shapes
        tr = STRtree([Point(r["x"], r["y"]) for r in rows if r["source"] == "osm"] or [Point(1e9, 1e9)])
        return [r for r in rows if r["source"] == "osm" or len(tr.query(Point(r["x"], r["y"]).buffer(15.0), predicate="intersects")) == 0]

    benches, lamps = [], []
    for e in furn:
        t = e.get("tags", {})
        if e["type"] != "node":
            continue
        pt = Point(*lonlat_to_xy(e["lon"], e["lat"]))
        if not area.contains(pt):
            continue
        if t.get("amenity") == "bench":
            d = t.get("direction", "")
            benches.append(row(f"n{e['id']}", "bench", "", "", pt, 0, "osm", float(d) if d.replace(".", "", 1).isdigit() else face(pt, 25.0)))
        elif t.get("highway") == "street_lamp":
            lamps.append(row(f"n{e['id']}", "lamp", "", "", pt, 0, "osm", None))

    # railings: fences hugging the boundary of a park, garden or square
    bound = [(p, g.boundary) for p, g in green if p["kind"] in ("park", "garden", "square") and g.area > 800]
    bt = STRtree([b for _, b in bound])
    rail = []
    for e in furn:
        t = e.get("tags", {})
        if e["type"] != "way" or t.get("barrier") != "fence":
            continue
        ln = way_line(e)
        if ln is None or not area.intersects(ln):
            continue
        for i in bt.query(ln.buffer(3.0)):
            if ln.intersection(bound[i][1].buffer(3.0)).length > 0.5 * ln.length:
                for seg in lines(ln.intersection(area)):
                    rail.append(dict(id=f"w{e['id']}", fence_type=t.get("fence_type") or "fence", space=bound[i][0]["name"] or bound[i][0]["kind"],
                                     length_m=round(seg.length), in_corridor=in_cor(seg), coords=llc(seg)))
                break
    key = lambda r: (r["id"], r.get("x", 0), r.get("y", 0))
    group = lambda r: {"fountain": "scl_fountain", "bench": "bench", "lamp": "streetlight"}.get(r["kind"], "scl_statue" if r["subtype"] == "statue" else "scl_monument")
    pts = sorted(dedupe(fountains) + dedupe(monuments) + benches + lamps, key=lambda r: (r["kind"], r["id"], r["x"], r["y"]))
    return dict(points=[dict(r, group=group(r)) for r in pts], railings=sorted(rail, key=lambda r: (r["id"], r["coords"][0])))


if __name__ == "__main__":
    c, rep = build()
    print(json.dumps(c, indent=1))
    for r in rep:
        if re.search("ahumada|estado|huerfanos|nueva york|bulnes", norm(r[1])):
            print(r)
