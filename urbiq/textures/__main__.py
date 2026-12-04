"""python -m urbiq.textures --out out/textures [--only <material> ...] [--scale 1] [--no-previews]
                         [--export out/mod_scl]"""
import argparse
import time
from pathlib import Path

from urbiq import atlas
from urbiq.textures import export, preview, sheets


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m urbiq.textures", description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("out/textures"))
    ap.add_argument("--only", nargs="+", metavar="MATERIAL", help="draw just these materials")
    ap.add_argument("--scale", type=float, default=1.0, help="sheet size factor (1 = 2048 x 4096 / 1024 x 1024)")
    ap.add_argument("--ss", type=int, default=2, help="supersampling factor")
    ap.add_argument("--no-previews", action="store_true", help="skip the contact sheet and archetype previews")
    ap.add_argument("--export", type=Path, metavar="DIR",
                    help="also write the BeamNG export (materials + texture sources) under DIR")
    a = ap.parse_args(argv)
    unknown = set(a.only or ()) - set(atlas.materials())
    if unknown:
        ap.error(f"unknown material(s): {', '.join(sorted(unknown))}")
    t0 = time.time()
    sheets.build(a.out, a.only, a.scale, a.ss)
    have_all = all((a.out / f"{m}.color.png").is_file() for m in atlas.materials())
    if not a.no_previews and have_all:
        for p in preview.all_previews(a.out):
            print("preview:", p)
    if a.export:
        mj = export.export(export.default_dest(a.export), a.out)
        print("export:", mj)
    print(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
