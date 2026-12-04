"""Landmarks group E (task landmarks_e): the Edificios Turri, the Facultad de Derecho, and the Mapocho bridges Puente
del Arzobispo, Pio Nono and Los Carros (packs/scl/code/landmarks/pieces_lx.py, sheet bne_urbiq_scl_lm_lx_a, adapter/santiago.on_bridge).

lx_outlines.json holds the building keys' outlines as BeamNG.Earth's map serves them (Overture through upstream's
mapdata, OSM-derived, ODbL; tools/landmark_live.py) and the live outlines near them (the wrong-key check)."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from urbiq import area, atlas, landmarks, mesh, pack
from urbiq.landmarks import pieces, pieces_mid
from urbiq.mesh.building import LODS
from urbiq.model import Building
from urbiq.textures import bands

FIX = json.loads((Path(__file__).with_name("lx_outlines.json")).read_text(encoding="utf-8"))
BUILT = tuple(FIX["keys"])
BRIDGES = ("puente_arzobispo_o", "puente_arzobispo_e", "puente_pionono", "puente_los_carros")
KEYS = BUILT + BRIDGES
BASE, BOTTOM = 10.0, 8.5
FULL_MAX, LITE_MAX = 1500, 300


def _xy(ll, lat0, lon0):
    kx = 111320.0 * math.cos(math.radians(lat0))
    return np.array([((lo - lon0) * kx, (la - lat0) * 111320.0) for la, lo in ll])


def _ring(key):
    if key in FIX["keys"]:
        return _xy(FIX["keys"][key]["outline"], *FIX["keys"][key]["centre"])
    e = landmarks.entry(key)
    return _xy(e["outline"], *e["match"])


def drawn(key, ring, lod):
    s = mesh.RecordingSink()
    d = landmarks.design(key, Building(ring=np.asarray(ring, float), lat=-33.45, lon=-70.6, seed=0.37))
    landmarks.draw(s, ring, d, BASE, BOTTOM, lod)
    return s


def _adapter_key(ll):
    lat0 = sum(p[0] for p in ll) / len(ll)
    lon0 = sum(p[1] for p in ll) / len(ll)
    poly = Polygon(_xy(ll, lat0, lon0))
    best, bd = None, float("inf")
    for k, la, lo in landmarks.points():
        x, y = _xy([(la, lo)], lat0, lon0)[0]
        if abs(x) > 500 or abs(y) > 500 or not poly.contains(Point(x, y)):
            continue
        if poly.area > 4.0 * float(landmarks.entry(k)["area_m2"]):
            continue
        if math.hypot(x, y) < bd:
            best, bd = k, math.hypot(x, y)
    return best


def test_keys_and_area():
    assert set(KEYS) <= set(landmarks.keys())
    for k in KEYS:
        assert area.in_area(*landmarks.entry(k)["match"]), k
    for k in BUILT:
        assert landmarks.entry(k)["overture_id"] == FIX["keys"][k]["id"], k
    for k in BRIDGES:
        e = landmarks.entry(k)
        assert e["standalone"] and e["bridge"] and len(e["outline"]) == 4


@pytest.mark.parametrize("key", KEYS)
def test_skins_are_ours_or_tiles(key):
    for part in landmarks.entry(key)["parts"]:
        assert part["type"] in pieces.PIECES
        sks = ([part["skin"]] if "skin" in part else []) + list((part.get("skins") or {}).values())
        for sk in sks:
            sp = pieces_mid._norm(sk)
            if "band" in sp:
                b = atlas.band(sp["band"])
                assert sp["band"].startswith("lx_") or sp["band"].startswith("pw_reja"), sp
                assert sp["band"] in bands.DRAW and 0 <= int(sp.get("bay", 0)) < b.bays
            else:
                assert sp["tile"] in atlas.materials()


def test_sheet():
    names = list(atlas.sheets()["bne_urbiq_scl_lm_lx_a"]["bands"])
    assert len(names) <= atlas.SLOTS and all(n.startswith("lx_") for n in names)
    assert all(bands.DRAW[n].__module__ == "urbiq.textures.bands.lx_e" for n in names)


@pytest.mark.parametrize("key", BUILT)
def test_match_point_in_its_live_outline(key):
    e = landmarks.entry(key)
    poly = Polygon(_xy(FIX["keys"][key]["outline"], *e["match"]))
    assert poly.contains(Point(0.0, 0.0))
    assert 0.9 < poly.area / float(e["area_m2"]) < 1.1
    assert _adapter_key(FIX["keys"][key]["outline"]) == key


def test_no_neighbour_takes_a_key():
    mine = {FIX["keys"][k]["id"] for k in BUILT}
    for i, ll in FIX["near"].items():
        if i not in mine:
            assert _adapter_key(ll) not in KEYS, i


def test_heights():
    for k in ("turri_o", "turri_c", "turri_e"):
        assert landmarks.height(k) == pytest.approx(39.0)        # the roof boards
    assert landmarks.height("turri_e_back") == pytest.approx(31.5)
    assert 20.0 <= landmarks.height("derecho") <= 26.0
    for k in BRIDGES:
        assert landmarks.height(k) <= 8.0, k


@pytest.mark.parametrize("key", KEYS)
def test_budgets_lods_determinism(key):
    ring = _ring(key)
    full, lite = drawn(key, ring, "full"), drawn(key, ring, "lite")
    assert 0 < full.tri_count <= FULL_MAX, (key, full.tri_count)
    assert 0 < lite.tri_count <= min(LITE_MAX, full.tri_count), (key, lite.tri_count)
    for lod in LODS:
        a, b = drawn(key, ring, lod), drawn(key, ring.copy(), lod)
        assert a.P == b.P and np.isfinite(np.array(a.P)).all()


@pytest.mark.parametrize("key", BRIDGES)
def test_bridges_hang_off_the_deck_and_keep_the_road_free(key):
    """z = 0 is the road: nothing reaches more than 2 m under it (the DEM's channel is shallow). Collision: the
    small end solids within 2 m of the bridge's ends and, for the footbridge, its own slab under the walk; nothing
    over the river's span or the lanes."""
    ring = _ring(key)
    full = drawn(key, ring, "full")
    z = np.array(full.P[2::3]) - BASE
    assert z.min() >= -2.0 - 1e-6
    coll = drawn(key, ring, "collision")
    assert coll.tri_count > 0
    d = landmarks.design(key, Building(ring=ring, lat=-33.45, lon=-70.6, seed=0.37))
    _, fr = landmarks.prepared(key, ring, d)
    P = np.array(coll.P).reshape(-1, 3)
    s = P[:, :2] @ np.array(fr.t)
    span = (s > fr.smin + 2.0) & (s < fr.smax - 2.0)
    if key == "puente_los_carros":
        assert (P[span, 2] - BASE <= 0.0).all() and (P[span, 2] - BASE >= -0.7 - 1e-6).all()
    else:
        assert not span.any()


class _Spec:
    def __init__(self, key, ring):
        self.ring = ring
        self.scl = landmarks.design(key, Building(ring=ring, lat=-33.45, lon=-70.6, seed=0.37))


def _adapter():
    """adapter/santiago.py loaded on its own (upstream's dnp stubbed by numpy when it is not on the path)."""
    import importlib.util
    import types
    sys.modules.setdefault("dnp", types.SimpleNamespace(hypot=np.hypot, dot=np.dot, sq=np.square, matmul=np.matmul, interp=np.interp))
    spec = importlib.util.spec_from_file_location("scl_adapter_santiago",
                                                  pack.ROOT / "adapter" / "santiago.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_on_bridge_takes_the_decks_rectangle_and_height():
    """on_bridge, the pure part: the decks crossing the outline set the ring across and the base."""
    santiago = _adapter()
    ring = np.array([[-20.0, -5.0], [20.0, -5.0], [20.0, 5.0], [-20.0, 5.0]])
    sp = _Spec("puente_arzobispo_o", ring.copy())
    deck = (np.array([[-30.0, 1.0], [30.0, 1.0]]), np.array([551.0, 552.0]), 7.0)
    other = (np.array([[-30.0, 12.0], [30.0, 12.0]]), np.array([540.0, 540.0]), 7.0)      # the twin deck
    santiago.on_bridge(sp, [deck, other])
    assert sp.scl.extras["deck_z"] == pytest.approx(551.5, abs=0.2)
    ys = sorted(set(np.round(sp.ring[:, 1], 6)))
    assert ys == pytest.approx([1.0 - 3.5 - 0.45, 1.0 + 3.5 + 0.45])
    assert sorted(set(np.round(sp.ring[:, 0], 6))) == pytest.approx([-20.0, 20.0])
    sp2 = _Spec("turri_e_back", ring.copy())
    santiago.on_bridge(sp2, [deck])
    assert "deck_z" not in sp2.scl.extras and np.array_equal(sp2.ring, ring)
