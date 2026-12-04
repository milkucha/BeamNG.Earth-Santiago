"""Side-by-side sheets of the lm_west renders next to reference photos (for looking only; written to
MAIN/out/lm_west/renders/compare_<key>.jpg, never into the repo or a texture):

  .venv\\Scripts\\python.exe tools\\render\\lm_west_compare.py"""
import os
from pathlib import Path

from PIL import Image, ImageDraw

MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
REN = MAIN / "out" / "lm_west" / "renders"
REF = MAIN / "data" / "reference" / "landmarks"
H = 420
# key: ([renders], [reference photos of similar angles])
SETS = {
    "estacion_central": (["estacion_central_street", "estacion_central_street_l", "estacion_central_detail"],
                         ["c04", "c02", "c06"]),
    "moneda": (["moneda_north", "moneda_south", "moneda_north_34"], ["c01", "c04", "c05"]),
    "entel": (["entel_street", "entel_head"], ["c05", "c02"]),
    "planetario": (["planetario_street", "planetario_aerial"], ["c05", "c04"]),
    "club_union": (["club_union_street", "club_union_aerial"], ["c04", "c01"]),
    "uchile": (["uchile_street", "uchile_aerial"], ["c01", "c04"]),
    "tribunales": (["tribunales_street", "tribunales_aerial"], ["c05", "c03"]),
    "catedral": (["catedral_street", "catedral_aerial"], ["c05", "c02", "c03"]),
}


def fit(p):
    im = Image.open(p).convert("RGB")
    return im.resize((round(im.width * H / im.height), H))


def row(paths, label):
    ims = [fit(p) for p in paths if p.exists()]
    W = sum(i.width for i in ims)
    out = Image.new("RGB", (max(W, 1), H + 22), "black")
    x = 0
    for i in ims:
        out.paste(i, (x, 22))
        x += i.width
    ImageDraw.Draw(out).text((6, 5), label, fill=(255, 255, 0))
    return out


def main():
    for key, (rens, refs) in SETS.items():
        a = row([REN / f"{r}.png" for r in rens], f"{key}: model (lm_west textures)")
        b = row([REF / key / f"{r}.jpg" for r in refs], "reference photos (Wikimedia Commons, see index.json)")
        W = max(a.width, b.width)
        sheet = Image.new("RGB", (W, a.height + b.height), "black")
        sheet.paste(a, (0, 0))
        sheet.paste(b, (0, a.height))
        if W > 2400:
            sheet = sheet.resize((2400, round(sheet.height * 2400 / W)))
        sheet.save(REN / f"compare_{key}.jpg", quality=85)
        print("compare", key, sheet.size)


if __name__ == "__main__":
    main()
