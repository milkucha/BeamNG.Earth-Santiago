"""contact.jpg of the landmarks_d renders (street, aerial and far lite view per group, renders only: no photos), into
MAIN/out/landmarks_d/ and docs/progress/19-landmarks-d/.

    python tools/render/lm_d_contact.py
"""
import os
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
REN = MAIN / "out" / "landmarks_d" / "renders"
H = 240
sys_path = ROOT / "tools" / "render"


def main():
    import sys
    sys.path.insert(0, str(sys_path))
    from lm_d_scene import GROUPS
    rows = []
    for g in GROUPS:
        ims = [Image.open(REN / f"{g}{v}.png").convert("RGB") for v in ("_street", "_aerial", "_lite_skyline")
               if (REN / f"{g}{v}.png").exists()]
        if not ims:
            continue
        ims = [i.resize((round(i.width * H / i.height), H)) for i in ims]
        W = sum(i.width for i in ims) + 6 * (len(ims) - 1) + 120
        row = Image.new("RGB", (W, H), (255, 255, 255))
        ImageDraw.Draw(row).text((6, H // 2), g, fill=(0, 0, 0))
        x = 120
        for i in ims:
            row.paste(i, (x, 0))
            x += i.width + 6
        rows.append(row)
    W = max(r.width for r in rows)
    sheet = Image.new("RGB", (W, sum(r.height for r in rows) + 6 * (len(rows) - 1)), (255, 255, 255))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 6
    for out in (MAIN / "out" / "landmarks_d" / "contact.jpg", ROOT / "docs" / "progress" / "19-landmarks-d" / "contact.jpg"):
        out.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(out, quality=82)
        print(out, sheet.size)


if __name__ == "__main__":
    main()
