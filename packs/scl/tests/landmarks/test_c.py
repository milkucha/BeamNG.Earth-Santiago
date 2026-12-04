"""The landmarks of task landmarks_c (packs/scl/code/landmarks/pieces_east2.py, sheets bne_urbiq_scl_lm_c_*, tiles_lm_c.yaml): their
match points, heights from the references, budgets, and (when MAIN/out/landmarks_c/rings_live.json is at hand: the
live map's outlines, fetched through upstream's mapdata) that each live outline holds its own match point and is
matched to its landmark as the adapter matches (adapter/santiago.py landmark_of: a point inside the ring, nearest
its centre, the ring at most AREA_MAX times the landmark's area)."""
import json
import math
import os
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from urbiq import landmarks, mesh, pack
from urbiq.landmarks import pieces, pieces_east2
from urbiq.mesh.building import LODS
from urbiq.model import Building

KEYS = ("santa_lucia_neptuno", "santa_lucia_terraza", "fuente_alemana", "tajamar_a", "tajamar_b", "tajamar_c",
        "tajamar_d", "torre_santa_maria", "consorcio", "cepal", "claro_arena", "hipico_tribuna", "hipico_tribuna_2",
        "hipico_tribuna_3", "teatro_oriente")
LIVE = Path(os.environ.get("SCL_MAIN") or pack.ROOT) / "out" / "landmarks_c" / "rings_live.json"
AREA_MAX = 4.0              # (adapter/santiago.py)
FULL_MAX, BOWL_MAX, LITE_MAX = 1500, 1500, 300
BASE, BOTTOM = 10.0, 8.5


def _xy(ll, lat0, lon0):
    kx = 111320.0 * math.cos(math.radians(lat0))
    return np.array([((lo - lon0) * kx, (la - lat0) * 111320.0) for lo, la in ll])


def _live():
    return json.loads(LIVE.read_text(encoding="utf-8"))


def drawn(key, ring, lod):
    s = mesh.RecordingSink()
    d = landmarks.design(key, Building(ring=np.asarray(ring, float), lat=-33.44, lon=-70.64, seed=0.37))
    landmarks.draw(s, ring, d, BASE, BOTTOM, lod)
    return s


def test_keys_and_pieces():
    assert set(KEYS) <= set(landmarks.keys())
    assert set(pieces_east2.PIECES) <= set(pieces.PIECES)
    for k in KEYS:
        for p in landmarks.entry(k)["parts"]:
            assert p["type"] in pieces.PIECES, (k, p["type"])


def test_new_footprints_match():
    """The live map's vertex means (the server's footprint centres) find their landmark."""
    for key, lat, lon in (("santa_lucia_neptuno", -33.4415869, -70.6438727),
                          ("santa_lucia_terraza", -33.4415684, -70.6439413),
                          ("tajamar_a", -33.4296139, -70.6234818), ("tajamar_b", -33.4294066, -70.6230690),
                          ("tajamar_c", -33.4297412, -70.6226774), ("tajamar_d", -33.4300736, -70.6229684),
                          ("torre_santa_maria", -33.4230815, -70.6222656), ("consorcio", -33.4191062, -70.5991662),
                          ("cepal", -33.4019025, -70.6005360), ("claro_arena", -33.3959293, -70.5007312),
                          ("hipico_tribuna", -33.4593086, -70.6704850), ("hipico_tribuna_2", -33.4601780, -70.6707197),
                          ("hipico_tribuna_3", -33.4610932, -70.6708941),
                          ("teatro_oriente", -33.4226269, -70.6129972), ("fuente_alemana", -33.4366306, -70.6363955)):
        assert landmarks.match(lat, lon) == key


def test_standalone_fountain_outline_is_its_match_point():
    e = landmarks.entry("fuente_alemana")
    assert e["standalone"] is True and e["overture_id"] is None
    lat, lon = np.asarray(e["outline"], float).mean(0)
    assert math.hypot((lat - e["match"][0]) * 111320.0, (lon - e["match"][1]) * 93000.0) < 1.0


def test_heights_from_the_references():
    assert landmarks.height("torre_santa_maria") == pytest.approx(110.0)
    assert 80.0 <= landmarks.height("tajamar_a") <= 88.0
    assert landmarks.height("tajamar_a") > landmarks.height("tajamar_c") > landmarks.height("tajamar_d") > \
        landmarks.height("tajamar_b")
    assert 55.0 <= landmarks.height("consorcio") <= 65.0
    assert 15.0 <= landmarks.height("santa_lucia_neptuno") <= 20.0
    assert 24.0 <= landmarks.height("claro_arena") <= 32.0
    assert 20.0 <= landmarks.height("hipico_tribuna") <= 28.0
    assert 6.0 <= landmarks.height("fuente_alemana") <= 10.0


@pytest.mark.skipif(not LIVE.exists(), reason="no live outlines (MAIN/out/landmarks_c/rings_live.json)")
def test_live_outlines_match_as_the_adapter_does():
    live = _live()
    pts = landmarks.points()
    for key, v in live.items():
        ll = v["ring"]
        lat0 = sum(p[1] for p in ll) / len(ll)
        lon0 = sum(p[0] for p in ll) / len(ll)
        ring = _xy(ll, lat0, lon0)
        poly = Polygon(ring)
        assert v["id"] == landmarks.entry(key)["overture_id"], key
        assert poly.area <= AREA_MAX * float(landmarks.entry(key)["area_m2"])
        inside = []
        for k, la, lo in pts:
            x, y = _xy([(lo, la)], lat0, lon0)[0]
            if poly.contains(Point(x, y)):
                inside.append((math.hypot(x, y), k))
        assert inside and min(inside)[1] == key, (key, sorted(inside)[:3])


@pytest.mark.skipif(not LIVE.exists(), reason="no live outlines")
@pytest.mark.parametrize("key", [k for k in KEYS if k != "fuente_alemana"])
def test_budgets_and_lods_on_the_live_outlines(key):
    ll = _live()[key]["ring"]
    ring = _xy(ll, sum(p[1] for p in ll) / len(ll), sum(p[0] for p in ll) / len(ll))
    full, lite = drawn(key, ring, "full"), drawn(key, ring, "lite")
    assert 0 < full.tri_count <= (BOWL_MAX if key == "claro_arena" else FULL_MAX), (key, full.tri_count)
    assert 0 < lite.tri_count <= min(LITE_MAX, full.tri_count), (key, lite.tri_count)
    zf, zl = max(full.P[2::3]) - BASE, max(lite.P[2::3]) - BASE
    assert zl >= 0.85 * zf and abs(zf - landmarks.height(key)) < 0.05
    for lod in LODS:
        a, b = drawn(key, ring, lod), drawn(key, ring.copy(), lod)
        assert a.P == b.P and np.isfinite(np.array(a.P)).all()


@pytest.mark.skipif(not LIVE.exists(), reason="no live outlines")
def test_bowl_roof_leaves_the_pitch_open():
    ll = _live()["claro_arena"]["ring"]
    ring = _xy(ll, sum(p[1] for p in ll) / len(ll), sum(p[0] for p in ll) / len(ll))
    s = drawn("claro_arena", ring, "full")
    mats = s.tris_by_material()
    assert mats.get("bne_urbiq_scl_lm_pitch", 0) > 0 and mats.get("bne_urbiq_scl_lm_steps", 0) > 0
    P = np.array(s.P).reshape(-1, 3)
    c = ring.mean(0)
    near = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) < 25.0          # over the pitch's middle: nothing but the turf
    assert (P[near, 2] < BASE + 1.0).all()
