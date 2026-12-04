"""Park structures are the stock generator's: a classless, nameless small footprint in an OSM park is not a house
(rules.yaml `park`, urbiq/parks.py); a named or classed building keeps its archetype; so do polygons that are really housing."""
import copy

import numpy as np
import pytest

from urbiq import area, classify, parks
from urbiq.model import Building


def _park(max_cover):
    """A big, thinly built park's interior point (lat, lon)."""
    p = next(p for p in parks.parks() if p["area_m2"] > 20000 and p["cover"] <= max_cover)
    pt = p["poly"].representative_point()
    return pt.y, pt.x


def _b(lat, lon, w=8.0, d=10.0, **kw):
    return Building(ring=np.array([[0, 0], [w, 0], [w, d], [0, d]], float), lat=lat, lon=lon, seed=0.4, **kw)


@pytest.fixture
def zone(monkeypatch):
    monkeypatch.setattr(area, "zone_at", lambda *a, **k: {"id": "t", "type": "poblacion", "comuna": "Ñuñoa"})


def test_a_classless_small_building_in_a_park_is_left_to_the_stock_generator(zone):
    lat, lon = _park(0.05)
    assert classify.classify(_b(lat, lon)) is None
    assert classify.classify(_b(lat, lon, cls="toilets")) is None
    assert classify.classify(_b(lat, lon, cls="pavilion")) is None


def test_named_classed_big_or_tall_buildings_in_a_park_keep_their_archetype(zone):
    lat, lon = _park(0.05)
    assert classify.classify(_b(lat, lon, cls="house")) is not None
    assert classify.classify(_b(lat, lon, name="Museo")) is not None
    assert classify.classify(_b(lat, lon, w=30, d=30)) is not None        # 900 m2
    assert classify.classify(_b(lat, lon, floors=5)) is not None


def test_the_same_footprint_outside_a_park_is_still_drawn(zone):
    assert classify.classify(_b(-33.4383, -70.6407)) is not None           # Ñuñoa street, no park there
    assert parks.at(-33.4383, -70.6407) is None


def test_an_oversized_cover_means_housing_not_park(zone):
    cov = next(p for p in parks.parks() if p["cover"] > classify.rules()["park"]["max_cover"] and p["area_m2"] > 5000)
    pt = cov["poly"].representative_point()
    assert classify.classify(_b(pt.y, pt.x)) is not None


def test_every_park_key_changes_the_output(zone, monkeypatch):
    lat, lon = _park(0.05)
    r = classify.rules()

    def drawn(lat=lat, lon=lon, **park):
        rr = copy.deepcopy(r)
        rr["park"].update(park)
        monkeypatch.setattr(classify, "rules", lambda: rr)
        return classify.classify(_b(lat, lon, floors=2)) is not None

    assert not drawn()
    assert drawn(max_area=10)                                              # the footprint is 80 m2
    assert drawn(max_floors=1)
    assert drawn(max_cover=-1.0)
    cov = next(p for p in parks.parks() if 0.05 < p["cover"] <= 0.10 and p["area_m2"] > 5000)
    pt = cov["poly"].representative_point()
    assert not drawn(pt.y, pt.x, max_cover=0.10) and drawn(pt.y, pt.x, max_cover=0.02)


def test_park_data_is_sound():
    ps = parks.parks()
    assert len(ps) > 2000
    assert {p["kind"] for p in ps} == {"park", "garden", "recreation_ground"}
    assert sum(p["cover"] <= 0.10 for p in ps) > 0.9 * len(ps)
