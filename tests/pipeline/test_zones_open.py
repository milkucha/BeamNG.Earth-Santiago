"""The zones made from open data only (pipeline/zoning.py open_*, pipeline/open_data.py, packs/scl/zones_open.json)."""
import json

import numpy as np
import pytest
import yaml
from shapely.geometry import Polygon, shape

import geo
import open_data
import zoning

ASSETS = zoning.ASSETS


def test_estate_names():
    assert open_data.is_estate_name("Villa Frei")
    assert open_data.is_estate_name("Población Los Castaños")
    assert open_data.is_estate_name("Conjunto Habitacional Los Almendros")
    assert open_data.is_estate_name("  condominio Las Lomas")
    assert not open_data.is_estate_name("Barrio Italia")           # an old neighbourhood, not a planned estate
    assert not open_data.is_estate_name("Parque Villa Real")
    assert not open_data.is_estate_name("")


def _poly(lon, lat, d=0.002):
    return Polygon([(lon - d, lat - d), (lon + d, lat - d), (lon + d, lat + d), (lon - d, lat + d)])


def test_landuse_flags():
    lon, lat = -70.60, -33.50
    lu = [{"landuse": "industrial", "name": "", "geom": _poly(lon, lat)},
          {"landuse": "residential", "name": "Villa Los Pinos", "geom": _poly(lon + 0.05, lat)},
          {"landuse": "residential", "name": "", "geom": _poly(lon + 0.10, lat)},
          {"landuse": "retail", "name": "", "geom": _poly(lon, lat + 0.05)}]
    places = [{"place": "neighbourhood", "name": "Población Norte", "x": lon - 0.05, "y": lat},
              {"place": "neighbourhood", "name": "Barrio Bellas Artes", "x": lon - 0.10, "y": lat}]
    pts = [(lon, lat), (lon + 0.05, lat), (lon + 0.10, lat), (lon, lat + 0.05), (lon - 0.05, lat), (lon - 0.10, lat),
           (lon + 0.2, lat)]
    x, y = geo.lonlat_to_xy(np.array([p[0] for p in pts]), np.array([p[1] for p in pts]))
    got = zoning.landuse_flags(np.asarray(x), np.asarray(y), lu, places, geo, estate_place_m=250)
    assert got["ind"].tolist() == [True, False, False, False, False, False, False]
    assert got["estate"].tolist() == [False, True, False, False, True, False, False]
    assert got["com"].tolist() == [False, False, False, True, False, False, False]


def _facts(n, area, **kw):
    f = {"x": np.arange(n, dtype=float), "y": np.zeros(n), "area": np.full(n, float(area)), "floors": np.full(n, np.nan),
         "tag": np.full(n, "", object), "zt": np.zeros(n, bool), "year": np.full(n, np.nan),
         "quality": np.full(n, np.nan), "use": np.full(n, "", object), "ind": np.zeros(n, bool),
         "com": np.zeros(n, bool), "estate": np.zeros(n, bool)}
    f.update({k: np.asarray(v) for k, v in kw.items()})
    return f


O = zoning.scheme()["open"]



def stats(f, comuna, land=60000.0):
    return zoning.open_cell_stats(f, np.ones(len(f["x"]), bool), land, comuna, O)


def test_comuna_prior_and_plot_size_set_year_and_quality():
    rich = stats(_facts(30, 400), "Vitacura")
    poor = stats(_facts(30, 60), "Puente Alto")
    assert rich["quality"] < 2 and poor["quality"] >= 4.9
    assert rich["year"] == O["comunas"]["Vitacura"]["era"]
    assert 1 <= stats(_facts(30, 40), "Lo Prado")["quality"] <= 5          # (clamped)


def test_estates_heritage_apartments_and_industry():
    f = _facts(30, 90, estate=np.ones(30, bool))
    s = stats(f, "Las Condes")                           # an estate in a rich comuna: era clamped, a bit poorer
    assert O["estate_era"][0] <= s["year"] <= O["estate_era"][1] and s["estate_share"] == 1.0
    s = stats(_facts(30, 150, zt=np.ones(30, bool)), "Providencia")
    assert s["year"] <= O["heritage_era"] and s["heritage_share"] == 1.0
    s = stats(_facts(30, 400, tag=np.full(30, "apartments", object)), "Ñuñoa")
    assert s["apt_share"] == 1.0 and s["year"] == O["comunas"]["Ñuñoa"]["era"] + O["apartment_era_add"]
    f = _facts(30, 400, floors=np.concatenate([np.full(15, 12.0), np.full(15, 2.0)]))
    assert stats(f, "Ñuñoa")["high_share"] == pytest.approx(0.5)
    s = stats(_facts(10, 1800, tag=np.full(10, "warehouse", object)), "Quinta Normal")
    assert s["industry_share"] == 1.0 and s["big_low_share"] == 1.0
    s = stats(_facts(10, 200, ind=np.ones(10, bool)), "Macul")
    assert s["industry_share"] == 1.0


def test_open_types_pick_the_expected_zone():
    def zone(f, comuna, land=60000.0):
        st = stats(f, comuna, land)
        return next((t["type"] for t in O["types"] if zoning._when(t.get("when") or {}, st, comuna)), None)
    assert zone(_facts(10, 2000), "Macul") == "industrial"
    assert zone(_facts(40, 55), "Puente Alto") in ("poblacion", "tract_9010")
    assert zone(_facts(40, 450), "Vitacura") == "suburban"
    assert zone(_facts(40, 200, tag=np.full(40, "apartments", object)), "Providencia") == "highrise_east"
    assert zone(_facts(40, 200, tag=np.full(40, "apartments", object)), "Santiago") == "highrise_new"
    assert zone(_facts(40, 120, zt=np.ones(40, bool)), "Santiago", land=12000.0) == "old_centre"
    assert zone(_facts(40, 140), "Ñuñoa") == "pericentral"


def test_every_area_comuna_has_a_prior_and_every_open_type_has_rules():
    comunas = yaml.safe_load((ASSETS / "area.yaml").read_text(encoding="utf-8"))["comunas"]
    assert set(comunas) <= set(O["comunas"])
    for c in O["comunas"].values():
        assert 1 <= c["income"] <= 5 and 1500 < c["era"] < 2100
    rules = {z["id"] for z in yaml.safe_load((ASSETS / "rules.yaml").read_text(encoding="utf-8"))["zones"]}
    assert {t["type"] for t in O["types"]} <= rules
    assert O["types"][-1]["when"] == {}                 # (every cell gets a type)


def test_no_cadastre_columns_are_read():
    """The open facts never name an exposure or SII column."""
    import inspect
    src = inspect.getsource(zoning.open_facts) + inspect.getsource(zoning.open_cell_stats) + \
        inspect.getsource(zoning.landuse_flags)
    assert "exp_" not in src and "sii_" not in src and "sii/" not in src


def test_zones_open_file():
    p = ASSETS / "zones_open.json"
    if not p.exists():
        pytest.skip("zones_open.json not made yet")
    fc = json.loads(p.read_text(encoding="utf-8"))
    assert "OpenStreetMap" in fc["attribution"] and "Overture" in fc["attribution"]
    comunas = set(yaml.safe_load((ASSETS / "area.yaml").read_text(encoding="utf-8"))["comunas"])
    assert {f["properties"]["comuna"] for f in fc["features"]} == comunas
    rules = {z["id"] for z in yaml.safe_load((ASSETS / "rules.yaml").read_text(encoding="utf-8"))["zones"]}
    for f in fc["features"]:
        assert f["properties"]["type"] in rules
        assert shape(f["geometry"]).is_valid
    assert len(p.read_bytes()) < 3_000_000
