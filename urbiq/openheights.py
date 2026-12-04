"""Floors from Google Open Buildings heights (CC BY 4.0): packs/scl/open_heights.json, made by pipeline/runtime.py
`open_heights`. Per footprint (keyed by its centre as the server computes it: the mean of the outer ring's vertices) the floors band of the median height and, where the
tallest part reaches 45 m, the floors of that height. Read only with BNE_URBIQ_OPEN=on (urbiq.switches.open_data)."""
import json
import math
from functools import lru_cache

import numpy as np

from urbiq import switches
from urbiq.atlas import ASSETS

CELL = 1.0 / 5000.0         # degrees: about 22 m of latitude
REACH_M = 8.0
_J = 1 << 24                # cell key = i * _J + j


@lru_cache(maxsize=1)
def _index():
    p = ASSETS / "open_heights.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))
    c, s = d["columns"], d["scale"]
    lat = (d["lat0"] + np.cumsum(np.asarray(c["dlat"], np.int64))) / s
    lon = (d["lon0"] + np.asarray(c["lon"], np.int64)) / s
    key = np.floor(lat / CELL).astype(np.int64) * _J + np.floor(lon / CELL).astype(np.int64)
    order = np.argsort(key, kind="stable")
    tower = np.zeros(len(lat), np.int16)
    for i, f in d["tower"].items():
        tower[int(i)] = f
    return lat, lon, key[order], order, {"floors": np.asarray(c["floors"], np.int16), "tower": tower}


def nearest(ix, lat: float, lon: float) -> int | None:
    """The index of the record of `ix` (as _index builds it) nearest (lat, lon) within REACH_M, or None."""
    la, lo, keys, order, cols = ix
    i, j = math.floor(lat / CELL), math.floor(lon / CELL)
    kx = 111320.0 * math.cos(math.radians(lat))
    best, best_d = None, REACH_M
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            k = (i + di) * _J + (j + dj)
            a, b = np.searchsorted(keys, k, "left"), np.searchsorted(keys, k, "right")
            for n in order[a:b].tolist():
                d = math.hypot((float(lo[n]) - lon) * kx, (float(la[n]) - lat) * 111320.0)
                if d < best_d:
                    best, best_d = n, d
    return best


def at(lat: float, lon: float) -> int | None:
    """The floors of the footprint at (lat, lon): the band of its median height, or the tower's where it has one
    (the tallest part's floors). None: switch off, no file, or no record within 8 m."""
    ix = _index() if switches.open_data() else None
    best = nearest(ix, lat, lon) if ix else None
    if best is None:
        return None
    cols = ix[4]
    return int(max(cols["floors"][best], cols["tower"][best]))
