"""The landmarks_b group (Palacio Cousiño, Estación Mapocho, Mercado Central, La Merced, Santo Domingo, El Salvador,
Sacramentinos, Palacio Pereira, Gratitud Nacional, San Francisco de Borja) on their real footprints, with their
textures from --tex, to MAIN out/landmarks_b/: scenes/<key>.obj + .json, and with --render renders/<key>_<view>.png
(Blender through the heavy lock, one at a time). Most of them lie outside today's corridor, so the footprints and
the neighbours come from the Overture file of the corridor's bounding box (MAIN data/raw/overture, the live map's
release), not from buildings.parquet.

  python tools/render/lm_b_scene.py [--only mercado_central,merced] [--render] [--views street,front]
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
import lm_mid_scene as mid  # noqa: E402

MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
RAW = MAIN / "data" / "raw" / "overture" / "buildings_corridor_bbox.parquet"
OUT = MAIN / "out" / "landmarks_b"
TEX = OUT / "textures"
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
KEYS = ("palacio_cousino", "estacion_mapocho", "mercado_central", "merced", "santo_domingo", "salvador",
        "sacramentinos", "palacio_pereira", "gratitud_nacional", "san_borja")
# extra cameras in the front frame: name -> (eye s, d, z), (target s, d, z), lens (s from the facade's middle)
VIEWS = {
    "palacio_cousino": {"front": ((0, -40, 1.6), (0, 10, 8), 22), "34": ((-40, -40, 1.6), (0, 15, 8), 22)},
    "estacion_mapocho": {"front": ((0, -80, 1.6), (0, 10, 14), 22), "34": ((-90, -60, 1.6), (0, 40, 12), 22),
                         "river": ((120, 40, 3.0), (0, 60, 12), 24)},
    "mercado_central": {"front": ((-44, -60, 1.6), (-44, 30, 12), 22), "34": ((-115, -55, 1.6), (-44, 30, 12), 22)},
    "merced": {"front": ((0, -35, 1.6), (0, 10, 18), 18), "34": ((-40, -30, 1.6), (0, 15, 18), 20)},
    "santo_domingo": {"front": ((0, -40, 1.6), (0, 10, 14), 20), "34": ((-40, -35, 1.6), (0, 20, 14), 22)},
    "salvador": {"front": ((0, -45, 1.6), (0, 10, 20), 18), "34": ((-45, -40, 1.6), (0, 25, 20), 20)},
    "sacramentinos": {"front": ((0, -70, 1.6), (0, 20, 25), 20), "34": ((-60, -60, 1.6), (0, 25, 25), 20)},
    "palacio_pereira": {"front": ((0, -30, 1.6), (0, 10, 8), 20), "34": ((-35, -30, 1.6), (0, 15, 8), 20)},
    "gratitud_nacional": {"front": ((0, -45, 1.6), (0, 10, 16), 20), "34": ((-40, -40, 1.6), (0, 20, 16), 22)},
    "san_borja": {"front": ((0, -35, 1.6), (0, 10, 12), 20), "34": ((-30, -30, 1.6), (0, 20, 12), 22)},
}
NEIGHBOURS_M = 200.0


def load_ring(key):
    """The footprint (lon, lat) of the landmark's Overture id in the raw bbox file."""
    oid = landmarks.entry(key)["overture_id"]
    row = duckdb.sql(f"select geometry from '{RAW.as_posix()}' where id = '{oid}'").fetchone()
    return None if row is None else np.asarray(ls.outer(row[0]).exterior.coords)[:-1, :2]


def neighbours(lat0, lon0, proj, skip):
    dlat = NEIGHBOURS_M / 111000.0
    dlon = NEIGHBOURS_M / (111000.0 * math.cos(math.radians(lat0)))
    con = duckdb.connect()
    con.sql("load spatial")
    rows = con.sql(f"""select id, geometry, num_floors, height from '{RAW.as_posix()}'
        where ST_Intersects(ST_GeomFromWKB(geometry),
                            ST_MakeEnvelope({lon0 - dlon}, {lat0 - dlat}, {lon0 + dlon}, {lat0 + dlat}))""").fetchall()
    out = []
    for oid, wkb, nf, h in rows:
        if oid in skip:
            continue
        c = np.asarray(ls.outer(wkb).exterior.coords)[:-1, :2]
        hh = float(h) if h else (3.2 * nf + 1.3 if nf else 7.0)
        out.append((mid.local(c, proj), min(hh, 160.0)))
    return out


def build(key, lod="full"):
    e = landmarks.entry(key)
    lat0, lon0 = e["match"]
    proj = ls.Proj(lat0, lon0)
    rl = load_ring(key)
    ring = mid.local(rl, proj)
    d = landmarks.design(key, Building(ring=ring, lat=lat0, lon=lon0, seed=0.5))
    sink = mesh.RecordingSink()
    landmarks.draw(sink, ring, d, 0.0, -ls.SKIRT, lod)
    counts = {}
    for lv in ("full", "lite", "collision"):
        cs = mesh.CountingSink()
        landmarks.draw(cs, ring, d, 0.0, -ls.SKIRT, lv)
        counts[lv] = cs.tri_count
    cams, fr = ls.cameras(key, ring, d, proj)
    for name, (eye, tgt, lens) in VIEWS.get(key, {}).items():
        cams[name] = mid.frame_cam(fr, eye, tgt, lens)
    sight = shapely.Polygon()
    for cam in cams.values():
        sight = sight.union(shapely.MultiPoint([cam["loc"][:2]] + [tuple(v) for v in ring]).convex_hull.buffer(2.0))
    for r, hh in neighbours(lat0, lon0, proj, {e["overture_id"]}):
        poly = shapely.Polygon(r)
        if poly.is_valid and poly.intersects(sight):
            continue
        ls._prism(sink, r, -ls.SKIRT, hh, ls.GREY)
    g = 900.0
    sink.quad((-g, -g, -0.02), (g, -g, -0.02), (g, g, -0.02), (-g, g, -0.02), (0, 0), (1, 0), (1, 1), (0, 1), ls.GROUND)
    name = key + ("" if lod == "full" else f"_{lod}")
    obj = mesh.write_obj(sink, OUT / "scenes" / f"{name}.obj", texture_dir=TEX)
    info = {"cameras": cams, "ground_z": 0.0, "triangles": counts, "height": landmarks.height(key), "lod": lod,
            "front_edge": fr.f, "W": fr.W, "D": fr.D}
    (OUT / "scenes" / f"{name}.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(name, json.dumps(counts), f"top {info['height']:.1f} m")
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--lod", default="full")
    ap.add_argument("--views", default="")
    ap.add_argument("--samples", default="16")
    ap.add_argument("--res", default="1280x720")
    a = ap.parse_args()
    keys = [k for k in KEYS if not a.only or k in a.only.split(",")]
    objs = [build(k, a.lod) for k in keys]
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
