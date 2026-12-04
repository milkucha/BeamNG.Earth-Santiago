"""BNE_URBIQ_OPEN=on: the open setup (urbiq/switches.py): switch, Open Buildings floors, OSM heritage, open zones."""
import json

import pytest
from shapely.geometry import Polygon

from urbiq import area, corridor, openheights, switches
from urbiq.atlas import ASSETS


@pytest.fixture
def open_on(monkeypatch):
    monkeypatch.setenv("BNE_URBIQ_OPEN", "on")


def test_switch_unset_changes_nothing(monkeypatch):
    monkeypatch.delenv("BNE_URBIQ_OPEN", raising=False)
    assert not switches.open_data() and switches.active() == {}
    assert openheights.at(-33.4429, -70.6506) is None


def test_open_switch_is_reported(open_on):
    assert switches.open_data() and switches.active() == {"BNE_URBIQ_OPEN": "on"}


def test_open_heights_lookup(open_on):
    d = json.loads((ASSETS / "open_heights.json").read_text(encoding="utf-8"))
    assert len(d["columns"]["floors"]) > 100_000
    i, tw = next((int(i), f) for i, f in d["tower"].items())
    assert tw >= 15 and tw > d["columns"]["floors"][i]            # a tower flag is the floors of the tallest part
    lat = (d["lat0"] + sum(d["columns"]["dlat"][: i + 1])) / d["scale"]
    lon = (d["lon0"] + d["columns"]["lon"][i]) / d["scale"]
    assert openheights.at(lat, lon) >= d["columns"]["floors"][i]  # (the nearest record within 8 m: maybe a neighbour)
    assert openheights.at(-33.0, -70.0) is None


def test_open_zones_hold_the_corridor():
    lat, lon = -33.43828, -70.64066                              # Centro, inside the corridor
    corridor_ids = {f["properties"]["id"] for f in
                    json.loads((ASSETS / "zones_corridor.json").read_text(encoding="utf-8"))["features"]}
    assert area.zone_at(lat, lon)["id"] in corridor_ids         # setup 3: the corridor's zone wins
    assert len(area.zones(True)[0]) == len(area.zones()[0]) - len(corridor_ids)   # (its own zones left out)
    assert area.zone_at(lat, lon, open_=True)["id"] not in corridor_ids - {"el_golf"}


def test_heritage_osm_polygons_are_read():
    h = json.loads((ASSETS / "heritage_osm.json").read_text(encoding="utf-8"))
    assert h["zones"] and "OpenStreetMap" in h["attribution"]
    p = Polygon(h["zones"][0]["ring"]).representative_point()
    assert corridor.load().heritage_at(p.y, p.x) is not None
