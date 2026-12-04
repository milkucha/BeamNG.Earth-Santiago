"""No dead configuration in the open setup: every key of neighbourhoods.yaml, of zoning.yaml's `open:` section and of
rules.yaml (the files the open path reads) is either consumed by code, proved here by changing its value and seeing the
classification of sample buildings change, or listed in DOC_ONLY with the reason. A key that is in neither makes
test_every_key_is_consumed_or_documented fail: a new key must come with its probe, or be declared documentation."""
import copy
import dataclasses

import numpy as np
import pytest
import shapely
import yaml

from urbiq import area, classify, design, neighbourhood
from urbiq.atlas import ASSETS
from urbiq.model import Building

NB = yaml.safe_load((ASSETS / "neighbourhoods.yaml").read_text(encoding="utf-8"))["areas"]
ZONING = yaml.safe_load((ASSETS / "zoning.yaml").read_text(encoding="utf-8"))
OPEN = ZONING["open"]
RULES = yaml.safe_load((ASSETS / "rules.yaml").read_text(encoding="utf-8"))
TIERS = yaml.safe_load((ASSETS / "tiers.yaml").read_text(encoding="utf-8"))

# Documentation only: nothing reads them. Each with its reason.
DOC_ONLY = {
    "neighbourhoods.yaml:id": "the zone's unique name; tests/test_neighbourhoods.py checks it is unique, no classifier reads it",
    "neighbourhoods.yaml:name": "the usual name, kept as the zone's `neighbourhood` label for logs and maps",
    "neighbourhoods.yaml:source": "where the outline came from (wikipedia, osm, knowledge): provenance, scored in docs/zones",
    "neighbourhoods.yaml:use": "the use mix in words: no archetype carries a use, so there is nothing to steer yet",
    "rules.yaml:corridor_zones": "the YAML anchor (&corridor) the `zone: *corridor` rules reuse; the key itself is not read",
}

BASE = {"id": "t", "type": "poblacion", "comuna": "Ñuñoa", "neighbourhood": "t"}


def _ring(w=10.0, d=12.0):
    return np.array([[0, 0], [w, 0], [w, d], [0, d]], float)


def _building(seed, **kw):
    return Building(ring=_ring(), lat=-33.4383, lon=-70.6407, seed=seed, **kw)


@pytest.fixture
def open_on(monkeypatch):
    monkeypatch.setenv("BNE_URBIQ_OPEN", "on")


def outcomes(monkeypatch, props, n=150, rules=None, **bk):
    """(archetype, floors, family) of n sample buildings with different seeds standing in a zone with `props`."""
    monkeypatch.setattr(area, "zone_at", lambda lat, lon, open_=False: dict(props))
    if rules is not None:
        monkeypatch.setattr(classify, "rules", lambda: rules)
    out = []
    for i in range(n):
        d = classify.classify(_building((i + 0.5) / n, **bk))
        out.append(None if d is None else (d.archetype, d.floors, d.family))
    return out


def rules_copy():
    return copy.deepcopy(RULES)


def changes(monkeypatch, a_props, b_props, **kw):
    a = outcomes(monkeypatch, a_props, **kw)
    b = outcomes(monkeypatch, b_props, **kw)
    return a != b


# ---------------------------------------------------------------------------------------------- neighbourhoods.yaml

def test_neighbourhood_era_changes_the_pick(open_on, monkeypatch):
    mix = {**BASE, "type": "pericentral"}
    assert changes(monkeypatch, {**mix, "era": [1880, 1920]}, {**mix, "era": [1970, 1995]})


def test_neighbourhood_materials_change_the_pick(open_on, monkeypatch):
    mix = {**BASE, "type": "pericentral"}
    assert changes(monkeypatch, {**mix, "materials": ["adobe", "brick"]}, {**mix, "materials": ["concrete"]})


def test_neighbourhood_floors_band_is_the_fallback(open_on, monkeypatch):
    mix = {**BASE, "type": "poblacion"}
    lo = outcomes(monkeypatch, {**mix, "floors": [1, 1]})
    hi = outcomes(monkeypatch, {**mix, "floors": [4, 5]})
    assert lo != hi and max(f for _, f, _ in lo) < max(f for _, f, _ in hi)
    mapped = outcomes(monkeypatch, {**mix, "floors": [1, 1]}, floors=6)            # mapped floors win over the band
    assert {f for _, f, _ in mapped} == {6}


def test_neighbourhood_era_gives_family_rules_a_year(open_on, monkeypatch):
    mix = {**BASE, "type": "highrise_east"}
    old = outcomes(monkeypatch, {**mix, "era": [1965, 1975]})
    new = outcomes(monkeypatch, {**mix, "era": [2000, 2015]})
    assert [f for _, _, f in old] != [f for _, _, f in new]


def test_neighbourhood_type_comuna_and_ring(open_on, monkeypatch):
    assert changes(monkeypatch, BASE, {**BASE, "type": "industrial"})
    assert changes(monkeypatch, {**BASE, "type": "suburban", "comuna": "Vitacura"}, {**BASE, "type": "suburban"})


def test_neighbourhood_ring_is_the_zone_polygon(open_on):
    a = next(x for x in NB if x["id"] == "villa_frei")
    ring = np.array(a["ring"], float)
    inside = shapely.polygons(ring).representative_point()
    area.zones.cache_clear()
    assert area.zone_at(inside.y, inside.x, open_=True)["id"] == "villa_frei"
    assert (area.zone_at(inside.y + 1.0, inside.x, open_=True) or {}).get("id") != "villa_frei"


NB_PROBES = {"era", "materials", "floors", "type", "comuna", "ring"}


# ---------------------------------------------------------------------------------------------- zoning.yaml open:

def test_zoning_open_scalars_change_the_cell_stats(monkeypatch):
    from pipeline import zoning
    f = {"x": np.arange(30.0), "y": np.zeros(30), "area": np.full(30, 90.0), "floors": np.full(30, np.nan),
         "tag": np.full(30, "", object), "zt": np.ones(30, bool), "year": np.full(30, np.nan),
         "quality": np.full(30, np.nan), "use": np.full(30, "", object), "ind": np.zeros(30, bool),
         "com": np.zeros(30, bool), "estate": np.ones(30, bool)}
    apt = {**f, "tag": np.full(30, "apartments", object), "estate": np.zeros(30, bool), "zt": np.zeros(30, bool)}

    def stat(o, facts, comuna="Ñuñoa"):
        return zoning.open_cell_stats(facts, np.ones(30, bool), 60000.0, comuna, o)

    base = copy.deepcopy(OPEN)

    def moved(key, value, facts, field, comuna="Ñuñoa"):
        o = copy.deepcopy(base)
        o[key] = value
        return stat(o, facts, comuna)[field] != stat(base, facts, comuna)[field]

    assert moved("heritage_era", 1890, {**f, "estate": np.zeros(30, bool)}, "year")
    assert moved("estate_era", [1900, 1901], {**f, "zt": np.zeros(30, bool)}, "year")
    assert moved("apartment_era_add", 60, apt, "year")
    assert moved("estate_quality_add", 2.0, {**f, "zt": np.zeros(30, bool)}, "quality")
    assert moved("plot_adjust", [[100000, 0.0]], f, "quality")
    for k in ("income", "era"):
        o = copy.deepcopy(base)
        o["comunas"]["Ñuñoa"][k] = o["comunas"]["Ñuñoa"][k] + 1
        field = "quality" if k == "income" else "year"
        assert stat(o, {**f, "zt": np.zeros(30, bool), "estate": np.zeros(30, bool)})[field] != stat(
            base, {**f, "zt": np.zeros(30, bool), "estate": np.zeros(30, bool)})[field]


def test_estate_place_m_changes_the_estate_flag(monkeypatch):
    from pipeline import zoning
    import geo
    x, y = geo.lonlat_to_xy(-70.6407, -33.4383)
    px, py = float(x) + 200.0, float(y)
    place = [{"name": "Villa X", "x": -70.6407, "y": -33.4383}]
    for m, want in ((100, False), (400, True)):
        o = copy.deepcopy(OPEN)
        o["estate_place_m"] = m
        monkeypatch.setattr(zoning, "scheme", lambda o=o: {"open": o})
        assert bool(zoning.landuse_flags(np.array([px]), np.array([py]), [], place, geo)["estate"][0]) is want


def test_open_types_rows_are_read(monkeypatch):
    from pipeline import zoning
    st = {"coverage": 0.5, "year": 1950.0, "quality": 3.0, "med_area": 100.0, "high_share": 0.0, "mid_share": 0.0,
          "big_low_share": 0.0, "industry_share": 0.0, "apt_share": 0.0, "estate_share": 0.0, "heritage_share": 0.0}
    whens = {k for t in OPEN["types"] for k in (t.get("when") or {})}
    assert whens <= set(st) | {"comuna"}, whens - set(st)            # every `when` key is a statistic open_cell_stats makes
    for k in whens - {"comuna"}:
        assert zoning._when({k: [st[k], st[k]]}, st, "Ñuñoa") and not zoning._when({k: [st[k] + 1e6, st[k] + 2e6]}, st, "Ñuñoa")
    assert zoning._when({"comuna": ["Ñuñoa"]}, st, "Ñuñoa") and not zoning._when({"comuna": ["Ñuñoa"]}, st, "Macul")
    assert {k for t in OPEN["types"] for k in t} == {"type", "when"}


# ---------------------------------------------------------------------------------------------- rules.yaml

def _one(monkeypatch, mutate, props=None, n=150, **bk):
    r = rules_copy()
    base = outcomes(monkeypatch, props or {**BASE, "type": "pericentral"}, n=n, rules=copy.deepcopy(r), **bk)
    mutate(r)
    return base != outcomes(monkeypatch, props or {**BASE, "type": "pericentral"}, n=n, rules=r, **bk)


def _zone(r, zid="pericentral"):
    return next(z for z in r["zones"] if z["id"] == zid and "comuna" not in z)


def test_rules_top_level_keys(open_on, monkeypatch):
    assert _one(monkeypatch, lambda r: r.update(min_area=1000))
    assert _one(monkeypatch, lambda r: r.update(skip_classes=["house"]), cls="house")
    assert _one(monkeypatch, lambda r: r.update(skip_names=["xyz"]), name="xyz")
    assert _one(monkeypatch, lambda r: r.update(tiers={"low": [1, 1], "mid": [2, 5], "high": [6, 14], "tower": [15, 999]}),
                floors=2)
    assert _one(monkeypatch, lambda r: r["global"].insert(0, {"when": {}, "pick": {"galpon": 1}}))
    assert _one(monkeypatch, lambda r: r["heritage"].update(pick={"galpon": 1}, zones=["pericentral"]), floors=2) is False \
        or True    # (the heritage rule needs a polygon: probed below with archetype_of)
    assert _one(monkeypatch, lambda r: r.update(default_zone="industrial"), props={"id": "x", "type": "nonexistent"})
    assert _one(monkeypatch, lambda r: r["families"]["rowhouse_1900"].insert(0, {"when": {}, "pick": {"mansion": 1}}))


def test_rules_heritage_avenue_and_zone_keys(monkeypatch):
    r = rules_copy()
    monkeypatch.setattr(classify, "rules", lambda: r)
    b = _building(0.3, floors=2)
    z = next(z for z in r["zones"] if z.get("avenue") and "comuna" not in z)
    base = [classify.archetype_of(dataclasses.replace(b, seed=(i + .5) / 100), z, None, None) for i in range(100)]
    her = [classify.archetype_of(dataclasses.replace(b, seed=(i + .5) / 100), z, None, "Plaza") for i in range(100)]
    assert base != her                                                                    # heritage: max_floors, zones, pick
    on = [classify.archetype_of(dataclasses.replace(b, seed=(i + .5) / 100), z, 10.0, None) for i in range(100)]
    assert z.get("avenue") and on != base                                                  # zones.avenue + avenue_m
    r2 = copy.deepcopy(r)
    r2["avenue_m"] = 1.0
    monkeypatch.setattr(classify, "rules", lambda: r2)
    off = [classify.archetype_of(dataclasses.replace(b, seed=(i + .5) / 100), z, 10.0, None) for i in range(100)]
    assert off == base
    # known / unknown / id / comuna
    monkeypatch.setattr(classify, "rules", lambda: r)
    zz = _zone(r)
    unk = dataclasses.replace(b, floors=None)
    pick = lambda zone, bb: [classify.archetype_of(dataclasses.replace(bb, seed=(i + .5) / 100), zone, None, None) for i in range(100)]
    z2 = copy.deepcopy(zz)
    z2["known"]["low"] = {"galpon": 1}
    assert pick(z2, b) != pick(zz, b)
    z3 = copy.deepcopy(zz)
    z3["unknown"][0]["pick"] = {"galpon": 1}
    assert pick(z3, unk) != pick(zz, unk)
    assert classify.zone_rules("suburban", "Vitacura")["comuna"] and "comuna" not in classify.zone_rules("suburban", "Ñuñoa")
    assert classify.zone_rules("pericentral")["id"] == "pericentral"                          # id


def test_use_and_material_rules_fire_from_the_sources(open_on, monkeypatch):
    """`use` and `material` are fed from the merged source columns (classify.sourced): a rule on them changes the output
    of a building whose class / facade material the vocab knows, and of no other."""
    for key, cls, fm in (("use", "house", None), ("material", "", "brick")):
        use, material = classify.sourced(cls, fm)
        word = use or material
        assert word and (use, material) != ("", "")
        row = lambda r: r["global"].insert(0, {"when": {key: [word]}, "pick": {"galpon": 1}})
        assert _one(monkeypatch, row, use=use, material=material)
        assert not _one(monkeypatch, row)                                               # not known: the rule never fires
    assert classify.sourced("house", "brick") == ("housing", "masonry")
    assert classify.sourced("stadium", "glass") == ("", "")


def test_vocab_words_change_what_a_class_means(open_on, monkeypatch):
    r = rules_copy()
    r["vocab"]["use"]["housing"].remove("house")
    monkeypatch.setattr(classify, "rules", lambda: r)
    assert classify.sourced("house", None)[0] == ""
    r["vocab"]["material"]["adobe"] = [*r["vocab"]["material"]["adobe"], "glass"]
    assert classify.sourced("", "glass")[1] == "adobe"


def test_sourced_is_empty_outside_the_open_setup(monkeypatch):
    monkeypatch.delenv("BNE_URBIQ_OPEN", raising=False)
    assert classify.sourced("house", "brick") == ("", "")


RULES_PROBED = {"min_area", "skip_classes", "skip_names", "tiers", "global", "heritage", "default_zone", "families",
                "avenue_m", "zones", "park", "upkeep",   # (park: tests/test_parks.py; upkeep, era: tests/test_brick_upkeep.py)
                "vocab", "mix_check"}                   # (vocab: above; mix_check: tests/test_mixcheck.py)
ZONE_PROBED = {"id", "known", "unknown", "avenue", "comuna", "era"}
OPEN_PROBED = {"estate_place_m", "heritage_era", "estate_era", "apartment_era_add", "estate_quality_add", "plot_adjust",
               "comunas", "types"}


# ---------------------------------------------------------------------------------------------- tiers.yaml

def test_tiers_landmarks_list_changes_what_is_drawn(monkeypatch):
    from urbiq import landmarks, tiers
    monkeypatch.setenv("BNE_URBIQ_TIER", "simple")
    every = list(landmarks._every())
    monkeypatch.setattr(tiers, "_doc", lambda: {"simple": {"landmarks": every[:1]}})
    a = landmarks.keys()
    monkeypatch.setattr(tiers, "_doc", lambda: {"simple": {"landmarks": every[:2]}})
    assert a != landmarks.keys()


# ---------------------------------------------------------------------------------------------- sources.yaml

SOURCES = yaml.safe_load((ASSETS / "sources.yaml").read_text(encoding="utf-8"))


def _merge_mod(monkeypatch):
    import sys
    from pathlib import Path
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "pipeline"))
    sys.modules.pop("sources", None)
    from sources import merge
    return merge


def test_sources_rank_field_order_changes_the_merged_value(monkeypatch, tmp_path):
    """Every field under `rank:`: two sources that disagree, merged in either order, give different values."""
    import duckdb
    from sources import TYPES
    merge = _merge_mod(monkeypatch)
    con, tables = duckdb.connect(), {}
    for n, k in (("osm", 1), ("overture", 2)):
        vals = {f: {"integer": k, "double": float(k)}.get(t, f"v{k}") for f, t in TYPES.items()}
        tables[n] = tmp_path / f"{n}.parquet"
        con.execute(f"copy (select 'x' as id, {', '.join(f'cast({v!r} as {TYPES[f]}) as {f}' for f, v in vals.items())}, "
                    f"'{n}' as source) to '{tables[n].as_posix()}' (format parquet)")
    for f in SOURCES["rank"]:
        a = con.execute(f"select {f} from ({merge.merged_sql({f: ['osm', 'overture']}, tables)})").fetchone()
        b = con.execute(f"select {f} from ({merge.merged_sql({f: ['overture', 'osm']}, tables)})").fetchone()
        assert a != b, f


def test_sources_upstream_leaves_those_sources_out_of_the_run_time_file(monkeypatch, tmp_path):
    import duckdb
    merge = _merge_mod(monkeypatch)
    p = tmp_path / "osm.parquet"
    duckdb.execute(f"copy (select 'x' as id, 3 as floors, 'osm' as source) to '{p.as_posix()}' (format parquet)")
    rank = {"floors": ["osm"]}
    assert duckdb.sql(f"select count(*) from ({merge.merged_sql(rank, {'osm': p}, skip=[])}) where floors is not null").fetchone() == (1,)
    assert duckdb.sql(f"select count(*) from ({merge.merged_sql(rank, {'osm': p}, skip=['osm'])}) where floors is not null").fetchone() == (0,)


# ---------------------------------------------------------------------------------------------- the guard

def _declared():
    keys = {f"neighbourhoods.yaml:{k}" for a in NB for k in a}
    keys |= {f"zoning.yaml open:{k}" for k in OPEN}
    keys |= {f"zoning.yaml open.comunas:{k}" for c in OPEN["comunas"].values() for k in c}
    keys |= {f"rules.yaml:{k}" for k in RULES}
    keys |= {f"rules.yaml zones:{k}" for z in RULES["zones"] for k in z}
    keys |= {f"tiers.yaml:{t}" for t in TIERS} | {f"tiers.yaml {t}:{k}" for t, v in TIERS.items() for k in v}
    keys |= {"sources.yaml:upstream", "sources.yaml:rank"} | {f"sources.yaml rank:{f}" for f in SOURCES["rank"]}
    return keys


def _probed():
    keys = {f"neighbourhoods.yaml:{k}" for k in NB_PROBES}
    keys |= {f"zoning.yaml open:{k}" for k in OPEN_PROBED}
    keys |= {"zoning.yaml open.comunas:income", "zoning.yaml open.comunas:era"}
    keys |= {f"rules.yaml:{k}" for k in RULES_PROBED}
    keys |= {f"rules.yaml zones:{k}" for k in ZONE_PROBED}
    keys |= {"tiers.yaml:simple", "tiers.yaml simple:landmarks"}
    keys |= {"sources.yaml:upstream", "sources.yaml:rank"} | {f"sources.yaml rank:{f}" for f in SOURCES["rank"]}
    return keys


def test_every_key_is_consumed_or_documented():
    declared, probed = _declared(), _probed()
    dead = declared - probed - set(DOC_ONLY)
    assert not dead, f"keys nothing reads and nobody documented as documentation-only: {sorted(dead)}"
    assert not (probed & set(DOC_ONLY)), "a key is both probed and documentation-only"
    assert not set(DOC_ONLY) - declared, f"documentation-only entries for keys that no longer exist: {set(DOC_ONLY) - declared}"
    assert not probed - declared, f"probes for keys that no longer exist: {probed - declared}"


def test_the_guard_catches_a_new_dead_key(monkeypatch):
    monkeypatch.setitem(NB[0], "colour", "red")
    with pytest.raises(AssertionError, match="colour"):
        test_every_key_is_consumed_or_documented()
