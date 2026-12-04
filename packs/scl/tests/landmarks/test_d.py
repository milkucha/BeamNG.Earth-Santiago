"""The landmarks of task landmarks_d (Cementerio General, La Vega, Hipodromo Chile, La Chascona, the funicular's Pio
Nono station, the Museo Nacional de Historia Natural, the Museo de la Memoria, Lourdes, the Escuela de Artes y Oficios,
the Estadio Nacional, the Monumental, the Templo Votivo, the Bahai temple, the Santander Arena, the Colegio Pedro de
Valdivia; packs/scl/code/landmarks/pieces_d.py, sheets bne_urbiq_scl_lm_d_*, tiles_lm_d.yaml) on their live-map outlines.

lm_d_outlines.json holds each key's outline as BeamNG.Earth's map serves it (Overture 2026-10-21.0 through upstream's
mapdata; OSM-derived, ODbL), simplified to <= 24 corners within 3 % of its area, the full ring's vertex mean, and every
live outline within 150 m of one of them (the wrong-key check). tools/landmark_live.py fetches them afresh."""
import json
import math
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from urbiq import area, atlas, landmarks, mesh
from urbiq.landmarks import pieces, pieces_d, pieces_mid
from urbiq.mesh.building import LODS
from urbiq.model import Building
from urbiq.textures import bands

FIX = json.loads((Path(__file__).with_name("lm_d_outlines.json")).read_text(encoding="utf-8"))
KEYS = tuple(FIX["keys"])
OUTSIDE_AREA = {"hipodromo_tribuna", "hipodromo_tribuna_2", "votivo", "cementerio_hemiciclo_o"}  # Independencia, Maipu
AREA_MAX = 4.0              # (adapter/santiago.py)
FULL_MAX, LITE_MAX = 1500, 300
BASE, BOTTOM = 10.0, 8.5


def _xy(ll, lat0, lon0):
    kx = 111320.0 * math.cos(math.radians(lat0))
    return np.array([((lo - lon0) * kx, (la - lat0) * 111320.0) for la, lo in ll])


def _ring(key):
    ll = FIX["keys"][key]["outline"]
    lat0, lon0 = FIX["keys"][key]["centre"]
    return _xy(ll, lat0, lon0)


def drawn(key, ring, lod):
    s = mesh.RecordingSink()
    d = landmarks.design(key, Building(ring=np.asarray(ring, float), lat=-33.45, lon=-70.65, seed=0.37))
    landmarks.draw(s, ring, d, BASE, BOTTOM, lod)
    return s


def _adapter_key(ll):
    """adapter/santiago.py landmark_of on an outline [[lat, lon], ...]: the landmark whose match point lies inside it,
    nearest its vertex mean, unless the outline is over AREA_MAX times that landmark's area."""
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
    out += list((part.get("skins") or {}).values())
    if part.get("fascia"):
        out.append(part["fascia"])
    return out


def test_keys_and_pieces():
    assert len(KEYS) == 35 and set(KEYS) <= set(landmarks.keys())
    assert set(pieces_d.PIECES) <= set(pieces.PIECES)
    for k in KEYS:
        e = landmarks.entry(k)
        assert e["overture_id"] == FIX["keys"][k]["id"], k
        for p in e["parts"]:
            assert p["type"] in pieces.PIECES, (k, p["type"])


@pytest.mark.parametrize("key", KEYS)
def test_skins_are_ours_or_tiles(key):
    """Band skins name an ld_ band of the lm_d sheets, drawn by an lm_d_ module in its own colours; tiles exist."""
    for part in landmarks.entry(key)["parts"]:
        for sk in _skins(part):
            sp = pieces_mid._norm(sk)
            if "band" in sp:
                b = atlas.band(sp["band"])
                assert sp["band"].startswith("ld_") and b.material.startswith("bne_urbiq_scl_lm_d_"), (key, sp)
                assert bands.DRAW[sp["band"]].__module__.startswith("urbiq.textures.bands.lm_d_"), sp
                assert 0 <= int(sp.get("bay", 0)) < b.bays
            else:
                assert sp["tile"] in atlas.materials(), (key, sp)


def test_sheets_and_tiles():
    mine = [m for m in atlas.materials() if m.startswith("bne_urbiq_scl_lm_d_")]
    assert len(mine) == 3
    for m in mine:
        names = list(atlas.sheets()[m]["bands"])
        assert len(names) <= atlas.SLOTS and all(n.startswith("ld_") for n in names)
    for t in ("ld_steps_bw", "ld_vega_fascia", "ld_bahai_petal", "ld_track"):
        assert "bne_urbiq_scl_" + t in atlas.materials()


@pytest.mark.parametrize("key", KEYS)
def test_match_point_inside_its_live_outline(key):
    """The match point lies inside the live outline (the outline's vertex mean where that is inside it), the
    outline's area is the YAML's, and the 10 m match finds the key there."""
    e = landmarks.entry(key)
    lat, lon = e["match"]
    ring = _xy(FIX["keys"][key]["outline"], lat, lon)
    poly = Polygon(ring)
    assert poly.contains(Point(0.0, 0.0)), key
    assert 0.9 < poly.area / float(e["area_m2"]) < 1.1, (key, poly.area)
    c = FIX["keys"][key]["centre"]
    if Polygon(_xy(FIX["keys"][key]["outline"], *c)).contains(Point(0.0, 0.0)):
        assert abs(lat - c[0]) < 2e-6 and abs(lon - c[1]) < 2e-6, key
    assert landmarks.match(lat, lon) == key


def test_each_key_takes_exactly_its_outline():
    """Over every live outline round the landmarks (the adapter's rule), each key goes to its own outline and to no
    other: a stand inside the Monumental's site, a hall inside the museum, a neighbour of La Chascona."""
    got = {}
    for k in KEYS:
        got.setdefault(_adapter_key(FIX["keys"][k]["outline"]), []).append(k)
        assert _adapter_key(FIX["keys"][k]["outline"]) == k, k
    mine = {FIX["keys"][k]["id"] for k in KEYS}
    for i, ll in FIX["near"].items():
        if i in mine:
            continue
        assert _adapter_key(ll) not in KEYS, (i, _adapter_key(ll))


def test_area_membership():
    for k in KEYS:
        lat, lon = landmarks.entry(k)["match"]
        assert bool(area.in_area(lat, lon)) == (k not in OUTSIDE_AREA), k


def test_heights_from_the_references():
    h = landmarks.height
    assert 70.0 <= h("votivo") <= 85.0                      # mirador 63-66 m, dome and cross over it
    assert 28.0 <= h("bahai") <= 32.0                       # ~30 m
    assert 25.0 <= h("santander_arena") <= 35.0             # dome 45 m over a sunk floor
    assert 44.0 <= h("lourdes") <= 52.0
    assert 17.0 <= h("estadio_nacional") <= 22.0
    assert h("monumental") == pytest.approx(9.5)
    assert all(h(k) <= 10.0 for k in KEYS if k.startswith("monumental_") and k not in ("monumental_rapanui",))
    assert h("monumental_rapanui") > h("monumental")
    assert 17.0 <= h("cementerio_portal") <= 22.0
    assert 17.0 <= h("hipodromo_tribuna") <= 22.0 and h("hipodromo_tribuna_2") < h("hipodromo_tribuna")
    assert 12.0 <= h("funicular_pionono") <= 16.0
    assert 18.0 <= h("mnhn") <= 22.0 and all(h(k) < 13.0 for k in ("mnhn_patio_e", "mnhn_patio_w", "mnhn_patio_s"))
    assert 6.0 <= h("chascona") <= 8.0
    assert 18.0 <= h("museo_memoria") <= 22.0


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


def test_monumental_site_tile_budget():
    """The Monumental is twelve outlines on one site: together they stay inside a tile's budget."""
    keys = [k for k in KEYS if k.startswith("monumental")]
    full = sum(drawn(k, _ring(k), "full").tri_count for k in keys)
    lite = sum(drawn(k, _ring(k), "lite").tri_count for k in keys)
    assert full <= 1500 and lite <= 600, (full, lite)


def test_stands_rise_from_the_pitch():
    """A Monumental stand's tiers are lowest on the pitch side and highest at the back."""
    ring = _ring("monumental_cordillera")
    s = drawn("monumental_cordillera", ring, "full")
    P = np.array(s.P).reshape(-1, 3)
    M = np.array(s.M)
    T = np.array(s.T).reshape(-1, 3)
    steps = s.materials.index("bne_urbiq_scl_ld_steps_bw")
    pts = P[T[M == steps].ravel()]
    lat0, lon0 = FIX["keys"]["monumental_cordillera"]["centre"]
    pc = _xy([FIX["keys"]["monumental_cancha"]["centre"]], lat0, lon0)[0]
    dist = np.hypot(pts[:, 0] - pc[0], pts[:, 1] - pc[1])
    assert np.corrcoef(dist, pts[:, 2])[0, 1] > 0.8


def test_bahai_has_nine_petals():
    ring = _ring("bahai")
    s = drawn("bahai", ring, "full")
    assert s.tris_by_material()["bne_urbiq_scl_ld_bahai_petal"] == 9 * 6 * 3 * 2
