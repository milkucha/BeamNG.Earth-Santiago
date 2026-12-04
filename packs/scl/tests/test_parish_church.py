import numpy as np
import pytest

from urbiq import classify, design
from urbiq.model import Building

RING = np.array([[0.0, 0.0], [14.0, 0.0], [14.0, 32.0], [0.0, 32.0]])


def _b(**kw) -> Building:
    return Building(ring=RING, lat=-33.44, lon=-70.65, seed=kw.pop("seed", 0.37), **kw)


@pytest.mark.parametrize("cls", ["church", "chapel"])
def test_rule_picks_the_archetype_for_a_church_footprint(cls):
    z = classify.zone_rules("meiggs_republica")
    assert classify.archetype_of(_b(cls=cls), z, 30.0, None) == "parish_church"
    assert classify.archetype_of(_b(cls="house"), z, 30.0, None) != "parish_church"


def test_family_follows_the_era():
    want = {1800: {"colonial", "neogothic"}, 1910: {"neogothic", "brick", "colonial"}, 1965: {"modern", "brick"}}
    for year, fams in want.items():
        got = {classify.family_of("parish_church", _b(cls="church", year=year, seed=i / 60), "centro")
               for i in range(60)}
        assert got <= fams and len(got) >= 2, (year, got)
    assert classify.family_of("parish_church", _b(cls="church"), "centro") is None    # no year: archetype weights


def test_design_is_deterministic_and_one_wall_high():
    for i in range(40):
        for fam in (None, "colonial", "neogothic", "brick", "modern"):
            d1 = design.make("parish_church", _b(seed=i / 40, cls="church"), fam)
            assert d1 == design.make("parish_church", _b(seed=i / 40, cls="church"), fam)
            assert d1.floors == 1 and d1.height == 9.5 and d1.ground_band.startswith("church_")
            assert d1.side_band.startswith("church_") and not d1.extras["continuous"]
    assert {design.make("parish_church", _b(seed=i / 80)).family for i in range(80)} == {
        "colonial", "neogothic", "brick", "modern"}
