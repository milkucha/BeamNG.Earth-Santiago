"""The low-rise families (suburban_house, commercial_low, galpon) and their sheets bne_urbiq_scl_low_a..d."""
import numpy as np
import pytest

from urbiq import atlas, design
from urbiq.model import Building
from urbiq.textures import bands, sheets

LOW_SHEETS = ("bne_urbiq_scl_low_a", "bne_urbiq_scl_low_b", "bne_urbiq_scl_low_c", "bne_urbiq_scl_low_d")
FAMILIES = {
    "suburban_house": {"west_fachada", "west_villa", "providencia", "las_condes"},
    "commercial_low": {"meiggs", "converted_house", "strip_centre"},
    "galpon": {"metal_shed", "masonry_workshop", "big_box"},
}
PERIMETER = ("perimeter_wall", "pw_solid", "pw_brick_hedge", "pw_security", "pw_wood", "pw_gates")
SQUARE = np.array([[0, 0], [14, 0], [14, 10], [0, 10]], float)


def test_low_sheets_are_full_and_drawn():
    for mat in LOW_SHEETS:
        names = sheets.band_names(mat)
        assert len(names) == atlas.SLOTS, mat
        for n in names:
            assert n in bands.DRAW and bands.DRAW[n].__module__.startswith("urbiq.textures.bands.low_"), n


@pytest.mark.parametrize("name", sorted(FAMILIES))
def test_families_by_district(name):
    a = design.archetypes()[name]
    assert {f["name"] for f in a["families"]} == FAMILIES[name]
    for f in a["families"]:
        assert f["side"], (name, f["name"])                    # no blank side walls
        for g in f["ground"]:                                   # ground bands are drawn at the ground height
            assert atlas.band(g).h_m == a["ground_h"], (name, g)
        for u in f["upper"] + f["side"]:
            assert atlas.band(u).h_m == a["floor_h"], (name, u)
        if name != "galpon":                                    # sheds: the wide grounds hold 4 different bays
            assert 2 <= len(f["ground"]) <= 3, (name, f["name"])
            assert 2 <= len(f["upper"]) <= 4, (name, f["name"])


@pytest.mark.parametrize("name", sorted(FAMILIES))
def test_every_family_gets_built(name):
    seen = {design.make(name, Building(ring=SQUARE, lat=-33.44, lon=-70.65, seed=i / 300)).family
            for i in range(300)}
    assert seen == FAMILIES[name]


def test_perimeter_variants_mix_along_one_front():
    b0 = atlas.band(PERIMETER[0])
    for n in PERIMETER:
        b = atlas.band(n)
        assert (b.h_m, b.w_m, b.bays) == (2.2, b0.w_m, b0.bays), n
        assert bands.PERIOD.get(n, 1) in (1, b.bays), n


@pytest.mark.parametrize("name", ["hw_fachada", "hp_upper_a", "cm_ground_b", "gl_box", "pw_solid"])
def test_walls_stay_near_white_and_draw_the_same_twice(name):
    """The wall surface is near-white (the building's tint colours it), and the drawing is deterministic."""
    rgb, _h, _r = sheets.render_band(name, scale=0.125, ss=1)
    again, _h2, _r2 = sheets.render_band(name, scale=0.125, ss=1)
    assert np.array_equal(rgb, again)
    lum = rgb.mean(axis=2)
    assert np.percentile(lum, 90) > 0.6, name
