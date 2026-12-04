"""Layout v2 in the mesher: upper / side variants picked per floor (the same on every wall, never 3 in a row) and
the hashed bay offset (the same for every floor of a wall, the ground floor its own).

The archetype "test_variety" exists only here (it is not shipped): a family of three upper variants and three
side variants, to show that variety works end to end (urbiq.design.make -> urbiq.mesh.draw)."""
from dataclasses import replace

import numpy as np
import pytest

from mesh_helpers import SHAPES, QuadSink, rect
from urbiq import atlas, design, mesh
from urbiq.mesh import building, geom
from urbiq.model import Building

BASE, BOTTOM = 10.0, 6.5
HOUSE = ["house_window", "house_door", "house_brick"]           # 2.8 m, 12 m, 3 bays each


@pytest.fixture
def variety(monkeypatch):
    real = design.archetypes()
    a = {**real["midrise_res"], "setback_top": 0.0, "balcony": 0.0,
         "families": [{"name": "default", "weight": 1.0, "ground": ["lobby"], "upper": list(HOUSE), "top": None,
                       "side": list(HOUSE)}]}
    design.validate("test_variety", a)
    monkeypatch.setattr(design, "archetypes", lambda: {**real, "test_variety": a})
    return a


def _make(name, ring, seed, floors=12, **extras):
    b = Building(ring=np.asarray(ring), lat=-33.44, lon=-70.65, seed=seed, floors=floors, front=0)
    d = design.make(name, b)
    return replace(d, extras={**d.extras, **extras}) if extras else d


def _band_of(material, vb):
    for sheet in atlas.sheets().values():
        for n in sheet.get("bands", {}):
            b = atlas.band(n)
            if b.material == material and abs(b.v[0] - vb) < 1e-12:
                return b
    return None


def _walls(d, ring):
    """{(edge, floor): (band, u0, u1)} of the band quads on the clean ring's walls (a setback's are left out)."""
    s = QuadSink()
    mesh.draw(s, ring, d, BASE, BOTTOM, "full")
    p = geom.clean(ring)
    out = {}
    for pts, uvs, mat in s.quads:
        if atlas.sheets().get(mat, {}).get("kind") != "bands":
            continue
        b = _band_of(mat, uvs[0][1])
        z0 = pts[0][2]
        f = 0 if abs(z0 - BASE) < 1e-9 else round((z0 - BASE - d.ground_h) / d.floor_h) + 1
        js = [j for j in range(len(p)) if geom.seg_dist(pts[0][:2], p[j], p[(j + 1) % len(p)]) < 1e-6
              and geom.seg_dist(pts[1][:2], p[j], p[(j + 1) % len(p)]) < 1e-6]
        if not js:              # a set-back top floor's wall (its own ring)
            continue
        (j,) = js
        assert (j, f) not in out
        out[(j, f)] = (b, uvs[0][0], uvs[1][0])
    return out


def _no_three(seq):
    return all(not (seq[i] == seq[i - 1] == seq[i - 2]) for i in range(2, len(seq)))


def test_three_variants_draw_different_bands_on_different_floors(variety):
    full = 0
    for i in range(12):
        seed = 0.03 + i / 12
        d = _make("test_variety", rect(16.0, 16.0), seed, fronts=(0, 1, 2, 3))   # every wall a facade
        assert d.upper_bands == tuple(HOUSE)
        w = _walls(d, rect(16.0, 16.0))
        per_floor = []
        for f in range(1, d.floors):
            names = {w[(j, f)][0].name for j in range(4)}
            assert len(names) == 1, (seed, f, names)            # the same on every wall: continuous round corners
            per_floor.append(names.pop())
        assert all(w[(j, 0)][0].name == "lobby" for j in range(4))
        want = design.floor_variants(seed, 3, d.floors)
        assert per_floor == [HOUSE[want[f]] for f in range(1, d.floors)]
        assert len(set(per_floor)) >= 2 and _no_three(per_floor), per_floor
        full += len(set(per_floor)) == 3
    assert full >= 6


def test_side_walls_take_their_own_variants(variety):
    ring = rect(16.0, 24.0)
    for i in range(8):
        seed = 0.05 + i / 8
        d = _make("test_variety", ring, seed)                   # edge 0 the street: three side walls
        w = _walls(d, ring)
        sides = [j for j in range(4) if (j, 0) in w and w[(j, 0)][0].name != "lobby"]
        assert sides == [1, 2, 3]
        seq = []
        for f in range(d.floors):
            names = {w[(j, f)][0].name for j in sides}
            assert len(names) == 1
            seq.append(names.pop())
        want = design.floor_variants(seed, 3, d.floors, "side floor", 0)
        assert seq == [HOUSE[k] for k in want] and _no_three(seq)


def test_bay_offset_aligned_across_floors(variety):
    moved = ground_own = 0
    for name in ("neoclassic", "midrise_res", "test_variety", "modern_continuous", "brutalist_slab"):   # flat
        for shape in ("wide", "L", "U", "skew"):
            ring = SHAPES[shape]
            for seed in (0.11, 0.47, 0.83):
                d = _make(name, ring, seed, floors=7)
                assert mesh.drawn_roof(ring, d) == "flat"
                w = _walls(d, ring)
                facade, _ = building._facade_mask(ring, geom.clean(ring), d, False)
                for j in {j for j, _ in w}:
                    ups = [w[(j, f)] for f in range(1, d.floors) if (j, f) in w]
                    for b, u0, u1 in ups + ([w[(j, 0)]] if (j, 0) in w else []):
                        k = u0 * b.bays
                        assert abs(k - round(k)) < 1e-9 and 0 <= round(k) < b.bays
                        n = (u1 - u0) * b.bays
                        assert abs(n - round(n)) < 1e-9 and round(n) >= 1
                    by_bays = {}
                    for b, u0, _ in ups:
                        by_bays.setdefault(b.bays, set()).add(u0)
                    assert all(len(v) == 1 for v in by_bays.values()), (name, shape, seed, j, by_bays)
                    if ups:
                        want = int(design.h01(seed, "bay", j) * ups[0][0].bays) / ups[0][0].bays
                        assert ups[0][1] == want
                        moved += want > 0
                    if (j, 0) in w and ups:
                        gb = w[(j, 0)][0]
                        key = "bay ground" if facade[j] else "bay"      # a side wall: one offset for all floors
                        g0 = int(design.h01(seed, key, j) * gb.bays) / gb.bays
                        assert w[(j, 0)][1] == g0
                        ground_own += facade[j] and g0 != ups[0][1]
    assert moved > 20 and ground_own > 10


def test_bay_offset_switch_and_v1_designs(variety, monkeypatch):
    ring = SHAPES["L"]
    d = _make("test_variety", ring, 0.37)
    assert any(u0 != 0 for _, u0, _ in _walls(d, ring).values())
    monkeypatch.setattr(building, "BAY_OFFSET", False)
    assert all(u0 == 0.0 for _, u0, _ in _walls(d, ring).values())
    monkeypatch.setattr(building, "BAY_OFFSET", True)
    # a Design with only the single-band fields (as urbiq.landmarks builds them): no variants, no offset
    v1 = replace(d, upper_bands=(), side_bands=None, side_band="midrise_plain")
    w = _walls(v1, ring)
    assert all(u0 == 0.0 for _, u0, _ in w.values())
    assert {b.name for (j, f), (b, _, _) in w.items() if f > 0} <= {"house_window", "midrise_plain"}
    # replacing the single field wins over a variant tuple that does not start with it
    w = _walls(replace(d, upper_band="house_brick"), ring)
    assert {b.name for (j, f), (b, _, _) in w.items() if f > 0 and b.name in HOUSE} <= {"house_brick",
                                                                                       *d.side_bands}


def test_variants_keep_the_budget(variety):
    """Variety costs no triangles: one quad per wall per floor whatever the variant."""
    ring = SHAPES["U"]
    d = _make("test_variety", ring, 0.6)
    one = replace(d, upper_bands=(d.upper_band,), side_bands=(d.side_band,))
    counts = []
    for dd in (d, one):
        s = QuadSink()
        mesh.draw(s, ring, dd, BASE, BOTTOM, "full")
        counts.append(s.tri_count)
    assert counts[0] == counts[1]
