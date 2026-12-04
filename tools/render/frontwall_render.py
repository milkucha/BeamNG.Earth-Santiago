"""Blender (headless, through tools/heavy.py): tools/render/render.py with two changes, for the front walls:
bne_urbiq_scl_rejas is alpha-tested by its data map (what export.OPACITY does in the game), and textures come from
MAIN/out/frontwall2/tex first, then MAIN/out/textures.

  blender -b --factory-startup -P tools/render/frontwall_render.py -- out/frontwall2/prov.obj --views front,along,aerial
"""
import os
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
NEW = MAIN / "out" / "frontwall2" / "tex"
ALPHA = {"bne_urbiq_scl_rejas"}
REF = 80 / 255                                         # export.py's alphaRef

g = {"__name__": "render_base", "__file__": str(HERE / "render.py")}
src = (HERE / "render.py").read_text(encoding="utf-8").rstrip()
assert src.endswith("main()")
exec(compile(src[:-len("main()")], "render.py", "exec"), g)
base_make, base_tex = g["make_material"], g["texture_for"]


def texture_for(name):
    p = NEW / f"{name}.color.png"
    return (p, True) if p.exists() else (MAIN / "out" / "textures" / f"{name}.color.png", True) \
        if (MAIN / "out" / "textures" / f"{name}.color.png").exists() else (None, False)


def make_material(mat, color_attr):
    kind = base_make(mat, color_attr)
    name = mat.name.split(".")[0]
    if name in ALPHA:
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        img = bpy.data.images.load(str(NEW / f"{name}.data.png"), check_existing=True)
        img.colorspace_settings.name = "Non-Color"
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image, tx.interpolation, tx.extension = img, "Linear", "REPEAT"
        cmp_ = nt.nodes.new("ShaderNodeMath")
        cmp_.operation, cmp_.inputs[1].default_value = "GREATER_THAN", REF
        nt.links.new(tx.outputs["Color"], cmp_.inputs[0])
        nt.links.new(cmp_.outputs[0], bsdf.inputs["Alpha"])
        try:
            mat.surface_render_method = "DITHERED"
        except (AttributeError, TypeError):
            mat.blend_method = "CLIP"
        mat.use_backface_culling = False
    return kind


g["texture_for"], g["make_material"] = texture_for, make_material
if "--" not in sys.argv:
    sys.argv += ["--"]
g["main"]()
