"""Scenes, renders and the contact sheet of the task malls' landmarks on their live-map outlines
(packs/scl/tests/landmarks/ml_outlines.json: BeamNG.Earth's map as served, simplified). A mall and its car park are drawn
together. Full lod only, a street and an aerial camera per mall; textures from --textures (the two bne_urbiq_scl_lm_ml sheets
and the tiles the malls use must be there).

    python tools/render/ml_scene.py [--only florida,egana] [--render] [--samples 16] [--contact]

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
FIX = ROOT / "packs" / "scl" / "tests" / "landmarks" / "ml_outlines.json"
OUT = MAIN / "out" / "malls" / "scenes"
RENDERS = MAIN / "out" / "malls" / "renders"
TEXTURES = MAIN / "out" / "malls" / "tex"
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
GROUND = ("scl_ground", (0.42, 0.45, 0.33))
SKIRT = 1.5
GROUPS = {
    "parque_arauco": ["parque_arauco", "parque_arauco_oriente", "parque_arauco_parking"],
    "alto_las_condes": ["alto_las_condes"],
    "apumanque": ["apumanque"],
    "los_dominicos": ["plaza_los_dominicos"],
    "egana": ["plaza_egana"],
    "florida": ["florida_center"],
    "vespucio": ["plaza_vespucio"],
    "tobalaba": ["plaza_tobalaba"],
    "quilin": ["paseo_quilin"],
    "alameda": ["plaza_alameda"],
    "arauco_estacion": ["arauco_estacion", "arauco_estacion_paseo"],
    "centro": ["mall_del_centro"],
    "la_reina": ["portal_la_reina", "portal_la_reina_parking"],
}
STREET_M = 70.0             # the street camera stands this far in front of the main atrium


def rings():
    fx = json.loads(FIX.read_text(encoding="utf-8"))["keys"]
    return {k: np.asarray([[lo, la] for la, lo in v["outline"]], float) for k, v in fx.items()}


def _atrium_s(key):
    for p in landmarks.entry(key)["parts"]:
        if p["type"] == "stage":
            return float(p.get("s", 0.0)), float(p.get("d", 0.0)) - float(p.get("dep", p["w"])) / 2
    return 0.0, 0.0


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
    s_at, d_at = _atrium_s(k0)
    sc = fr.anchor("facade") + s_at
    st = fr.xy(sc - 25.0, d_at - STREET_M)
    tgt = fr.xy(sc, d_at + 10.0)
    street = {"loc": [st[0], st[1], 1.7], "target": [tgt[0], tgt[1], h * 0.45], "lens": 20}
    D = max(size * 0.9 + 40.0, h * 1.6)
    a = fr.xy(sc - D * 0.5, -D * 0.75)
    aerial = {"loc": [a[0], a[1], D * 0.5], "target": [c[0], c[1], h * 0.3], "lens": 28}
    OUT.mkdir(parents=True, exist_ok=True)
    sink = mesh.RecordingSink()
    for k, ring, d in placed:
        landmarks.draw(sink, ring, d, 0.0, -SKIRT, "full")
    g = 900.0
    sink.quad((-g, -g, -0.02), (g, -g, -0.02), (g, g, -0.02), (-g, g, -0.02), (0, 0), (1, 0), (1, 1), (0, 1), GROUND)
    obj = mesh.write_obj(sink, OUT / f"{group}.obj", texture_dir=TEXTURES)
    (OUT / f"{group}.json").write_text(json.dumps({"cameras": {"street": street, "aerial": aerial}, "ground_z": 0.0,
                                                   "lod": "full"}, indent=1), encoding="utf-8")
    print(f"{group}: {sink.tri_count} triangles")
    return obj


def contact():
    from PIL import Image, ImageDraw
    H = 240
    rows = []
    for g in GROUPS:
        ims = [Image.open(RENDERS / f"{g}{v}.png").convert("RGB") for v in ("_street", "_aerial")
               if (RENDERS / f"{g}{v}.png").exists()]
        if not ims:
            continue
        ims = [i.resize((round(i.width * H / i.height), H)) for i in ims]
        row = Image.new("RGB", (sum(i.width for i in ims) + 6 * (len(ims) - 1) + 120, H), (255, 255, 255))
        ImageDraw.Draw(row).text((6, H // 2), g, fill=(0, 0, 0))
        x = 120
        for i in ims:
            row.paste(i, (x, 0))
            x += i.width + 6
        rows.append(row)
    # two columns of rows
    half = (len(rows) + 1) // 2
    cols = [rows[:half], rows[half:]]
    cw = [max(r.width for r in col) for col in cols if col]
    sheet = Image.new("RGB", (sum(cw) + 12, half * (H + 6)), (255, 255, 255))
    x = 0
    for col, w in zip(cols, cw):
        y = 0
        for r in col:
            sheet.paste(r, (x, y))
            y += H + 6
        x += w + 12
    for out in (MAIN / "out" / "malls" / "contact.jpg", ROOT / "docs" / "progress" / "20-malls" / "contact.jpg"):
        out.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(out, quality=82)
        print(out, sheet.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--contact", action="store_true")
    a = ap.parse_args()
    R = rings()
    groups = a.only.split(",") if a.only else list(GROUPS)
    objs = [build(g, R) for g in groups]
    if a.render:
        RENDERS.mkdir(parents=True, exist_ok=True)
        for obj in objs:
            r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "tools" / "render" / "render.py"),
                                "--", str(obj), "--out", str(RENDERS), "--samples", str(a.samples)],
                               capture_output=True, text=True)
            print(obj.name, "ok" if r.returncode == 0 else r.stderr[-800:], flush=True)
    if a.contact:
        contact()


if __name__ == "__main__":
    main()
