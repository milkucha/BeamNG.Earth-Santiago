"""The landmarks_b renders beside the references they were modelled from, and a contact sheet of the renders alone.

  compare_<key>.jpg  renders (left) and reference photos (right) at one height, in MAIN out/landmarks_b/ only
                     (the photos are look-only references: they never leave out/)
  contact.jpg        every landmark's front and 3/4 renders, for docs/progress/16-landmarks-b/

  python tools/render/lm_b_compare.py
"""
import os
from pathlib import Path

from PIL import Image, ImageDraw

MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
OUT = MAIN / "out" / "landmarks_b"
REN = OUT / "renders"
REF = MAIN / "data" / "landmark_refs"
H = 420
SETS = {
    "palacio_cousino": ("01_palacio_cousino", ["Fachada_Museo_Palacio_Cousi_o_-_A7400591.jpg",
                                               "Palacio_Cousino_20171129_fRF01.jpg"]),
    "estacion_mapocho": ("03_estacion_mapocho", ["Centro_cultural_Estaci_n_Mapocho_04.JPG",
                                                 "Centro_cultural_Estaci_n_Mapocho_01.JPG"]),
    "mercado_central": ("04_mercado_central", ["Frontis_del_Mercado_Central_de_Santiago.jpg",
                                               "Chile-02622_-_Mercado_Central__49039330386_.jpg"]),
    "merced": ("10_basilica_merced", ["Basilica_de_la_Merced_-fRF_01.jpg",
                                      "Basilica_de_La_Merced_-_Santiago_-_panoramio.jpg"]),
    "santo_domingo": ("11_santo_domingo", ["Fachada_principal_de_la_Iglesia_de_Santo_Domingo.JPG"]),
    "salvador": ("13_basilica_salvador", ["Bas_lica_del_Salvador__Santiago_20230519.jpg",
                                          "Frontis_Bas_lica_del_Salvador.JPG"]),
    "sacramentinos": ("14_sacramentinos", ["Basilica_de_Los_Sacramentinos_02.JPG",
                                           "Basilica_de_Los_Sacramentinos_01.JPG"]),
    "palacio_pereira": ("17_palacio_pereira", ["mly_1316859239673144.jpg",
                                               "Palacio_Pereira_-_maqueta_edificio__11_.jpg"]),
    "gratitud_nacional": ("19_gratitud_nacional", ["Iglesia_de_la_Gratitud_Nacional__Santiago_20231014.jpg",
                                                   "Gratitud_Nacional_Proyecto_Original__cropped_.jpg"]),
    "san_borja": ("20_san_francisco_borja", ["Carabineros_Iglesia_San_Francisco_de_Borja_f02.jpg"]),
}
VIEWS = ("front", "34")


def tile(path, h=H):
    im = Image.open(path).convert("RGB")
    return im.resize((max(1, round(im.width * h / im.height)), h))


def row(ims, h=H, gap=8):
    W = sum(i.width for i in ims) + gap * (len(ims) - 1)
    out = Image.new("RGB", (W, h), (255, 255, 255))
    x = 0
    for i in ims:
        out.paste(i, (x, 0))
        x += i.width + gap
    return out


def main():
    for key, (d, refs) in SETS.items():
        ims = [tile(REN / f"{key}_{v}.png") for v in VIEWS if (REN / f"{key}_{v}.png").exists()]
        ims += [tile(REF / d / r) for r in refs if (REF / d / r).exists()]
        if ims:
            out = row(ims)
            if out.width > 3600:
                out = out.resize((3600, round(H * 3600 / out.width)))
            out.save(OUT / f"compare_{key}.jpg", quality=85)
            print("compare", key, out.size)
    rows = []
    for key in SETS:
        ims = [tile(REN / f"{key}_{v}.png", 300) for v in VIEWS + ("aerial",) if (REN / f"{key}_{v}.png").exists()]
        if ims:
            r = row(ims, 300)
            ImageDraw.Draw(r).text((8, 6), key, fill=(255, 255, 255))
            rows.append(r)
    W = max(r.width for r in rows)
    sheet = Image.new("RGB", (W, sum(r.height + 8 for r in rows)), (255, 255, 255))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 8
    sheet.save(OUT / "contact.jpg", quality=85)
    print("contact", sheet.size)


if __name__ == "__main__":
    main()
