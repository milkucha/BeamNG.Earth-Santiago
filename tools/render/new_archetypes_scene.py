"""Street scenes of the six outer-comuna archetypes (bloque_walkup, poblacion_house, casa_50s, condo_house,
torre_residencial, strip_commercial): a 20 m street with a row of buildings each side, written as OBJ and rendered in
Blender (one process at a time, through tools/heavy.py). Textures from --tex (default out/textures).

  .venv\\Scripts\\python.exe tools\\render\\new_archetypes_scene.py --tex <dir> --out <dir> [--only a,b] [--no-render]
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from urbiq import design, mesh  # noqa: E402
from urbiq.design import h01  # noqa: E402
from urbiq.model import Building  # noqa: E402

BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
PYTHON = ROOT.parents[2] / ".venv" / "Scripts" / "python.exe" if ".claude" in str(ROOT) else ROOT / ".venv" / "Scripts" / "python.exe"
WALK, ROAD, GROUND = ("scl_sidewalk", (0.62, 0.61, 0.58)), ("scl_road", (0.30, 0.30, 0.31)), ("scl_ground", (0.42, 0.45, 0.33))
# archetype: (lot width range, depth range, gap between buildings, setback from the kerb, count per side)
SPEC = {"bloque_walkup": ((34, 44), (11, 13), 8, 10, 3), "poblacion_house": ((7, 10), (14, 20), 0, 3, 9),
        "casa_50s": ((10, 14), (14, 18), 4, 6, 6), "condo_house": ((6, 7), (10, 12), 0, 5, 12),
        "torre_residencial": ((20, 26), (18, 24), 10, 12, 3), "strip_commercial": ((18, 30), (20, 32), 3, 14, 4)}


def scene(name):
    wr, dr, gap, back, n = SPEC[name]
    items = []
    for side in (1, -1):
        x = 0.0
        for k in range(n):
            s = h01(0.31 + 0.17 * side, name, k)
            w = wr[0] + (wr[1] - wr[0]) * h01(s, "w")
            d = dr[0] + (dr[1] - dr[0]) * h01(s, "d")
            if side == 1:
                ring, front = [(x, 10 + back), (x + w, 10 + back), (x + w, 10 + back + d), (x, 10 + back + d)], 0
            else:
                ring, front = [(x, -10 - back - d), (x + w, -10 - back - d), (x + w, -10 - back), (x, -10 - back)], 2
            b = Building(ring=np.asarray(ring, float), lat=-33.52, lon=-70.58, seed=s, front=front)
            items.append((ring, design.make(name, b), b, 0.0))
            x += w + gap
        length = x
    return items, length


def build(name, tex, out):
    items, length = scene(name)
    sink = mesh.RecordingSink()
    for ring, d, b, z in items:
        mesh.draw(sink, np.asarray(ring, float), d, z, -1.5, "full")
    for x0, x1, y0, y1, look in ((-30, length + 30, -10, 10, ROAD), (-30, length + 30, 10, 10 + 3, WALK),
                                 (-30, length + 30, -13, -10, WALK), (-30, length + 30, 13, 70, GROUND),
                                 (-30, length + 30, -70, -13, GROUND)):
        pts = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]
        sink.quad(*pts, *[(p[0] / 4, p[1] / 4) for p in pts], look)
    obj = mesh.write_obj(sink, out / f"{name}.obj", texture_dir=tex)
    tall = max(d.floors * d.floor_h for _, d, _, _ in items)
    cams = {"street": {"loc": [-6, -4, 1.4], "target": [length * 0.7, 3, 4 + tall * 0.25], "lens": 20},
            "aerial": {"loc": [-30, -70 - tall, 25 + tall], "target": [length * 0.5, 8, 4], "lens": 26}}
    import json
    (out / f"{name}.json").write_text(json.dumps({"cameras": cams, "ground_z": 0.0}), encoding="utf-8")
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tex", type=Path, default=ROOT / "out" / "textures")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    wrap = a.out / "_render_wrapper.py"
    wrap.write_text(
        "import sys\nfrom pathlib import Path\n"
        f"src = Path(r'{ROOT / 'tools' / 'render' / 'render.py'}').read_text(encoding='utf-8')\n"
        f"src = src.replace('TEX = ROOT / \"out\" / \"textures\"', 'TEX = Path(r\"{a.tex}\")')\n"
        f"src = src.replace('ROOT = Path(__file__).resolve().parents[2]', 'ROOT = Path(r\"{ROOT}\")')\n"
        "exec(compile(src, 'render.py', 'exec'), {'__name__': '__main__', '__file__': 'render.py'})\n", encoding="utf-8")
    for name in SPEC:
        if a.only and name not in a.only.split(","):
            continue
        obj = build(name, a.tex, a.out)
        print("scene", obj)
        if not a.no_render:
            cmd = [str(PYTHON), str(ROOT.parents[2] / "tools" / "heavy.py") if ".claude" in str(ROOT) else str(ROOT / "tools" / "heavy.py"), "--",
                   BLENDER, "-b", "--factory-startup", "-P", str(wrap), "--", str(obj), "--out", str(a.out / "renders"),
                   "--samples", "24"]
            subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
