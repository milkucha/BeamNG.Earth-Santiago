"""The western landmarks (lm_west) on their real footprints, with their neighbours as grey blocks, rendered in
Blender (through the heavy-job lock) with the textures in MAIN/out/lm_west/textures (then MAIN/out/textures):

  .venv\\Scripts\\python.exe tools\\render\\lm_west_scene.py estacion_central [--render] [--lod full] [--samples 16]

A scene is a group of landmarks drawn together (GROUPS: Estacion Central's shed and wings), cameras in the first
one's front frame (CAMS: (s, d, z) of the eye and the target, lens). Rings: the parquet's by Overture id, a YAML
`outline` ([[lat, lon], ...]), or MAIN/out/lm_west/rings_extra.json ({key: [[lon, lat], ...]}: the live map's).
Writes MAIN/out/lm_west/scenes/<name>.obj (+ .json) and MAIN/out/lm_west/renders/<name>_<view>.png."""
import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import duckdb
import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from urbiq import landmarks, mesh  # noqa: E402

MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
PARQUET = MAIN / "data" / "buildings" / "buildings.parquet"
OUT = MAIN / "out" / "lm_west"
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
PY = MAIN / ".venv" / "Scripts" / "python.exe"
R_EARTH = 6371008.8
SKIRT = 1.5
GREY = ("bne_urbiq_scl_plaster", (0.55, 0.55, 0.56))
GROUND = ("scl_ground", (0.42, 0.45, 0.33))
PAVE = ("scl_sidewalk", (0.62, 0.61, 0.58))

GROUPS = {"estacion_central": ["estacion_central", "estacion_central_wing_e", "estacion_central_wing_w"]}
# views: name -> (eye (s, d, z), target (s, d, z), lens), in the first key's front frame (s right along the front as
# seen from the street, d into the building); "W" / "D" are the frame's width and depth
CAMS = {
    "estacion_central": {
        "street": ((-8.0, -75.0, 1.6), (0.0, 0.0, 12.0), 24),
        "street_l": ((-55.0, -55.0, 1.6), (0.0, 5.0, 11.0), 22),
        "aerial": ((-110.0, -120.0, 85.0), (0.0, 60.0, 5.0), 30),
        "detail": ((-4.0, -32.0, 4.0), (0.0, 0.0, 17.0), 30),
    },
    "entel": {
        "street": ((-30.0, -230.0, 1.6), (0.0, 0.0, 62.0), 24),
        "aerial": ((-160.0, -190.0, 120.0), (0.0, 0.0, 70.0), 24),
        "head": ((-25.0, -95.0, 75.0), (0.0, 0.0, 101.0), 45),
    },
    "moneda": {
        "south": ((-25.0, -120.0, 1.6), (0.0, 10.0, 10.0), 26),
        "north": ((20.0, "D+95", 1.6), (0.0, "D-10", 10.0), 26),
        "north_34": ((-75.0, "D+70", 1.6), (-10.0, "D-10", 9.0), 22),
        "aerial": ((-150.0, -130.0, 110.0), (0.0, "D/2", 0.0), 30),
    },
}


def default_cams(h, W, D):
    dist = max(45.0, 0.9 * W, 0.6 * h)
    return {"street": ((-0.25 * W, -dist, 1.6), (0.0, D * 0.3, min(h * 0.45, 60.0)), 22 if h < 60 else 16),
            "aerial": ((-0.8 * max(W, D) - 40, -0.9 * max(W, D) - 50, max(h * 0.8, 0.6 * max(W, D) + 30)),
                       (0.0, D * 0.45, h * 0.35), 30)}


class Proj:
    def __init__(self, lat0, lon0):
        self.lat0, self.lon0 = lat0, lon0
        self.kx = math.cos(math.radians(lat0)) * R_EARTH * math.pi / 180.0
        self.ky = R_EARTH * math.pi / 180.0

    def xy(self, lon, lat):
        return ((np.asarray(lon, float) - self.lon0) * self.kx, (np.asarray(lat, float) - self.lat0) * self.ky)


def outer(wkb):
    g = shapely.from_wkb(bytes(wkb))
    return max(getattr(g, "geoms", [g]), key=lambda p: p.area)


def ring_ll(key):
    """The outer ring (lon, lat) of a landmark: rings_extra.json, the YAML's outline, else the parquet's."""
    extra = OUT / "rings_extra.json"
    if extra.exists():
        ex = json.loads(extra.read_text(encoding="utf-8"))
        if key in ex:
            return np.asarray(ex[key], float)
    e = landmarks.entry(key)
    if e.get("outline"):
        return np.asarray([(lon, lat) for lat, lon in e["outline"]], float)
    row = duckdb.sql(f"select geometry from '{PARQUET.as_posix()}' where id = '{e['overture_id']}'").fetchone()
    if row is None:
        raise SystemExit(f"{key}: no footprint")
    return np.asarray(outer(row[0]).exterior.coords)[:-1, :2]


def neighbours(lat0, lon0, proj, skip, reach=230.0):
    dlat = reach / 111000.0
    dlon = reach / (111000.0 * math.cos(math.radians(lat0)))
    q = ",".join(f"'{i}'" for i in skip if i)
    rows = duckdb.sql(f"""select id, geometry, num_floors, height from '{PARQUET.as_posix()}'
        where lat between {lat0 - dlat} and {lat0 + dlat} and lon between {lon0 - dlon} and {lon0 + dlon}
        {f'and id not in ({q})' if q else ''}""").fetchall()
    out = []
    for _, wkb, nf, h in rows:
        c = np.asarray(outer(wkb).exterior.coords)[:-1, :2]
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


def build(name, keys, lod="full", views=None):
    from urbiq.model import Building
    e0 = landmarks.entry(keys[0])
    lat0, lon0 = e0["match"]
    proj = Proj(lat0, lon0)
    sink = mesh.RecordingSink()
    counts = {}
    frame0 = None
    tops = []
    rings = []
    for k in keys:
        ll = ring_ll(k)
        x, y = proj.xy(ll[:, 0], ll[:, 1])
        ring = np.column_stack([x, y])
        rings.append(ring)
        la, lo = landmarks.entry(k)["match"]
        b = Building(ring=ring, lat=la, lon=lo, seed=0.5)
        d = landmarks.design(k, b)
        landmarks.draw(sink, ring, d, 0.0, -SKIRT, lod)
        counts[k] = {}
        for lv in ("full", "lite", "collision"):
            cs = mesh.CountingSink()
            landmarks.draw(cs, ring, d, 0.0, -SKIRT, lv)
            counts[k][lv] = cs.tri_count
        if frame0 is None:
            frame0 = landmarks.prepared(k, ring, d)[1]
        tops.append(landmarks.height(k))
    fr = frame0
    h = max(tops)
    cams_fr = CAMS.get(name) or default_cams(h, fr.W, fr.D)
    sc = fr.anchor("facade")
    cams = {}
    def val(x):
        return float(eval(x, {"W": fr.W, "D": fr.D})) if isinstance(x, str) else x
    for v, (eye, tgt, lens) in cams_fr.items():
        if views and v not in views:
            continue
        eye, tgt = [val(x) for x in eye], [val(x) for x in tgt]
        E = fr.xy(sc + eye[0], eye[1])
        T = fr.xy(sc + tgt[0], tgt[1])
        cams[v] = {"loc": [E[0], E[1], eye[2]], "target": [T[0], T[1], tgt[2]], "lens": lens}
    skip = [landmarks.entry(k).get("overture_id") for k in keys]
    sight = shapely.MultiPoint([tuple(v) for r in rings for v in r]).convex_hull
    for c in cams.values():
        sight = sight.union(shapely.MultiPoint([c["loc"][:2]] + [tuple(v) for r in rings for v in r]).convex_hull
                            .buffer(2.0))
    keep = [shapely.Polygon(r) for r in rings]
    for r, hh in neighbours(lat0, lon0, proj, skip):
        poly = shapely.Polygon(r)
        if not poly.is_valid or poly.intersects(sight) or any(poly.intersects(k_) for k_ in keep):
            continue
        _prism(sink, r, -SKIRT, hh, GREY)
    g = 900.0
    sink.quad((-g, -g, -0.02), (g, -g, -0.02), (g, g, -0.02), (-g, g, -0.02), (0, 0), (1, 0), (1, 1), (0, 1), PAVE)
    (OUT / "scenes").mkdir(parents=True, exist_ok=True)
    nm = name if lod == "full" else f"{name}_{lod}"
    obj = mesh.write_obj(sink, OUT / "scenes" / f"{nm}.obj", texture_dir=OUT / "textures")
    info = {"cameras": cams, "ground_z": 0.0, "triangles": counts, "height": h, "lod": lod}
    (OUT / "scenes" / f"{nm}.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(nm, json.dumps(counts), f"top {h:.1f} m")
    return obj


def render(obj, samples, res="1280x720"):
    env = dict(os.environ, LMW_TEX=str(OUT / "textures"), LMW_TEX2=str(MAIN / "out" / "textures"))
    (OUT / "renders").mkdir(parents=True, exist_ok=True)
    cmd = [str(PY), str(MAIN / "tools" / "heavy.py"), "--", BLENDER, "-b", "--factory-startup", "-P",
           str(ROOT / "tools" / "render" / "lm_west_blend.py"), "--", str(obj), "--out", str(OUT / "renders"),
           "--samples", str(samples), "--res", res]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit(f"render failed: {obj}")
    print("rendered", obj.stem)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--lod", default="full")
    ap.add_argument("--samples", default="16")
    ap.add_argument("--views", default="")
    ap.add_argument("--res", default="1280x720")
    a = ap.parse_args()
    for n in a.names:
        obj = build(n, GROUPS.get(n, [n]), a.lod, a.views.split(",") if a.views else None)
        if a.render:
            render(obj, a.samples, a.res)


if __name__ == "__main__":
    main()
