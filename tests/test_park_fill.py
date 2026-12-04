"""Trees and ground for parks (assets/space/parks.yaml, urbiq/parkfill.py): every key changes the output; the fill is
seeded, independent of how the map is cut into cells, and stays on open lawn."""
import copy

import numpy as np
import shapely

from urbiq import parkfill, parks

CFG = parkfill.config()


def _box():
    p = next(p for p in parks.parks() if p["kind"] == "park" and p["area_m2"] > 100000 and p["cover"] <= 0.05)
    return p["poly"].bounds


def _sites(cfg=None, trees=((), ())):
    return parkfill.sites(*_box(), *trees, cfg=cfg)


def _cfg(**kw):
    c = copy.deepcopy(CFG)
    c["trees"].update(kw)
    return c


def test_every_tree_fill_key_changes_the_sites():
    base = _sites()
    assert len(base) > 50
    probes = {"min_m2": 1e9, "inset_m": 12.0, "spacing_m": 11.0, "grove_m": 60.0, "grove_share": 0.9, "p_grove": 0.9,
              "p_open": 0.5, "height_m": [20, 21]}
    for key, alt in probes.items():
        assert _sites(_cfg(**{key: alt})) != base, key
    x0, y0, x1, y1 = _box()                                                # a canopy over the whole box: nothing is bare
    rng = np.random.default_rng(3)
    canopy = (rng.uniform(x0, x1, 20000), rng.uniform(y0, y1, 20000))
    assert len(_sites(trees=canopy)) < len(base) / 3
    assert _sites(_cfg(near_m=5.0), canopy) != _sites(trees=canopy)
    assert len(_sites(_cfg(max_near=10 ** 6), canopy)) == len(base)
    assert set(CFG["trees"]) == set(probes) | {"near_m", "max_near"}      # a new key needs its probe here


def test_the_fill_is_seeded_and_cell_independent():
    x0, y0, x1, y1 = _box()
    xm = (x0 + x1) / 2
    whole = parkfill.sites(x0, y0, x1, y1, (), ())
    halves = parkfill.sites(x0, y0, xm, y1, (), ()) + parkfill.sites(xm, y0, x1, y1, (), ())
    assert whole == parkfill.sites(x0, y0, x1, y1, (), ()) and sorted(whole) == sorted(halves)


def test_the_fill_stays_on_open_lawn_off_paths_and_walls():
    box = _box()
    got = _sites()
    for lon, lat, h, u in got:
        assert 6 <= h <= 14 and 0 <= u < 1
        assert box[0] <= lon < box[2] and box[1] <= lat < box[3]
    g = parkfill.plantable(*box)
    x, y = parkfill.to_xy(*np.array([[s[0], s[1]] for s in got]).T)
    assert shapely.contains_xy(g, x, y).all()                              # inside the lawn shrunk by inset_m


def test_every_grass_key_changes_the_dry_parks():
    g = CFG["grass"]
    base = parks.dry(g["max_green"], g["min_m2"])
    assert len(base) > 20
    assert len(parks.dry(0.1, g["min_m2"])) < len(base) < len(parks.dry(1.01, g["min_m2"]))     # max_green
    assert len(parks.dry(g["max_green"], 1e9)) == 0 < len(base)                                 # min_m2
    assert set(g) == {"max_green", "min_m2"}


def test_no_fill_in_corridor_mode_or_far_from_the_area(monkeypatch):
    from urbiq import area
    assert parkfill.sites(-70.40, -33.30, -70.39, -33.29, (), ()) == []
    monkeypatch.setattr(area, "config", lambda: {"area": "corridor"})
    assert _sites() == []
