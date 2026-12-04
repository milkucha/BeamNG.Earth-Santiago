"""packs/scl/space/ground.json: the corridor's parks, gardens and Alameda median (LAWN) and its pedestrian streets at
their width between the buildings (PAVERS), for adapter/space.py to paint on the terrain blocks.

    .venv\\Scripts\\python.exe -m pipeline.space_ground

Reads data/public_space/spaces.geojson (OSM, ODbL) and data/buildings/buildings.parquet (OSM / Overture, ODbL).
Format: docs/scope/space_interface.md. Polygons are clipped to the area (the corridor and the comunas), so the server needs no area test.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import shapely
from shapely.geometry import LineString, Point, mapping, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

from pipeline.geo import lonlat_to_xy, xy_to_lonlat
from urbiq import corridor

sys.path.insert(0, str(Path(__file__).resolve().parent))      # (the pipeline steps import each other by bare name)
import area as the_area                                       # noqa: E402  (reads data/zones: run with SCL_DATA=<data>/area)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "packs" / "scl" / "space" / "ground.json"
# (a git worktree has no data/: the main checkout's)
DATA = next(d for d in (ROOT / "data", ROOT.parents[2] / "data") if (d / "public_space").is_dir())
UNDER = ("park",)                               # before upstream's squares: a square inside a park stays paved
OVER = ("garden", "grass", "flowerbed")         # after them: a lawn or bed mapped inside a square stays green
WIDTH_M = (3.0, 20.0)                           # a pedestrian street's painted width, clamped
WIDTH_DEFAULT_M = 6.0                           # no building on one side or both, no width tag
STEP_M, RAY_M = 8.0, 25.0


def to_m(g):
    return shapely.transform(g, lambda a: np.column_stack(lonlat_to_xy(a[:, 0], a[:, 1])))


def to_ll(g):
    return shapely.transform(g, lambda a: np.column_stack(xy_to_lonlat(a[:, 0], a[:, 1])))


def corridor_m():
    c = corridor.load()
    ax = np.asarray(json.loads((ROOT / "packs/scl/axis.json").read_text(encoding="utf-8"))["axis"])
    cor = to_m(LineString(ax)).buffer(c.buffer_m)
    return unary_union([cor, the_area.load_area_xy().simplify(2.0)])     # the corridor and the rest of the area


def width_of(line_m, tree, blds, tag):
    """Median distance between the building walls either side of the line, sampled every STEP_M."""
    try:
        return float(np.clip(float(str(tag).split()[0]), *WIDTH_M))
    except (TypeError, ValueError):
        pass
    got = []
    for s in np.arange(STEP_M / 2, max(line_m.length, STEP_M / 2 + 1e-3), STEP_M):
        p = line_m.interpolate(s)
        a, b = line_m.interpolate(max(s - 1, 0)), line_m.interpolate(min(s + 1, line_m.length))
        d = np.array([b.x - a.x, b.y - a.y])
        if not d.any():
            continue
        nx, ny = -d[1] / np.hypot(*d), d[0] / np.hypot(*d)
        side = []
        for k in (1, -1):
            ray = LineString([(p.x, p.y), (p.x + k * nx * RAY_M, p.y + k * ny * RAY_M)])
            hits = [blds[i] for i in tree.query(ray, predicate="intersects")]
            side.append(min((Point(p).distance(h.intersection(ray)) for h in hits), default=None))
        if None not in side:
            got.append(sum(side))
    return float(np.clip(np.median(got), *WIDTH_M)) if got else WIDTH_DEFAULT_M


def polys(g):
    """[[outer, hole, ...]] lon/lat rings of a (multi)polygon, 7 decimals."""
    out = []
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon" or p.area <= 0:
            continue
        out.append([np.round(np.asarray(r.coords), 7).tolist() for r in (p.exterior, *p.interiors)])
    return out


def main() -> None:
    feats = json.loads((DATA / "public_space/spaces.geojson").read_text(encoding="utf-8"))["features"]
    cor = corridor_m()
    shapely.prepare(cor)
    big = DATA / "area/buildings/buildings.parquet"
    t = pq.read_table(big if big.exists() else DATA / "buildings/buildings.parquet", columns=["geometry"])
    blds = [to_m(g) for g in shapely.from_wkb(t.column("geometry").to_numpy(zero_copy_only=False))]
    blds = [b for b in blds if b.intersects(cor)]
    tree = STRtree(blds)
    under, over, pavers, zones = [], [], [], []
    widths = []
    for f in feats:
        p, g = f["properties"], shape(f["geometry"])
        k, name = p["kind"], p.get("name") or ""
        gm = to_m(g)
        if not gm.intersects(cor):
            continue
        if g.geom_type in ("Polygon", "MultiPolygon"):
            gm = gm.buffer(0).intersection(cor).simplify(0.3)
            if k in UNDER or (p.get("median") and k not in OVER):
                under.append(gm)
            elif k in OVER:
                over.append(gm)
            elif k == "pedestrian_area":
                pavers.append(gm)
            if k in ("square", "pedestrian_area") or (k == "park" and name.lower().startswith("plaza")):
                zones.append(("square", gm))
            elif k == "park" and name.lower().startswith("cerro"):
                zones.append(("cerro", gm))
        elif k == "pedestrian_street" and g.geom_type == "LineString":
            w = width_of(gm, tree, blds, p.get("tags", {}).get("width"))
            widths.append((name, round(w, 1)))
            pavers.append(gm.buffer(w / 2, cap_style="flat").intersection(cor).simplify(0.3))
    doc = {"version": 1, "source": "OpenStreetMap contributors (ODbL), via data/public_space",
           "lawn_under": polys(to_ll(unary_union(under))), "pavers": polys(to_ll(unary_union(pavers))),
           "lawn_over": polys(to_ll(unary_union(over))),
           "zones": [[z, r] for z, g in zones for r in polys(to_ll(g))]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    area = {k: round(to_m(unary_union([shape({"type": "Polygon", "coordinates": r}) for r in doc[k]])).area)
            for k in ("lawn_under", "pavers", "lawn_over")}
    print(f"{OUT}: m2 {area}, zones {len(doc['zones'])}, {OUT.stat().st_size // 1024} kB")
    for name, w in sorted(set(widths))[:400]:
        if name:
            print(f"  {name}: {w} m")


if __name__ == "__main__":
    main()
