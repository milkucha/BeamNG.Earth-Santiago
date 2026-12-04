"""Scenes, renders and the contact sheet of task landmarks_e: the Edificios Turri and the Facultad de Derecho on their
live-map outlines (packs/scl/tests/landmarks/lx_outlines.json), the Arzobispo, Pio Nono and Los Carros bridges on their own
outlines with a stand-in deck (a dark slab at z 0, where upstream's road deck goes) over a ground 1.8 m lower (the
DEM's shallow channel). Full lod, a street and an aerial camera per group.

    python tools/render/lx_scene.py [--only turri,pionono] [--render] [--samples 16] [--contact]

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
FIX = ROOT / "packs" / "scl" / "tests" / "landmarks" / "lx_outlines.json"
OUT = MAIN / "out" / "landmarks_e" / "scenes"
RENDERS = MAIN / "out" / "landmarks_e" / "renders"
TEXTURES = MAIN / "out" / "landmarks_e" / "tex"
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
GROUND = ("scl_ground", (0.42, 0.45, 0.33))
DECK = ("scl_deck", (0.20, 0.20, 0.21))
SKIRT = 1.5
CHANNEL = 1.8
GROUPS = {"turri": ["turri_o", "turri_c", "turri_e", "turri_e_back"], "derecho": ["derecho"],
          "arzobispo": ["puente_arzobispo_o", "puente_arzobispo_e"], "pionono": ["puente_pionono"],
          "los_carros": ["puente_los_carros"]}


def rings():
    fx = json.loads(FIX.read_text(encoding="utf-8"))["keys"]
    out = {k: np.asarray([[lo, la] for la, lo in v["outline"]], float) for k, v in fx.items()}
    for g in GROUPS.values():
        for k in g:
            if k not in out:
                out[k] = np.asarray([[lo, la] for la, lo in landmarks.entry(k)["outline"]], float)
    return out


def build(group, R):
    keys = GROUPS[group]
    bridge = bool(landmarks.entry(keys[0]).get("bridge"))
    ll0 = R[keys[0]]
    lat0, lon0 = ll0[:, 1].mean(), ll0[:, 0].mean()
    kx = 111320.0 * math.cos(math.radians(lat0))

    def xy(ll):
        return np.column_stack([(ll[:, 0] - lon0) * kx, (ll[:, 1] - lat0) * 111320.0])
    sink = mesh.RecordingSink()
    placed = []
    for k in keys:
        ring = xy(R[k])
        d = landmarks.design(k, Building(ring=ring, lat=lat0, lon=lon0, seed=0.5))
        landmarks.draw(sink, ring, d, 0.0, -SKIRT, "full")
        placed.append((k, ring, d))
        if bridge:                              # the stand-in of upstream's deck, 60 cm thick
            for z in (0.0,):  # (top and underside)
                p = [tuple(q) for q in ring]
                sink.quad((*p[0], z), (*p[1], z), (*p[2], z), (*p[3], z), (0, 0), (1, 0), (1, 1), (0, 1), DECK)
                sink.quad((*p[3], z - 0.6), (*p[2], z - 0.6), (*p[1], z - 0.6), (*p[0], z - 0.6),
                          (0, 0), (1, 0), (1, 1), (0, 1), DECK)
    k0, r0, d0 = placed[0]
    _, fr = landmarks.prepared(k0, r0, d0)
    allp = np.vstack([r for _, r, _ in placed])
    c = allp.mean(0)
    size = float(np.ptp(allp, 0).max())
    h = max(landmarks.height(k) for k in keys)
    if bridge:                                  # from the bank downstream, low; and over the river
        st = fr.xy(fr.smin - 12.0, -28.0)
        street = {"loc": [st[0], st[1], 1.7], "target": [c[0], c[1], 1.0], "lens": 22}
        a = fr.xy(fr.smin - 25.0, -45.0)
        aerial = {"loc": [a[0], a[1], 28.0], "target": [c[0], c[1], 0.0], "lens": 30}
    else:
        sc = fr.anchor("facade")
        st = fr.xy(sc - 30.0, -60.0)
        tgt = fr.xy(sc, 10.0)
        street = {"loc": [st[0], st[1], 1.7], "target": [tgt[0], tgt[1], h * 0.45], "lens": 20}
        D = max(size * 0.9 + 40.0, h * 1.6)
        a = fr.xy(sc - D * 0.5, -D * 0.75)
        aerial = {"loc": [a[0], a[1], D * 0.5], "target": [c[0], c[1], h * 0.3], "lens": 28}
    g, gz = 900.0, (-CHANNEL if bridge else 0.0) - 0.02
    sink.quad((-g, -g, gz), (g, -g, gz), (g, g, gz), (-g, g, gz), (0, 0), (1, 0), (1, 1), (0, 1), GROUND)
    OUT.mkdir(parents=True, exist_ok=True)
    obj = mesh.write_obj(sink, OUT / f"{group}.obj", texture_dir=TEXTURES)
    (OUT / f"{group}.json").write_text(json.dumps({"cameras": {"street": street, "aerial": aerial}, "ground_z": gz,
                                                   "lod": "full"}, indent=1), encoding="utf-8")
    print(f"{group}: {sink.tri_count} triangles")
    return obj


def contact():
    from PIL import Image, ImageDraw
    H = 260
    rows = []
    for g in GROUPS:
        ims = [Image.open(RENDERS / f"{g}{v}.png").convert("RGB") for v in ("_street", "_aerial")
               if (RENDERS / f"{g}{v}.png").exists()]
        if not ims:
            continue
        ims = [i.resize((round(i.width * H / i.height), H)) for i in ims]
        row = Image.new("RGB", (sum(i.width for i in ims) + 6 * (len(ims) - 1) + 100, H), (255, 255, 255))
        ImageDraw.Draw(row).text((6, H // 2), g, fill=(0, 0, 0))
        x = 100
        for i in ims:
            row.paste(i, (x, 0))
            x += i.width + 6
        rows.append(row)
    sheet = Image.new("RGB", (max(r.width for r in rows), len(rows) * (H + 6)), (255, 255, 255))
    for i, r in enumerate(rows):
        sheet.paste(r, (0, i * (H + 6)))
    for out in (MAIN / "out" / "landmarks_e" / "contact.jpg", ROOT / "docs" / "progress" / "22-landmarks-e" / "contact.jpg"):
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
