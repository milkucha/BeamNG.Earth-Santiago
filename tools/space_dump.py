"""Dump what the public-space hooks (adapter/space.py) do at one spot, without the game: the terrain layer mask of a
block (before / after) as a PNG and the corridor's tree groups of the geotiles around it.

    .venv\\Scripts\\python.exe tools/space_dump.py --lat -33.4378 --lon -70.6504 --name armas
        [--upstream out/pubspace/upstream] [--cache out/pubspace/cache] [--out out/pubspace] [--radius 1]

Runs on a patched upstream copy (adapter/apply.py --upstream ...). The mask is painted on a flat grid of 2 m samples
over DIRT, with no roads: it shows our polygons only. Trees need the map cells (downloaded into --cache).
"""
import argparse
import collections
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MAIN = next(d for d in (ROOT, ROOT.parents[2]) if (d / "out").is_dir())
COLOURS = {"LAWN": (70, 150, 60), "PAVERS": (150, 150, 160), "DIRT": (120, 95, 70), "ASPHALT": (40, 40, 40)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--upstream", default=str(MAIN / "out/pubspace/upstream"))
    ap.add_argument("--cache", default=str(MAIN / "out/pubspace/cache"))
    ap.add_argument("--out", default=str(MAIN / "out/pubspace"))
    ap.add_argument("--radius", type=int, default=1)
    ap.add_argument("--no-trees", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.upstream) / "server"))
    import surface as s
    import sclspace
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    # the ground: 600 m x 600 m at 2 m
    n, sq = 300, 2.0
    kx = np.cos(np.radians(a.lat)) * 111320.0
    r, c = np.mgrid[0:n, 0:n]
    lat = a.lat + (n / 2 - r - 0.5) * sq / 111320.0          # row 0 = north
    lon = a.lon + (c - n / 2 + 0.5) * sq / kx
    idx = np.full((n, n), s.DIRT, np.uint8)
    t0 = time.perf_counter()
    got = sclspace.ground_over(sclspace.ground_under(idx, lat, lon), lat, lon)
    dt = time.perf_counter() - t0
    names = {getattr(s, k): k for k in COLOURS}
    rgb = np.zeros((n, n, 3), np.uint8)
    for i, k in names.items():
        rgb[got == i] = COLOURS[k]
    from PIL import Image
    Image.fromarray(rgb).resize((n * 2, n * 2), Image.NEAREST).save(out / f"mask_{a.name}.png")
    share = {k: round(float((got == i).mean()), 3) for i, k in names.items()}
    print(json.dumps({"ground": a.name, "s": round(dt, 3), "share": share}))

    # the road tiles around it: the street kit's rows and the paving's triangles
    import geodesy
    import roads
    frame = geodesy.EnuFrame(a.lat, a.lon, 550.0)
    flat = lambda la, lo: np.full(np.shape(la), 550.0)      # noqa: E731
    for tx in range(-a.radius, a.radius + 1):
        for ty in range(-a.radius, a.radius + 1):
            box = roads.tile_bbox(tx, ty)
            t0 = time.perf_counter()
            kit = sclspace.rows(frame, box, flat)
            pm = sclspace.with_paving(None, frame, box, flat, (box[0], box[1], 0.0))
            print(json.dumps({"road_tile": [tx, ty], "kit_rows": len(kit),
                              "kit": dict(collections.Counter(r[0] for r in kit)),
                              "paving_tris": 0 if pm is None else len(pm[1]), "s": round(time.perf_counter() - t0, 3)}))
    if a.no_trees:
        return

    # the trees: geotiles around the spot, upstream's rows with and without the mix
    import geotiles
    import mapdata
    import netfetch
    import vegetation as v
    md = mapdata.MapData(a.cache, fetcher=netfetch.Fetcher())
    veg = v.Vegetation(md, a.cache)
    gx0, gy0 = geotiles.tile_of(a.lat, a.lon)
    (out / "veg").mkdir(exist_ok=True)
    rows_all = []
    for gx in range(int(gx0) - a.radius, int(gx0) + a.radius + 1):
        for gy in range(int(gy0) - a.radius, int(gy0) + a.radius + 1):
            t0 = time.perf_counter()
            rows, _pivot = v.geo_tile_items(gx, gy, veg, lambda k: True, lambda la, lo: np.full(np.shape(la), 550.0))
            dt = time.perf_counter() - t0
            js, _ = v.geo_tile_items(gx, gy, veg, lambda k: True, lambda la, lo: np.full(np.shape(la), 550.0),
                                     as_json=True)
            groups = sclspace.veg_groups(js)
            cnt = collections.Counter(groups[r[0]] for r in rows)
            path, k = v.write_tile(str(out / "veg"), "/veg", None, gx, gy, js, geo={"key": geotiles.key(gx, gy),
                                                                                   "frame": [0, 0], "pivot": 0})
            print(json.dumps({"geotile": [gx, gy], "items": len(rows), "s": round(dt, 3), "groups": dict(cnt),
                              "header_extra": list(groups[len(v.GROUPS):])}))
            rows_all += rows
    (out / f"trees_{a.name}.json").write_text(json.dumps(rows_all), encoding="utf-8")

    # a top-down preview over the mask, 1 px a metre: paving, trees by group, kit items
    from PIL import ImageDraw
    import mapcells
    im = Image.fromarray(rgb).resize((n * 2, n * 2), Image.NEAREST)
    dr = ImageDraw.Draw(im)
    top, left = lat[0, 0] + sq / 2 / 111320.0, lon[0, 0] - sq / 2 / kx

    def px(lo, la):
        return list(zip(((np.asarray(lo) - left) * kx).tolist(), ((top - np.asarray(la)) * 111320.0).tolist()))
    for _, rings, _mat, _rep, w in sclspace._paving():
        pts = px(rings[0][:, 0], rings[0][:, 1])
        (dr.line(pts, fill=(225, 190, 120), width=max(1, int(w))) if w else dr.polygon(pts, outline=(225, 190, 120)))
    tree_rgb = {"scl_plane": (30, 200, 30), "palm": (250, 230, 40), "eucalyptus": (90, 200, 200), "scl_cypress": (0, 90, 0),
                "pine_west": (0, 120, 120), "deciduous": (120, 230, 120), "poplar": (180, 255, 180)}
    names = list(v.GROUPS) + list(sclspace.TREE_GROUPS)
    for key in mapcells.cells_for_bbox(float(lat.min()), float(lon.min()), float(lat.max()), float(lon.max())):
        it = sclspace.trees(sclspace.cell(veg, key))
        t = np.flatnonzero((it.kind == v.KIND_TREE) & (it.lat >= lat.min()) & (it.lat <= lat.max())
                           & (it.lon >= lon.min()) & (it.lon <= lon.max()))
        for (x, y), g in zip(px(it.lon[t], it.lat[t]), it.group[t]):
            dr.ellipse([x - 2, y - 2, x + 2, y + 2], fill=tree_rgb.get(names[g], (200, 200, 200)))
    kit = sclspace._kit()
    if kit is not None:
        for (x, y), g in zip(px(kit[1], kit[2]), kit[0]):
            dr.rectangle([x - 3, y - 3, x + 3, y + 3], fill=(230, 40, 40) if "fountain" in g or "monument" in g
                         or "obelisk" in g else (40, 40, 230))
    im.save(out / f"preview_{a.name}.png")


if __name__ == "__main__":
    main()
