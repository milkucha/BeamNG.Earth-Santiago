"""Find the Google Open Buildings 2.5D Temporal GeoTIFF tiles that cover an area, and download them (no account).

    python pipeline/open_buildings_tiles.py --list            # tiles, count, total size (no download)
    python pipeline/open_buildings_tiles.py --get --max-gb 1  # download; refuses if the total is above --max-gb

The public bucket gs://open-buildings-temporal-data/v1 is read over plain HTTPS. Manifests are per UTM zone and S2
cell; each source tile has an affine transform (0.5 m pixels) and size. Licence CC BY 4.0 or ODbL 1.0 (your choice).
Any city: pass --bbox W S E N (lon/lat) and --epsg (UTM zone, 327xx south / 326xx north) and --year.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import requests
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, USER_AGENT  # noqa: E402

OUT = DATA / "open_sources" / "open_buildings"
API = "https://storage.googleapis.com/storage/v1/b/open-buildings-temporal-data/o"
RAW = "https://storage.googleapis.com/open-buildings-temporal-data/"


def manifests(epsg: int, year: int) -> list[str]:
    r = requests.get(API, params={"prefix": "v1/manifests/", "fields": "items(name)", "maxResults": 2000},
                     headers={"User-Agent": USER_AGENT}, timeout=60)
    r.raise_for_status()
    tag = f"EPSG_{epsg}_{year}_"
    return [i["name"] for i in r.json()["items"] if tag in i["name"]]


def tiles(bbox, epsg: int, year: int):
    """Yield (gs path under v1/geotiffs, x0, y0, x1, y1) of every tile touching the bbox (UTM metres)."""
    tr = Transformer.from_crs(4326, epsg, always_xy=True)
    w, s, e, n = bbox
    xs, ys = zip(*(tr.transform(x, y) for x, y in ((w, s), (w, n), (e, s), (e, n))))
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in manifests(epsg, year):
        p = OUT / Path(name).name
        if not p.exists():
            p.write_bytes(requests.get(RAW + name, timeout=120).content)
        m = json.loads(p.read_text())
        prefix = m["uriPrefix"].replace("gs://open-buildings-temporal-data/", "")
        for ts in m["tilesets"]:
            for src in ts["sources"]:
                t, d = src["affineTransform"], src["dimensions"]
                x0, y1 = t["translateX"], t["translateY"]
                x1, y0 = x0 + d["width"] * t["scaleX"], y1 + d["height"] * t["scaleY"]
                if x0 < bx1 and x1 > bx0 and y0 < by1 and y1 > by0:
                    for u in src["uris"]:
                        yield prefix + u, x0, y0, x1, y1      # uriPrefix and uri are concatenated as is


def size_of(obj: str) -> int:
    r = requests.get(f"{API}/{requests.utils.quote(obj, safe='')}", params={"fields": "size"},
                     headers={"User-Agent": USER_AGENT}, timeout=60)
    return int(r.json()["size"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bbox", nargs=4, type=float, default=(-70.740895, -33.6433849, -70.4277225, -33.3507691))
    ap.add_argument("--epsg", type=int, default=32719)
    ap.add_argument("--year", type=int, default=2023)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--get", action="store_true")
    ap.add_argument("--max-gb", type=float, default=1.0)
    a = ap.parse_args()
    found = list(tiles(a.bbox, a.epsg, a.year))
    sizes = [size_of(f[0]) for f in found]
    print(len(found), "tiles,", round(sum(sizes) / 2 ** 30, 3), "GB")
    for f, s in zip(found, sizes):
        print(f[0], s, [round(v) for v in f[1:]])
    if a.get:
        if sum(sizes) > a.max_gb * 2 ** 30:
            sys.exit("over the size limit, not downloading")
        for f, _ in zip(found, sizes):
            p = OUT / f"{a.year}" / Path(f[0]).name
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists():
                p.write_bytes(requests.get(RAW + f[0], timeout=600).content)


if __name__ == "__main__":
    main()
