"""adapter/space.py after the first drive: paving cut by the carriageways (no dirt on the streets, smooth edges), the
area's lamp lenses dimmed, the mapped plazas levelled. Stand-ins for upstream's modules, as test_space_integration."""
import importlib.util
import math
import sys
import types
from pathlib import Path

import numpy as np
import pytest
import shapely

from urbiq.pack import ROOT
IN = (-33.4430, -70.6537)               # Plaza de la Constitucion (inside the area)
FAR = (-33.30, -70.40)


class Frame:
    def __init__(self, lat, lon):
        self.lat0, self.lon0, self.kx = lat, lon, np.cos(np.radians(lat)) * 111320.0

    def enu_to_geodetic(self, e, n, h):
        return self.lat0 + np.asarray(n) / 111320.0, self.lon0 + np.asarray(e) / self.kx, h

    def geodetic_to_enu(self, lat, lon, h):
        return (np.asarray(lon) - self.lon0) * self.kx, (np.asarray(lat) - self.lat0) * 111320.0, np.asarray(h) - 550.0


def _merge(a, b):
    return b if a is None else a


def _ring_dist(ring, pts):
    r = shapely.LinearRing(ring)
    return np.array([r.distance(shapely.Point(p)) for p in pts])


@pytest.fixture(scope="module")
def space():
    fake = {
        "santiago": types.SimpleNamespace(ON=True),
        "dnp": types.SimpleNamespace(hypot=np.hypot, sq=np.square, lstsq=np.linalg.lstsq, matmul=np.matmul, cos=np.cos,
                                     sin=np.sin),
        "dmath": types.SimpleNamespace(cos=math.cos, atan2=math.atan2),
        "plazas": types.SimpleNamespace(merge=_merge),
        "polygon": types.SimpleNamespace(contains_points=lambda ring, pts: shapely.contains_xy(
            shapely.Polygon(ring), np.asarray(pts)[:, 0], np.asarray(pts)[:, 1])),
        "busyard": types.SimpleNamespace(_ring_dist=_ring_dist),
        "dem": types.SimpleNamespace(zoom_for=lambda lat, m: 16),
    }
    saved = {k: sys.modules.get(k) for k in fake}
    sys.modules.update({k: types.ModuleType(k) for k in fake})
    for k, ns in fake.items():
        sys.modules[k].__dict__.update(vars(ns))
    spec = importlib.util.spec_from_file_location("sclspace_polish", ROOT / "adapter" / "space.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod
    for k, m in saved.items():
        if m is None:
            sys.modules.pop(k, None)
        else:
            sys.modules[k] = m


def test_grid_triangles_cover_the_polygon_counter_clockwise(space):
    poly = shapely.Polygon([(0, 0), (30, 0), (30, 5), (5, 25), (0, 25)])
    P, T = space._tris(poly, 8.0)
    a = P[T]
    u, v = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]
    area2 = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    assert (area2 > 0).all()
    assert abs(area2.sum() / 2 - poly.area) < 1e-3


def test_paving_stops_short_of_the_carriageway(space, monkeypatch):
    lat, lon = IN
    fr = Frame(lat, lon)
    # a pedestrian street 6 m wide along x, crossed by a 10 m road along y = 0 at x = 50
    line = np.array([[lon, lat], [lon + 100 / fr.kx, lat]])
    bb = (line[:, 0].min(), lat - 1e-4, line[:, 0].max(), lat + 1e-4)
    item = (bb, [line], "bne_urbiq_scl_paving_paseo", (2.0, 2.0), 6.0)
    monkeypatch.setattr(space, "_paving", lambda: [item])
    monkeypatch.setattr(space, "road_lines", lambda frame, box, md: [(np.array([[50.0, -40.0], [50.0, 40.0]]), 5.0)])
    flat = lambda la, lo: np.full(np.shape(la), 550.0)      # noqa: E731
    P, T, UV, mats, I = space.with_paving(None, fr, (0, -20, 100, 20), flat, (0.0, -20.0, 0.0), md=object())
    assert mats == ["bne_urbiq_scl_paving_paseo"]
    xy = P[:, :2] + [0.0, -20.0]
    assert (np.abs(xy[:, 0] - 50.0) >= 5.0 + space.CUT_M - 1e-6).all()       # no point on the road (+ the margin)
    a = xy[T]
    area = np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1])
                  - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])).sum() / 2
    assert abs(area - 6.0 * (100.0 - 2 * (5.0 + space.CUT_M))) < 1.0         # the street, flat ends cut exactly
    assert np.allclose(P[:, 2], space.LIFT_M)


def test_no_kit_on_a_carriageway(space, monkeypatch):
    lat, lon = IN
    fr = Frame(lat, lon)
    # three railing panels along x from x = 0, 2.5, 5 (2.5 m each) and a bench at x = 20; a 6 m road along x = 6
    xs = np.array([0.0, 2.5, 5.0, 20.0])
    kit = (np.array(["scl_railing", "scl_railing", "scl_railing", "bench"], object), lon + xs / fr.kx, np.full(4, lat),
           np.zeros(4), np.zeros(4), np.array(["r", "r", "r", "bench"], object))
    monkeypatch.setattr(space, "_kit", lambda: kit)
    monkeypatch.setattr(space, "_kit_groups", lambda: {"scl_railing": {"height_m": 1.1, "length_m": 2.5},
                                                       "bench": {"height_m": 0.9}})
    monkeypatch.setattr(space, "road_lines", lambda frame, box, md: [(np.array([[6.0, -40.0], [6.0, 40.0]]), 3.0)])
    flat = lambda la, lo: np.full(np.shape(la), 550.0)      # noqa: E731
    assert len(space.rows(fr, (-50, -50, 50, 50), flat, [])) == 4
    got = space.rows(fr, (-50, -50, 50, 50), flat, [], md=object())
    assert [r[1] for r in got] == [0.0, 20.0]               # the panels reaching x 3..9 left out


def test_lamp_lenses_dimmed_inside_the_area_only(space):
    fr = Frame(*IN)
    far = Frame(*FAR)
    rows = [["lamplens", 0.0, 0.0, 9.0, 0.0, 1.0, 1.0, 0.0], ["streetlight", 0.0, 0.0, 0.0, 0.0, 1.0, 9.0, 0.0]]
    space.dim_lenses(fr, rows)
    assert rows[0][0] == "scl_lamplens" and rows[1][0] == "streetlight" and rows[0][1:] == [0.0, 0.0, 9.0, 0.0, 1.0,
                                                                                            1.0, 0.0]
    rows = [["lamplens", 0.0, 0.0, 9.0, 0.0, 1.0, 1.0, 0.0]]
    space.dim_lenses(far, rows)
    assert rows[0][0] == "lamplens"


class Dem:
    """A plane falling 8 % to the east with a 3 m bump in the middle."""

    def __init__(self, lat, lon):
        self.fr = Frame(lat, lon)

    def sample(self, la, lo, zoom):
        x, y, _ = self.fr.geodetic_to_enu(la, lo, np.zeros(np.shape(la)))
        return 500.0 - 0.08 * x + 3.0 * np.exp(-(x * x + y * y) / 200.0)


def test_plaza_levelled_inside_blended_at_its_edge(space, monkeypatch):
    lat, lon = IN
    fr = Frame(lat, lon)
    sq = np.array([[-40, -40], [40, -40], [40, 40], [-40, 40], [-40, -40]], np.float64)
    ring = np.c_[lon + sq[:, 0] / fr.kx, lat + sq[:, 1] / 111320.0]
    bb = (ring[:, 0].min(), ring[:, 1].min(), ring[:, 0].max(), ring[:, 1].max())
    monkeypatch.setattr(space, "_flat_items", lambda: [(bb, ring, "p")])
    space._FLAT.clear()
    dem = Dem(lat, lon)
    xs = np.array([0.0, 20.0, -39.5, 60.0])
    la, lo, _ = fr.enu_to_geodetic(xs, np.zeros(4), 0)
    z = dem.sample(la, lo, 16)
    got = space.level(dem, z, la, lo)
    assert abs(got[0] - 500.0) < 0.2 and abs(got[1] - (500.0 - space.FLAT_SLOPE * 20.0)) < 0.2   # on the plane
    assert abs(got[2] - z[2]) < 0.2 and got[3] == z[3]                    # the edge blends, outside untouched
    far = Frame(*FAR)
    la, lo, _ = far.enu_to_geodetic(xs, np.zeros(4), 0)
    assert space.level(dem, z, la, lo) is z
    assert space.level(None, z, la, lo) is z
    centre = fr.enu_to_geodetic(np.array(0.0), np.array(0.0), 0)[:2]
    assert space.level(dem, 503.0, *centre) == pytest.approx(500.0, abs=0.2)          # (a scalar)
    assert space.level(dem, 512.0, *centre) == pytest.approx(508.0, abs=0.2)          # (40 m in: 4 m at most, 1:10)
