"""The proposed patch that keeps a Santiago landmark's own silhouette far away (its lite model, not a box), and its test
against a scratch copy of upstream's buildings.py (MAIN/upstream is never written).

How BeamNG.Earth draws a building by distance (upstream/server/buildings.py, v1.10.1-beta):
  < ~500 m      near tile, full mesh (santiago.draw lod "full")
  ~500-1000 m   near tile's coarse detail below BLD_LOD_PX (2700 px), then far tiles (far_tile: build_parts lite=True)
                -> our "lite" lod
  1000-1600 m   far packs (pack_meshes, PACK_STYLE "sky" by default): every building whose boxy() is true goes through
                _sky_simplify + _sky_mesh(day=True): a quad per wall of its (simplified) outline up to spec.height.
                boxy() only spares upstream's own landmarks (cls == landmarks.LANDMARK); ours have roof "flat" and no
                steeple, so they become boxes of their whole height
  1600-4800 m   skyline tiles (sky_items + _sky_mesh): _sky_simplify (<= 12 corners, an oriented box under 600 m2),
                then a box of the full height: Costanera a 300 m prism of its footprint
  4.8-20+ km    horizon ring (bldhz.squares): the same tile_buildings (our hooks run) + _sky_simplify + _sky_mesh

The patch (four anchored edits, the text expected once in buildings.py and its replacement): a Santiago landmark
(spec.scl with a landmark key) is left as it is by _sky_simplify, drawn by santiago.draw(lite) in _sky_mesh as
upstream's own landmarks are, and kept out of the packs' sky style (it takes the lite mesh there); and a footprint
that is a Santiago landmark is not dropped from the skyline as too small (the Virgin's 30 m2 pedestal). No adapter
change is needed: santiago.draw already takes lite and landmark_of is the near tiles' own test.

    .venv\\Scripts\\python.exe tools\\far_landmarks_patch.py --test     (scratch copy in out/far_patch/, upstream tests)
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[1])    # the main checkout (data/, out/, upstream/, .venv/)
PY = "server/buildings.py"

SKY_LM = ("            landmarks.build(m, spec, gmin, _landmark_token(spec), lite=True, tokens=_landmark_tokens())\n"
          "            continue\n")
SIMPLIFY_COPY = "        if copy:\n            spec = copymod.copy(spec)\n"
BOXY = "        return (s.cls != landmarks.LANDMARK and not s.fr_house"
SMALL = ("                if h_ < min_size[0] and abs(float(dnp.dot(e[:-1], n[1:]) - dnp.dot(e[1:], n[:-1]))) / 2 < "
         "min_size[1]:\n                    continue\n")

EDITS_FAR = [
    # _sky_mesh: a Santiago landmark's lite model (as upstream's landmarks.build just above), not a box
    (PY, SKY_LM, SKY_LM +
     "        if spec.scl and spec.scl.landmark:     # (a Santiago landmark: its lite model, santiago.draw)\n"
     "            santiago.draw(m, spec, gmin, gmax, _Looks(spec.seed), lite=True)\n"
     "            continue\n"),
    # _sky_simplify: its outline kept (the model is drawn on it), nothing flattened
    (PY, SIMPLIFY_COPY,
     "        if spec.scl and spec.scl.landmark:     # (a Santiago landmark: drawn as its own model, _sky_mesh)\n"
     "            out.append((spec, gmin, gmax))\n"
     "            continue\n" + SIMPLIFY_COPY),
    # pack_meshes: not one of the sky style's boxes (the lite mesh, as upstream's landmarks)
    (PY, BOXY, "        return (s.cls != landmarks.LANDMARK and not (s.scl and s.scl.landmark) and not s.fr_house"),
    # tile_buildings with min_size (the skyline, the horizon): a Santiago landmark's footprint is not dropped as small
    # (the Virgin's pedestal: 30 m2, mapped 14 m high, under the skyline's 30 m / 40 m2 floor)
    (PY, SMALL, SMALL.replace("min_size[1]:\n", "min_size[1] \\\n"
                              "                        and santiago.landmark_of(frame, cx, cy, e, n) is None:\n")),
]


def apply_edits(text: str, edits=EDITS_FAR) -> str:
    crlf = "\r\n" in text
    t = text.replace("\r\n", "\n")
    for _f, old, new in edits:
        if t.count(old) != 1:
            raise SystemExit(f"far patch: expected once, found {t.count(old)} times:\n{old}")
        t = t.replace(old, new)
    return t.replace("\n", "\r\n") if crlf else t


def scratch(dest: Path) -> Path:
    """MAIN/upstream/server/buildings.py patched into dest/buildings.py (MAIN untouched)."""
    dest.mkdir(parents=True, exist_ok=True)
    src = MAIN / "upstream" / PY
    out = dest / "buildings.py"
    out.write_bytes(apply_edits(src.read_bytes().decode("utf-8")).encode("utf-8"))
    return out


RUNNER = r'''
import sys, importlib.util
scratch, server = sys.argv[1], sys.argv[2]
sys.path.insert(0, server)
spec = importlib.util.spec_from_file_location("buildings", scratch + "/buildings.py")
mod = importlib.util.module_from_spec(spec)
sys.modules["buildings"] = mod
spec.loader.exec_module(mod)
assert "santiago.draw(m, spec, gmin, gmax, _Looks(spec.seed), lite=True)" in open(scratch + "/buildings.py").read()
import pytest
sys.exit(pytest.main(sys.argv[3:]))
'''


def run_tests(dest: Path, tests=("tests/test_buildings.py",), extra=()) -> int:
    server = MAIN / "upstream" / "server"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    runner = dest / "_run.py"
    runner.write_text(RUNNER, encoding="utf-8")
    cmd = [str(MAIN / ".venv" / "Scripts" / "python.exe"), str(runner), dest.as_posix(), str(server), "-q",
           "-p", "no:cacheprovider", *[str(server / t) for t in tests], *extra]
    return subprocess.run(cmd, cwd=str(server), env=env).returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "out" / "far_patch"))
    a = ap.parse_args()
    dest = Path(a.out)
    p = scratch(dest)
    print("patched scratch copy:", p)
    if a.test:
        sys.exit(run_tests(dest))


if __name__ == "__main__":
    main()
