"""Golden data for the Rust geometry kernel (native/urbiq): runs urbiq/mesh/geom.py and the three shapely calls of the
mesh builder, exactly as the engine calls them, on real footprints, and writes native/urbiq/tests/data/geom.json.

    .venv\\Scripts\\python.exe tools/geom_fixtures.py [--buildings data/buildings/buildings.parquet]

Footprints: Overture / OSM / Open Buildings (open data) from data/buildings/buildings.parquet, geometry column only,
moved to metres around their own centroid (so the file holds no place). Seeded: the same input gives the same file.
"""
import argparse
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "native" / "urbiq" / "tests" / "data" / "geom.json"
PARAPET_T, SETBACK_M, SETBACK_MIN_M2 = 0.2, 2.5, 16.0     # as urbiq/mesh/building.py
N_VALID, N_INVALID, N_BIG, N_TINY = 200, 60, 30, 20

SYNTH = {
    "bowtie": [(0, 0), (10, 10), (10, 0), (0, 10)],
    "spike": [(0, 0), (10, 0), (10, 10), (5, 10), (5, 30), (5, 10), (0, 10)],
    "L": [(0, 0), (24, 0), (24, 10), (10, 10), (10, 22), (0, 22)],
    "U": [(0, 0), (30, 0), (30, 20), (20, 20), (20, 8), (10, 8), (10, 20), (0, 20)],
    "triangle": [(0, 0), (20, 0), (6, 15)],
    "thin": [(0, 0), (30, 0), (30, 1.2), (0, 1.2)],
    "dumbbell": [(0, 0), (10, 0), (10, 4), (14, 4), (14, 0), (24, 0), (24, 10), (14, 10), (14, 6), (10, 6), (10, 10), (0, 10)],
    "clockwise": [(0, 0), (0, 12), (20, 12), (20, 0)],
    "square": [(0, 0), (12, 0), (12, 12), (0, 12)],
    "circle120": [(20 * math.cos(t * 2 * math.pi / 119), 20 * math.sin(t * 2 * math.pi / 119)) for t in range(119)],
    "star": [((12 if i % 2 == 0 else 5) * math.cos(i * math.pi / 6), (12 if i % 2 == 0 else 5) * math.sin(i * math.pi / 6)) for i in range(12)],
}


def load_rings(path):
    import pyarrow.parquet as pq
    from shapely import wkb
    t = pq.read_table(path, columns=["geometry", "lat", "lon"]).to_pylist()
    rng = random.Random(20261203)
    rng.shuffle(t)
    valid, invalid, big, tiny = [], [], [], []
    for r in t:
        g = wkb.loads(bytes(r["geometry"]))
        if g.geom_type == "MultiPolygon":
            g = max(g.geoms, key=lambda x: x.area)
        if g.geom_type != "Polygon":
            continue
        k = 111320.0 * math.cos(math.radians(r["lat"]))
        pts = [((x - r["lon"]) * k, (y - r["lat"]) * 110574.0) for x, y in list(g.exterior.coords)[:-1]]
        if len(pts) < 3:
            continue
        ring = [(round(x, 4), round(y, 4)) for x, y in pts]
        if not g.is_valid:
            bucket, cap = invalid, N_INVALID
        elif len(ring) > 64:
            bucket, cap = big, N_BIG
        elif g.area * k * 110574.0 < 4.0:
            bucket, cap = tiny, N_TINY
        else:
            bucket, cap = valid, N_VALID
        if len(bucket) < cap:
            bucket.append(ring)
        if len(valid) >= N_VALID and len(invalid) >= N_INVALID and len(big) >= N_BIG and len(tiny) >= N_TINY:
            break
    return valid, invalid, big, tiny


def coords(g):
    return [[x, y] for x, y in g.exterior.coords]


def poly_json(g):
    return {"ext": coords(g), "holes": [[[x, y] for x, y in h.coords] for h in g.interiors]}


def buffered(g):
    """A shapely buffer result as the parts the engine could see: type, area and each polygon."""
    if g.is_empty:
        return {"type": "empty", "area": 0.0, "polys": []}
    polys = [g] if g.geom_type == "Polygon" else [x for x in g.geoms if x.geom_type == "Polygon"]
    return {"type": g.geom_type, "area": g.area, "polys": [poly_json(x) for x in polys]}


def case(name, ring):
    from shapely.geometry import Polygon
    from urbiq.mesh import geom
    out = {"name": name, "ring": [list(q) for q in ring], "area": geom.area(ring), "clean": None}
    p = geom.clean(ring)
    out["clean"] = None if p is None else [list(q) for q in p]
    # the repair step on its own, on the ring clean() hands to it
    s = geom._simplify([(float(x), float(y)) for x, y in ring])
    if len(s) >= 3:
        if geom.area(s) < 0:
            s = s[::-1]
        out["simplified"] = [list(q) for q in s]
        r = geom._repair(s)
        out["repair"] = None if r is None else [list(q) for q in r]
    if p is None:
        return out
    out["spans"] = {"triangulate": [list(t) for t in geom.triangulate(p)]}
    c, u, hl, hw = geom.oriented_box(p)
    out["box"] = {"c": list(c), "u": list(u), "hl": hl, "hw": hw, "ring": [list(q) for q in geom.box_ring(c, u, hl, hw)]}
    out["offset_in"] = [list(q) for q in geom.offset(p, -0.8)]
    out["offset_out"] = [list(q) for q in geom.offset(p, 1.5)]
    out["edge_frames"] = [[geom.edge_frame(p[i], p[(i + 1) % len(p)])[0]] for i in range(len(p))]
    out["seg_dist"] = [geom.seg_dist((c[0] + 3.0, c[1] - 2.0), p[i], p[(i + 1) % len(p)]) for i in range(len(p))]
    # 2. the rooftop box's room, and the two candidate boxes it asks about (rooftop_box with fixed sizes)
    try:
        room = Polygon(p).buffer(-(PARAPET_T + 0.4), join_style="mitre")
        out["room"] = buffered(room)
        v = (-u[1], u[0])
        for tag, (fx, fy) in (("a", (0.1, -0.15)), ("c", (0.0, 0.0))):
            cx, cy = c[0] + u[0] * fx * hl + v[0] * fy * hw, c[1] + u[1] * fx * hl + v[1] * fy * hw
            k = [(cx + u[0] * sx * 1.5 + v[0] * sy * 1.8, cy + u[1] * sx * 1.5 + v[1] * sy * 1.8)
                 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            out["room_contains_" + tag] = {"k": [list(q) for q in k], "in": bool(room.contains(Polygon(k)))}
    except Exception as e:          # the engine's failure path: no box
        out["room"] = {"type": "error", "error": type(e).__name__, "area": 0.0, "polys": []}
    # 3. the set-back ring (_setback_ring)
    try:
        g = Polygon(p).buffer(-SETBACK_M, join_style="mitre", mitre_limit=3.0)
        out["setback"] = buffered(g)
        res = None
        if not (g.is_empty or g.geom_type != "Polygon" or g.area < SETBACK_MIN_M2):
            res = geom.clean(list(g.exterior.coords))
        out["setback_ring"] = None if res is None else [list(q) for q in res]
    except Exception as e:
        out["setback"] = {"type": "error", "error": type(e).__name__, "area": 0.0, "polys": []}
        out["setback_ring"] = None
    return out


def units(rng):
    """Single-call cases of the small functions on random numbers (bit-exact in Rust)."""
    from urbiq.mesh import geom
    pt = lambda: (round(rng.uniform(-20, 20), 3), round(rng.uniform(-20, 20), 3))   # noqa: E731
    u = {"cross_segments": [], "dist_to_line": [], "spike": [], "miter": [], "seg_dist": [], "edge_frame": [], "hypot": []}
    for _ in range(300):
        a, b, c, d = pt(), pt(), pt(), pt()
        u["cross_segments"].append({"in": [a, b, c, d], "out": geom._cross_segments(a, b, c, d)})
        u["dist_to_line"].append({"in": [a, b, c], "out": geom._dist_to_line(a, b, c)})
        u["seg_dist"].append({"in": [a, b, c], "out": geom.seg_dist(a, b, c)})
        u["edge_frame"].append({"in": [a, b], "out": [geom.edge_frame(a, b)[0], list(geom.edge_frame(a, b)[1]), list(geom.edge_frame(a, b)[2])]})
        e = (round(rng.uniform(-0.4, 0.4), 3), round(rng.uniform(-0.4, 0.4), 3))
        u["spike"].append({"in": [a, b, e], "out": geom._spike(a, b, e)})
        n0, n1 = (math.cos(t), math.sin(t)) if (t := rng.uniform(0, 2 * math.pi)) else None, None
        t1 = rng.uniform(0, 2 * math.pi)
        n1 = (math.cos(t1), math.sin(t1))
        u["miter"].append({"in": [list(n0), list(n1)], "out": list(geom.miter(n0, n1))})
    # math.hypot (CPython's own algorithm, not libm's) on the magnitudes the mesher sees
    for _ in range(3000):
        x, y = rng.uniform(-60, 60) * 10 ** rng.uniform(-3, 1), rng.uniform(-60, 60) * 10 ** rng.uniform(-3, 1)
        u["hypot"].append({"in": [x, y], "out": math.hypot(x, y)})
    # touching and collinear corner cases of the segment test
    for a, b, c, d in (((0, 0), (1, 1), (1, 1), (2, 0)), ((0, 0), (2, 0), (1, 0), (3, 0)), ((0, 0), (2, 2), (0, 2), (2, 0))):
        u["cross_segments"].append({"in": [a, b, c, d], "out": geom._cross_segments(a, b, c, d)})
    return u


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--buildings", default=str(ROOT / "data" / "buildings" / "buildings.parquet"))
    a = ap.parse_args()
    import sys
    sys.path.insert(0, str(ROOT))
    valid, invalid, big, tiny = load_rings(a.buildings)
    cases = [case(n, r) for n, r in SYNTH.items()]
    # the data holds no invalid ring (Overture and OSM are cleaned): two adjacent vertices swapped make a bowtie
    rng = random.Random(11)
    swapped = []
    for r in [r for r in valid if len(r) >= 5][:60]:
        r = list(r)
        i = rng.randrange(len(r))
        r[i], r[(i + 1) % len(r)] = r[(i + 1) % len(r)], r[i]
        swapped.append(r)
    for tag, rings in (("valid", valid), ("invalid", invalid), ("swapped", swapped), ("big", big), ("tiny", tiny)):
        cases += [case(f"{tag}{i}", r) for i, r in enumerate(rings)]
    doc = {"consts": {"PARAPET_T": PARAPET_T, "SETBACK_M": SETBACK_M, "SETBACK_MIN_M2": SETBACK_MIN_M2},
           "cases": cases, "units": units(random.Random(7))}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    print(f"{len(cases)} cases, {OUT.stat().st_size / 1e6:.2f} MB -> {OUT}")


if __name__ == "__main__":
    main()
