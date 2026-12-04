"""Build Santiago's plane and jacaranda trees into packs/scl/space_kit/ (DAE per variant, textures, materials) and
print triangle counts per LOD.

    python tools/build_trees.py [--skeletons <dir of the npm package @dgreenheck/ez-tree>] [--obj out/trees/trees.obj]

--skeletons first grows the EZ-Tree skeletons again (needs Node; the package is installed outside the repo:
`npm i @dgreenheck/ez-tree` somewhere and pass node_modules/@dgreenheck/ez-tree); they are kept in tools/tree_skeletons.
--obj also writes each variant's three LODs side by side (rows: near, mid, far) for tools/render/trees.py.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from urbiq.space_kit import build, trees  # noqa: E402


def grow(ez: Path) -> None:
    specs = [{"name": n, "options": s["ez"]} for n, s in trees.spec().items() if not s.get("pollard") and not s.get("skeleton")]
    out = subprocess.run(["node", str(Path(__file__).with_name("ez_skeleton.mjs")), str(ez)], input=json.dumps(specs),
                         capture_output=True, text=True, check=True).stdout
    trees.SKELETONS.mkdir(exist_ok=True)
    for name, sk in json.loads(out).items():
        (trees.SKELETONS / f"{name}.json").write_text(json.dumps(sk, separators=(",", ":")), encoding="utf-8")
        print("skeleton", name, len(sk["branches"]), "branches", len(sk["leaves"]), "leaves")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skeletons", type=Path)
    ap.add_argument("--obj", type=Path)
    a = ap.parse_args()
    if a.skeletons:
        grow(a.skeletons)
    build(trees=True)
    for name, s in trees.spec().items():
        lods, col, _ = trees.build_variant(name, s, trees.skeleton(name))
        print(f"{name:24s} " + "  ".join(f"{m.triangles:5d}" for _, m in lods) + f"  col {col.triangles}  h {s['height']} m")
        if a.obj:
            a.obj.parent.mkdir(parents=True, exist_ok=True)
            for i, (_, m) in enumerate(lods):
                trees.write_obj(a.obj.with_name(f"{name}_lod{i}.obj"), m)


if __name__ == "__main__":
    main()
