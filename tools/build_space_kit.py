"""Build the Santiago street-furniture kit into packs/scl/space_kit/ (DAE per shape, main.materials.json,
kit.yaml), print triangle counts, and optionally an OBJ of the kit in a row for a Blender render.

    python tools/build_space_kit.py [--obj out/space-kit/kit.obj]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from urbiq.space_kit import COLOURS, build, cap, layout, write_obj  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--obj", type=Path, help="also write the kit laid out in a row (near and far LODs) as OBJ")
    a = ap.parse_args()
    kit = build(trees=True)
    for p in kit:
        print(f"{p.name:28s} near {p.near.triangles:5d}  far {p.far.triangles:5d}  cap {cap(p.name):5d}  "
              f"h {p.height:.2f} m")
    if a.obj:
        a.obj.parent.mkdir(parents=True, exist_ok=True)
        write_obj(a.obj, layout(kit), COLOURS)
        write_obj(a.obj.with_name(a.obj.stem + "_far.obj"), layout(kit, far=True), COLOURS)
        print("wrote", a.obj, "and its _far twin")


if __name__ == "__main__":
    main()
