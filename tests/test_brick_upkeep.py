"""The exposed-brick 1960-89 house (casa_50s/brick70), clean façades by upkeep (urbiq/upkeep.py, the `_clean` twin bands)
and the year inferred from a zone's or neighbourhood's era, all in the open setup. Each new key of rules.yaml (`upkeep`,
the zones' `era`, the casa_50s rows) is changed here and the classified output is seen to change (docs/decisions/014)."""
import copy
import dataclasses
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

from urbiq import area, atlas, classify, design, upkeep
from urbiq.model import Building
from urbiq.textures import bands, sheets
from urbiq.textures.bands import upkeep as band_upkeep

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import design_bins  # noqa: E402

RING = np.array([[0, 0], [10, 0], [10, 12], [0, 12]], float)
RULES = yaml.safe_load((atlas.ASSETS / "rules.yaml").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def open_on(monkeypatch):
    monkeypatch.setenv("BNE_URBIQ_OPEN", "on")


def designs(monkeypatch, props, n=300, rules=None, **bk):
    monkeypatch.setattr(area, "zone_at", lambda lat, lon, open_=False: dict(props))
    if rules is not None:
        monkeypatch.setattr(classify, "rules", lambda: rules)
    return [classify.classify(Building(ring=RING, lat=-33.4383, lon=-70.6407, seed=(i + 0.5) / n, **bk)) for i in range(n)]


def fams(ds):
    return [(d.archetype, d.family) for d in ds]


ESTATES = {"id": "t", "type": "estates_6080", "comuna": "Macul"}


# ------------------------------------------------------------------------------------------------ the brick house

def test_brick70_is_drawn_in_the_estates_and_follows_its_weight(monkeypatch):
    ds = designs(monkeypatch, ESTATES, floors=1)
    casa = [d for d in ds if d.archetype == "casa_50s"]
    share = sum(d.family == "brick70" for d in casa) / len(casa)
    assert len(casa) > 100 and 0.38 < share < 0.65                     # the rows give brick70 0.55
    r = copy.deepcopy(RULES)
    for row in r["families"]["casa_50s"][:3]:
        row["pick"] = {"brick70": 0.9, "detached": 0.1}
    more = [d for d in designs(monkeypatch, ESTATES, rules=r, floors=1) if d.archetype == "casa_50s"]
    assert sum(d.family == "brick70" for d in more) / len(more) > share + 0.3


def test_brick70_is_a_brick_house_with_its_own_roof(monkeypatch):
    d = next(d for d in designs(monkeypatch, ESTATES, floors=2) if d.family == "brick70")
    assert d.ground_band.startswith("b70_") and all(u.startswith("b70_") for u in d.upper_bands)
    assert atlas.band(d.ground_band).material == "bne_urbiq_scl_facade_brick70"
    assert max(sum(c) for c in [d.wall[1]]) <= 3.0 and min(d.wall[1]) > 0.85       # near-white tint: the brick is drawn


def test_brick70_needs_a_year_of_1958_to_1992(monkeypatch):
    old = designs(monkeypatch, ESTATES, floors=1, year=1935)
    new = designs(monkeypatch, ESTATES, floors=1, year=1975)                          # a mapped year wins over the era
    assert not any(f == "brick70" for _, f in fams(old)) and any(f == "brick70" for _, f in fams(new))


# ------------------------------------------------------------------------------------------------ the inferred year

def test_inferred_year_is_in_the_range_and_a_hash():
    ys = [classify.inferred_year((i + 0.5) / 500, [1960, 1989]) for i in range(500)]
    assert min(ys) == 1960 and max(ys) == 1989 and len(set(ys)) == 30
    assert ys == [classify.inferred_year((i + 0.5) / 500, [1960, 1989]) for i in range(500)]
    assert classify.inferred_year(0.3, None) is None


def test_zone_era_gives_the_year_rules_a_year(monkeypatch):
    r = copy.deepcopy(RULES)
    z = next(z for z in r["zones"] if z["id"] == "estates_6080")
    z["era"] = [1900, 1920]
    old = fams(designs(monkeypatch, ESTATES, rules=r, floors=1))
    z["era"] = [1965, 1985]
    assert old != fams(designs(monkeypatch, ESTATES, rules=r, floors=1))
    z["era"] = [1960, 1990]
    nine = designs(monkeypatch, ESTATES, rules=r, floors=10)                         # 9+ floors of 1958-82: the slab rule
    z["era"] = [2005, 2015]
    assert fams(nine) != fams(designs(monkeypatch, ESTATES, rules=r, floors=10))


def test_neighbourhood_era_wins_over_the_zones(monkeypatch):
    a = fams(designs(monkeypatch, {**ESTATES, "neighbourhood": "t", "era": [1930, 1940]}, floors=1))
    b = fams(designs(monkeypatch, {**ESTATES, "neighbourhood": "t", "era": [1965, 1985]}, floors=1))
    assert a != b and not any(f == "brick70" for _, f in a) and any(f == "brick70" for _, f in b)


def test_every_non_corridor_zone_type_has_an_era():
    corridor = set(RULES["corridor_zones"] if "corridor_zones" in RULES else [])
    for z in RULES["zones"]:
        if z["id"] not in corridor:
            assert z["era"][0] < z["era"][1], z["id"]


def test_year_is_not_inferred_outside_the_open_setup(monkeypatch):
    monkeypatch.delenv("BNE_URBIQ_OPEN")
    monkeypatch.setattr(area, "zone_at", lambda lat, lon, open_=False: dict(ESTATES))
    d = classify.classify(Building(ring=RING, lat=-33.4383, lon=-70.6407, seed=0.3, floors=1))
    assert d is None or "clean" not in d.extras


# ------------------------------------------------------------------------------------------------ upkeep

def test_clean_share_follows_income_and_zone():
    cfg = RULES["upkeep"]
    assert upkeep.clean_share("Vitacura", "suburban", cfg) > upkeep.clean_share("Ñuñoa", "suburban", cfg) > 0
    assert upkeep.clean_share("Puente Alto", "suburban", cfg) == 0 == upkeep.clean_share("Nowhere", "suburban", cfg)
    assert upkeep.clean_share("Vitacura", "suburban", cfg) == cfg["max"]
    assert upkeep.clean_share("Ñuñoa", "poblacion", cfg) < upkeep.clean_share("Ñuñoa", "suburban", cfg)
    for key, v in (("clean_income", 2.0), ("span", 8.0), ("max", 0.2), ("zone_add", {"suburban": -1.0})):
        assert upkeep.clean_share("Ñuñoa", "suburban", {**cfg, key: v}) != upkeep.clean_share("Ñuñoa", "suburban", cfg)


def _clean_count(monkeypatch, comuna, ztype="pericentral", cfg=None):
    r = copy.deepcopy(RULES)
    r["upkeep"] = cfg or r["upkeep"]
    ds = designs(monkeypatch, {"id": "t", "type": ztype, "comuna": comuna}, rules=r, floors=1)
    return sum(1 for d in ds if d.extras["clean"]), ds


def test_kept_buildings_wear_twin_bands_and_poor_comunas_have_none(monkeypatch):
    n_rich, ds = _clean_count(monkeypatch, "Providencia")
    n_poor, _ = _clean_count(monkeypatch, "Puente Alto")
    assert n_rich > 100 and n_poor == 0
    allbands = lambda d: {d.ground_band, d.upper_band, d.top_band, d.side_band, *d.upper_bands, *(d.side_bands or ())}
    worn = [d for d in ds if any(b and b.endswith("_clean") for b in allbands(d))]
    assert worn and all(d.extras["clean"] for d in worn)
    for d in worn:                                                                    # a twin is the original's size
        for b in allbands(d):
            if b and b.endswith("_clean"):
                o, t = atlas.band(b[:-6]), atlas.band(b)
                assert (o.h_m, o.w_m, o.bays) == (t.h_m, t.w_m, t.bays)
    assert ds == designs_again(monkeypatch)                                           # deterministic


def designs_again(monkeypatch):
    return _clean_count(monkeypatch, "Providencia")[1]


def test_upkeep_keys_change_the_output(monkeypatch):
    base = _clean_count(monkeypatch, "Ñuñoa")[0]
    cfg = RULES["upkeep"]
    for key, v in (("clean_income", 5.0), ("span", 0.5), ("max", 0.05), ("zone_add", {"pericentral": -5.0})):
        assert _clean_count(monkeypatch, "Ñuñoa", cfg={**cfg, key: v})[0] != base, key


def test_tiles_and_bands_without_a_twin_are_left_alone():
    assert upkeep.twin("@bne_urbiq_scl_glass") == "@bne_urbiq_scl_glass" and upkeep.twin("c50_up_a") == "c50_up_a"
    assert upkeep.twin("hw_side") == "hw_side_clean"


# ------------------------------------------------------------------------------------------------ the twin bands

TWINS = [n for s in atlas.sheets().values() for n in s.get("bands", {}) if n.endswith("_clean")]


def test_there_are_twins_and_they_cost_two_sheets():
    mats = {atlas.band(n).material for n in TWINS}
    assert len(TWINS) == 14 and mats == {"bne_urbiq_scl_upkeep_a", "bne_urbiq_scl_upkeep_b"}


@pytest.mark.parametrize("name", TWINS)
def test_a_twin_is_its_original_without_the_wear(name):
    o, t = atlas.band(name[:-6]), atlas.band(name)
    assert (o.h_m, o.w_m, o.bays) == (t.h_m, t.w_m, t.bays)
    assert name in bands.DRAW and bands.PERIOD.get(name, 1) == bands.PERIOD.get(name[:-6], 1)
    assert sheets.seed_names(t.material, name) == sheets.seed_names(o.material, name[:-6])
    a = sheets.render_band(name[:-6], 0.25, 1)[0]
    b = sheets.render_band(name, 0.25, 1)[0]
    assert a.shape == b.shape and np.abs(a - b).max() > 0.2                          # the graffiti / patches are gone
    assert np.abs(a - b).mean() < 0.05                                               # and little else changed
    with band_upkeep.clean_mode():
        assert np.array_equal(b, sheets.render_band(name[:-6], 0.25, 1)[0])
    assert np.array_equal(a, sheets.render_band(name[:-6], 0.25, 1)[0])              # (clean_mode leaves nothing behind)


# ------------------------------------------------------------------------------------------------ the table

def test_design_bins_has_a_row_for_every_archetype_and_family():
    for name, a in design.archetypes().items():
        for f in a["families"]:
            era, mat, use = design_bins.bins(name, f["name"])
            for row in (era, mat, use):
                assert abs(sum(row) - 1.0) < 1e-9, (name, f["name"])
    for (arch, fam), row in design_bins.FAMILY_BINS.items():
        assert fam in {f["name"] for f in design.archetypes()[arch]["families"]}
        assert all(abs(sum(r) - 1.0) < 1e-9 for r in row)
    for (arch, fam) in design_bins.FACADE_BRICK:
        assert fam in {f["name"] for f in design.archetypes()[arch]["families"]}


def test_design_bins_family_rows_change_what_the_scorer_sees(monkeypatch):
    ds = designs(monkeypatch, ESTATES, floors=1)
    mean = lambda: np.mean([design_bins.bins(d.archetype, d.family)[0] for d in ds], axis=0)
    before = mean()
    monkeypatch.setitem(design_bins.FAMILY_BINS, ("casa_50s", "brick70"), ((1, 0, 0, 0),) + design_bins.BINS["casa_50s"][1:])
    assert not np.allclose(before, mean())
    assert design_bins.bins("casa_50s", "detached") == design_bins.BINS["casa_50s"]
    assert design_bins.is_brick_facade("casa_50s", "brick70") and not design_bins.is_brick_facade("casa_50s", "paired")
    ds = [d for d in ds if d.archetype == "casa_50s"]
    assert sum(design_bins.is_brick_facade(d.archetype, d.family) for d in ds) == sum(d.family == "brick70" for d in ds)
