"""adapter/space.py (the public-space hooks) against stand-ins for the upstream modules it reads: the same object back
outside the corridor, our layers and groups inside it."""
import importlib.util
import math
import sys
import types
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
FORESTAL = (-33.4357, -70.6425)         # inside Parque Forestal's polygon
FAR = (-33.30, -70.40)                  # outside the corridor
GROUPS = ("deciduous", "conifer", "shrub", "rock", "pine_west", "palm", "juniper", "desert_shrub", "desert_rock",
          "oak_west", "tropical", "mediterranean", "conifer_clump", "deciduous_clump", "oak_west_clump",
          "mediterranean_clump", "vine", "straw_n", "straw_s", "silage_n", "silage_s", "eucalyptus",
          "eucalyptus_clump", "poplar", "creosote")       # upstream vegetation.GROUPS (v1.10.1-beta)


@dataclass
class Items:
    lon: np.ndarray
    lat: np.ndarray
    height: np.ndarray
    radius: np.ndarray
    kind: np.ndarray
    group: np.ndarray
    rank: np.ndarray
    yaw: np.ndarray
    scale: np.ndarray

    def __len__(self):
        return len(self.lon)


def _grid_affine(lat, lon):
    lat0, lon0 = float(lat[0, 0]), float(lon[0, 0])
    dla, dlo = float(lat[1, 0] - lat[0, 0]), float(lon[0, 1] - lon[0, 0])
    return lambda lo, la: ((np.asarray(lo) - lon0) / dlo, (np.asarray(la) - lat0) / dla)


@pytest.fixture(scope="module")
def space():
    fake = {
        "santiago": types.SimpleNamespace(ON=True),
        "dnp": types.SimpleNamespace(hypot=np.hypot, sq=np.square),
        "dmath": types.SimpleNamespace(cos=math.cos, atan2=math.atan2),
        "surface": types.SimpleNamespace(ASPHALT=0, GRASS=1, COBBLE=7, LAWN=8, PAVERS=13, BRICK=14, DIRT=15,
                                         grid_affine=_grid_affine),
        "vegetation": types.SimpleNamespace(GROUPS=GROUPS, groups_list=lambda: list(GROUPS), KIND_TREE=0, G_DECIDUOUS=0,
                                            CLUMP_GROUPS=(12, 13, 14, 15, 22), Items=Items),
    }
    saved = {k: sys.modules.get(k) for k in fake}
    sys.modules.update({k: types.ModuleType(k) for k in fake})
    for k, ns in fake.items():
        sys.modules[k].__dict__.update(vars(ns))
    spec = importlib.util.spec_from_file_location("sclspace_test", ROOT / "adapter" / "space.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod
    for k, m in saved.items():
        if m is None:
            sys.modules.pop(k, None)
        else:
            sys.modules[k] = m


def _grid(lat, lon, n=60):
    r, c = np.mgrid[0:n, 0:n]
    return lat + (n / 2 - r) * 2 / 111320.0, lon + (c - n / 2) * 2 / 93000.0


def test_ground_paints_the_park_and_spares_the_road(space):
    lat, lon = _grid(*FORESTAL)
    idx = np.full(lat.shape, 15, np.uint8)
    idx[:, :3] = 0                                      # a road along the west edge
    got = space.ground_over(space.ground_under(idx, lat, lon), lat, lon)
    assert (got == 8).any()
    assert (got[:, :3] == 0).all()


def test_ground_and_trees_untouched_outside_the_corridor(space):
    lat, lon = _grid(*FAR)
    idx = np.full(lat.shape, 15, np.uint8)
    assert space.ground_over(space.ground_under(idx, lat, lon), lat, lon) is idx
    n = 5
    it = Items(np.full(n, FAR[1]), np.full(n, FAR[0]), *(np.ones(n) for _ in range(2)), np.zeros(n, np.uint8),
               np.zeros(n, np.uint8), *(np.zeros(n) for _ in range(3)))
    assert space.trees(it) is it


def test_tree_mix_is_seeded_and_names_known_groups(space):
    rng = np.random.default_rng(1)
    n = 400
    lat, lon = FORESTAL[0] + rng.uniform(-1e-3, 1e-3, n), FORESTAL[1] + rng.uniform(-1e-3, 1e-3, n)
    kind = np.zeros(n, np.uint8)
    kind[:10] = 1                                       # bushes keep their group
    it = Items(lon, lat, np.full(n, 12.0), np.ones(n), kind, np.zeros(n, np.uint8), *(np.zeros(n) for _ in range(3)))
    a, b = space.trees(it), space.trees(it)
    assert (a.group == b.group).all()
    assert (a.group[:10] == 0).all()
    assert len(set(a.group[10:].tolist())) >= 3
    assert int(a.group.max()) < 25 + len(space.TREE_GROUPS)


def test_tile_header_lists_our_groups_only_when_used(space):
    assert space.veg_groups("[[0,1.0,2.0,3.0,0,1,10,0.1],[5,1,2,3,0,1,10,0.2]]") == GROUPS
    assert space.veg_groups("[[0,1,2,3,0,1,10,0.1],[26,1,2,3,0,1,10,0.2]]")[-len(space.TREE_GROUPS):] == space.TREE_GROUPS
    assert space.veg_groups([[25, 1, 2, 3, 0, 1, 10, 0.1]])[-len(space.TREE_GROUPS):] == space.TREE_GROUPS


class _Frame:
    """An equirectangular stand-in for geodesy.EnuFrame round a point."""

    def __init__(self, lat, lon):
        self.lat0, self.lon0, self.kx = lat, lon, np.cos(np.radians(lat)) * 111320.0

    def enu_to_geodetic(self, e, n, h):
        return self.lat0 + np.asarray(n) / 111320.0, self.lon0 + np.asarray(e) / self.kx, h

    def geodetic_to_enu(self, lat, lon, h):
        return (np.asarray(lon) - self.lon0) * self.kx, (np.asarray(lat) - self.lat0) * 111320.0, np.asarray(h) - 550.0


def test_kit_lines_become_pieces_along_them(space, monkeypatch):
    lat, lon = -33.4430, -70.6537                       # Plaza de la Constitucion
    east = 20.0 / (np.cos(np.radians(lat)) * 111320.0)  # 20 m
    doc = {"points": [["scl_obelisk", lon, lat, 0.0, "o"]],
           "lines": [["scl_railing", [[lon, lat + 1e-4], [lon + east, lat + 1e-4]], "r"]]}
    monkeypatch.setattr(space, "_json", lambda name: doc if name == "kit.json" else {})
    monkeypatch.setattr(space, "_kit_groups", lambda: {"scl_obelisk": {"height_m": 8.2},
                                                       "scl_railing": {"height_m": 1.1, "length_m": 2.5}})
    space._kit.cache_clear()
    got = space.rows(_Frame(lat, lon), (-50, -50, 50, 50), lambda la, lo: np.full(np.shape(la), 550.0))
    space._kit.cache_clear()
    rail = [r for r in got if r[0] == "scl_railing"]
    assert len(rail) == 8 and all(min(r[4], 360 - r[4]) < 0.5 for r in rail)
    assert [r for r in got if r[0] == "scl_obelisk"][0][1:4] == [0.0, 0.0, 0.0]



def _dry_and_bare():
    """(a dry park, a thinly wooded one) of parks.json: big, not housing."""
    from urbiq import parks
    big = [p for p in parks.parks() if p["kind"] == "park" and p["area_m2"] > 30000 and p["cover"] <= 0.05]
    dry = next(p for p in big if p["green"] is not None and p["green"] < 0.3)
    return dry, big


def test_a_dry_park_is_painted_grass_not_lawn(space):
    dry, big = _dry_and_bare()

    def painted(p):
        c = p["poly"].representative_point()
        lat, lon = _grid(c.y, c.x, 10)
        got = space.ground_over(space.ground_under(np.full(lat.shape, 15, np.uint8), lat, lon), lat, lon)
        return (got == 1).sum(), (got == 8).sum()

    grass, lawn = painted(dry)
    assert grass > 50 and lawn == 0                                             # GRASS where LAWN would have gone
    grass, lawn = painted(next(p for p in big if p["green"] is not None and p["green"] > 0.9))
    assert lawn > 50 and grass == 0                                             # a green park keeps its LAWN


class _Key(tuple):
    def __new__(cls, box):
        return super().__new__(cls, (14, 0, 0))

    def __init__(self, box):
        self.box = box

    def bounds(self):
        return self.box


def _empty_items():
    z = np.zeros(0)
    return Items(z, z, z, z, np.zeros(0, np.uint8), np.zeros(0, np.uint8), z, z, z)


def test_cell_plants_the_bare_lawn_of_a_park_and_leaves_the_rest_alone(space):
    _, big = _dry_and_bare()
    box = big[0]["poly"].bounds
    veg = types.SimpleNamespace(cell=lambda key: _empty_items())
    space._CELLS.clear()
    got = space.cell(veg, _Key(box))
    mapped = len(space._mapped_trees()[(space._mapped_trees()[:, 0] >= box[0]) & (space._mapped_trees()[:, 0] < box[2])
                                       & (space._mapped_trees()[:, 1] >= box[1]) & (space._mapped_trees()[:, 1] < box[3])])
    planted = slice(mapped, None)                                                # the park's own trees come after the mapped
    assert len(got) - mapped > 20 and (got.kind == 0).all()
    assert (got.rank[planted] >= 0.3).all() and ((got.height[planted] >= 6) & (got.height[planted] <= 14)).all()
    space._CELLS.clear()
    again = space.cell(veg, _Key(box))
    assert (again.lon == got.lon).all() and (again.lat == got.lat).all()         # seeded
    space._CELLS.clear()
    assert len(space.cell(veg, _Key((-70.40, -33.30, -70.39, -33.29)))) == 0     # outside the area: nothing


def test_module_off_gives_upstream_back_untouched(space, monkeypatch):
    """BNE_URBIQ=off: the ground, the cell's items and the tree mix are the object upstream made (stock byte-identity)."""
    _, big = _dry_and_bare()
    box = big[0]["poly"].bounds
    c = big[0]["poly"].representative_point()
    lat, lon = _grid(c.y, c.x, 10)
    idx = np.full(lat.shape, 15, np.uint8)
    items = _empty_items()
    monkeypatch.setattr(space.santiago, "ON", False)
    assert space.ground_over(space.ground_under(idx, lat, lon), lat, lon) is idx
    assert space.cell(types.SimpleNamespace(cell=lambda key: items), _Key(box)) is items
