"""Placeholder textures (clearly marked) for previews while the real ones (out/textures) are not drawn yet.

Band sheets: each slot a pale colour, bay edges as dark lines, one window per bay with its sill (so a cut,
mirrored or upside-down window shows), the band's name and bay number upright. Tiles: one repeat with its grid,
the direction a roof's ribs run (down the slope = along v). Run with the project's Python (PIL)."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from urbiq import atlas  # noqa: E402

OUT = ROOT / "out" / "textures_placeholder"
SLOT_TINTS = [(250, 246, 236), (236, 244, 250), (246, 236, 246), (238, 250, 238), (250, 240, 228),
              (236, 238, 250), (250, 250, 230), (240, 240, 240)]


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def band_sheet(material: str, sheet: dict, w=1024, h=2048) -> Image.Image:
    im = Image.new("RGB", (w, h), (120, 120, 120))
    dr = ImageDraw.Draw(im)
    slot_h = h // atlas.SLOTS
    f = _font(22)
    names = list(sheet.get("bands", {}))
    for slot in range(atlas.SLOTS):
        y0 = slot * slot_h
        if slot >= len(names):
            dr.rectangle([0, y0, w, y0 + slot_h - 1], fill=(90, 90, 90))
            dr.text((10, y0 + 10), "empty slot", fill=(200, 200, 200), font=f)
            continue
        b = atlas.band(names[slot])
        dr.rectangle([0, y0, w, y0 + slot_h - 1], fill=SLOT_TINTS[slot])
        bay = w / b.bays
        for k in range(b.bays):
            x0 = k * bay
            # window: upper part of the floor, sill under it (a darker band), a red corner mark top-left
            wx0, wx1 = x0 + bay * 0.28, x0 + bay * 0.72
            wy0, wy1 = y0 + slot_h * 0.18, y0 + slot_h * 0.70
            dr.rectangle([wx0, wy0, wx1, wy1], fill=(70, 95, 120))
            dr.rectangle([wx0 - 6, wy1, wx1 + 6, wy1 + 8], fill=(120, 90, 60))
            dr.polygon([(wx0, wy0), (wx0 + 24, wy0), (wx0, wy0 + 24)], fill=(200, 30, 30))
            dr.line([(x0, y0), (x0, y0 + slot_h)], fill=(40, 40, 40), width=4)
            dr.text((x0 + 8, y0 + slot_h * 0.75), f"{b.name} {k + 1}/{b.bays}", fill=(20, 20, 20), font=f)
        dr.rectangle([0, y0 + slot_h - 10, w, y0 + slot_h - 1], fill=(150, 140, 130))      # plinth / floor line
        dr.text((8, y0 + 4), "PLACEHOLDER", fill=(200, 30, 30), font=f)
    return im


def tile(material: str, sheet: dict, px=512) -> Image.Image:
    im = Image.new("RGB", (px, px), (238, 238, 238))
    dr = ImageDraw.Draw(im)
    f = _font(20)
    mu, mv = sheet["m"]
    if material == "bne_urbiq_scl_glass":
        im.paste((150, 170, 185), (0, 0, px, px))
        n = max(1, round(mu / 1.5))
        for k in range(n + 1):
            dr.line([(k * px / n, 0), (k * px / n, px)], fill=(220, 220, 225), width=6)
        dr.rectangle([0, px - px * 0.18, px, px], fill=(60, 66, 72))               # spandrel at the floor line
    elif "roof" in material and material != "bne_urbiq_scl_roof_flat":
        for k in range(8):                       # ribs / tile rows running along v (down the slope)
            x = (k + 0.5) * px / 8
            dr.rectangle([x - 10, 0, x + 10, px], fill=(200, 200, 200))
        dr.polygon([(px / 2, 30), (px / 2 - 25, 80), (px / 2 + 25, 80)], fill=(200, 30, 30))   # v up = up the slope
    elif material == "bne_urbiq_scl_trim":
        for k in range(6):
            dr.rectangle([0, k * px / 6, px, k * px / 6 + 14], fill=(170, 170, 170))
    else:
        for k in range(5):
            dr.line([(0, k * px / 4), (px, k * px / 4)], fill=(205, 205, 205), width=3)
            dr.line([(k * px / 4, 0), (k * px / 4, px)], fill=(205, 205, 205), width=3)
    dr.rectangle([0, 0, px - 1, px - 1], outline=(200, 30, 30), width=4)
    dr.text((12, 12), f"PLACEHOLDER {material}", fill=(200, 30, 30), font=f)
    dr.text((12, 40), f"{mu} x {mv} m", fill=(60, 60, 60), font=f)
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for mat, sheet in atlas.sheets().items():
        im = band_sheet(mat, sheet) if sheet["kind"] == "bands" else tile(mat, sheet)
        im.save(OUT / f"{mat}.color.png")
    print(f"placeholders -> {OUT}")


if __name__ == "__main__":
    main()
