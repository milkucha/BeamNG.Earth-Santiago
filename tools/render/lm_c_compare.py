"""compare_<group>.jpg for the landmarks_c groups: the renders (street, aerial, far lite) beside a reference photo,
all scaled to one height, and contact.jpg of them all (MAIN/out/landmarks_c/). Reference photos are for looking
only: these sheets stay in out/ and docs/progress, never in a texture.

    python tools/render/lm_c_compare.py
"""
import os
from pathlib import Path

from PIL import Image, ImageDraw

MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
REN = MAIN / "out" / "landmarks_c" / "renders"
OUT = MAIN / "out" / "landmarks_c"
REF = MAIN / "data" / "landmark_refs"
H = 360
SETS = {
    "neptuno": "21_santa_lucia_neptuno/Cerro_Santa_Luc_a__9488519903_.jpg",
    "fuente_alemana": "22_fuente_alemana/Parque_Forestal__Fuente_Alemana_01.jpg",
    "tajamar": "24_torres_tajamar/Torres_de_Tajamar__Providencia__Santiago_20230311_01.jpg",
    "torre_santa_maria": "25_torre_santa_maria/Torre_Santa_Mar_a__Providencia__Santiago_20230311.jpg",
    "consorcio": "26_consorcio/Edificio_Consorcio_Santiago_f04_-Enrique_Browne___Borja_Huidobro.jpg",
    "cepal": "27_cepal/Edificio_CEPAL.jpg",
    "claro_arena": "28_san_carlos/Vista_A_rea_del_Claro_Arena__San_Carlos_de_Apoquindo_.jpg",
    "hipico": "29_club_hipico/CL-SDC-Pferderennbahn.jpg",
    "teatro_oriente": "44_teatro_oriente/Teatro_Oriente__Providencia__Santiago_20210808.jpg",
}


def scaled(p):
    im = Image.open(p).convert("RGB")
    return im.resize((max(1, round(im.width * H / im.height)), H))


def main():
    rows = []
    for g, ref in SETS.items():
        ims = [scaled(REN / f"{g}{v}.png") for v in ("_street", "_aerial", "_lite_skyline")
               if (REN / f"{g}{v}.png").exists()]
        ims.append(scaled(REF / ref))
        W = sum(i.width for i in ims) + 8 * (len(ims) - 1)
        row = Image.new("RGB", (W, H + 22), (30, 30, 30))
        x = 0
        for i, lab in zip(ims, ["street (full)", "aerial (full)", "far (lite)", "reference (look only)"][-len(ims):]
                          if len(ims) == 4 else ["street (full)", "aerial (full)", "reference (look only)"]):
            row.paste(i, (x, 22))
            ImageDraw.Draw(row).text((x + 4, 5), f"{g}: {lab}", fill=(240, 240, 200))
            x += i.width + 8
        row.save(OUT / f"compare_{g}.jpg", quality=86)
        rows.append(row)
    W = max(r.width for r in rows)
    sheet = Image.new("RGB", (W, sum(r.height for r in rows)), (30, 30, 30))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    sheet.save(OUT / "contact.jpg", quality=84)
    print("wrote", OUT / "contact.jpg", sheet.size)
    # the renders alone (for docs/progress: no reference photos in the repo), two groups a row
    tiles = []
    for g in SETS:
        ims = [scaled(REN / f"{g}{v}.png").resize((427, 240)) for v in ("_street", "_aerial")
               if (REN / f"{g}{v}.png").exists()]
        t = Image.new("RGB", (427 * 2 + 8, 262), (30, 30, 30))
        for i, im in enumerate(ims):
            t.paste(im, (i * 435, 22))
        ImageDraw.Draw(t).text((4, 5), f"{g}: street, aerial (full lod)", fill=(240, 240, 200))
        tiles.append(t)
    rows_n = (len(tiles) + 1) // 2
    out = Image.new("RGB", (tiles[0].width * 2 + 12, rows_n * tiles[0].height), (30, 30, 30))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % 2) * (t.width + 12), (i // 2) * t.height))
    out.save(OUT / "contact_renders.jpg", quality=84)
    print("wrote", OUT / "contact_renders.jpg", out.size)


if __name__ == "__main__":
    main()
