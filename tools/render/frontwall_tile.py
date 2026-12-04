"""Build one 256 m tile of Santiago houses with the block-aware front walls (urbiq.frontwall.link_tile), without the
game, and write it as an OBJ + JSON (cameras) for tools/render/frontwall_render.py. Works from a worktree: this
worktree's `scl` is used over upstream's installed copy.

    MAIN\\.venv\\Scripts\\python.exe tools/render/frontwall_tile.py --lat -33.4300 --lon -70.6112 --out out/frontwall2/prov
        [--force]       module on whatever the corridor says (a tile outside it: a zone of the Providencia core is assumed)

(lat, lon) is the tile's south-west corner. Needs data/bne-cache of MAIN (the map data is downloaded into it if absent).
Mirrors what upstream's doors() hook does for the walls: the same edge_gaps, then one link_tile call for the tile."""
import os
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[2])    # the main checkout (data/, out/, upstream/, .venv/)
sys.path[:0] = [str(ROOT), str(MAIN / "upstream" / "server"), str(MAIN / "tools")]

GROUND_Z = 550.0
BASE_Z = 0.0                                 # (the meshes are relative to the ground: z 0 is the ground)
CHAINAGE, OFFSET = 10500.0, 400.0           # --force outside the corridor: the Providencia core, off the avenue


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-link", action="store_true", help="the per-building walls of before (link_tile not called)")
    a = ap.parse_args()
    import buildings as b
    import geodesy
    import mapcells
    import mapdata
    import netfetch
    import roads
    import santiago
    from urbiq import corridor, frontwall
    if a.force:
        santiago.in_corridor = lambda lat, lon: True
        orig = corridor.Corridor.locate
        corridor.Corridor.locate = lambda self, lat, lon: orig(self, lat, lon) or (CHAINAGE, OFFSET)
    cache = MAIN / "data" / "bne-cache"
    md = mapdata.MapData(str(cache), fetcher=netfetch.Fetcher())
    frame = geodesy.EnuFrame(a.lat, a.lon, GROUND_Z)
    ground = lambda lat, lon: np.full(np.shape(lat), GROUND_Z)          # noqa: E731
    b.road_tile_items(frame, 0, 0, md, ground)                          # (one-off loads)
    items, _ = b.road_tile_items(frame, 0, 0, md, ground)
    cells = [cd.layers.get("roads") for cd in mapcells.load_cells(md, roads.cells_of_tile(frame, 0, 0), ("roads",))]
    lines = []
    roads.build_tile(frame, 0, 0, cells, ground, None, lines=lines)
    x0, y0 = roads.tile_bbox(0, 0)[:2]
    segs, halves, minor = [], [], []
    for ln in lines:
        p = np.asarray(ln[0], np.float64)
        if len(p) >= 2:
            segs.append(np.concatenate([p[:-1], p[1:]], 1))
            halves += [float(ln[1])] * (len(p) - 1)
            minor += [len(ln) > 2 and ln[2] in b.BACK_ROAD_CLASSES] * (len(p) - 1)
    segs, halves, minor = np.concatenate(segs), np.array(halves), np.array(minor)
    real = frontwall.edge_gaps

    def gaps(mids, edges, nearest, dist, half):                          # (the hook's call, plus the alley flag)
        near = np.asarray(nearest, np.float64)
        A, D = segs[:, :2], segs[:, 2:] - segs[:, :2]
        u = np.clip(((near[:, None, :] - A) * D).sum(-1) / np.maximum((D * D).sum(-1), 1e-12), 0, 1)
        k = np.linalg.norm(near[:, None, :] - (A + u[..., None] * D), axis=-1).argmin(1)
        return real(mids, edges, nearest, dist, half, minor[k])
    frontwall.edge_gaps = gaps
    b.doors(items, lines, x0, y0, [])
    frontwall.edge_gaps = real
    ours = [(s.scl, np.asarray(b.drawn_ring(s), np.float64)[:, :2] + [x0, y0]) for s, _, _ in items
            if getattr(s, "scl", None) and not s.scl.landmark]
    allrings = [np.asarray(s.ring, np.float64)[:, :2] + [x0, y0] for s, _, _ in items]
    if not a.no_link:
        frontwall.link_tile(ours, segs, halves, allrings, (x0, y0))
    for d, _ in ours:
        if a.no_link:
            d.extras.pop("fw_runs", None)
    print(f"{len(items)} buildings, {len(ours)} Santiago", flush=True)
    parts = b.build_parts([it[:3] for it in items])
    runs = [(d, r) for d, _ in ours for r in (d.extras.get("fw_runs") or [])]
    styles = {}
    for _d, r in runs:
        styles[r.band] = styles.get(r.band, 0) + 1
    print("runs", len(runs), styles, flush=True)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_obj(out.with_suffix(".obj"), parts, x0, y0)
    cams = cameras(runs, x0, y0)
    out.with_suffix(".json").write_text(json.dumps({"cameras": cams, "ground_z": BASE_Z, "runs": len(runs),
                                                    "styles": styles}), encoding="utf-8")


def cameras(runs, x0, y0):
    cams = {}
    best = sorted(runs, key=lambda dr: -dr[1].length)[:2]
    for k, (d, r) in enumerate(best):
        a, e = np.array(r.a) + [0, 0], np.array(r.b)
        mid = (a + e) / 2 + [x0, y0]
        t = (e - a) / max(np.linalg.norm(e - a), 1e-9)
        n = np.array([t[1], -t[0]])                                       # the road's side of the wall
        z = BASE_Z
        cams[f"front{k}"] = {"loc": [*(mid + n * 9.0), z + 1.6], "target": [*mid, z + 1.3], "lens": 24}
        cams[f"along{k}"] = {"loc": [*(mid - t * 22 + n * 5.0), z + 1.7], "target": [*(mid + t * 12), z + 1.3], "lens": 22}
    if best:
        m = np.mean([(np.array(r.a) + r.b) / 2 for _, r in best], 0) + [x0, y0]
        cams["aerial"] = {"loc": [m[0] - 55, m[1] - 70, BASE_Z + 60], "target": [m[0], m[1], BASE_Z], "lens": 30}
    return cams


def write_obj(path, parts, x0, y0):
    with open(path, "w", encoding="utf-8") as f:
        base = 0
        for P, UV, T, M, mats, C in (p[:6] for p in parts):
            P = np.asarray(P) + [x0, y0, 0.0]
            for (x, y, z), c in zip(P, np.asarray(C)):
                f.write(f"v {x:.3f} {y:.3f} {z:.3f} {c[0] / 255:.3f} {c[1] / 255:.3f} {c[2] / 255:.3f}\n")
            for u, v in np.asarray(UV):
                f.write(f"vt {u:.5f} {v:.5f}\n")
            M, T = np.asarray(M), np.asarray(T)
            for mi in np.unique(M):
                f.write(f"usemtl {mats[int(mi)]}\n")
                for i, j, k in T[M == mi] + base + 1:
                    f.write(f"f {i}/{i} {j}/{j} {k}/{k}\n")
            base += len(P)


if __name__ == "__main__":
    main()
