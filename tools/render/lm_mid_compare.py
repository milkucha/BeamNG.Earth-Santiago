"""compare_<key>.jpg for the lm_mid landmarks: the renders (left) beside reference photos from similar angles
(right), all scaled to one height; MAIN out/lm_mid/renders/. Reference photos are for looking only: these sheets
stay in out/ (and docs/progress), never in a texture.

  python tools/render/lm_mid_compare.py
"""
import os
from pathlib import Path

from PIL import Image

MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
REN = MAIN / "out" / "lm_mid" / "renders"
REF = MAIN / "data" / "reference" / "landmarks"
H = 420
SETS = {
    "san_francisco": (["ne34", "tower", "west"],
                      ["Iglesia_de_San_Francisco,_Santiago_20230815_01.jpg", "Frontis_Iglesia_de_San_Francisco.JPG"]),
    "biblioteca": (["front", "aerial"], ["WLMCL_-_Biblioteca_Nacional_01.JPG", "WLMCL_-_Biblioteca_Nacional_03.JPG"]),
    "castillo_hidalgo": (["front", "aerial"], ["Cerro_Santa_Lucía_-_Castillo_Hidalgo.JPG",
                                               "Castillo_Hidalgo_en_el_Cerro_Santa_Lucía.jpg"]),
    "uc_casa_central": (["front", "aerial"], ["Casa_Central_UC,_Santiago_20230325.jpg", "PUC_von_oben.jpg"]),
    "gam": (["34w", "front"], ["Centro_Cultural_Gabriela_Mistral,_Santiago_20230422.jpg",
                               "2017_Santiago_de_Chile_-_Avenida_Libertador_Bernardo_O'Higgins_227_-_Centro_Gabriela_"
                               "Mistral_(GAM).jpg"]),
    "telefonica": (["front", "aerial"], ["Torre_Telefónica_Chile,_Providencia,_Santiago_20230311.jpg",
                                         "Torre_Telefónica_Chile_y_entorno.jpg"]),
    "divina_providencia": (["front", "aerial"], ["2017_Santiago_de_Chile_-_Avenida_Providencia_N°_1619_-_Iglesia_de_la_"
                                                 "Providencia.jpg", "Iglesia_de_la_Divina_Providencia_-_costado.jpg"]),
}


def tile(path):
    im = Image.open(path).convert("RGB")
    return im.resize((max(1, round(im.width * H / im.height)), H))


def main():
    for key, (views, refs) in SETS.items():
        ims = [tile(REN / f"{key}_{v}.png") for v in views if (REN / f"{key}_{v}.png").exists()]
        ims += [tile(REF / key / r) for r in refs if (REF / key / r).exists()]
        if not ims:
            continue
        gap = 8
        W = sum(i.width for i in ims) + gap * (len(ims) - 1)
        out = Image.new("RGB", (W, H), (255, 255, 255))
        x = 0
        for i in ims:
            out.paste(i, (x, 0))
            x += i.width + gap
        if out.width > 3600:
            out = out.resize((3600, round(H * 3600 / out.width)))
        out.save(REN / f"compare_{key}.jpg", quality=85)
        print("compare", key, out.size)


if __name__ == "__main__":
    main()
