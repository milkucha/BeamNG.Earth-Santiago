"""The civic landmarks (lm_civic) on their live map outlines, rendered like the western ones (tools/render/
lm_west_scene.py, whose scene builder and Blender call this reuses) into MAIN/out/landmarks_a/:

  .venv\\Scripts\\python.exe tools\\render\\lm_civic_scene.py bolsa [ariztia ...] [--render] [--samples 16]
  .venv\\Scripts\\python.exe tools\\render\\lm_civic_scene.py --compare      side-by-side sheets with a reference photo

Outlines: MAIN/out/landmarks_a/rings_extra.json (tools/landmark_live.py KEY ... --rings <that file>). Textures:
MAIN/out/landmarks_a/textures (the lm_civic sheets), then MAIN/out/textures. Reference photos are only looked at:
the compare sheets go to MAIN/out/landmarks_a/renders/, never into the repo or a texture."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lm_west_scene as lw  # noqa: E402

lw.OUT = lw.MAIN / "out" / "landmarks_a"
REFS = lw.MAIN / "data" / "landmark_refs"
# key: (view, eye (s, d, z), target (s, d, z), lens) in its front frame; the rest default (lm_west_scene)
lw.CAMS.update({
    "bolsa": {"street": ((-6.0, -60.0, 1.6), (0.0, 10.0, 14.0), 24),
              "aerial": ((-90.0, -80.0, 70.0), (0.0, 35.0, 8.0), 30)},
    "ariztia": {"street": ((-4.0, -55.0, 1.6), (0.0, 8.0, 24.0), 20),
                "aerial": ((-80.0, -90.0, 80.0), (0.0, 12.0, 20.0), 30)},
    "san_agustin": {"street": ((-30.0, -40.0, 1.6), (0.0, 8.0, 12.0), 22),
                    "aerial": ((-90.0, -70.0, 70.0), (0.0, 30.0, 6.0), 30)},
    "ex_congreso": {"street": ((-4.0, -60.0, 1.6), (0.0, 0.0, 11.0), 24),
                    "aerial": ((-120.0, -110.0, 90.0), (0.0, 40.0, 5.0), 30)},
    "museo_historico": {"street": ((-12.0, -55.0, 1.6), (0.0, 0.0, 13.0), 24),
                        "aerial": ((-80.0, -70.0, 60.0), (0.0, 20.0, 6.0), 30)},
    "correo_central": {"street": ((0.0, -45.0, 1.6), (0.0, 0.0, 9.0), 24),
                       "aerial": ((-70.0, -70.0, 55.0), (0.0, 25.0, 5.0), 30)},
})
COMPARE = {
    "bellas_artes": "n02_bellas_artes/Museo_Nacional_de_Bellas_Artes__Santiago_de_Chile..jpg",
    "correo_central": "n05_correo_central/Correo_Central__Santiago_20231208.jpg",
    "museo_historico": "n06_museo_historico/Museo_Histórico_Nacional__Santiago_de_Chile.JPG",
    "municipalidad": "n07_municipalidad/Edificio_de_la_Municipalidad_de_Santiago_20220619_01.jpg",
    "ex_congreso": "n08_ex_congreso/2017_Santiago_de_Chile_-_Ministerio_de_Relaciones_Exteriores_-_Ex_Congreso_Nacional.jpg",
    "teatro_municipal": "n09_teatro_municipal/Teatro_Municipal__Santiago_20230521_01.jpg",
    "san_agustin": "n12_san_agustin/Iglesia_de_San_Agust_n__Santiago_20260128.jpg",
    "bolsa": "n15_bolsa/Edificio_de_la_Bolsa_de_Comercio__Santiago_20220625.jpg",
    "palacio_errazuriz": "n16_palacio_errazuriz/Palacio_Err_zuriz.JPG",
    "ariztia": "n18_ariztia/Edificio_Arizt_a__Santiago_20230816.jpg",
}


def compare(keys, h=480):
    from PIL import Image
    out = []
    for k in keys:
        ren = lw.OUT / "renders" / f"{k}_street.png"
        if not ren.exists():
            continue
        a = Image.open(ren).convert("RGB")
        b = Image.open(REFS / COMPARE[k]).convert("RGB")
        a = a.resize((int(a.width * h / a.height), h))
        b = b.resize((int(b.width * h / b.height), h))
        s = Image.new("RGB", (a.width + b.width + 8, h), (30, 30, 30))
        s.paste(a, (0, 0))
        s.paste(b, (a.width + 8, 0))
        p = lw.OUT / "renders" / f"compare_{k}.jpg"
        s.save(p, quality=88)
        out.append(p)
        print(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--lod", default="full")
    ap.add_argument("--samples", default="16")
    ap.add_argument("--res", default="1280x720")
    ap.add_argument("--compare", action="store_true")
    a = ap.parse_args()
    for n in a.names:
        obj = lw.build(n, [n], a.lod)
        if a.render:
            lw.render(obj, a.samples, a.res)
    if a.compare:
        compare(a.names or list(COMPARE))


if __name__ == "__main__":
    main()
