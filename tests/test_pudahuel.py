"""Pudahuel, the 15th comuna (docs/city_tool/ADD_PLACE.md): it is in the area, its zones and neighbourhoods are read,
its zoning row moves its cells, and what lies outside it is still outside."""
import copy
import json

import numpy as np
import pytest
import shapely
import yaml

from urbiq import area, atlas

POBLACIONES = (-33.4405, -70.7525)       # Pudahuel poblaciones (Avenida San Pablo side)
SUR = (-33.4590, -70.7480)               # Pudahuel Sur
CDV = (-33.4560, -70.8500)               # Ciudad de los Valles
TERMINAL = (-33.3925, -70.7940)          # inside the airport grounds
WEST = (-33.4200, -70.9200)              # farmland in the west
OUTSIDE = {"Maipú": (-33.5106, -70.7572), "Quilicura": (-33.3637, -70.7316), "Lampa": (-33.2850, -70.8800)}


def test_pudahuel_is_in_the_area_and_its_neighbours_stay_out():
    for p in (POBLACIONES, SUR, CDV, TERMINAL, WEST):
        assert area.in_area(*p), p
    for name, p in OUTSIDE.items():
        assert not area.in_area(*p), name
    assert "Pudahuel" in area.config()["comunas"]


def test_the_old_outline_is_kept():
    """The 14 comunas' own centres and edges are inside as before."""
    for p in [(-33.4429, -70.6506), (-33.4569, -70.5978), (-33.6110, -70.5757), (-33.4560, -70.7000)]:
        assert area.in_area(*p), p


def test_pudahuel_zones_exist_and_neighbourhoods_win():
    zones = json.loads((atlas.ASSETS / "zones_open.json").read_text(encoding="utf-8"))["features"]
    mine = [f for f in zones if f["properties"]["comuna"] == "Pudahuel"]
    assert mine and {f["properties"]["type"] for f in mine} <= {z["id"] for z in __import__("urbiq.classify", fromlist=["x"]).rules()["zones"]}
    for p, want in ((CDV, "ciudad_de_los_valles"), (POBLACIONES, "pudahuel_poblaciones"), (SUR, "pudahuel_sur_villas")):
        z = area.zone_at(*p, open_=True)
        assert z and z["id"] == want and z["comuna"] == "Pudahuel", (p, z)


def test_the_zoning_row_moves_the_cells():
    from pipeline import zoning
    o = zoning.scheme()["open"]
    assert set(o["comunas"]["Pudahuel"]) == {"income", "era"}
    f = {"x": np.arange(30.0), "y": np.zeros(30), "area": np.full(30, 90.0), "floors": np.full(30, np.nan),
         "tag": np.full(30, "", object), "zt": np.zeros(30, bool), "year": np.full(30, np.nan),
         "quality": np.full(30, np.nan), "use": np.full(30, "", object), "ind": np.zeros(30, bool),
         "com": np.zeros(30, bool), "estate": np.zeros(30, bool)}
    base = zoning.open_cell_stats(f, np.ones(30, bool), 60000.0, "Pudahuel", o)
    for key, field in (("income", "quality"), ("era", "year")):
        o2 = copy.deepcopy(o)
        o2["comunas"]["Pudahuel"][key] += 0.5
        assert zoning.open_cell_stats(f, np.ones(30, bool), 60000.0, "Pudahuel", o2)[field] != base[field]


def test_every_neighbourhood_is_inside_its_comuna_by_the_outline():
    """(tests/test_neighbourhoods.py does it with the comunas file of the pipeline run; this with area.json alone.)"""
    areas = [a for a in yaml.safe_load((atlas.ASSETS / "neighbourhoods.yaml").read_text(encoding="utf-8"))["areas"]
             if a["comuna"] == "Pudahuel"]
    assert {a["id"] for a in areas} == {"ciudad_de_los_valles", "pudahuel_poblaciones", "pudahuel_sur_villas"}
    for a in areas:
        g = shapely.polygons(np.array(a["ring"], float))
        assert area.in_area(*g.representative_point().coords[0][::-1]), a["id"]
