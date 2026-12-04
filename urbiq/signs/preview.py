"""A look at signs without the game: draw them through the real quad code onto a flat wall and rasterise the quads
with the atlas (alpha-tested at the material's alphaRef). `python -m urbiq.signs.preview out.png [n]` writes a sheet of
n real signs from signs.json (a fixed spread through the file) at 60 px/m, and the same at a quarter of that size (a
sign seen from a car)."""
import json
import sys

import numpy as np
from PIL import Image

from urbiq.mesh.sinks import RecordingSink
from urbiq.signs import atlas, sign

ALPHA_REF = 80 / 255
PPM = 60                    # px per metre


def render(names, ppm=PPM, width_m=6.0, height_m=3.4, chain=()):
    """One image per name: its sign on a plaster wall of width_m x height_m (ground floor height_m)."""
    cov = atlas.coverage()
    tiles = []
    for i, nm in enumerate(names):
        sink = RecordingSink()
        ring = [(0.0, 0.0), (width_m, 0.0), (width_m, 10.0), (0.0, 10.0)]
        rec = {"name": nm, "dx": 0.0, "dy": -5.0, "nx": 0.0, "ny": -1.0, "w": width_m,
               "chain": 1 if i in chain else 0}
        sign.draw(sink, ring, [True, False, False, False], ring, (rec,), 0.0, height_m)
        W, H = round(width_m * ppm), round(height_m * ppm)
        img = np.zeros((H, W, 3), np.float32)
        img[:] = (0.78, 0.74, 0.68)
        P, UV, C, T, _M, _m = sink.arrays()
        for q in range(0, len(T), 2):
            idx = sorted(set(T[q].tolist() + T[q + 1].tolist()))
            xs, zs = P[idx, 0], P[idx, 2]
            x0, x1 = int(round(xs.min() * ppm)), int(round(xs.max() * ppm))
            y0, y1 = H - int(round(zs.max() * ppm)), H - int(round(zs.min() * ppm))
            if x1 <= x0 or y1 <= y0:
                continue
            u0, u1, v0, v1 = UV[idx, 0].min(), UV[idx, 0].max(), UV[idx, 1].min(), UV[idx, 1].max()
            if u1 - u0 < 1e-6:                                         # (the board: one texel)
                a = np.ones((y1 - y0, x1 - x0), np.float32)
            else:
                box = (int(round(u0 * atlas.SIZE)), int(round((1 - v1) * atlas.SIZE)),
                       int(round(u1 * atlas.SIZE)), int(round((1 - v0) * atlas.SIZE)))
                a = np.asarray(Image.fromarray((cov[box[1]:box[3], box[0]:box[2]] * 255).astype(np.uint8))
                               .resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255.0
            a = np.clip((a - ALPHA_REF) / 0.2 + 0.5, 0, 1)
            col = np.asarray(C[idx[0]], np.float32)
            ys, xs_ = slice(max(y0, 0), min(y1, H)), slice(max(x0, 0), min(x1, W))
            aa = a[ys.start - y0:ys.stop - y0, xs_.start - x0:xs_.stop - x0, None]
            img[ys, xs_] = img[ys, xs_] * (1 - aa) + col * aa
        tiles.append(img)
    return tiles


def sheet(names, path, cols=3, ppm=PPM, **kw):
    tiles = render(names, ppm, **kw)
    h, w = tiles[0].shape[:2]
    rows = (len(tiles) + cols - 1) // cols
    out = np.full((rows * (h + 6), cols * (w + 6), 3), 0.2, np.float32)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        out[r * (h + 6):r * (h + 6) + h, c * (w + 6):c * (w + 6) + w] = t
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(path)
    return path


if __name__ == "__main__":
    out = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    recs = json.loads(sign.SIGNS_JSON.read_text(encoding="utf-8"))["signs"]
    pick = [recs[int(i * len(recs) / n)] for i in range(n)]
    sheet([r["name"] for r in pick], out, chain={i for i, r in enumerate(pick) if r.get("chain")})
    big = Image.open(out)
    big.resize((big.width // 4, big.height // 4), Image.BOX).save(out.replace(".png", "_far.png"))
    print(out)
