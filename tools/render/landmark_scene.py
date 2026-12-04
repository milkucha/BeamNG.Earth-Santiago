"""One scene, preview and render for any landmark group: the generic replacement of the per-batch `*_scene.py` files
(docs/city_tool/MODELER.md, step 7). Reads the batch's outline fixture (tools/landmark_outlines.py), draws each landmark
at full lod on its live outline with its neighbours as grey blocks, and writes to MAIN/out/<task>/ only.

    .venv\\Scripts\\python.exe tools\\render\\landmark_scene.py --task scel --fixture packs/scl/tests/landmarks/scel_outlines.json \\
        --group terminals=scel_t1,scel_t2,scel_tower --group pier_d=scel_pier_d [--preview] [--render] [--contact NN-name]

  (no flag)   write the OBJ scene and camera file per group, print triangle counts (light)
  --preview   also a Blender-free picture per group (matplotlib painter's algorithm, flat shading, the texture's mean
              colour): for checking massing and winding while the machine is busy. Light.
  --render    also Blender street + aerial renders with the real textures from --textures (default MAIN/out/textures;
              a material missing there is drawn grey). HEAVY: run the whole command through tools/heavy.py.
  --contact NN-name   contact sheet of the renders (or previews) into MAIN/out/<task>/contact.jpg and a copy in
              docs/progress/NN-name/ (add its line to docs/progress/README.md)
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
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
GROUND = ("scl_ground", (0.42, 0.45, 0.33))
NEIGHBOUR = ("scl_sidewalk", (0.78, 0.78, 0.78))
SKIRT = 1.5
NEIGHBOUR_H = 6.0
MIN_NEIGHBOUR_M2 = 80.0


def local(ll, lat0, lon0):
    kx = 111320.0 * math.cos(math.radians(lat0))
    return np.array([((lo - lon0) * kx, (la - lat0) * 111320.0) for la, lo in ll])


def build(group, keys, fx, out, textures, cams=()):
    first = fx["keys"][keys[0]]
    lat0, lon0 = first["centre"]
    sink = mesh.RecordingSink()
    rings, hs = [], []
    for k in keys:
        ring = local(fx["keys"][k]["outline"], lat0, lon0)
        d = landmarks.design(k, Building(ring=ring, lat=lat0, lon=lon0, seed=0.5))
        landmarks.draw(sink, ring, d, 0.0, -SKIRT, "full")
        rings.append(ring)
        hs.append(landmarks.height(k))
    allp = np.vstack(rings)
    c = allp.mean(0)
    size = float(np.ptp(allp, 0).max())
    for ll in fx.get("near", {}).values():           # (neighbours: flat grey blocks, no detail)
        ring = local(ll, lat0, lon0)[:-1]
        if len(ring) < 3 or np.hypot(*(ring.mean(0) - c)) > size:
            continue
        if abs(mesh.geom.area([tuple(q) for q in ring])) < MIN_NEIGHBOUR_M2:      # (kiosks and benches block the view)
            continue
        if mesh.geom.area([tuple(q) for q in ring]) < 0:
            ring = ring[::-1]
        for j in range(len(ring)):
            a, b = ring[j], ring[(j + 1) % len(ring)]
            sink.quad((*a, 0.0), (*b, 0.0), (*b, NEIGHBOUR_H), (*a, NEIGHBOUR_H), (0, 0), (1, 0), (1, 1), (0, 1), NEIGHBOUR)
        sink.poly([(q[0], q[1], NEIGHBOUR_H) for q in ring], [(0, 0)] * len(ring), NEIGHBOUR)
    k0 = keys[0]
    d0 = landmarks.design(k0, Building(ring=rings[0], lat=lat0, lon=lon0, seed=0.5))
    _, fr = landmarks.prepared(k0, rings[0], d0)
    h = max(hs)
    sc = fr.anchor("facade")
    back = max(60.0, size * 0.55)
    st = fr.xy(sc, -back)
    street = {"loc": [st[0], st[1], 1.7], "target": [c[0], c[1], h * 0.35], "lens": 20 if size > 150 else 24}
    D = max(size * 0.9 + 40.0, h * 1.6)
    a = fr.xy(sc - D * 0.45, -D * 0.8)
    aerial = {"loc": [a[0], a[1], D * 0.55], "target": [c[0], c[1], h * 0.25], "lens": 28}
    g = 1500.0
    sink.quad((-g, -g, -0.02), (g, -g, -0.02), (g, g, -0.02), (-g, g, -0.02), (0, 0), (1, 0), (1, 1), (0, 1), GROUND)
    out.mkdir(parents=True, exist_ok=True)
    obj = mesh.write_obj(sink, out / f"{group}.obj", texture_dir=textures)
    cameras = {"street": street, "aerial": aerial}
    for spec in cams:                         # --cam name=lat,lon,h,lat,lon,h[,lens]: the same eye and target for every group
        name, v = spec.split("=", 1)
        v = [float(x) for x in v.split(",")]
        (ex, ey), (tx, ty) = local([v[0:2]], lat0, lon0)[0], local([v[3:5]], lat0, lon0)[0]
        cameras[name] = {"loc": [ex, ey, v[2]], "target": [tx, ty, v[5]], "lens": v[6] if len(v) > 6 else 22}
    (out / f"{group}.json").write_text(json.dumps({"cameras": cameras, "ground_z": -0.02,
                                                   "lod": "full"}, indent=1), encoding="utf-8")
    print(f"{group}: {sum(landmarks.height(k) > 0 for k in keys)} landmarks, {sink.tri_count} triangles incl. neighbours")
    return obj, sink, (c, size, h)


def preview(sink, c, size, h, path, textures, az=205.0, el=32.0, half=None):
    """A Blender-free oblique picture: triangles sorted far to near, flat shaded, tinted by the texture's mean colour."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    P, UV, C, T, M, mats = sink.arrays()
    base = {}
    for i, m in enumerate(mats):
        f = Path(textures) / f"{m}.color.png"
        col = (0.6, 0.6, 0.6)
        if f.exists():
            from PIL import Image
            col = tuple(np.asarray(Image.open(f).convert("RGB").resize((16, 16)), float).reshape(-1, 3).mean(0) / 255.0)
        base[i] = col
    a, e = math.radians(az), math.radians(el)
    right = np.array([math.cos(a), -math.sin(a), 0.0])
    view = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])    # towards the camera
    up = np.cross(view, right)
    keep = np.array([mats[m] != GROUND[0] for m in M])        # (no ground: it is the background)
    T, M = T[keep], M[keep]
    tri = P[T] - np.array([c[0], c[1], 0.0])
    x, y = tri @ right, tri @ up
    depth = tri @ view
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nn = np.linalg.norm(n, axis=1, keepdims=True)
    n = n / np.maximum(nn, 1e-9)
    sun = np.array([0.4, -0.5, 0.75])
    sun /= np.linalg.norm(sun)
    shade = 0.45 + 0.55 * np.abs(n @ sun)
    face = np.array([np.array(base[m]) * C[T[i]].mean(0) * shade[i] for i, m in enumerate(M)]).clip(0, 1)
    order = np.argsort(depth.mean(1))
    polys = np.stack([x, y], -1)[order]
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=100)
    ax.add_collection(PolyCollection(polys, facecolors=face[order], edgecolors="none", linewidths=0))
    half = half or max(size * 0.62, h * 1.2)
    ax.set_xlim(-half * 1.5, half * 1.5)
    ax.set_ylim(-half * 0.7 + h * 0.3, half * 0.7 + h * 0.3)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(path, bbox_inches="tight", facecolor="#8fae7a")
    plt.close(fig)


def contact(out, names, progress):
    from PIL import Image, ImageDraw
    H = 300
    rows = []
    for g in names:
        ims = [Image.open(p).convert("RGB") for p in (out / "renders" / f"{g}_street.png", out / "renders" / f"{g}_aerial.png",
                                                      out / "preview" / f"{g}.png") if p.exists()]
        if not ims:
            continue
        ims = [i.resize((round(i.width * H / i.height), H)) for i in ims]
        row = Image.new("RGB", (sum(i.width for i in ims) + 6 * len(ims) + 100, H), (255, 255, 255))
        ImageDraw.Draw(row).text((6, H // 2), g, fill=(0, 0, 0))
        x = 100
        for i in ims:
            row.paste(i, (x, 0))
            x += i.width + 6
        rows.append(row)
    sheet = Image.new("RGB", (max(r.width for r in rows), len(rows) * (H + 6)), (255, 255, 255))
    for i, r in enumerate(rows):
        sheet.paste(r, (0, i * (H + 6)))
    for dest in (out / "contact.jpg", ROOT / "docs" / "progress" / progress / "contact.jpg"):
        dest.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(dest, quality=82)
        print(dest, sheet.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--fixture", required=True)
    ap.add_argument("--group", action="append", required=True, help="name=key1,key2 (the first key sets the camera)")
    ap.add_argument("--textures", default=str(MAIN / "out" / "textures"))
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--contact", metavar="NN-name")
    ap.add_argument("--cam", action="append", default=[], help="name=lat,lon,h,lat,lon,h[,lens]: an extra camera")
    ap.add_argument("--views", help="render only the cameras whose names start with these (comma list)")
    a = ap.parse_args()
    fx = json.loads(Path(a.fixture).read_text(encoding="utf-8"))
    out = MAIN / "out" / a.task
    groups = dict(g.split("=", 1) for g in a.group)
    names = list(groups)
    for g, keys in groups.items():
        obj, sink, (c, size, h) = build(g, keys.split(","), fx, out / "scenes", a.textures, a.cam)
        if a.preview:
            (out / "preview").mkdir(parents=True, exist_ok=True)
            preview(sink, c, size, h, out / "preview" / f"{g}.png", a.textures)
        if a.render:
            (out / "renders").mkdir(parents=True, exist_ok=True)
            r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "tools" / "render" / "render.py"), "--",
                                str(obj), "--out", str(out / "renders"), "--samples", str(a.samples),
                                "--tex", str(a.textures)] + (["--views", a.views] if a.views else []),
                               capture_output=True, text=True)
            print(g, "rendered" if r.returncode == 0 else r.stderr[-800:], flush=True)
    if a.contact:
        contact(out, names, a.contact)


if __name__ == "__main__":
    main()
