"""Side-by-side A/B comparison images from in-game screenshots.

Reads <AB>/<setup>_<pose>.png, writes <AB>/compare/<pose>.jpg and compare/index.jpg.
Rerunnable; uses whichever setups exist.  Usage: python tools/ab_compare.py [ab_dir]
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

AB = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Desktop" / "AB"
OUT = AB / "compare"
ORDER = ["stock", "simple", "complex"]     # the release tiers (tools/play.py SETUPS)
LABELS = {
    "stock": "stock BeamNG.Earth",
    "simple": "simple tier",
    "complex": "complex tier: photo facades, Santiago models",
}
W = 960
BAR = 36
TITLE = 56
GAP = 8
BG = (24, 24, 24)


def font(size: int):
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def scan() -> dict[str, dict[str, Path]]:
    poses: dict[str, dict[str, Path]] = {}
    for p in AB.glob("*.png"):
        for s in ORDER:
            if p.stem.startswith(s + "_"):
                poses.setdefault(p.stem[len(s) + 1:], {})[s] = p
                break
    return poses


def compose(pose: str, files: dict[str, Path]) -> Image.Image:
    setups = [s for s in ORDER if s in files]
    cols = len(setups) if len(setups) <= 3 else (len(setups) + 1) // 2
    rows = -(-len(setups) // cols)
    ims = {}
    for s in setups:
        im = Image.open(files[s]).convert("RGB")
        ims[s] = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
    h = max(i.height for i in ims.values())
    cw, ch = W, BAR + h
    canvas = Image.new("RGB", (cols * cw + (cols + 1) * GAP, TITLE + rows * (ch + GAP) + GAP), BG)
    d = ImageDraw.Draw(canvas)
    d.text((GAP + 4, TITLE // 2), pose, fill=(255, 255, 255), font=font(28), anchor="lm")
    f = font(20)
    for n, s in enumerate(setups):
        x = GAP + (n % cols) * (cw + GAP)
        y = TITLE + (n // cols) * (ch + GAP)
        d.rectangle([x, y, x + cw, y + BAR], fill=(52, 52, 52))
        d.text((x + 10, y + BAR // 2), f"{s} - {LABELS[s]}" if LABELS[s] != s else s,
               fill=(255, 255, 255), font=f, anchor="lm")
        canvas.paste(ims[s], (x, y + BAR))
    return canvas


def index(poses: dict[str, dict[str, Path]]) -> Image.Image | None:
    pair = [s for s in ("stock", "complex") if any(s in f for f in poses.values())]
    if not pair:
        return None
    tw = 320
    th = round(tw * 9 / 16)
    names = sorted(poses)
    f = font(14)
    rowh = th + 20
    img = Image.new("RGB", (GAP + len(pair) * (tw + GAP), 30 + len(names) * (rowh + GAP)), BG)
    d = ImageDraw.Draw(img)
    for c, s in enumerate(pair):
        d.text((GAP + c * (tw + GAP) + 4, 15), LABELS[s], fill=(255, 255, 255), font=font(16), anchor="lm")
    for r, n in enumerate(names):
        y = 30 + r * (rowh + GAP)
        d.text((GAP + 2, y + 9), n, fill=(200, 200, 200), font=f, anchor="lm")
        for c, s in enumerate(pair):
            p = poses[n].get(s)
            if p:
                t = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
                img.paste(t, (GAP + c * (tw + GAP), y + 18))
    return img


def main() -> None:
    poses = scan()
    OUT.mkdir(exist_ok=True)
    present = sorted({s for f in poses.values() for s in f}, key=ORDER.index)
    print("setups:", present)
    for pose in sorted(poses):
        files = poses[pose]
        missing = [s for s in present if s not in files]
        if missing:
            print(f"MISSING {pose}: {missing}")
        compose(pose, files).save(OUT / f"{pose}.jpg", quality=88)
        print("wrote", OUT / f"{pose}.jpg")
    idx = index(poses)
    if idx:
        idx.save(OUT / "index.jpg", quality=85)
        print("wrote", OUT / "index.jpg")


if __name__ == "__main__":
    main()
