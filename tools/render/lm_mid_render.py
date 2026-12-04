"""Blender script: tools/render/render.py with its textures read from $LM_TEX first, then $LM_TEX2 (the shipped set).

  blender -b --factory-startup -P tools/render/lm_mid_render.py -- <scene.obj> [render.py's options]
"""
import os
from pathlib import Path

src_path = Path(__file__).with_name("render.py")
src = src_path.read_text(encoding="utf-8")
tex, tex2 = os.environ["LM_TEX"], os.environ.get("LM_TEX2", "")
src = src.replace('TEX = ROOT / "out" / "textures"', f'TEX = Path(r"{tex}")\nTEX2 = Path(r"{tex2}")')
src = src.replace("for d in (TEX, PLACEHOLDER):", "for d in (TEX, TEX2, PLACEHOLDER):")
src = src.replace("return p, d is TEX", "return p, d in (TEX, TEX2)")
# (the mirror glass of the lm_mid tiles is glossy like the shipped curtain wall)
src = src.replace('0.25 if name == "bne_urbiq_scl_glass" else 0.85', '0.25 if name in GLOSSY else 0.85')
src = src.replace('if name == "bne_urbiq_scl_glass":', 'if name in GLOSSY:')
src = src.replace("def make_material(", 'GLOSSY = ("bne_urbiq_scl_glass", "bne_urbiq_scl_lm_mirror")\n\n\ndef make_material(', 1)
exec(compile(src, str(src_path), "exec"), {"__file__": str(src_path), "__name__": "__main__"})
