"""The outlines of OSM parks, gardens and recreation grounds (spaces.geojson, area-wide) with how built-up each is:
assets/space/parks.json, read by urbiq/parks.py (the classifier leaves a classless park structure to the stock
generator; the lush-park filler plants trees in them).

`cover` is the footprints' ground area (centres inside the polygon) over the polygon's area: real parks are a few
per cent, an OSM "park" that covers a housing estate or a club is far above. `green` is the share of the park's lawn
(assets/space/lawns.geojson inside it) whose EOX Sentinel-2 cloudless 2023 pixel (z14, read from the server's imagery
cache, data/bne-cache/imagery/eox2023) passes upstream's photo_lawns test (2g - r - b > 10), null with no pixels: the
rest of a LAWN paint would turn to bare DIRT in game. Only this share is kept, no pixels. Rings are lon/lat, holes
kept, simplified 1.5 m. Deterministic, no network.

    .venv\\Scripts\\python.exe -W ignore -m pipeline.parks
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import shapely
from PIL import Image
from shapely.geometry import shape

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
from geo import lonlat_to_xy, xy_to_lonlat       # noqa: E402

MAIN = next(p for p in HERE.parents if (p / "data" / "public_space" / "spaces.geojson").exists())
OUT = HERE.parents[1] / "packs" / "scl" / "space" / "parks.json"
KINDS = ("park", "garden", "recreation_ground")
MIN_M2 = 100.0
LAWN_GREEN = 10                  # surface.LAWN_GREEN (upstream): 2g - r - b of the ground photo above which a LAWN stays
STEP_M = 8.0                     # one EOX pixel at z14


def to_m(g):
    return shapely.transform(g, lambda a: np.column_stack(lonlat_to_xy(a[:, 0], a[:, 1])))


def to_ll(g):
    return shapely.transform(g, lambda a: np.column_stack(xy_to_lonlat(a[:, 0], a[:, 1])))


_TILES: dict = {}


def _eox(x, y):
    if (x, y) not in _TILES:
        p = MAIN / "data" / "bne-cache" / "imagery" / "eox2023" / "14" / str(x) / f"{y}.jpg"
        _TILES[(x, y)] = np.asarray(Image.open(p).convert("RGB"), np.int32) if p.exists() else None
    return _TILES[(x, y)]


def green_share(lawn) -> float | None:
    """Share of the 8 m grid points inside the lon/lat geometry `lawn` whose EOX pixel is green (None: under 12 pixels)."""
    if lawn.is_empty:
        return None
    x0, y0, x1, y1 = lawn.bounds
    kx = 111320.0 * np.cos(np.radians((y0 + y1) / 2))
    gx, gy = np.meshgrid(np.arange(x0, x1, STEP_M / kx), np.arange(y0, y1, STEP_M / 111320.0))
    gx, gy = gx.ravel(), gy.ravel()
    ins = shapely.contains_xy(lawn, gx, gy)
    gx, gy = gx[ins], gy[ins]
    n = 2.0 ** 14
    fx, fy = (gx + 180) / 360 * n, (0.5 - np.arcsinh(np.tan(np.radians(gy))) / (2 * np.pi)) * n
    tx, ty = np.floor(fx).astype(int), np.floor(fy).astype(int)
    exg = np.full(len(gx), np.nan)
    for a, b in set(zip(tx.tolist(), ty.tolist())):
        t = _eox(a, b)
        if t is None:
            continue
        m = (tx == a) & (ty == b)
        c = t[np.clip(((fy[m] - b) * 256).astype(int), 0, 255), np.clip(((fx[m] - a) * 256).astype(int), 0, 255)]
        exg[m] = 2 * c[:, 1] - c[:, 0] - c[:, 2]
    exg = exg[~np.isnan(exg)]
    return float((exg > LAWN_GREEN).mean()) if len(exg) >= 12 else None


def build() -> int:
    area = shape(json.loads((HERE.parents[1] / "packs" / "scl" / "area.json").read_text(encoding="utf-8"))["features"][0]["geometry"])
    doc = json.loads((MAIN / "data" / "public_space" / "spaces.geojson").read_text(encoding="utf-8"))
    t = pq.read_table(MAIN / "data" / "area" / "buildings" / "buildings.parquet", columns=["lat", "lon", "area_m2"])
    tree = shapely.STRtree(shapely.points(np.array(t["lon"]), np.array(t["lat"])))
    b_area = np.array(t["area_m2"])
    lawns = json.loads((HERE.parents[1] / "packs" / "scl" / "space" / "lawns.geojson").read_text(encoding="utf-8"))["features"]
    lg = [shape(f["geometry"]) for f in lawns]
    ltree = shapely.STRtree(lg)
    rows = []
    for f in sorted(doc["features"], key=lambda f: f["properties"]["id"]):
        p = f["properties"]
        if p["kind"] not in KINDS or f["geometry"]["type"] not in ("Polygon", "MultiPolygon"):
            continue
        g = shape(f["geometry"])
        if not area.intersects(g):
            continue
        gm = to_m(g)
        if gm.area < MIN_M2:
            continue
        cover = float(b_area[tree.query(g, predicate="contains")].sum() / gm.area)
        hit = ltree.query(g, predicate="intersects")
        green = green_share(shapely.union_all([lg[i] for i in hit]).intersection(g)) if len(hit) else None
        gm = shapely.set_precision(gm.simplify(1.5), 0.1)
        for q in ([gm] if gm.geom_type == "Polygon" else list(gm.geoms)):
            if q.geom_type != "Polygon" or q.is_empty:
                continue
            m2, q = round(q.area), to_ll(q)
            rows.append({"id": p["id"], "kind": p["kind"], "name": p["name"], "area_m2": m2, "cover": round(cover, 3),
                         "green": None if green is None else round(green, 2),
                         "rings": [[[round(x, 5), round(y, 5)] for x, y in r.coords]
                                   for r in [q.exterior, *q.interiors]]})
    OUT.write_text(json.dumps({"version": 1, "note": "Contains OpenStreetMap data (c) OpenStreetMap contributors, ODbL.",
                               "parks": rows}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(rows)


if __name__ == "__main__":
    print(build(), "parks")
