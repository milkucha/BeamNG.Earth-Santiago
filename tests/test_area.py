"""urbiq.area: the area test and the zone lookup (docs/scope/area_interface.md)."""
import time

import numpy as np
import pytest

from urbiq import area, classify, corridor

LA_MONEDA = (-33.4429, -70.6506)
MAIPU = (-33.5106, -70.7572)                # Plaza de Maipu: outside all 15 comunas
NUNOA = (-33.4569, -70.5978)                # Plaza Nunoa
PUENTE_ALTO = (-33.6110, -70.5757)          # Plaza de Puente Alto
FAR = (-33.30, -70.40)


@pytest.fixture
def mode():
    """Switch area.yaml's `area:` for one test."""
    cfg = area.config()
    old = cfg["area"]

    def set_(m):
        cfg["area"] = m
        area._area.cache_clear()
        area._bounds.cache_clear()
        area.zones.cache_clear()
    yield set_
    set_(old)


def _old_zone(lat, lon):
    """The zone the chainage rule of before the area gave (rules.yaml zones cut at zoning.yaml's `to` points)."""
    from pipeline import zoning
    c = corridor.load()
    s = c.locate(lat, lon)[0]
    for z in zoning.scheme()["corridor"]:
        if s < c.refs[z["to"]]:
            return z["id"]
    return zoning.scheme()["corridor"][-1]["id"]


def test_comunas_area(mode):
    mode("comunas")
    assert area.in_area(*LA_MONEDA) and area.in_area(*NUNOA) and area.in_area(*PUENTE_ALTO)
    assert not area.in_area(*MAIPU) and not area.in_area(*FAR)
    got = area.in_area(np.array([LA_MONEDA[0], MAIPU[0]]), np.array([LA_MONEDA[1], MAIPU[1]]))
    assert got.tolist() == [True, False]


def test_corridor_mode_is_the_old_corridor(mode):
    mode("corridor")
    c = corridor.load()
    rng = np.random.default_rng(3)
    lat = rng.uniform(c.bbox[0], c.bbox[2], 400)
    lon = rng.uniform(c.bbox[1], c.bbox[3], 400)
    old = np.array([c.locate(a, o) is not None for a, o in zip(lat, lon)])
    assert old.any() and not old.all()
    assert (area.in_area(lat, lon) == old).all()
    assert not area.in_area(*NUNOA)


def test_corridor_zones_match_the_chainage_rule(mode):
    mode("corridor")
    c = corridor.load()
    rng = np.random.default_rng(7)
    lat = rng.uniform(c.bbox[0], c.bbox[2], 6000)
    lon = rng.uniform(c.bbox[1], c.bbox[3], 6000)
    inside = [(a, o) for a, o in zip(lat, lon) if c.locate(a, o) is not None]
    assert len(inside) > 500
    for a, o in inside:
        assert area.zone_at(a, o)["id"] == _old_zone(a, o)


def test_zone_lookup(mode):
    mode("comunas")
    assert area.zone_at(*LA_MONEDA)["type"] == "centro"
    assert classify.zone_of(*LA_MONEDA)[0]["id"] == "centro"
    assert area.zone_at(*FAR) is None
    assert classify.zone_of(*FAR)[0]["id"] == classify.rules()["default_zone"]
    props, _ = area.zones()
    pts = [LA_MONEDA, NUNOA, PUENTE_ALTO, FAR]
    idx = area.zones_at([p[0] for p in pts], [p[1] for p in pts])
    for (a, o), i in zip(pts, idx):
        z = area.zone_at(a, o)
        assert (props[i] if i >= 0 else None) == z


def test_every_zone_type_has_rules():
    ids = {z["id"] for z in classify.rules()["zones"]}
    props, _ = area.zones()
    assert {p["type"] for p in props} <= ids
    assert classify.rules()["default_zone"] in ids


def test_fast_for_many_footprints(mode):
    mode("comunas")
    rng = np.random.default_rng(1)
    lat, lon = rng.uniform(-33.65, -33.35, 200_000), rng.uniform(-70.75, -70.43, 200_000)
    area.in_area(lat[:10], lon[:10])
    area.zones_at(lat[:10], lon[:10])
    t = time.perf_counter()
    inside = area.in_area(lat, lon)
    zi = area.zones_at(lat, lon)
    dt = time.perf_counter() - t
    assert inside.any() and (~inside).any() and len(zi) == len(lat)
    assert dt < 3.0, dt
