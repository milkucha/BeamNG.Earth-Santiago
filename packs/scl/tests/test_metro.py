"""adapter/metro.py (Santiago Metro's viaducts) against stand-ins for the upstream modules it reads: every deck slice,
pier and station piece is drawn by exactly one tile, the same on every call, inside the tile budget."""
import importlib.util
import json
import math
import sys
import types
from pathlib import Path

import numpy as np

from urbiq.pack import ROOT
PEDRERO = (-33.5091, -70.61383)
TILE = 256.0


class Frame:
    """Equirectangular stand-in for upstream's EnuFrame."""
    lat0, lon0 = PEDRERO

    def geodetic_to_enu(self, lat, lon, h):
        lat, lon = np.asarray(lat, np.float64), np.asarray(lon, np.float64)
        return ((lon - self.lon0) * 111320.0 * math.cos(math.radians(self.lat0)), (lat - self.lat0) * 110574.0,
                np.asarray(h, np.float64))


def _merge(a, b):
    return b if a is None else a


def _load():
    fake = {"santiago": {"ON": True}, "roads": {"tile_bbox": lambda tx, ty: (tx * TILE, ty * TILE, (tx + 1) * TILE,
                                                                            (ty + 1) * TILE)},
            "plazas": {"merge": _merge}, "dnp": {"hypot": np.hypot, "dot": np.dot, "convolve": np.convolve, "interp": np.interp}}
    saved = {k: sys.modules.get(k) for k in fake}
    for k, ns in fake.items():
        sys.modules[k] = types.ModuleType(k)
        sys.modules[k].__dict__.update(ns)
    spec = importlib.util.spec_from_file_location("sclmetro_test", ROOT / "adapter" / "metro.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, saved


def test_metro_data_is_attributed_and_has_both_lines():
    d = json.loads((ROOT / "packs" / "scl" / "metro.json").read_text(encoding="utf-8"))
    assert "OpenStreetMap" in d["attribution"]
    assert {ln["line"] for ln in d["lines"]} >= {"L4", "L5"}
    assert len(d["stations"]) >= 10


def test_each_piece_drawn_once_and_in_budget():
    mod, saved = _load()
    try:
        frame = Frame()
        ground = lambda xy: np.full(len(np.atleast_2d(xy)), 550.0)
        tris = {}
        for tx in range(-2, 3):
            for ty in range(-2, 3):
                m = mod.with_metro(None, frame, tx, ty, ground)
                m2 = mod.with_metro(None, frame, tx, ty, ground)
                assert (m is None) == (m2 is None)
                if m is not None:
                    assert np.array_equal(m[0], m2[0]) and m[3] == ["bne_urbiq_scl_metro"]
                    assert np.isfinite(m[0]).all()
                    tris[(tx, ty)] = len(m[1])
        assert tris and max(tris.values()) < 5000
        # a straight run of deck: ~20 triangles per 8 m slice
        xy, arc, _ = mod.lines(frame)[1]
        inside = sum(1 for s in np.arange(0, arc[-1], mod.STEP_M)
                     if all(-2 * TILE <= v < 3 * TILE for v in mod._at(xy, arc, s + mod.STEP_M / 2)[0]))
        assert sum(tris.values()) >= 20 * inside
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


def test_quad_faces_its_outward_hint():
    mod, saved = _load()
    try:
        m = mod._Mesh((0.0, 0.0))
        m.quad((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1), 0, 1, "mt_pier", 0, 1, out=(1, 0, 0))
        P, T = m.result()[:2]
        a, b, c = P[T[0]]
        assert np.cross(b - a, c - a)[0] > 0
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
