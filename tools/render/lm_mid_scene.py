"""The lm_mid landmarks on their real footprints (MAIN data/buildings/buildings.parquet) with their textures from
--tex, from several cameras (a driver on the avenue, a pedestrian in front, a 3/4 aerial and the views of the
reference photos), to MAIN out/lm_mid/: scenes/<key>.obj + .json, and with --render renders/<key>_<view>.png
(Blender through the heavy lock, one at a time).

  python tools/render/lm_mid_scene.py [--only gam,telefonica] [--render] [--views street,aerial] [--lod full]
         [--ring parquet|live]   live: the UC on a ring scaled to the live map's 5,255 m2

Group members (a landmark's separate buildings: the GAM tower, the convent) are drawn as their models.
"""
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
sys.path.insert(0, str(Path(__file__).resolve().parent))

from urbiq import landmarks, mesh  # noqa: E402
from urbiq.model import Building  # noqa: E402
import landmarks_scene as ls  # noqa: E402

MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
PARQUET = MAIN / "data" / "buildings" / "buildings.parquet"
OUT = MAIN / "out" / "lm_mid"
TEX = OUT / "textures"
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
KEYS = ("san_francisco", "biblioteca", "castillo_hidalgo", "uc_casa_central", "gam", "telefonica",
        "divina_providencia")
GROUPS = {"san_francisco": ("san_francisco_convento",), "gam": ("gam_villavicencio",),
          "castillo_hidalgo": ("santa_lucia_torreon",)}
UC_LIVE_M2 = 5255.0
# extra cameras in the landmark's front frame: name -> (eye s, d, z), (target s, d, z), lens; s from the facade's
# middle (frame anchor "facade"), d negative in front
VIEWS = {
    "san_francisco": {"ne34": ((-75, -55, 1.6), (5, 15, 16), 24), "front": ((5, -48, 1.6), (5, 10, 15), 20),
                      "west": ((70, 10, 1.6), (30, 12, 18), 22), "tower": ((45, -35, 1.6), (29, 5, 26), 22)},
    "biblioteca": {"front": ((0, -55, 1.6), (0, 10, 13), 22), "34": ((-60, -55, 1.6), (0, 15, 12), 24)},
    "castillo_hidalgo": {"front": ((0, -40, 3.0), (0, 10, 6), 22), "34": ((35, -40, 6.0), (0, 15, 6), 22)},
    "uc_casa_central": {"front": ((0, -55, 1.6), (0, 10, 13), 22), "34": ((-70, -50, 1.6), (0, 15, 12), 24)},
    "gam": {"front": ((-48, -45, 1.6), (-48, 10, 9), 20), "34w": ((-150, -60, 1.6), (-60, 10, 12), 22),
            "plaza": ((5, -30, 1.6), (12, 20, 7), 20)},
    "telefonica": {"front": ((-10, -150, 1.6), (-10, 20, 60), 22), "34": ((-130, -120, 1.6), (0, 20, 60), 22),
                   "base": ((-30, -60, 1.6), (-20, 10, 15), 20)},
    "divina_providencia": {"front": ((-3, -45, 1.6), (-3, 10, 16), 22), "34": ((-45, -50, 1.6), (0, 15, 15), 22)},
}


def load_ring(key):
    oid = landmarks.entry(key)["overture_id"]
    row = duckdb.sql(f"select geometry from '{PARQUET.as_posix()}' where id = '{oid}'").fetchone()
    if row is None:
        return None
    return np.asarray(ls.outer(row[0]).exterior.coords)[:-1, :2]


def local(ring_ll, proj):
    x, y = proj.xy(ring_ll[:, 0], ring_ll[:, 1])
    return np.column_stack([x, y])


def scaled(ring, area):
    c = ring.mean(0)
    k = math.sqrt(area / abs(shapely.Polygon(ring).area))
    return c + (ring - c) * k


def neighbours(lat0, lon0, proj, skip):
    dlat = ls.NEIGHBOURS_M / 111000.0
    dlon = ls.NEIGHBOURS_M / (111000.0 * math.cos(math.radians(lat0)))
    rows = duckdb.sql(f"""select id, geometry, num_floors, height from '{PARQUET.as_posix()}'
        where lat between {lat0 - dlat} and {lat0 + dlat} and lon between {lon0 - dlon} and {lon0 + dlon}""").fetchall()
    out = []
    for oid, wkb, nf, h in rows:
        if oid in skip:
            continue
        c = np.asarray(ls.outer(wkb).exterior.coords)[:-1, :2]
        hh = float(h) if h else (3.2 * nf + 1.3 if nf else 7.0)
        out.append((local(c, proj), min(hh, 160.0)))
    return out


def frame_cam(fr, eye, tgt, lens):
    s0 = fr.anchor("facade")
    a = fr.xy(s0 + eye[0], eye[1])
    b = fr.xy(s0 + tgt[0], tgt[1])
    return {"loc": [a[0], a[1], eye[2]], "target": [b[0], b[1], tgt[2]], "lens": lens}


def build(key, lod="full", ring_mode="parquet"):
    e = landmarks.entry(key)
    lat0, lon0 = e["match"]
    proj = ls.Proj(lat0, lon0)
    members = [key] + [k for k in GROUPS.get(key, ()) if k in landmarks.keys()]
    sink = mesh.RecordingSink()
    counts, skip = {}, set()
    main = None
    for k in members:
        rl = load_ring(k)
        if rl is None:
            print(f"{k}: no footprint")
            continue
        skip.add(landmarks.entry(k)["overture_id"])
        ring = local(rl, proj)
        if ring_mode == "live" and k == "uc_casa_central":
            ring = scaled(ring, UC_LIVE_M2)
        d = landmarks.design(k, Building(ring=ring, lat=lat0, lon=lon0, seed=0.5))
        landmarks.draw(sink, ring, d, 0.0, -ls.SKIRT, lod)
        c = {}
        for lv in ("full", "lite", "collision"):
            cs = mesh.CountingSink()
            landmarks.draw(cs, ring, d, 0.0, -ls.SKIRT, lv)
            c[lv] = cs.tri_count
        counts[k] = c
        if k == key:
            main = (ring, d)
    ring, d = main
    cams, fr = ls.cameras(key, ring, d, proj)
    for name, (eye, tgt, lens) in VIEWS.get(key, {}).items():
        cams[name] = frame_cam(fr, eye, tgt, lens)
    sight = shapely.MultiPoint([cams["street"]["loc"][:2]] + [tuple(v) for v in ring]).convex_hull.buffer(2.0)
    for cam in cams.values():
        sight = sight.union(shapely.MultiPoint([cam["loc"][:2]] + [tuple(v) for v in ring]).convex_hull.buffer(2.0))
    for r, hh in neighbours(lat0, lon0, proj, skip):
        poly = shapely.Polygon(r)
        if poly.is_valid and poly.intersects(sight):
            continue
        ls._prism(sink, r, -ls.SKIRT, hh, ls.GREY)
    ls.axis_road(sink, proj)
    g = 900.0
    sink.quad((-g, -g, -0.02), (g, -g, -0.02), (g, g, -0.02), (-g, g, -0.02), (0, 0), (1, 0), (1, 1), (0, 1), ls.GROUND)
    scenes = OUT / "scenes"
    name = key + ("" if lod == "full" else f"_{lod}") + ("_live" if ring_mode == "live" else "")
    obj = mesh.write_obj(sink, scenes / f"{name}.obj", texture_dir=TEX)
    info = {"cameras": cams, "ground_z": 0.0, "triangles": counts, "height": landmarks.height(key), "lod": lod,
            "front_edge": fr.f, "W": fr.W, "D": fr.D}
    (scenes / f"{name}.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(name, json.dumps(counts), f"top {info['height']:.1f} m")
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--lod", default="full")
    ap.add_argument("--ring", default="parquet")
    ap.add_argument("--views", default="")
    ap.add_argument("--samples", default="16")
    ap.add_argument("--res", default="1280x720")
    a = ap.parse_args()
    keys = [k for k in KEYS if not a.only or k in a.only.split(",")]
    objs = [build(k, a.lod, a.ring) for k in keys]
    if a.render:
        out = OUT / "renders"
        out.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, LM_TEX=str(TEX), LM_TEX2=str(MAIN / "out" / "textures"))
        for obj in objs:
            cmd = [sys.executable, str(MAIN / "tools" / "heavy.py"), "--", BLENDER, "-b", "--factory-startup", "-P",
                   str(ROOT / "tools" / "render" / "lm_mid_render.py"), "--", str(obj), "--out", str(out),
                   "--samples", a.samples, "--res", a.res] + (["--views", a.views] if a.views else [])
            r = subprocess.run(cmd, capture_output=True, text=True, env=env)
            if r.returncode != 0:
                print(r.stdout[-3000:], r.stderr[-3000:])
                raise SystemExit(f"render failed: {obj}")
            print("rendered", obj.stem)


if __name__ == "__main__":
    main()
