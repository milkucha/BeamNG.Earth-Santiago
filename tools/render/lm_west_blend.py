"""tools/render/render.py with its texture folders taken from the environment (LMW_TEX first, then LMW_TEX2): run
by Blender as render.py is (tools/render/lm_west_scene.py starts it)."""
import os
from pathlib import Path

src_path = Path(__file__).with_name("render.py")
src = src_path.read_text(encoding="utf-8")
src = src.replace('TEX = ROOT / "out" / "textures"', f'TEX = Path(r"{os.environ["LMW_TEX"]}")')
src = src.replace('PLACEHOLDER = ROOT / "out" / "textures_placeholder"',
                  f'PLACEHOLDER = Path(r"{os.environ.get("LMW_TEX2", "")}")')
exec(compile(src, str(src_path), "exec"), {"__name__": "__main__", "__file__": str(src_path)})
