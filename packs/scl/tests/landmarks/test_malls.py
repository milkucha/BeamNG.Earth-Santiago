"""The shopping malls (task malls: Parque Arauco, Alto Las Condes, Apumanque, Mall Plaza Los Dominicos, Mall Plaza
Egana, Florida Center, Mall Plaza Vespucio, Mall Plaza Tobalaba, Mall Paseo Quilin, Mall Plaza Alameda, Arauco
Estacion, Mall del Centro, Portal La Reina; sheets bne_urbiq_scl_lm_ml_*) on their live-map outlines.

ml_outlines.json holds each key's outline as BeamNG.Earth's map serves it (Overture 2026-10-21.0 through upstream's
mapdata; OSM-derived, ODbL), simplified to <= 32 corners within 3 % of its area, the full ring's vertex mean, and every
live outline within 150 m of a match point (the wrong-key check). tools/landmark_live.py fetches them afresh."""
import json
import math
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from urbiq import area, atlas, landmarks, mesh
from urbiq.landmarks import pieces, pieces_mid
from urbiq.mesh.building import LODS
from urbiq.model import Building
from urbiq.textures import bands
from urbiq.textures.bands import ml_names

FIX = json.loads((Path(__file__).with_name("ml_outlines.json")).read_text(encoding="utf-8"))
KEYS = tuple(FIX["keys"])
AREA_MAX = 4.0              # (adapter/santiago.py)
FULL_MAX, LITE_MAX = 1500, 300
BASE, BOTTOM = 10.0, 8.5
NAMED = {"parque_arauco": "PARQUE ARAUCO", "alto_las_condes": "ALTO LAS CONDES", "apumanque": "APUMANQUE",
         "plaza_los_dominicos": "MALL PLAZA LOS DOMINICOS", "plaza_egana": "MALL PLAZA EGAÑA",
         "florida_center": "FLORIDA CENTER", "plaza_vespucio": "MALL PLAZA VESPUCIO",
         "plaza_tobalaba": "MALL PLAZA TOBALABA", "paseo_quilin": "MALL PASEO QUILÍN",
         "plaza_alameda": "MALL PLAZA ALAMEDA", "arauco_estacion": "ARAUCO ESTACIÓN",
         "mall_del_centro": "MALL DEL CENTRO", "portal_la_reina": "PORTAL LA REINA",
         "parque_arauco_parking": "ESTACIONAMIENTOS", "portal_la_reina_parking": "ESTACIONAMIENTOS"}


def _xy(ll, lat0, lon0):
    kx = 111320.0 * math.cos(math.radians(lat0))
    return np.array([((lo - lon0) * kx, (la - lat0) * 111320.0) for la, lo in ll])


def _ring(key):
    return _xy(FIX["keys"][key]["outline"], *FIX["keys"][key]["centre"])


def drawn(key, ring, lod):
    s = mesh.RecordingSink()
    d = landmarks.design(key, Building(ring=np.asarray(ring, float), lat=-33.45, lon=-70.6, seed=0.37))
    landmarks.draw(s, ring, d, BASE, BOTTOM, lod)
    return s


def _adapter_key(ll):
    """adapter/santiago.py landmark_of on an outline [[lat, lon], ...] (as packs/scl/tests/landmarks/test_d.py)."""
    lat0 = sum(p[0] for p in ll) / len(ll)
    lon0 = sum(p[1] for p in ll) / len(ll)
    poly = Polygon(_xy(ll, lat0, lon0))
    best, bd = None, float("inf")
    for k, la, lo in landmarks.points():
        x, y = _xy([(la, lo)], lat0, lon0)[0]
        if abs(x) > 500 or abs(y) > 500 or not poly.contains(Point(x, y)):
            continue
        if poly.area > AREA_MAX * float(landmarks.entry(k)["area_m2"]):
            continue
        if math.hypot(x, y) < bd:
            best, bd = k, math.hypot(x, y)
    return best


def _skins(part):
    out = [part["skin"]] if "skin" in part else []
    return out + list((part.get("skins") or {}).values())


def test_keys():
    assert len(KEYS) == 17 and set(KEYS) <= set(landmarks.keys())
    assert "costanera_mall" not in KEYS
    for k in KEYS:
        assert landmarks.entry(k)["overture_id"] == FIX["keys"][k]["id"], k


@pytest.mark.parametrize("key", KEYS)
def test_skins_are_ours_or_tiles(key):
    """Band skins name an ml_ band of the ml sheets, drawn by an ml_ module; tiles exist."""
    for part in landmarks.entry(key)["parts"]:
        assert part["type"] in pieces.PIECES
        for sk in _skins(part):
            sp = pieces_mid._norm(sk)
            if "band" in sp:
                b = atlas.band(sp["band"])
                assert sp["band"].startswith("ml_") and b.material.startswith("bne_urbiq_scl_lm_ml_"), (key, sp)
                assert bands.DRAW[sp["band"]].__module__.startswith("urbiq.textures.bands.ml_"), sp
                assert 0 <= int(sp.get("bay", 0)) < b.bays
            else:
                assert sp["tile"] in atlas.materials(), (key, sp)


def test_sheets():
    mine = [m for m in atlas.materials() if m.startswith("bne_urbiq_scl_lm_ml_")]
    assert len(mine) == 2
    for m in mine:
        names = list(atlas.sheets()[m]["bands"])
        assert len(names) <= atlas.SLOTS and all(n.startswith("ml_") for n in names)


@pytest.mark.parametrize("key", sorted(NAMED))
def test_each_mall_wears_its_own_name(key):
    decals = [p for p in landmarks.entry(key)["parts"] if p["type"] == "decal"]
    assert len(decals) == 1, key
    sk = decals[0]["skin"]
    assert ml_names.NAMES[sk["band"]][int(sk["bay"])][0] == NAMED[key]
    assert decals[0]["w"] / (decals[0]["z1"] - decals[0]["z0"]) == pytest.approx(8.0)     # the bay's 24 x 3 m


@pytest.mark.parametrize("key", KEYS)
def test_match_point_inside_its_live_outline(key):
    e = landmarks.entry(key)
    lat, lon = e["match"]
    poly = Polygon(_xy(FIX["keys"][key]["outline"], lat, lon))
    assert poly.contains(Point(0.0, 0.0)), key
    assert 0.9 < poly.area / float(e["area_m2"]) < 1.1, (key, poly.area)
    c = FIX["keys"][key]["centre"]
    if Polygon(_xy(FIX["keys"][key]["outline"], *c)).contains(Point(0.0, 0.0)):
        assert abs(lat - c[0]) < 2e-6 and abs(lon - c[1]) < 2e-6, key
    assert landmarks.match(lat, lon) == key


def test_each_key_takes_exactly_its_outline():
    for k in KEYS:
        assert _adapter_key(FIX["keys"][k]["outline"]) == k, k
    mine = {FIX["keys"][k]["id"] for k in KEYS}
    for i, ll in FIX["near"].items():
        if i in mine:
            continue
        assert _adapter_key(ll) not in KEYS, (i, _adapter_key(ll))


def test_all_inside_the_area():
    for k in KEYS:
        assert area.in_area(*landmarks.entry(k)["match"]), k


def test_heights():
    h = landmarks.height
    for k in KEYS:
        assert 9.0 <= h(k) <= 30.0, (k, h(k))
    assert h("mall_del_centro") > h("arauco_estacion_paseo")


@pytest.mark.parametrize("key", KEYS)
def test_budgets_and_lods_on_the_live_outlines(key):
    ring = _ring(key)
    full, lite = drawn(key, ring, "full"), drawn(key, ring, "lite")
    assert 0 < full.tri_count <= FULL_MAX, (key, full.tri_count)
    assert 0 < lite.tri_count <= min(LITE_MAX, full.tri_count), (key, lite.tri_count)
    zf, zl = max(full.P[2::3]) - BASE, max(lite.P[2::3]) - BASE
    assert zl >= 0.85 * zf and abs(zf - landmarks.height(key)) < 0.05, (key, zl, zf)
    for lod in LODS:
        a, b = drawn(key, ring, lod), drawn(key, ring.copy(), lod)
        assert a.P == b.P and np.isfinite(np.array(a.P)).all()


@pytest.mark.parametrize("key", KEYS)
def test_front_parts_stand_on_the_outline(key):
    """The atrium, anchor blocks and canopies sit on the live outline's front: their footprint is at least 70 % inside
    the outline grown by 5 m (they stand proud of the facade by a few metres, never out in the street)."""
    ring = _ring(key)
    got = landmarks.prepared(key, ring, landmarks.design(key, Building(ring=ring, lat=-33.45, lon=-70.6, seed=0.37)))
    p, fr = got
    poly = Polygon(p).buffer(5.0)
    for part in landmarks.entry(key)["parts"]:
        if part["type"] != "stage":
            continue
        r = pieces_mid._stage_ring(type("C", (), {"fr": fr})(), part)
        q = Polygon(r)
        assert q.intersection(poly).area >= 0.7 * q.area, (key, part["s"])


def test_site_tile_budget():
    """Parque Arauco and Portal La Reina are several outlines on one site: together within a tile's budget."""
    for site in ("parque_arauco", "portal_la_reina"):
        keys = [k for k in KEYS if k.startswith(site)]
        full = sum(drawn(k, _ring(k), "full").tri_count for k in keys)
        assert full <= 2500, (site, full)
