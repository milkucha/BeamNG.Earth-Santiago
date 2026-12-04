"""Shared helpers of a landmark batch's tests (docs/city_tool/MODELER.md, step 6): the live outlines of the batch's
fixture (tools/landmark_outlines.py) as local rings, a landmark drawn at a lod, and the adapter's own matching
(adapter/santiago.py landmark_of, loaded with a stand-in for upstream's dnp) so a test proves the hook, not a copy of it.
The older batches (test_lx.py, test_malls.py ...) each carry their own copies of these; new batches import this."""
import importlib.util
import json
import math
import sys
import types
from pathlib import Path

import numpy as np

from urbiq import landmarks, mesh
from urbiq.model import Building

ROOT = Path(__file__).resolve().parents[4]
BASE, BOTTOM = 10.0, 8.5


def fixture(name: str) -> dict:
    return json.loads((Path(__file__).with_name(name)).read_text(encoding="utf-8"))


def local(ll, lat0, lon0):
    """[[lat, lon], ...] as an (n, 2) array of metres east and north of (lat0, lon0)."""
    kx = 111320.0 * math.cos(math.radians(lat0))
    return np.array([((lo - lon0) * kx, (la - lat0) * 111320.0) for la, lo in ll])


def ring_of(fix: dict, key: str) -> np.ndarray:
    return local(fix["keys"][key]["outline"], *fix["keys"][key]["centre"])


def drawn(key: str, ring, lod: str, seed: float = 0.37) -> mesh.RecordingSink:
    s = mesh.RecordingSink()
    d = landmarks.design(key, Building(ring=np.asarray(ring, float), lat=-33.45, lon=-70.6, seed=seed))
    landmarks.draw(s, ring, d, BASE, BOTTOM, lod)
    return s


def load_adapter():
    """adapter/santiago.py as a module (upstream's dnp stood in for), or None-safe for the caller to restore."""
    saved = sys.modules.get("dnp")
    sys.modules["dnp"] = types.SimpleNamespace(hypot=np.hypot, dot=np.dot)
    try:
        spec = importlib.util.spec_from_file_location("santiago_adapter_test", ROOT / "adapter" / "santiago.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        if saved is None:
            sys.modules.pop("dnp", None)
        else:
            sys.modules["dnp"] = saved
    return mod


class Frame:
    """A flat anchor frame at (lat0, lon0): what the adapter's landmark_of needs of upstream's EnuFrame."""

    def __init__(self, lat0, lon0, h0=0.0):
        self.lat0, self.lon0, self.h0 = lat0, lon0, h0

    def geodetic_to_enu(self, lat, lon, h):
        kx = 111320.0 * math.cos(math.radians(self.lat0))
        return ((np.asarray(lon) - self.lon0) * kx, (np.asarray(lat) - self.lat0) * 111320.0, np.asarray(h))


def hook_key(santiago, outline_ll, frame=None):
    """The landmark key the adapter gives a live outline [[lat, lon], ...] (its ring's vertex mean as the match point)."""
    ll = np.asarray(outline_ll, float)
    frame = frame or Frame(*ll.mean(0))
    e, n, _ = frame.geodetic_to_enu(ll[:, 0], ll[:, 1], np.zeros(len(ll)))
    if not (e[0] == e[-1] and n[0] == n[-1]):
        e, n = np.append(e, e[0]), np.append(n, n[0])
    return santiago.landmark_of(frame, float(e[:-1].mean()), float(n[:-1].mean()), e, n)
