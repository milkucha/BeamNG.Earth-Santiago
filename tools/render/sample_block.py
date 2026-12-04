"""Test scenes for the mesher, without any external data, written to out/scenes/ (OBJ + MTL + a JSON of cameras and
stats); with --render each is rendered by tools/render/render.py in Blender (one process at a time).

  a_row        each archetype once, a row per seed (3 seeds), fronts on a street
  b_<arch>     a continuous street block (colonial_row, rowhouse_1900, neoclassic, modern_continuous,
               commercial_low): lots 8-20 m wide sharing party walls, both sides of a 20 m street rising 4 %
  c_towers     midrise_res, highrise_res, glass_tower, brutalist_slab on irregular and L-shaped footprints

Run: .venv\\Scripts\\python.exe tools\\render\\sample_block.py [--render] [--only a_row,b_neoclassic] [--lod full]
"""
import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from urbiq import design, mesh  # noqa: E402
from urbiq.design import h01  # noqa: E402
from urbiq.mesh import stats  # noqa: E402
from urbiq.model import Building  # noqa: E402

OUT = ROOT / "out" / "scenes"
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
SKIRT = 1.5
ROAD = ("scl_road", (0.30, 0.30, 0.31))
WALK = ("scl_sidewalk", (0.62, 0.61, 0.58))
GROUND = ("scl_ground", (0.42, 0.45, 0.33))

SIZES = {"colonial_row": (12, 24), "rowhouse_1900": (9, 20), "neoclassic": (20, 24), "modern_continuous": (18, 22),
         "brutalist_slab": (40, 14), "social_block": (30, 10), "midrise_res": (24, 16), "highrise_res": (22, 22),
         "glass_tower": (30, 28), "suburban_house": (10, 9), "commercial_low": (12, 18), "galpon": (24, 36)}


def _b(ring, seed, front):
    return Building(ring=np.asarray(ring, float), lat=-33.44, lon=-70.62, seed=seed, front=front)


def _ground_quad(items, x0, x1, y0, y1, g, look):
    items.append(("ground", [(x0, y0, g(x0)), (x1, y0, g(x1)), (x1, y1, g(x1)), (x0, y1, g(x0))], look))


def scene_row():
    """Each archetype once per row; a row per seed, its fronts (edge 0) on the street south of it."""
    items, cams = [], {}
    g = lambda x: 0.0  # noqa: E731
    for r, seed in enumerate((0.13, 0.52, 0.91)):
        y = r * 90.0
        x = 0.0
        for name in design.archetypes():
            w, d = SIZES[name]
            ring = [(x, y), (x + w, y), (x + w, y + d), (x, y + d)]
            items.append(("bld", ring, design.make(name, _b(ring, seed + 0.001 * x, 0)), 0.0, -SKIRT))
            x += w + 6.0
        _ground_quad(items, -30, x + 30, y - 16, y - 4, g, ROAD)
        _ground_quad(items, -30, x + 30, y - 4, y, g, WALK)
        cams[f"street_s{r}"] = {"loc": [-12.0, y - 7.0, 1.2], "target": [60.0, y + 4.0, 6.0], "lens": 22}
    cams["aerial"] = {"loc": [-60.0, -110.0, 120.0], "target": [180.0, 90.0, 0.0], "lens": 30}
    cams["front_s0"] = {"loc": [150.0, -60.0, 14.0], "target": [150.0, 10.0, 12.0], "lens": 18}
    return items, cams, 0.0


def scene_block(name, slope=0.04, length=130.0):
    """A continuous block each side of a 20 m street along x (y = -10..10), the street rising `slope`."""
    items, cams = [], {}
    g = lambda x: slope * x  # noqa: E731
    for side in (1, -1):
        x, k = 0.0, 0
        while x < length:
            s = h01(0.3 + 0.17 * side, name, k)
            w = 8.0 + 12.0 * h01(s, "w")
            depth = 18.0 + 12.0 * h01(s, "d")
            x1 = min(length, x + w)
            if x1 - x < 6.0:
                break
            if side == 1:           # north: edge 0 faces south, the street
                ring, front = [(x, 13.0), (x1, 13.0), (x1, 13.0 + depth), (x, 13.0 + depth)], 0
            else:                   # south: edge 2 faces north
                ring, front = [(x, -13.0 - depth), (x1, -13.0 - depth), (x1, -13.0), (x, -13.0)], 2
            base = g(x1)
            items.append(("bld", ring, design.make(name, _b(ring, s, front)), base, g(x) - SKIRT))
            x, k = x1, k + 1
        y0, y1 = (10.0, 13.0) if side == 1 else (-13.0, -10.0)
        _ground_quad(items, -40, length + 40, y0, y1, g, WALK)
        y0, y1 = (13.0, 60.0) if side == 1 else (-60.0, -13.0)
        _ground_quad(items, -40, length + 40, y0, y1, g, GROUND)
    _ground_quad(items, -40, length + 40, -10, 10, g, ROAD)
    cams["street"] = {"loc": [-6.0, -4.0, g(-6) + 1.2], "target": [70.0, 2.0, g(70) + 5.0], "lens": 22}
    cams["aerial"] = {"loc": [-50.0, -95.0, 75.0], "target": [65.0, 0.0, g(65)], "lens": 30}
    return items, cams, g(-40)


def scene_towers():
    """Towers on irregular and L-shaped footprints, 3 x 3 blocks of 56 m with 16 m streets."""
    items, cams = [], {}
    g = lambda x: 0.0  # noqa: E731
    names = ["midrise_res", "highrise_res", "glass_tower", "brutalist_slab"]
    shapes = [
        lambda x, y: [(x, y), (x + 34, y), (x + 34, y + 14), (x + 14, y + 14), (x + 14, y + 36), (x, y + 36)],     # L
        lambda x, y: [(x + 2, y), (x + 30, y + 3), (x + 34, y + 26), (x + 12, y + 34), (x - 2, y + 18)],         # pentagon
        lambda x, y: [(x, y), (x + 36, y + 2), (x + 33, y + 22), (x + 1, y + 19)],                                # skewed
        lambda x, y: [(x, y), (x + 40, y), (x + 40, y + 30), (x + 26, y + 30), (x + 26, y + 18), (x + 14, y + 18),
                      (x + 14, y + 30), (x, y + 30)],                                                             # U
        lambda x, y: [(x, y), (x + 22, y), (x + 22, y + 22), (x, y + 22)],                                        # square
        lambda x, y: [(x, y), (x + 14, y), (x + 14, y + 8), (x + 30, y + 8), (x + 30, y + 24), (x, y + 24)],      # L 2
    ]
    k = 0
    for i in range(3):
        for j in range(3):
            x, y = i * 72.0 + 8, j * 72.0 + 8
            name = names[k % 4]
            ring = shapes[k % len(shapes)](x, y)
            items.append(("bld", ring, design.make(name, _b(ring, 0.07 + 0.11 * k, 0)), 0.0, -SKIRT))
            k += 1
    for i in range(4):
        _ground_quad(items, i * 72.0 - 16, i * 72.0, -20, 236, g, ROAD)
        _ground_quad(items, -20, 236, i * 72.0 - 16, i * 72.0, g, ROAD)
    cams["street"] = {"loc": [-8.0, -12.0, 1.2], "target": [60.0, 40.0, 20.0], "lens": 20}
    cams["aerial"] = {"loc": [-90.0, -120.0, 160.0], "target": [110.0, 110.0, 10.0], "lens": 30}
    return items, cams, 0.0


SCENES = {"a_row": scene_row, **{f"b_{n}": (lambda n=n: scene_block(n)) for n in
          ("colonial_row", "rowhouse_1900", "neoclassic", "modern_continuous", "commercial_low")},
          "c_towers": scene_towers}


def build(name, lod="full"):
    items, cams, ground_z = SCENES[name]()
    blds = [it[1:] for it in items if it[0] == "bld"]
    sink = mesh.RecordingSink()
    t = time.perf_counter()
    for ring, d, b, z in blds:
        mesh.draw(sink, ring, d, b, z, lod)
    ms = (time.perf_counter() - t) * 1000
    n_bld = sink.tri_count
    for it in items:
        if it[0] == "ground":
            pts, look = it[1], it[2]
            sink.quad(*pts, *[(p[0] / 4, p[1] / 4) for p in pts], look)
    rep = stats.tile(blds)
    OUT.mkdir(parents=True, exist_ok=True)
    if lod != "full":
        name = f"{name}_{lod}"
    obj = mesh.write_obj(sink, OUT / f"{name}.obj", texture_dir=ROOT / "out" / "textures")
    mesh.write_glb(sink, OUT / f"{name}.glb", texture_dir=ROOT / "out" / "textures")
    info = {"cameras": cams, "ground_z": ground_z, "buildings": len(blds), "lod": lod,
            "triangles": {k: v["triangles"] for k, v in rep.items()}, "build_ms": round(ms, 2),
            "archetypes": sorted({d.archetype for _, d, _, _ in blds}),
            "roofs": sorted({f"{d.archetype}:{mesh.drawn_roof(r, d)}" for r, d, _, _ in blds})}
    (OUT / f"{name}.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(f"{name}: {len(blds)} buildings, {n_bld} triangles ({lod}), {ms:.1f} ms; all lods {info['triangles']}")
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--lod", default="full")
    ap.add_argument("--views", default="")
    ap.add_argument("--samples", default="")
    a = ap.parse_args()
    names = [n for n in SCENES if not a.only or n in a.only.split(",")]
    import placeholders
    placeholders.main()
    objs = [build(n, a.lod) for n in names]
    if a.render:
        for obj in objs:
            cmd = [BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "tools" / "render" / "render.py"), "--",
                   str(obj)] + (["--views", a.views] if a.views else []) + (["--samples", a.samples] if a.samples else [])
            print(" ".join(cmd))
            subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
