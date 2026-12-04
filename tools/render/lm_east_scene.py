"""The eastern landmarks (task lm_east) on their real footprints, as tools/render/landmarks_scene.py, with paths in the
main checkout (this script may run from a worktree) and three views: street, aerial (full lod) and a distant skyline
view (the lite lod, the mesh BeamNG.Earth shows from ~500 m on: its far tiles, and with the far patch its packs and
skyline). A standalone landmark (no map footprint) stands on its `outline`, on a stand-in hill when it has `hill_m`.

  python tools/render/lm_east_scene.py [--only costanera,titanium] [--render] [--samples 24] [--scale-to 38000]

--scale-to A: the footprint scaled about its centre to A m2 (a live outline of another size). Scenes to
MAIN/out/lm_east/scenes, renders to MAIN/out/lm_east/renders (Blender: run this through tools/heavy.py).
"""
import os
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "render"))

import landmarks_scene as LS  # noqa: E402
from urbiq import landmarks, mesh  # noqa: E402
from urbiq.model import Building  # noqa: E402

MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
LS.PARQUET = MAIN / "data" / "buildings" / "buildings.parquet"
OUT = MAIN / "out" / "lm_east" / "scenes"
RENDERS = MAIN / "out" / "lm_east" / "renders"
TEXTURES = ROOT / "out" / "textures"          # (render.py reads <its checkout>/out/textures)
HILL = ("scl_ground", (0.36, 0.38, 0.27))

EAST = ("costanera", "costanera_mall", "costanera_t1", "costanera_t3", "costanera_t4", "titanium",
        "escuela_militar", "escuela_militar_frente", "los_dominicos", "san_cristobal_virgen", "san_cristobal_antenas")


def ring_of(key, rings):
    e = landmarks.entry(key)
    if key in rings:
        return rings[key][0]
    if e.get("outline"):
        ll = np.asarray(e["outline"], float)
        return np.column_stack([ll[:, 1], ll[:, 0]])
    return None


def hill(sink, top_z, r_top=70.0, r_base=None, n=24):
    """A stand-in cone of a hill (San Cristobal: ~300 m over the city), its flat top at top_z round (0, 0)."""
    r_base = r_base or top_z * 3.2
    for j in range(n):
        a0, a1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
        p = [(r_base * math.cos(a0), r_base * math.sin(a0), -0.2), (r_base * math.cos(a1), r_base * math.sin(a1), -0.2),
             (r_top * math.cos(a1), r_top * math.sin(a1), top_z), (r_top * math.cos(a0), r_top * math.sin(a0), top_z)]
        sink.quad(*p, (0, 0), (1, 0), (1, 1), (0, 1), HILL)
    sink.poly([(r_top * math.cos(2 * math.pi * j / n), r_top * math.sin(2 * math.pi * j / n), top_z) for j in range(n)],
              [(0, 0)] * n, HILL)


def build(key, ring_ll, scale_to=None, extra=()):
    e = landmarks.entry(key)
    lat0, lon0 = e["match"]
    proj = LS.Proj(lat0, lon0)
    x, y = proj.xy(ring_ll[:, 0], ring_ll[:, 1])
    ring = np.column_stack([x, y])
    if scale_to:
        c = ring.mean(0)
        k = math.sqrt(float(scale_to) / shapely.Polygon(ring).area)
        ring = c + (ring - c) * k
    base = float(e.get("hill_m", 0.0))
    b = Building(ring=ring, lat=lat0, lon=lon0, seed=0.5)
    d = landmarks.design(key, b)
    counts = {}
    for lv in ("full", "lite", "collision"):
        cs = mesh.CountingSink()
        landmarks.draw(cs, ring, d, base, base - LS.SKIRT, lv)
        counts[lv] = cs.tri_count
    cams, fr = LS.cameras(key, ring, d, proj)
    h = landmarks.height(key)
    c = fr.xy(fr.anchor("facade"), fr.D / 2)
    for cam in cams.values():
        cam["loc"][2] += base if cam["loc"][2] > 5 else 0.0
        cam["target"][2] += base
    if base > 0:            # (the street view from the summit's terrace, a little below the model)
        f = fr.xy(fr.anchor("facade"), -max(30.0, 1.2 * h))
        cams["street"] = {"loc": [f[0], f[1], base + 1.7], "target": [c[0], c[1], base + h * 0.5], "lens": 24}
    # skyline: from far off in front (~2.5 km, or 7 x the height), a telephoto at a driver's eye
    dist = 1800.0 if h > 60 else 1400.0         # (the render's ground ends at 2 km)
    sk = fr.xy(fr.anchor("facade"), -dist)
    lens = min(300.0, max(35.0, 0.55 * dist / max(h + base, 0.45 * max(fr.W, fr.D), 20.0) * 24.0))
    skyline = {"loc": [sk[0], sk[1], 1.7], "target": [c[0], c[1], base + h * 0.45], "lens": round(lens, 1)}
    OUT.mkdir(parents=True, exist_ok=True)
    name = key if not scale_to else f"{key}_live"
    out = {}
    for lod, views in (("full", {"street": cams["street"], "aerial": cams["aerial"]}),
                       ("lite", {"skyline": skyline, "aerial": cams["aerial"]})):
        sink = mesh.RecordingSink()
        landmarks.draw(sink, ring, d, base, base - LS.SKIRT, lod)
        for k2, r2 in extra:            # (the other east landmarks next to it, same lod)
            e2 = landmarks.entry(k2)
            x2, y2 = proj.xy(r2[:, 0], r2[:, 1])
            ring2 = np.column_stack([x2, y2])
            d2 = landmarks.design(k2, Building(ring=ring2, lat=lat0, lon=lon0, seed=0.5))
            b2 = float(e2.get("hill_m", 0.0))
            landmarks.draw(sink, ring2, d2, b2, b2 - LS.SKIRT, lod)
        if base > 0:
            hill(sink, base - 0.05)
        elif lod == "full":
            sight = shapely.MultiPoint([cams["street"]["loc"][:2]] + [tuple(v) for v in ring]).convex_hull.buffer(2.0)
            sight = sight.union(shapely.MultiPoint([cams["aerial"]["loc"][:2]] + [tuple(v) for v in ring])
                                .convex_hull.buffer(2.0))
            skip = {e["overture_id"]} | {landmarks.entry(k2).get("overture_id") for k2, _ in extra}
            for r, hh in LS.neighbours(lat0, lon0, proj, e["overture_id"]):
                poly = shapely.Polygon(r)
                if poly.is_valid and poly.intersects(sight):
                    continue
                LS._prism(sink, r, -LS.SKIRT, hh, LS.GREY)
            LS.axis_road(sink, proj)
        g = 900.0
        sink.quad((-g, -g, -0.02), (g, -g, -0.02), (g, g, -0.02), (-g, g, -0.02), (0, 0), (1, 0), (1, 1), (0, 1),
                  LS.GROUND)
        stem = name if lod == "full" else f"{name}_lite"
        obj = mesh.write_obj(sink, OUT / f"{stem}.obj", texture_dir=TEXTURES)
        (OUT / f"{stem}.json").write_text(json.dumps({"cameras": views, "ground_z": 0.0, "triangles": counts,
                                                       "height": h, "front_edge": fr.f, "lod": lod}, indent=1),
                                          encoding="utf-8")
        out[lod] = obj
    print(f"{name}: tris full/lite/collision {counts['full']}/{counts['lite']}/{counts['collision']}, top {h:.1f} m, "
          f"front edge {fr.f} n=({fr.n[0]:.2f}, {fr.n[1]:.2f}), area {shapely.Polygon(ring).area:.0f} m2")
    return out


def render(objs, samples):
    RENDERS.mkdir(parents=True, exist_ok=True)
    for obj in objs:
        cmd = [LS.BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "tools" / "render" / "render.py"), "--",
               str(obj), "--out", str(RENDERS), "--samples", str(samples)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout[-2000:], r.stderr[-2000:])
            raise SystemExit(f"render failed: {obj}")
        print("rendered", obj.stem)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--samples", default="24")
    ap.add_argument("--scale-to", type=float, default=None)
    ap.add_argument("--with", dest="with_", default="", help="other landmarks drawn in the same scene")
    a = ap.parse_args()
    keys = [k for k in EAST if k in landmarks.keys() and (not a.only or k in a.only.split(","))]
    want = set(keys) | set(x for x in a.with_.split(",") if x)
    rings = LS.load_rings([k for k in want if landmarks.entry(k).get("overture_id")])
    extra = [(k, ring_of(k, rings)) for k in a.with_.split(",") if k and ring_of(k, rings) is not None]
    objs = []
    for k in keys:
        r = ring_of(k, rings)
        if r is None:
            print(f"{k}: no footprint")
            continue
        got = build(k, r, a.scale_to, [x for x in extra if x[0] != k])
        objs += [got["full"], got["lite"]]
    if a.render:
        render(objs, a.samples)


if __name__ == "__main__":
    main()
