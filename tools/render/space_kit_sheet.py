"""Tile the kit renders (tools/render/space_kit.py) into one sheet, optionally with a strip of reference photos.

  python tools/render/space_kit_sheet.py <render dir> <out.png> [reference dir]

The sheet with references stays in out/ (photo pixels never enter the repo); the one without may be committed.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from urbiq.space_kit import pieces  # noqa: E402

src, out = Path(sys.argv[1]), Path(sys.argv[2])
refs = Path(sys.argv[3]) if len(sys.argv) > 3 else None
kit = pieces()
tiles = sorted(src.glob("piece_*.png"))
t = Image.open(tiles[0]).size[0]
cols = 5
rows = (len(tiles) + cols - 1) // cols
ref_h = 0
ref_files = []
if refs:
    ref_files = [refs / e["file"] for e in json.loads((refs / "index.json").read_text(encoding="utf-8"))]
    ref_h = (len(ref_files) + 5) // 6 * (t * 3 // 5)
sheet = Image.new("RGB", (cols * t, rows * (t + 18) + ref_h), "white")
d = ImageDraw.Draw(sheet)
for i, f in enumerate(tiles):
    x, y = (i % cols) * t, (i // cols) * (t + 18)
    sheet.paste(Image.open(f).convert("RGB"), (x, y + 18))
    p = kit[i]
    d.text((x + 4, y + 3), f"{p.name}  {p.near.triangles}/{p.far.triangles} tris  {p.height} m", fill="black")
if refs:
    w = cols * t // 6
    for i, f in enumerate(ref_files):
        im = Image.open(f).convert("RGB")
        im.thumbnail((w, t * 3 // 5))
        sheet.paste(im, ((i % 6) * w, rows * (t + 18) + (i // 6) * (t * 3 // 5)))
sheet.save(out)
print(out)
