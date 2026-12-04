"""BNE_URBIQ_KIT=generic (the "basic" A/B setup): adapter/space.py keeps its placement but draws only stock models and
materials (packs/scl/space/generic.yaml). Stand-ins for upstream's modules, as test_space_polish; the names in
generic.yaml are checked against upstream/ (the pinned clone) when it is there."""
import importlib.util
import json
import math
import re
import sys
import types
from collections import namedtuple
from pathlib import Path

import numpy as np
import pytest
import shapely
import yaml

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream"
GENERIC = yaml.safe_load((ROOT / "packs/scl/space/generic.yaml").read_text(encoding="utf-8"))
IN = (-33.4430, -70.6537)               # Plaza de la Constitucion (inside the area)
GROUPS = ("deciduous", "conifer", "shrub", "rock", "pine_west", "palm", "juniper", "desert_shrub", "desert_rock",
          "oak_west", "tropical", "mediterranean", "conifer_clump", "deciduous_clump", "oak_west_clump",
          "mediterranean_clump", "vine", "straw_n", "straw_s", "silage_n", "silage_s", "eucalyptus",
          "eucalyptus_clump", "poplar", "creosote")          # (vegetation.GROUPS at v1.10.1-beta)
Items = namedtuple("Items", "lon lat height radius kind group rank yaw scale")


class Frame:
    def __init__(self, lat, lon):
        self.lat0, self.lon0, self.kx = lat, lon, np.cos(np.radians(lat)) * 111320.0

    def enu_to_geodetic(self, e, n, h):
        return self.lat0 + np.asarray(n) / 111320.0, self.lon0 + np.asarray(e) / self.kx, h

    def geodetic_to_enu(self, lat, lon, h):
        return (np.asarray(lon) - self.lon0) * self.kx, (np.asarray(lat) - self.lat0) * 111320.0, np.asarray(h) - 550.0


@pytest.fixture(scope="module")
def space():
    fake = {
        "santiago": types.SimpleNamespace(ON=True),
        "dnp": types.SimpleNamespace(hypot=np.hypot, sq=np.square, lstsq=np.linalg.lstsq, matmul=np.matmul, cos=np.cos,
                                     sin=np.sin),
        "dmath": types.SimpleNamespace(cos=math.cos, atan2=math.atan2),
        "plazas": types.SimpleNamespace(merge=lambda a, b: b if a is None else a),
        "vegetation": types.SimpleNamespace(GROUPS=GROUPS, groups_list=lambda: list(GROUPS), Items=Items, KIND_TREE=0, CLUMP_GROUPS=(12, 13, 14, 15, 22),
                                            G_DECIDUOUS=0),
    }
    saved = {k: sys.modules.get(k) for k in fake}
    sys.modules.update({k: types.ModuleType(k) for k in fake})
    for k, ns in fake.items():
        sys.modules[k].__dict__.update(vars(ns))
    spec = importlib.util.spec_from_file_location("sclspace_kit", ROOT / "adapter" / "space.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod
    for k, m in saved.items():
        if m is None:
            sys.modules.pop(k, None)
        else:
            sys.modules[k] = m


@pytest.fixture
def generic(monkeypatch):
    monkeypatch.setenv("BNE_URBIQ_KIT", "generic")


def _clear(space):
    for f in (space._kit, space._kit_generic, space._paving, space._paving_generic, space._tree_rules_generic):
        f.cache_clear()


# --- the names are stock -------------------------------------------------------------------------------------------
def _catalog():
    lua = UP / "mod/beamng_earth/lua/ge/extensions/beamngEarth"
    if not (lua / "trees.lua").exists():
        pytest.skip("no upstream/ clone")
    text = (lua / "trees.lua").read_text(encoding="utf-8") + (lua / "frFenceAssets.lua").read_text(encoding="utf-8")
    return set(re.findall(r"^\s*(\w+) = \{", text, re.M)) | set(re.findall(r"M\.CATALOG\.(\w+) =", text))


def test_generic_names_are_upstream_groups_and_materials():
    cat = _catalog()
    veg = (UP / "server/vegetation.py").read_text(encoding="utf-8")
    for ours, stock in GENERIC["trees"].items():
        assert not ours.startswith("scl_") or stock in GROUPS, ours
        assert f'"{stock}"' in veg and stock in cat
    for kind, k in GENERIC["kit"].items():
        assert k is None or (k["group"] in cat and not k["group"].startswith("scl_")), kind
    mats = set()
    for f in (UP / "mod/beamng_earth/levels/beamng_earth/art/shapes/beamngEarth").glob("**/*.materials.json"):
        mats |= set(json.loads(f.read_text(encoding="utf-8")))
    plazas = (UP / "server/plazas.py").read_text(encoding="utf-8")
    for ours, (stock, rep) in GENERIC["materials"].items():
        assert stock in mats or f'("{stock}", {rep})' in plazas, stock       # (italy_sidewalk_tiles: the game's own)
        assert not stock.startswith("bne_urbiq_scl")


# --- trees -----------------------------------------------------------------------------------------------------------
def test_generic_trees_keep_upstreams_group_but_where_a_tree_is_mapped(space, generic, monkeypatch):
    lat, lon = IN
    east = 30.0 / (np.cos(np.radians(lat)) * 111320.0)
    pts = [[lon, lat, 12.0, "Platanus"], [lon + east, lat, 0.0, "Quillaja"], [lon + 2 * east, lat, 0.0, "Phoenix"]]
    monkeypatch.setattr(space, "_json", lambda name: {"points": pts} if name == "trees.json" else {})
    _clear(space)
    n = 4
    it = Items(np.array([lon, lon + east, lon + 2 * east, lon + 3 * east]), np.full(n, lat), np.full(n, 10.0),
               np.full(n, 3.0), np.zeros(n, np.uint8), np.array([4, 4, 4, 1], np.uint8), np.zeros(n), np.zeros(n),
               np.ones(n))
    got = space.trees(it).group
    _clear(space)
    assert [GROUPS[g] for g in got] == ["deciduous", "mediterranean", "palm", "conifer"]    # (the last: upstream's)
    assert (got < len(GROUPS)).all()
    assert space.veg_groups([[int(g)] for g in got]) == GROUPS


def test_every_taxon_has_a_stock_group(space, generic, monkeypatch):
    doc = yaml.safe_load((ROOT / "packs/scl/space/trees.yaml").read_text(encoding="utf-8"))
    lat, lon = IN
    monkeypatch.setattr(space, "_json", lambda name: {"points": [[lon, lat, 0.0, t] for t in doc["taxa"]]}
                        if name == "trees.json" else {})
    _clear(space)
    _, mapped = space._tree_rules_generic()
    _clear(space)
    assert len(mapped) == len(doc["taxa"]) and (mapped[:, 2] < len(GROUPS)).all()


# --- the street kit --------------------------------------------------------------------------------------------------
def _kit_doc(lat, lon):
    kx = np.cos(np.radians(lat)) * 111320.0
    return {"points": [["bench", lon, lat, 90.0, "b"], ["scl_fountain", lon + 10 / kx, lat, 0.0, "f"],
                       ["scl_monument", lon + 20 / kx, lat, 0.0, "m"], ["scl_statue", lon + 30 / kx, lat, 0.0, "s"],
                       ["streetlight", lon, lat + 10 / 111320.0, 0.0, "l"]],
            "lines": [["scl_railing_park", [[lon, lat - 10 / 111320.0], [lon + 10 / kx, lat - 10 / 111320.0]], "r"]]}


def _rows(space, monkeypatch, props=None):
    lat, lon = IN
    doc = _kit_doc(lat, lon)
    monkeypatch.setattr(space, "_json", lambda name: doc if name == "kit.json" else {})
    _clear(space)
    got = space.rows(Frame(lat, lon), (-50, -50, 50, 50), lambda la, lo: np.full(np.shape(la), 550.0),
                     [] if props is None else props)
    _clear(space)
    return got


def test_generic_kit_is_stock_and_keeps_the_placement(space, generic, monkeypatch):
    got = _rows(space, monkeypatch)
    assert sorted({r[0] for r in got}) == ["bench", "fr_fence_iron", "streetlight"]     # no fountain, monument, statue
    bench = [r for r in got if r[0] == "bench"][0]
    assert bench[1:3] == [0.0, 0.0] and bench[4] == 0.0 and bench[6] == 0.9   # faces north: its front (+y) at yaw + 90
    rail = sorted((r for r in got if r[0] == "fr_fence_iron"), key=lambda r: r[1])
    assert [r[1] for r in rail] == [1.1, 3.3, 5.5, 7.7] and all(r[2] == -10.0 and r[6] == 1.23 for r in rail)


def test_unset_kit_is_ours(space, monkeypatch):
    monkeypatch.delenv("BNE_URBIQ_KIT", raising=False)
    got = _rows(space, monkeypatch)
    assert all(r[0].startswith("scl_") for r in got)
    assert any(r[0].startswith("scl_fountain") for r in got)


def test_generic_bench_replaces_upstreams_and_lenses_stay_stock(space, generic, monkeypatch):
    props = [["bench", 0.5, 0.0, 0.0, 0.0, 1.0, 0.9, 0.0], ["lamplens", 0.0, 10.0, 9.0, 0.0, 1.0, 1.0, 0.0]]
    got = _rows(space, monkeypatch, props)
    assert props == [["lamplens", 0.0, 10.0, 9.0, 0.0, 1.0, 1.0, 0.0]]       # their bench out, the lens not dimmed
    assert len([r for r in got if r[0] == "bench"]) == 1


# --- paving ----------------------------------------------------------------------------------------------------------
def test_generic_paving_is_stock(space, generic, monkeypatch):
    lat, lon = IN
    kx = np.cos(np.radians(lat)) * 111320.0
    sq = [[lon + x / kx, lat + y / 111320.0] for x, y in ((0, 0), (20, 0), (20, 20), (0, 20), (0, 0))]
    doc = {"areas": [["bne_urbiq_scl_paving_granite", [sq], "a"]],
           "paths": [["bne_urbiq_scl_paving_maicillo", 3.0, [[lon, lat - 20 / 111320.0], [lon + 30 / kx, lat - 20 / 111320.0]],
                      "p"],
                     ["bne_urbiq_scl_paving_baldosa", 6.0, [[lon - 30 / kx, lat], [lon - 30 / kx, lat + 30 / 111320.0]], "q"]]}
    monkeypatch.setattr(space, "_json", lambda name: doc if name == "paving.json" else {})
    monkeypatch.setattr(space, "road_lines", lambda frame, box, md: [])
    _clear(space)
    P, T, UV, mats, I = space.with_paving(None, Frame(lat, lon), (-50, -50, 50, 50),
                                          lambda la, lo: np.full(np.shape(la), 550.0), (0.0, 0.0, 0.0), md=object())
    _clear(space)
    assert mats == ["bne_eu_walk_slabs", "italy_sidewalk_tiles", "bne_eu_walk_gravel"]     # (generic_priority)
    assert len(T) and shapely.Polygon(P[T[I == 1][0]][:, :2]).area > 0
