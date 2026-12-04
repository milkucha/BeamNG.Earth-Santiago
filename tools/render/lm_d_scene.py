"""Scenes and renders of the task landmarks_d landmarks on their live-map outlines (packs/scl/tests/landmarks/lm_d_outlines.json:
BeamNG.Earth's map as served, simplified). Groups that stand together are drawn together. Two OBJ per group: full
(street and aerial views) and lite (a far view), textures from MAIN/out/textures (render.py's own folder otherwise).

    python tools/render/lm_d_scene.py [--only monumental,bahai] [--render] [--samples 24]

--render runs Blender headless per scene; run the whole command through tools/heavy.py.
"""
import os
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from urbiq import landmarks, mesh  # noqa: E402
from urbiq.model import Building  # noqa: E402

MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
FIX = ROOT / "packs" / "scl" / "tests" / "landmarks" / "lm_d_outlines.json"
OUT = MAIN / "out" / "landmarks_d" / "scenes"
RENDERS = MAIN / "out" / "landmarks_d" / "renders"
TEXTURES = MAIN / "out" / "textures"
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
GROUND = ("scl_ground", (0.42, 0.45, 0.33))
SKIRT = 1.5
GROUPS = {
    "cementerio": ["cementerio_portal", "cementerio_hemiciclo_o", "cementerio_hemiciclo_e"],
    "vega": ["vega", "vega_central"],
    "hipodromo": ["hipodromo_tribuna", "hipodromo_tribuna_2"],
    "chascona": ["chascona", "chascona_alta"],
    "funicular": ["funicular_pionono"],
    "mnhn": ["mnhn", "mnhn_patio_e", "mnhn_patio_w", "mnhn_patio_s"],
    "memoria": ["museo_memoria"],
    "lourdes": ["lourdes"],
    "eao": ["eao"],
    "nacional": ["estadio_nacional"],
    "monumental": ["monumental", "monumental_cancha", "monumental_cordillera", "monumental_oceano", "monumental_arica",
                   "monumental_lautaro", "monumental_magallanes", "monumental_tucapel", "monumental_galvarino",
                   "monumental_rapanui", "monumental_caupolican", "monumental_foso"],
    "votivo": ["votivo"],
    "bahai": ["bahai"],
    "arena": ["santander_arena"],
    "cpdv": ["cpdv", "cpdv_gimnasio"],
}
# (street view: metres in front of the first key's facade, sideways along it, eye height, lens)
STREET = {"cementerio": (75.0, 0.0, 1.7, 20), "vega": (30.0, -40.0, 1.7, 20), "hipodromo": (90.0, 30.0, 1.7, 20),
          "chascona": (14.0, -12.0, 1.7, 20), "funicular": (22.0, -6.0, 1.7, 20), "mnhn": (70.0, 15.0, 1.7, 20),
          "memoria": (45.0, -20.0, 1.7, 20), "lourdes": (60.0, -12.0, 1.7, 22), "eao": (45.0, 25.0, 1.7, 20),
          "nacional": (120.0, 40.0, 1.7, 20), "monumental": (60.0, -80.0, 1.7, 20), "votivo": (120.0, 25.0, 1.7, 22),
          "bahai": (45.0, 0.0, 1.7, 22), "arena": (90.0, 30.0, 1.7, 20), "cpdv": (40.0, -30.0, 1.7, 20)}


def rings():
    fx = json.loads(FIX.read_text(encoding="utf-8"))["keys"]
    return {k: np.asarray([[lo, la] for la, lo in v["outline"]], float) for k, v in fx.items()}


def build(group, R):
    keys = GROUPS[group]
    ll0 = R[keys[0]]
    lat0, lon0 = ll0[:, 1].mean(), ll0[:, 0].mean()
    kx = 111320.0 * math.cos(math.radians(lat0))

    def xy(ll):
        return np.column_stack([(ll[:, 0] - lon0) * kx, (ll[:, 1] - lat0) * 111320.0])
    placed = []
    for k in keys:
        ring = xy(R[k])
        placed.append((k, ring, landmarks.design(k, Building(ring=ring, lat=lat0, lon=lon0, seed=0.5))))
    k0, r0, d0 = placed[0]
    _, fr = landmarks.prepared(k0, r0, d0)
    allp = np.vstack([r for _, r, _ in placed])
    c = allp.mean(0)
    size = float(np.ptp(allp, 0).max())
    h = max(landmarks.height(k) for k in keys)
    fwd, side, eye, lens = STREET[group]
    sc = fr.anchor("facade")
    st = fr.xy(sc + side, -fwd)
    tgt = fr.xy(sc, fr.D / 2)
    street = {"loc": [st[0], st[1], eye], "target": [tgt[0], tgt[1], min(h * 0.4, 30.0)], "lens": lens}
    D = max(size * 1.3 + 40.0, h * 1.6)
    a = fr.xy(sc - D * 0.55, -D * 0.8)
    aerial = {"loc": [a[0], a[1], max(D * 0.55, h * 0.7)], "target": [c[0], c[1], h * 0.35], "lens": 28}
    far = fr.xy(sc, -max(600.0, 8 * h))
    skyline = {"loc": [far[0], far[1], 1.7], "target": [c[0], c[1], h * 0.45],
               "lens": round(min(200.0, max(30.0, 0.5 * max(600.0, 8 * h) / max(h, size * 0.5, 15.0) * 24.0)), 1)}
    OUT.mkdir(parents=True, exist_ok=True)
    objs = []
    for lod, views in (("full", {"street": street, "aerial": aerial}), ("lite", {"skyline": skyline})):
        sink = mesh.RecordingSink()
        for k, ring, d in placed:
            landmarks.draw(sink, ring, d, 0.0, -SKIRT, lod)
        g = 900.0
        sink.quad((-g, -g, -0.02), (g, -g, -0.02), (g, g, -0.02), (-g, g, -0.02), (0, 0), (1, 0), (1, 1), (0, 1),
                  GROUND)
        stem = group if lod == "full" else f"{group}_lite"
        obj = mesh.write_obj(sink, OUT / f"{stem}.obj", texture_dir=TEXTURES)
        (OUT / f"{stem}.json").write_text(json.dumps({"cameras": views, "ground_z": 0.0, "lod": lod}, indent=1),
                                          encoding="utf-8")
        objs.append(obj)
        print(f"{stem}: {sink.tri_count} triangles")
    return objs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--samples", type=int, default=24)
    a = ap.parse_args()
    R = rings()
    groups = a.only.split(",") if a.only else list(GROUPS)
    objs = [o for g in groups for o in build(g, R)]
    if a.render:
        RENDERS.mkdir(parents=True, exist_ok=True)
        for obj in objs:
            r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "tools" / "render" / "render.py"),
                                "--", str(obj), "--out", str(RENDERS), "--samples", str(a.samples)],
                               capture_output=True, text=True)
            print(obj.name, "ok" if r.returncode == 0 else r.stderr[-800:])


if __name__ == "__main__":
    main()
