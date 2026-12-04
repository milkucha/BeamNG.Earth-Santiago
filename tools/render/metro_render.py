"""Blender (headless, through tools/heavy.py): tools/render/render.py with textures from MAIN/out/metro/tex first
(the bne_urbiq_scl_metro sheet), then MAIN/out/textures.

  blender -b --factory-startup -P tools/render/metro_render.py -- out/metro/pedrero.obj --out out/metro
"""
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
NEW = MAIN / "out" / "metro" / "tex"

g = {"__name__": "render_base", "__file__": str(HERE / "render.py")}
src = (HERE / "render.py").read_text(encoding="utf-8").rstrip()
assert src.endswith("main()")
exec(compile(src[:-len("main()")], "render.py", "exec"), g)


def texture_for(name):
    for d in (NEW, MAIN / "out" / "textures"):
        p = d / f"{name}.color.png"
        if p.exists():
            return p, True
    return None, False


g["texture_for"] = texture_for
g["main"]()
