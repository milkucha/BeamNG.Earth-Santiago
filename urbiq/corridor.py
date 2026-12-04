"""The corridor: its axis (Alameda - Providencia - Apoquindo) and where a point sits along it.

axis.json (the pack): {"axis": [[lon, lat], ...] west to east, "buffer_m": 600, "refs": {name: chainage m}}
heritage_osm.json (the pack, OSM polygons, ODbL): {"zones": [{"name": ..., "ring": [[lon, lat], ...]}, ...]} (may be absent)
"""
import json
import math
from functools import lru_cache

import numpy as np

from urbiq.atlas import ASSETS

R = 6371008.8


class Corridor:
    def __init__(self, axis_lonlat, buffer_m: float, refs: dict[str, float], heritage=()):
        ll = np.asarray(axis_lonlat, np.float64)
        self.lat0, self.lon0 = float(ll[:, 1].mean()), float(ll[:, 0].mean())
        self._kx = math.cos(math.radians(self.lat0)) * R * math.pi / 180.0
        self._ky = R * math.pi / 180.0
        self.xy = self._to_xy(ll[:, 1], ll[:, 0])
        d = np.diff(self.xy, axis=0)
        self._len = np.hypot(d[:, 0], d[:, 1])
        self._s0 = np.concatenate(([0.0], np.cumsum(self._len)))
        self.length = float(self._s0[-1])
        self.buffer_m = float(buffer_m)
        self.refs = {k: float(v) for k, v in refs.items()}
        self.bbox = (float(ll[:, 1].min()) - self.buffer_m / self._ky, float(ll[:, 0].min()) - self.buffer_m / self._kx,
                     float(ll[:, 1].max()) + self.buffer_m / self._ky, float(ll[:, 0].max()) + self.buffer_m / self._kx)
        self.heritage = [(h["name"], self._to_xy(np.asarray(h["ring"])[:, 1], np.asarray(h["ring"])[:, 0]))
                         for h in heritage]
        self._hbox = [(*r.min(0), *r.max(0)) for _, r in self.heritage]    # (test the boxes first)

    def _to_xy(self, lat, lon) -> np.ndarray:
        return np.column_stack(((np.asarray(lon, np.float64) - self.lon0) * self._kx,
                                (np.asarray(lat, np.float64) - self.lat0) * self._ky))

    def locate(self, lat: float, lon: float) -> tuple[float, float] | None:
        """(chainage m from the west end, offset m: north / left of the axis positive), or None outside the corridor."""
        if not (self.bbox[0] <= lat <= self.bbox[2] and self.bbox[1] <= lon <= self.bbox[3]):
            return None
        p = self._to_xy([lat], [lon])[0]
        a, d = self.xy[:-1], np.diff(self.xy, axis=0)
        t = np.clip(((p - a) * d).sum(1) / np.maximum(self._len ** 2, 1e-9), 0.0, 1.0)
        q = a + d * t[:, None]
        dist = np.hypot(*(p - q).T)
        i = int(dist.argmin())
        if dist[i] > self.buffer_m:
            return None
        side = d[i, 0] * (p[1] - a[i, 1]) - d[i, 1] * (p[0] - a[i, 0])
        return float(self._s0[i] + t[i] * self._len[i]), float(math.copysign(dist[i], side))

    def heritage_at(self, lat: float, lon: float) -> str | None:
        """The name of the OSM heritage polygon (heritage_osm.json) holding the point."""
        x, y = self._to_xy([lat], [lon])[0]
        for (name, ring), (x0, y0, x1, y1) in zip(self.heritage, self._hbox):
            if x0 <= x <= x1 and y0 <= y <= y1 and _inside(ring, x, y):
                return name
        return None


def _inside(ring: np.ndarray, x: float, y: float) -> bool:
    x0, y0 = ring[:, 0], ring[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    cross = (y0 > y) != (y1 > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
    return bool(np.count_nonzero(cross & (x < xi)) % 2)


@lru_cache(maxsize=1)
def load() -> Corridor:
    a = json.loads((ASSETS / "axis.json").read_text(encoding="utf-8"))
    op = ASSETS / "heritage_osm.json"
    heritage = json.loads(op.read_text(encoding="utf-8"))["zones"] if op.exists() else ()
    return Corridor(a["axis"], a["buffer_m"], a["refs"], heritage)
