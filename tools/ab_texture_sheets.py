"""Side-by-side texture sheets of each archetype BNE_URBIQ_TEX=v1 swaps: its bands now (left) and before the photo passes
(right), cut flat from the band sheets' colour maps at half size, with each side's palette below (docs/progress/26-ab-textures/).

    .venv\\Scripts\\python.exe tools/ab_texture_sheets.py [--textures out/textures] [--out docs/progress/26-ab-textures]

The bands are shown untinted, as the sheets hold them (the game multiplies the wall by the building's palette tint).
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from urbiq import atlas, design  # noqa: E402

W, ROW, GAP, HEAD = 1024, 256, 24, 40       # half size: a band row 2048 x 512 -> 1024 x 256


def refs(a: dict) -> list[str]:
    """Every band and @tile an archetype names, in family order, once each."""
    out = []
    for f in a["families"]:
        for key in design.LISTS:
            for r in f.get(key) or ():
                if r not in out:
                    out.append(r)
    return out


def strip(textures: Path, ref: str) -> Image.Image:
    if ref.startswith("@"):
        with Image.open(textures / f"{ref[1:]}.color.png") as im:
            tile = im.convert("RGB")
        row = Image.new("RGB", (W, ROW))
        t = tile.resize((ROW, ROW))
        for x in range(0, W, ROW):
            row.paste(t, (x, 0))
        return row
    b = atlas.band(ref)
    with Image.open(textures / f"{b.material}.color.png") as im:
        sheet = im.convert("RGB")
    h = sheet.height // atlas.SLOTS
    return sheet.crop((0, b.slot * h, sheet.width, (b.slot + 1) * h)).resize((W, ROW), Image.LANCZOS)


def column(textures: Path, a: dict, title: str, font) -> Image.Image:
    rs = refs(a)
    sw = 40
    img = Image.new("RGB", (W, HEAD + len(rs) * (ROW + GAP + 6) + sw + 30), (32, 32, 32))
    d = ImageDraw.Draw(img)
    d.text((8, 8), title, fill=(240, 240, 240), font=font)
    y = HEAD
    for r in rs:
        d.text((6, y), r, fill=(200, 200, 200), font=font)
        img.paste(strip(textures, r), (0, y + GAP))
        y += ROW + GAP + 6
    pal = []
    for f in a["families"]:
        for c in f.get("palette") or ():
            if c not in pal:
                pal.append(c)
    for c in a["palette"]:
        if c not in pal:
            pal.append(c)
    d.text((6, y), "palette", fill=(200, 200, 200), font=font)
    for i, c in enumerate(pal[:24]):
        x = 80 + i * (sw + 4)
        d.rectangle((x, y, x + sw, y + sw), fill=tuple(int(255 * v) for v in c))
    return img


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--textures", default=str(ROOT / "out" / "textures"))
    ap.add_argument("--out", default=str(ROOT / "docs" / "progress" / "26-ab-textures"))
    a = ap.parse_args()
    textures, out = Path(a.textures), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    try:
        font = ImageFont.truetype("arial.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    cur, v1 = design.archetypes(), design.archetypes_v1()
    for name in sorted(v1):
        left = column(textures, cur[name], f"{name}: now (main)", font)
        right = column(textures, v1[name], f"{name}: v1, before the photo passes (BNE_URBIQ_TEX=v1)", font)
        img = Image.new("RGB", (2 * W + GAP, max(left.height, right.height)), (32, 32, 32))
        img.paste(left, (0, 0))
        img.paste(right, (W + GAP, 0))
        path = out / f"{name}.jpg"
        img.save(path, quality=86)
        print(path, img.size)


if __name__ == "__main__":
    main()
