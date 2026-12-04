"""Liber and Jambo: the user's invented names for two supermarket building types (no real logos; brand-adjacent
colours, decision 021).

packs/scl/supermarkets.json: {"stores": [{"lat", "lon", "brand", "format", ...}]} keyed by the footprint's centre as the
server computes it (the same key as openheights), written by pipeline/supermarkets.py. brand "liber" (Lider-family stores, and other
chains' stores under the size threshold) or "jambo" (Jumbo, and other chains' big boxes); format "express" (a shopfront
of a mixed building: only the ground band changes), "box" (Liber's mid box) or "big" (Jambo's big box).
"""
import json
import math
from functools import lru_cache

from urbiq.atlas import ASSETS

CELL = 1.0 / 5000.0
REACH_M = 8.0
ARCHETYPE = {"box": "liber", "big": "jambo"}
EXPRESS_BAND = "super_express"
# The fascia of the `*_front*` bands (packs/scl/code/bands/super.py draws it from these numbers): metres up the wall,
# its width in one repeat of the band, and the band's width w_m (a wall takes round(L / w_m) repeats). A chain store
# (family `chain`) leaves it blank in the texture and urbiq/signs puts the chain's own board on it.
FASCIA = {"liber": {"z0": 3.95, "z1": 5.3, "w": 10.6, "w_m": 36.0},
          "jambo": {"z0": 6.15, "z1": 7.65, "w": 17.0, "w_m": 45.0}}


@lru_cache(maxsize=1)
def _grid() -> dict:
    p = ASSETS / "supermarkets.json"
    grid: dict = {}
    if p.exists():
        for r in json.loads(p.read_text(encoding="utf-8"))["stores"]:
            grid.setdefault((math.floor(r["lat"] / CELL), math.floor(r["lon"] / CELL)), []).append(r)
    return grid


def at(lat: float, lon: float) -> dict | None:
    """The store whose footprint centre is nearest (lat, lon) within REACH_M, or None."""
    g = _grid()
    if not g:
        return None
    i, j = math.floor(lat / CELL), math.floor(lon / CELL)
    kx = 111320.0 * math.cos(math.radians(lat))
    best, best_d = None, REACH_M
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            for r in g.get((i + di, j + dj), ()):
                d = math.hypot((r["lon"] - lon) * kx, (r["lat"] - lat) * 111320.0)
                if d < best_d:
                    best, best_d = r, d
    return best
