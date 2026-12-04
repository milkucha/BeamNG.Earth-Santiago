import numpy as np

from urbiq import design
from urbiq.model import Building

RING = np.array([[0.0, 0.0], [12.0, 0.0], [12.0, 20.0], [0.0, 20.0]])


def _b(**kw) -> Building:
    return Building(ring=RING, lat=-33.44, lon=-70.65, seed=kw.pop("seed", 0.37), **kw)


def test_every_archetype_makes_a_design_and_is_deterministic():
    for name in design.archetypes():
        d1, d2 = design.make(name, _b()), design.make(name, _b())
        assert d1 == d2 and d1.height > 0 and d1.floors >= 1


def test_mapped_floors_and_height_win():
    assert design.make("midrise_res", _b(floors=9)).floors == 9
    assert design.make("midrise_res", _b(height=4.0 + 2.7 * 10)).floors == 11


def test_choices_vary_with_the_seed():
    looks = {design.make("colonial_row", _b(seed=i / 50)).wall for i in range(50)}
    assert len(looks) >= 4


def test_h01_is_stable():
    assert abs(design.h01(0.5, "x") - design.h01(0.5, "x")) == 0 and 0 <= design.h01(0.5, "x") < 1
    assert design.h01(0.5, "x") != design.h01(0.5, "y")


# ------------------------------------------------------------------------------------------------ families

def test_design_fields_of_the_family():
    for name, a in design.archetypes().items():
        for i in range(40):
            d = design.make(name, _b(seed=i / 40))
            fam = next(f for f in a["families"] if f["name"] == d.family)
            assert d.upper_bands == tuple(fam["upper"]) and d.upper_band == d.upper_bands[0]
            assert d.ground_band in fam["ground"]
            if fam["side"]:
                assert d.side_bands == tuple(fam["side"]) and d.side_band == d.side_bands[0]
            else:
                assert d.side_bands is None and d.side_band is None
            assert d.top_band is None or (fam["top"] and d.top_band in fam["top"] and d.floors >= 3)


def test_family_pick_follows_the_weights():
    fam = lambda n, w: {"name": n, "weight": w, "ground": ["neo_ground"], "upper": ["neo_upper"], "top": None,
                        "side": None}
    a = {"families": [fam("a", 3.0), fam("b", 1.0), fam("c", 0.5)]}
    n = 6000
    counts = {"a": 0, "b": 0, "c": 0}
    for i in range(n):
        counts[design.family(a, i / n)["name"]] += 1
    for k, w in (("a", 3.0), ("b", 1.0), ("c", 0.5)):
        assert abs(counts[k] / n - w / 4.5) < 0.025, counts
    assert design.family(a, 0.3) is design.family(a, 0.3)          # deterministic


def test_floor_variants_never_three_in_a_row():
    for n in (2, 3, 4):
        used = set()
        for i in range(300):
            seed = i / 300
            v = design.floor_variants(seed, n, 30)
            assert len(v) == 30 and v[0] == 0 and all(0 <= x < n for x in v)
            for f in range(3, 30):
                assert not (v[f] == v[f - 1] == v[f - 2]), (n, seed, v)
            for f in range(1, 30):                  # the plain hash pick unless the rule had to step in
                plain = int(design.h01(seed, "floor", f) * n)
                assert v[f] == plain or v[f - 1] == v[f - 2] == plain
            used |= set(v[1:])
            assert v == design.floor_variants(seed, n, 30)
        assert used == set(range(n))
    assert design.floor_variants(0.4, 1, 12) == (0,) * 12
    assert design.floor_variants(0.4, 3, 0) == ()
    side = design.floor_variants(0.4, 2, 40, "side floor", 0)       # from the ground floor on
    assert all(not (side[f] == side[f - 1] == side[f - 2]) for f in range(2, 40))
