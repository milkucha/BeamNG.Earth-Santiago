"""Per-footprint building height from Google Open Buildings 2.5D Temporal (2023), by windowed reads of the public COGs.

    python pipeline/open_buildings_height.py --scope corridor            # data/buildings/buildings.parquet
    python pipeline/open_buildings_height.py --scope area [--max-gb 2]   # the rest of data/area/buildings

Needs rasterio. Tiles are 512 px deflate-tiled GeoTIFFs with one block run per band, so only the blocks that touch a
footprint are fetched, and only bands 2 (building_height, m above terrain) and 3 (building_presence). Before reading,
the bytes of every block to be touched are summed from the TIFF tags and the run stops if the sum exceeds --max-gb.

Per footprint: pixels inside the polygon with presence >= PRESENCE; h_max, h_med, h_p90 of their height; n = pixel count.
Output: data/open_sources/open_buildings/heights_<scope>.parquet (id, h_max, h_med, h_p90, n, n_in).
Floors rule (floors_from_height): ground floor GROUND_M, then FLOOR_M per further floor, at least 1.
Licence of the data: CC BY 4.0 or ODbL 1.0.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("GDAL_HTTP_MERGE_CONSECUTIVE_RANGES", "YES")
os.environ.setdefault("GDAL_CACHEMAX", "768")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")

import duckdb  # noqa: E402
import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
import rasterio  # noqa: E402
from pyproj import Transformer  # noqa: E402
from rasterio.features import geometry_mask  # noqa: E402
from rasterio.windows import Window  # noqa: E402
from shapely import wkb  # noqa: E402
from shapely.ops import transform as shp_transform  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA  # noqa: E402
from open_buildings_tiles import RAW, size_of, tiles  # noqa: E402

OUT = DATA / "open_sources" / "open_buildings"
PRESENCE = 0.5
GROUND_M, FLOOR_M = 4.0, 3.0
BLOCK = 512
BANDS = (2, 3)       # height, presence (band 1 is the fractional count)


def floors_from_height(h):
    """Ground floor GROUND_M, each further floor FLOOR_M: 4 m -> 1, 7 m -> 2, 31 m -> 10."""
    return np.maximum(1, 1 + np.round((np.asarray(h, dtype=float) - GROUND_M) / FLOOR_M))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scope", choices=("corridor", "area"), required=True)
    ap.add_argument("--parquet", help="a comuna added later (docs/city_tool/ADD_PLACE.md): its own buildings table "
                                      "(buildings_<comuna>.parquet); needs --name")
    ap.add_argument("--name", help="with --parquet: the output is heights_<name>.parquet")
    ap.add_argument("--max-gb", type=float, default=2.0)
    ap.add_argument("--year", type=int, default=2023)
    a = ap.parse_args()
    area_file = DATA / "area" / "buildings" / "buildings.parquet"
    src = DATA / "buildings" / "buildings.parquet" if a.scope == "corridor" else area_file
    out_name = a.scope
    if a.parquet:
        src, out_name = Path(a.parquet), a.name or sys.exit("--parquet needs --name")
    con = duckdb.connect()
    skip = ""
    if a.scope == "area" and not a.parquet and (OUT / "heights_corridor.parquet").exists():
        skip = f"where id not in (select id from '{OUT / 'heights_corridor.parquet'}')"
    rows = con.execute(f"select id, geometry from '{src}' {skip}").fetchall()
    ids = [r[0] for r in rows]
    tr = Transformer.from_crs(4326, 32719, always_xy=True)
    polys = [shp_transform(lambda x, y, z=None: tr.transform(x, y), wkb.loads(bytes(r[1]))) for r in rows]
    del rows
    allb = np.array([p.bounds for p in polys])
    bbox_ll = (*tr.transform(allb[:, 0].min(), allb[:, 1].min(), direction="INVERSE"),
               *tr.transform(allb[:, 2].max(), allb[:, 3].max(), direction="INVERSE"))
    tl = []
    for path, x0, y0, x1, y1 in tiles(bbox_ll, 32719, a.year):
        tl.append((size_of(path), path, x0, y0, x1, y1))
    tl.sort(reverse=True)                     # larger tiles first where S2 cells overlap
    assign = np.full(len(ids), -1)
    for i, (_, _, x0, y0, x1, y1) in enumerate(tl):
        free = assign < 0
        inside = free & (allb[:, 0] >= x0) & (allb[:, 2] <= x1) & (allb[:, 1] >= y0) & (allb[:, 3] <= y1)
        assign[inside] = i
    print(len(ids), "footprints;", int((assign >= 0).sum()), "inside one tile;", len(tl), "tiles", flush=True)

    # 1) the blocks to be fetched and their bytes, from the tags
    need: dict[int, set] = {}
    for k, (_, path, x0, y0, x1, y1) in enumerate(tl):
        sel = np.where(assign == k)[0]
        if not len(sel):
            continue
        b = allb[sel]
        c0, c1 = ((b[:, 0] - x0) / 0.5 // BLOCK).astype(int), ((b[:, 2] - x0) / 0.5 // BLOCK).astype(int)
        r0, r1 = ((y1 - b[:, 3]) / 0.5 // BLOCK).astype(int), ((y1 - b[:, 1]) / 0.5 // BLOCK).astype(int)
        s = need.setdefault(k, set())
        for i in range(len(sel)):
            for r in range(r0[i], r1[i] + 1):
                for c in range(c0[i], c1[i] + 1):
                    s.add((r, c))
    total = 0
    for k, blocks in need.items():
        with rasterio.open(RAW + tl[k][1]) as ds:
            for r, c in blocks:
                for bi in BANDS:
                    total += int(ds.get_tag_item(f"BLOCK_SIZE_{c}_{r}", dm="TIFF", bidx=bi) or 0)
    print(sum(len(v) for v in need.values()), "blocks,", round(total / 2 ** 30, 3), "GB to read", flush=True)
    if total > a.max_gb * 2 ** 30:
        sys.exit(f"over the cap of {a.max_gb} GB, not reading")

    # 2) read, block order within each tile
    res = {}
    for k in need:
        _, path, x0, y0, x1, y1 = tl[k]
        sel = np.where(assign == k)[0]
        order = sorted(sel, key=lambda i: (int((y1 - allb[i, 3]) / 0.5 // BLOCK), int((allb[i, 0] - x0) / 0.5 // BLOCK)))
        with rasterio.open(RAW + path) as ds:
            for i in order:
                p = polys[i]
                col0, row0 = int((p.bounds[0] - x0) / 0.5), int((y1 - p.bounds[3]) / 0.5)
                col1, row1 = int(np.ceil((p.bounds[2] - x0) / 0.5)), int(np.ceil((y1 - p.bounds[1]) / 0.5))
                w = Window(col0, row0, max(1, col1 - col0), max(1, row1 - row0))
                h, pr = ds.read(list(BANDS), window=w)
                tf = ds.window_transform(w)
                m = ~geometry_mask([p], out_shape=h.shape, transform=tf, all_touched=True)
                n_in = int(m.sum())
                v = m & (pr >= PRESENCE) & (h > 0) & (h != ds.nodata)
                hv = h[v]
                res[i] = (float(hv.max()), float(np.median(hv)), float(np.percentile(hv, 90)), int(v.sum()), n_in) if len(hv) else \
                    (np.nan, np.nan, np.nan, 0, n_in)
        print("tile", path, "done", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    idx = sorted(res)
    t = pa.table({"id": [ids[i] for i in idx], "h_max": [res[i][0] for i in idx], "h_med": [res[i][1] for i in idx],
                  "h_p90": [res[i][2] for i in idx], "n": [res[i][3] for i in idx], "n_in": [res[i][4] for i in idx]})
    pq.write_table(t, OUT / f"heights_{out_name}.parquet")
    print(len(idx), "footprints ->", OUT / f"heights_{out_name}.parquet")


if __name__ == "__main__":
    main()
