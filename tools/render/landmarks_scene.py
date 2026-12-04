"""Each landmark of packs/scl/landmarks.yaml on its real footprint (data/buildings/buildings.parquet), with its
neighbours as grey blocks and the corridor's axis as a road, written to out/scenes/landmarks/<key>.obj (+ JSON of
cameras and triangle counts); with --render, rendered by tools/render/render.py (Blender, one process at a time) to
out/renders/landmarks/<key>_{street,aerial}.png.

  .venv\\Scripts\\python.exe tools\\render\\landmarks_scene.py [--only moneda,gam] [--render] [--lod full]
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import duckdb
import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from urbiq import landmarks, mesh  # noqa: E402
from urbiq.atlas import ASSETS  # noqa: E402
from urbiq.model import Building  # noqa: E402

PARQUET = ROOT / "data" / "buildings" / "buildings.parquet"
OUT = ROOT / "out" / "scenes" / "landmarks"
RENDERS = ROOT / "out" / "renders" / "landmarks"
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
R_EARTH = 6371008.8
SKIRT = 1.5
NEIGHBOURS_M = 220.0
AXIS_VIEW_M = 260.0          # m: a landmark this near the axis is seen from it
ROAD = ("scl_road", (0.30, 0.30, 0.31))
GROUND = ("scl_ground", (0.42, 0.45, 0.33))
GREY = ("bne_urbiq_scl_plaster", (0.55, 0.55, 0.56))


class Proj:
    """lat/lon -> local metres (east, north) round (lat0, lon0), as urbiq/corridor.py's."""

    def __init__(self, lat0, lon0):
        self.lat0, self.lon0 = lat0, lon0
        self.kx = math.cos(math.radians(lat0)) * R_EARTH * math.pi / 180.0
        self.ky = R_EARTH * math.pi / 180.0

    def xy(self, lon, lat):
        return ((np.asarray(lon, float) - self.lon0) * self.kx, (np.asarray(lat, float) - self.lat0) * self.ky)


def outer(wkb):
    g = shapely.from_wkb(bytes(wkb))
    return max(getattr(g, "geoms", [g]), key=lambda p: p.area)


def load_rings(keys):
    """{key: (outer ring lon/lat (n, 2) without closing point, attrs)} from the parquet by Overture id."""
    ids = {landmarks.entry(k)["overture_id"]: k for k in keys}
    q = ",".join(f"'{i}'" for i in ids)
    out = {}
    for oid, wkb, nf, h in duckdb.sql(f"select id, geometry, num_floors, height from '{PARQUET.as_posix()}' "
                                      f"where id in ({q})").fetchall():
        poly = outer(wkb)
        out[ids[oid]] = (np.asarray(poly.exterior.coords)[:-1, :2], {"floors": nf, "height": h})
    return out


def neighbours(lat0, lon0, proj, skip_id):
    dlat = NEIGHBOURS_M / 111000.0
    dlon = NEIGHBOURS_M / (111000.0 * math.cos(math.radians(lat0)))
    rows = duckdb.sql(f"""select id, geometry, num_floors, height from '{PARQUET.as_posix()}'
        where lat between {lat0 - dlat} and {lat0 + dlat} and lon between {lon0 - dlon} and {lon0 + dlon}
        and id != '{skip_id}'""").fetchall()
    out = []
    for _, wkb, nf, h in rows:
        poly = outer(wkb)
        c = np.asarray(poly.exterior.coords)[:-1, :2]
        x, y = proj.xy(c[:, 0], c[:, 1])
        hh = float(h) if h else (3.2 * nf + 1.3 if nf else 7.0)
        out.append((np.column_stack([x, y]), min(hh, 160.0)))
    return out


def _prism(sink, ring, z0, z1, look):
    r = [(float(a), float(b)) for a, b in ring]
    if sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r))) < 0:
        r = r[::-1]
    n = len(r)
    for j in range(n):
        a, b = r[j], r[(j + 1) % n]
        sink.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
                  (0, 0), (1, 0), (1, 1), (0, 1), look)
    sink.poly([(x, y, z1) for x, y in r], [(0, 0)] * n, look)


def axis_road(sink, proj, half=14.0, reach=700.0):
    ax = json.loads((ASSETS / "axis.json").read_text(encoding="utf-8"))["axis"]
    ll = np.asarray(ax, float)
    x, y = proj.xy(ll[:, 0], ll[:, 1])
    pts = np.column_stack([x, y])
    for a, b in zip(pts[:-1], pts[1:]):
        if min(np.hypot(*a), np.hypot(*b)) > reach:
            continue
        d = b - a
        L = float(np.hypot(*d))
        if L < 1e-6:
            continue
        nx, ny = -d[1] / L * half, d[0] / L * half
        q = [(a[0] - nx, a[1] - ny, 0.02), (b[0] - nx, b[1] - ny, 0.02), (b[0] + nx, b[1] + ny, 0.02),
             (a[0] + nx, a[1] + ny, 0.02)]
        sink.quad(*q, (0, 0), (1, 0), (1, 1), (0, 1), ROAD)


def cameras(key, ring, design, proj):
    """street: a driver's eye on the corridor's axis when it passes within AXIS_VIEW_M, else in front of the facade;
    aerial: a 3/4 view from the front left, framing the whole height."""
    p, fr = landmarks.prepared(key, ring, design)
    h = landmarks.height(key)
    sc = fr.anchor("facade")
    c = fr.xy(sc, fr.D / 2)
    size = max(fr.W, fr.D)
    tgt_z = min(max(6.0, h * 0.42), 140.0)
    eye = None
    ax = json.loads((ASSETS / "axis.json").read_text(encoding="utf-8"))["axis"]
    ll = np.asarray(ax, float)
    x, y = proj.xy(ll[:, 0], ll[:, 1])
    line = shapely.LineString(np.column_stack([x, y]))
    q = line.interpolate(line.project(shapely.Point(c)))
    dq = math.hypot(q.x - c[0], q.y - c[1])
    if dq <= AXIS_VIEW_M and dq > 25.0:
        # (a car on the avenue, a little before the building)
        s0 = line.project(q)
        back = max(0.35 * dq, 0.7 * size, 0.6 * h, 60.0)
        q2 = line.interpolate(max(0.0, s0 - back))
        eye = [q2.x, q2.y, 1.2]
    if eye is None:
        dist = max(40.0, min(0.6 * fr.W, 90.0), 0.5 * h)
        f = fr.xy(sc, -dist)
        eye = [f[0] + fr.t[0] * dist * 0.3, f[1] + fr.t[1] * dist * 0.3, 1.2]
    street = {"loc": eye, "target": [c[0], c[1], tgt_z], "lens": 20 if h < 60 else 16}
    Dh = max(size * 1.2 + 60.0, h * 1.5)
    a = fr.xy(sc - Dh * 0.55, -Dh * 0.8)
    tall = h > 80.0
    aerial = {"loc": [a[0], a[1], h * 0.55 + 30.0 if tall else Dh * 0.55], "target": [c[0], c[1], h * 0.5 if tall
              else h * 0.4], "lens": 24 if tall else 30}
    return {"street": street, "aerial": aerial}, fr


def build(key, ring_ll, attrs, lod="full"):
    e = landmarks.entry(key)
    lat0, lon0 = e["match"]
    proj = Proj(lat0, lon0)
    x, y = proj.xy(ring_ll[:, 0], ring_ll[:, 1])
    ring = np.column_stack([x, y])
    b = Building(ring=ring, lat=lat0, lon=lon0, seed=0.5)
    d = landmarks.design(key, b)
    sink = mesh.RecordingSink()
    landmarks.draw(sink, ring, d, 0.0, -SKIRT, lod)
    n_model = sink.tri_count
    counts = {}
    for lv in ("full", "lite", "collision"):
        cs = mesh.CountingSink()
        landmarks.draw(cs, ring, d, 0.0, -SKIRT, lv)
        counts[lv] = cs.tri_count
    cams, fr = cameras(key, ring, d, proj)
    # (the neighbours in the street camera's line of sight are left out: the landmark is what is looked at)
    sight = shapely.MultiPoint([cams["street"]["loc"][:2]] + [tuple(v) for v in ring]).convex_hull.buffer(2.0)
    sight = sight.union(shapely.MultiPoint([cams["aerial"]["loc"][:2]] + [tuple(v) for v in ring]).convex_hull
                        .buffer(2.0))
    for r, hh in neighbours(lat0, lon0, proj, e["overture_id"]):
        poly = shapely.Polygon(r)
        if poly.is_valid and poly.intersects(sight):
            continue
        _prism(sink, r, -SKIRT, hh, GREY)
    axis_road(sink, proj)
    g = 900.0
    sink.quad((-g, -g, -0.02), (g, -g, -0.02), (g, g, -0.02), (-g, g, -0.02), (0, 0), (1, 0), (1, 1), (0, 1), GROUND)
    OUT.mkdir(parents=True, exist_ok=True)
    name = key if lod == "full" else f"{key}_{lod}"
    obj = mesh.write_obj(sink, OUT / f"{name}.obj", texture_dir=ROOT / "out" / "textures")
    info = {"cameras": cams, "ground_z": 0.0, "triangles": counts, "height": landmarks.height(key),
            "front_edge": fr.f, "front_normal": [round(fr.n[0], 3), round(fr.n[1], 3)], "lod": lod,
            "model_triangles_this_lod": n_model}
    (OUT / f"{name}.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(f"{name}: tris full/lite/collision {counts['full']}/{counts['lite']}/{counts['collision']}, "
          f"top {info['height']:.1f} m, front edge {fr.f} n={info['front_normal']}")
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--lod", default="full")
    ap.add_argument("--views", default="")
    ap.add_argument("--samples", default="24")
    a = ap.parse_args()
    keys = [k for k in landmarks.keys() if not a.only or k in a.only.split(",")]
    rings = load_rings(keys)
    for k in keys:
        if k not in rings:
            print(f"{k}: no footprint in the parquet")
    objs = [build(k, *rings[k], lod=a.lod) for k in keys if k in rings]
    if a.render:
        RENDERS.mkdir(parents=True, exist_ok=True)
        for obj in objs:
            cmd = [BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "tools" / "render" / "render.py"), "--",
                   str(obj), "--out", str(RENDERS), "--samples", a.samples] + (["--views", a.views] if a.views else [])
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0:
                print(r.stdout[-2000:], r.stderr[-2000:])
                raise SystemExit(f"render failed: {obj}")
            print("rendered", obj.stem)


if __name__ == "__main__":
    main()
