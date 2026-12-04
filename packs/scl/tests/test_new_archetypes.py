import numpy as np
import pytest

from urbiq import atlas, design
from urbiq.model import Building
from urbiq.textures import bands

NEW = {
    "bloque_walkup": {"painted", "brick"},
    "poblacion_house": {"block", "brick", "mediagua"},
    "casa_50s": {"detached", "paired", "brick70"},
    "condo_house": {"render", "siding"},
    "torre_residencial": {"glass_balcony", "ghetto"},
    "strip_commercial": {"showroom", "shops", "tiltup"},
}
SHEETS = ["bne_urbiq_scl_bloque", "bne_urbiq_scl_poblacion", "bne_urbiq_scl_casa50", "bne_urbiq_scl_facade_brick70", "bne_urbiq_scl_condo", "bne_urbiq_scl_torre", "bne_urbiq_scl_strip"]
RING = np.array([[0.0, 0.0], [14.0, 0.0], [14.0, 30.0], [0.0, 30.0]])


def _b(seed, **kw) -> Building:
    return Building(ring=RING, lat=-33.5, lon=-70.58, seed=seed, **kw)


@pytest.mark.parametrize("name", sorted(NEW))
def test_archetype_loads_and_every_band_exists(name):
    a = design.archetypes()[name]
    for f in a["families"]:
        for key in ("ground", "upper", "top", "side"):
            for band in f.get(key) or []:
                assert band.startswith("@") or atlas.band(band).material in SHEETS, (name, band)
                assert band in bands.DRAW


@pytest.mark.parametrize("name", sorted(NEW))
def test_builds_every_family_and_is_deterministic(name):
    seen = set()
    for i in range(120):
        d = design.make(name, _b(i / 120))
        assert d == design.make(name, _b(i / 120))
        assert d.floors >= 1 and d.ground_band
        seen.add(d.family)
    assert seen == NEW[name]


def test_floor_ranges_match_the_building_types():
    for name, (lo, hi) in {"bloque_walkup": (3, 4), "condo_house": (2, 2), "torre_residencial": (8, 20),
                           "poblacion_house": (1, 2)}.items():
        fl = {design.make(name, _b(i / 200)).floors for i in range(200)}
        assert min(fl) >= lo and max(fl) <= hi, (name, fl)


@pytest.mark.parametrize("sheet", SHEETS)
def test_sheet_bands_have_drawings_and_fit_8_slots(sheet):
    s = atlas.sheets()[sheet]
    assert 1 <= len(s["bands"]) <= 8
    assert all(n in bands.DRAW for n in s["bands"])
