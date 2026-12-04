"""The western landmarks (packs/scl/code/landmarks/pieces_west.py, sheets bne_urbiq_scl_lm_west_*): each drawn on a ring of its real
footprint's size and shape (no data files: rectangles, an L, a circle of the measured sizes) and on awkward rings,
at every lod; budgets (5,000 triangles for Estacion Central and La Moneda, 3,000 for the others, 400 lite),
determinism, a closed collision solid as tall as the model, every band it names drawn by this task's modules."""
import math

import numpy as np
import pytest

from urbiq import atlas, landmarks, mesh
from urbiq.landmarks import pieces, pieces_west
from urbiq.landmarks.frame import bearing_normal
from urbiq.mesh.building import LODS
from urbiq.model import Building

BASE, BOTTOM = 10.0, 8.5
WEST = ("estacion_central", "estacion_central_wing_e", "estacion_central_wing_w", "planetario", "moneda",
        "club_union", "uchile", "tribunales", "entel", "catedral")
BIG = {"estacion_central", "moneda"}
FULL_MAX, BIG_MAX, LITE_MAX = 3000, 5000, 400
# the footprints' measured extents (m, along the front x into the building), from the map (out/lm_west/rings.json)
SIZE = {"estacion_central": (48.0, 155.0), "estacion_central_wing_e": (15.0, 155.0),
        "estacion_central_wing_w": (16.0, 155.0), "planetario": (52.0, 46.0), "moneda": (105.0, 108.0),
        "club_union": (39.0, 72.0), "uchile": (69.0, 62.0), "tribunales": (115.0, 40.0), "catedral": (35.0, 104.0)}


def oriented(key, pts):
    """pts given with the front along +x facing -y, turned to face the landmark's bearing."""
    nx, ny = bearing_normal(landmarks.entry(key)["bearing"])
    ux, uy = -ny, nx
    out = [(x * ux - y * nx, x * uy - y * ny) for x, y in pts]
    return np.asarray(out) + np.array([300.0, -200.0])


def real_ring(key):
    if key == "entel":
        r = 8.25
        return oriented(key, [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, False)])
    w, d = SIZE[key]
    if key == "catedral":            # the front run and the long nave, an annex to the south-west (an L)
        return oriented(key, [(-w / 2, 0), (w / 2, 0), (w / 2, d), (-w / 2 - 25, d), (-w / 2 - 25, 40),
                              (-w / 2, 40)])
    return oriented(key, [(-w / 2, 0), (w / 2, 0), (w / 2, d), (-w / 2, d)])


def awkward(key):
    r = real_ring(key)
    s = math.sqrt(float(landmarks.entry(key)["area_m2"]) / 3.0)
    return {
        "L": np.array([(0, 0), (2 * s, 0), (2 * s, s), (s, s), (s, 2 * s), (0, 2 * s)], float),
        "clockwise": r[::-1].copy(),
        "closed": np.vstack([r, r[:1]]),
        "tiny": np.array([(0, 0), (4.0, 0), (4.0, 3.0), (0, 3.0)]),
        "sliver": np.array([(0, 0), (60.0, 0), (60.0, 2.5), (0, 2.5)]),
        "jagged": np.array([(math.cos(a) * (20 + 6 * (k % 2)), math.sin(a) * (20 + 6 * (k % 2)))
                            for k, a in enumerate(np.linspace(0, 2 * math.pi, 40, endpoint=False))]),
    }


def drawn(key, ring, lod):
    s = mesh.RecordingSink()
    d = landmarks.design(key, Building(ring=np.asarray(ring, float), lat=-33.44, lon=-70.65, seed=0.37))
    landmarks.draw(s, ring, d, BASE, BOTTOM, lod)
    return s


def test_every_west_landmark_exists_and_uses_west_pieces():
    for k in WEST:
        e = landmarks.entry(k)
        assert any(p["type"] in pieces_west.PIECES for p in e["parts"]), k
    assert set(pieces_west.PIECES) <= set(pieces.PIECES)
    assert all(t.startswith("w_") for t in pieces_west.PIECES)


def test_bands_named_are_drawn_here():
    from urbiq.textures import bands, tiles
    names = set()
    for k in WEST:
        for p in landmarks.entry(k)["parts"]:
            for v in (p.get("faces") or {}).values():
                names |= {n for n in v if not n.startswith("@")}
            for f in ("band", "gable_band"):
                if p.get(f):
                    names.add(p[f])
    for n in names:
        b = atlas.band(n)
        assert b.material.startswith("bne_urbiq_scl_lm_west_"), n
        assert bands.DRAW[n].__module__.startswith("urbiq.textures.bands.lm_west_"), n
    for m in atlas.materials():
        if m.startswith("bne_urbiq_scl_lmw_"):
            assert tiles.DRAW[m].__module__ == "urbiq.textures.bands.lm_west_tiles", m
    for m in ("bne_urbiq_scl_lm_west_a", "bne_urbiq_scl_lm_west_b", "bne_urbiq_scl_lm_west_c", "bne_urbiq_scl_lm_west_d"):
        assert len(atlas.sheets()[m]["bands"]) <= atlas.SLOTS


def test_new_landmarks_carry_their_footprint_data():
    en = landmarks.entry("entel")
    assert en["standalone"] is True and len(en["outline"]) >= 8
    lat = sum(p[0] for p in en["outline"]) / len(en["outline"])
    lon = sum(p[1] for p in en["outline"]) / len(en["outline"])
    assert abs(lat - en["match"][0]) < 2e-6 and abs(lon - en["match"][1]) < 2e-6
    ca = landmarks.entry("catedral")
    assert ca["overture_id"] and 4000 < ca["area_m2"] < 5500
    assert abs(ca["match"][0] + 33.4378) < 0.0005 and abs(ca["match"][1] + 70.6517) < 0.0005


@pytest.mark.parametrize("key", WEST)
def test_draws_every_lod_on_every_ring(key):
    for name, r in {"real": real_ring(key), **awkward(key)}.items():
        for lod in LODS:
            s = drawn(key, r, lod)
            assert np.isfinite(np.array(s.P)).all(), (key, name, lod)
            if name != "tiny":
                assert s.tri_count > 0, (key, name, lod)
    for r in (np.zeros((0, 2)), np.array([(0, 0), (1, 0)]), np.array([(0, 0), (1, 0), (2, 0)])):
        for lod in LODS:
            drawn(key, r, lod)


@pytest.mark.parametrize("key", WEST)
def test_budget(key):
    cap = BIG_MAX if key in BIG else FULL_MAX
    for name, r in {"real": real_ring(key), "L": awkward(key)["L"], "jagged": awkward(key)["jagged"]}.items():
        full, lite = drawn(key, r, "full").tri_count, drawn(key, r, "lite").tri_count
        assert full <= cap and lite <= LITE_MAX and lite <= full, (key, name, full, lite)


@pytest.mark.parametrize("key", WEST)
def test_deterministic(key):
    for lod in LODS:
        a, b = drawn(key, real_ring(key), lod), drawn(key, real_ring(key).copy(), lod)
        assert a.P == b.P and a.T == b.T and a.UV == b.UV and a.C == b.C and a.materials == b.materials


@pytest.mark.parametrize("key", WEST)
def test_collision_is_closed_and_tall(key):
    s = drawn(key, real_ring(key), "collision")
    P = np.array(s.P).reshape(-1, 3)
    T = np.array(s.T).reshape(-1, 3)
    va = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]).sum(0) / 2
    assert abs(va[0]) < 1e-3 and abs(va[1]) < 1e-3 and va[2] > 0, (key, va)
    assert P[:, 2].max() >= BASE + landmarks.height(key) - 1e-6
    assert P[:, 2].min() >= BOTTOM - 1e-6
    # (a car meets a wall: the solid's walls reach down to the skirt round the footprint)
    walls = [t for t in T if P[t, 2].min() <= BOTTOM + 1e-6 and P[t, 2].max() > BASE + 1.0]
    assert walls, key


def test_shed_gable_follows_the_texture():
    """The gable's lower edge in the piece and in the texture's drawing are one curve."""
    from urbiq.textures.bands import lm_west_ec as ec
    for x in (0.0, 6.0, 12.0, 20.0, 22.5, 24.0):
        a = pieces_west.gable_bottom(x, ec.HW, ec.EAVE, ec.RIDGE, ec.CROWN_D, ec.EAVE_D, ec.HAUNCH_W, ec.HAUNCH_DROP)
        assert abs(a - float(ec.gable_bottom(np.float64(x)))) < 1e-9
    e = landmarks.entry("estacion_central")["parts"][0]
    assert (e["eave"], e["ridge"], e["overhang"]) == (ec.EAVE, ec.RIDGE, ec.E)
    assert (e["arch"]["crown_d"], e["arch"]["eave_d"], e["arch"]["haunch_w"], e["arch"]["drop"]) == (
        ec.CROWN_D, ec.EAVE_D, ec.HAUNCH_W, ec.HAUNCH_DROP)
    assert abs(atlas.band("ec_gable").h_m - (ec.RIDGE - ec.SPRING)) < 1e-9
    assert abs(atlas.band("ec_gable").w_m - 2 * (ec.HW + ec.E)) < 1e-9


def test_back_parts_land_on_the_rear_front():
    """La Moneda's north block (back: true) stands on the far side of the footprint from the south one."""
    r = real_ring("moneda")
    d = landmarks.design("moneda", Building(ring=r, lat=-33.44, lon=-70.65, seed=0.37))
    _, fr = landmarks.prepared("moneda", r, d)
    ctx = pieces.Ctx(mesh.CountingSink(), "full", BASE, BOTTOM, fr, r, {})
    north = [p for p in landmarks.entry("moneda")["parts"] if p.get("back") and p["type"] == "w_walls"][0]
    q = pieces_west.resolve(ctx, north)
    assert q["d"] + q["dep"] > fr.D - 2.0 and q["d"] > fr.D / 2
