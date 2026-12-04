"""Tile the tree renders (tools/render/trees.py) into one contact sheet, with triangle counts per LOD in the labels.

  python tools/render/trees_sheet.py <render dir> <out.png>
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from urbiq.space_kit import trees  # noqa: E402

src, out = Path(sys.argv[1]), Path(sys.argv[2])
names = list(trees.spec())
tiles = [(n, Image.open(src / f"sheet_{n}.png").convert("RGB")) for n in names]
w, h = tiles[0][1].size
w2, h2 = w // 2, h // 2
streets = [Image.open(src / f"street_{k}.png").convert("RGB") for k in ("plane", "jacaranda", "mix")]
sheet = Image.new("RGB", (2 * w2, 4 * (h2 + 16) + 2 * (h2 + 0)), "white")
d = ImageDraw.Draw(sheet)
for i, (n, im) in enumerate(tiles):
    x, y = (i % 2) * w2, (i // 2) * (h2 + 16)
    s = trees.spec()[n]
    lods, _, _ = trees.build_variant(n, s, trees.skeleton(n))
    d.text((x + 4, y + 2), f"{n}  {s['height']} m  tris near/mid/far "
           + "/".join(str(m.triangles) for _, m in lods), fill="black")
    sheet.paste(im.resize((w2, h2)), (x, y + 16))
y0 = 4 * (h2 + 16)
for i, im in enumerate(streets[:2]):
    sheet.paste(im.resize((w2, h2)), (i * w2, y0))
sheet.paste(streets[2].resize((w2, h2)), (0, y0 + h2))
sheet.crop((0, 0, 2 * w2, y0 + 2 * h2)).save(out)
print(out)
