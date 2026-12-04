"""Santiago's airport (Arturo Merino Benitez, SCL): the two terminals, the control tower and the six piers with their
boarding bridges (packs/scl/landmarks/scel_*.yaml, packs/scl/code/landmarks/pieces_scel.py), drawn on their live
outlines. They were drawn through a landmark-only patch (docs/decisions/025) until Pudahuel joined the area on
2026-12-03: the OSM aerodrome polygon (area_landmark_only.json, kept as the example of a patch) lies wholly inside
Pudahuel, so area.yaml `landmark_only:` is empty and the airport draws because it is in the area. The patch tests below
carve the aerodrome out of the area to prove the mechanism is still what it was.

scel_outlines.json holds the footprints as BeamNG.Earth's map serves them (Overture 2026-10-21.0, OSM-derived, ODbL;
tools/landmark_outlines.py) and the live outlines near them; scel_jetbridges.json the OSM aeroway=jet_bridge ways (ODbL).
Proves: the aerodrome is inside Pudahuel; with it carved out, a patch makes the landmarks appear inside it and nowhere
else (the config keys change the output); the models draw at every lod within their budget, deterministically, on their
outlines."""
import math

import numpy as np
import pytest
import yaml
from shapely.geometry import Point, Polygon

from lm_kit import BASE, BOTTOM, Frame, drawn, fixture, hook_key, load_adapter, ring_of
from urbiq import area, classify, landmarks
from urbiq.atlas import ASSETS
from urbiq.landmarks import pieces
from urbiq.mesh.building import LODS
from urbiq.model import Building

FIX = fixture("scel_outlines.json")
JETS = fixture("scel_jetbridges.json")["bridges"]
KEYS = tuple(FIX["keys"])
PIERS = tuple(k for k in KEYS if k.startswith("scel_pier"))
MAIPU = (-33.5106, -70.7572)            # outside the 15 comunas
LEGACY = {"hipodromo_tribuna", "hipodromo_tribuna_2", "votivo", "cementerio_hemiciclo_o"}
FULL_MAX = {"scel_t2": 1300, "scel_t1": 900, "scel_tower": 200}      # (piers: 1400 each, the wavy roof and its bridges)
PIER_MAX, LITE_MAX, TOTAL_MAX = 1400, 150, 8000


@pytest.fixture(scope="module")
def sant():
    return load_adapter()


@pytest.fixture
def reload_landmarks():
    """Rebuild the landmark and area caches after a test changed area.yaml's dict (and again on the way out)."""
    def reset():
        area._landmark_only.cache_clear()
        area._bounds.cache_clear()
        landmarks._every.cache_clear()
        landmarks.height.cache_clear()
    reset()
    yield reset
    reset()


# ---------------------------------------------------------------------------------------------------- the area

def _aerodrome():
    """The OSM aerodrome polygon (area_landmark_only.json: the example patch)."""
    return next(g for pr, g in area._geoms(ASSETS / "area_landmark_only.json") if pr["id"] == "scel")


@pytest.fixture
def carved(monkeypatch, reload_landmarks):
    """The area with the aerodrome carved out, as it was before Pudahuel joined: the airport is outside it."""
    import shapely
    g = shapely.difference(area._area(), _aerodrome())
    shapely.prepare(g)
    monkeypatch.setattr(area, "_area", lambda: g)
    area._bounds.cache_clear()
    reload_landmarks()
    return g


def test_the_airport_is_in_the_area_since_pudahuel_joined():
    for k in KEYS:
        la, lo = FIX["keys"][k]["centre"]
        assert area.in_area(la, lo), k
        assert area.in_landmark_area(la, lo), k
    assert not area.in_landmark_area(*MAIPU)
    assert not area.in_landmark_area(-33.30, -70.40)
    assert area.in_area(-33.4429, -70.6506) and area.in_landmark_area(-33.4429, -70.6506)       # (La Moneda)
    assert area.in_area(-33.4400, -70.7600)                       # Pudahuel's town
    assert not area.config().get("landmark_only")                 # (no patch is needed any more)


def test_the_aerodrome_lies_inside_pudahuel():
    """What made the patch redundant: the polygon's part outside the area is under a hectare."""
    kx = 111320.0 * math.cos(math.radians(-33.4))
    assert _aerodrome().difference(area._area()).area * kx * 111320.0 < 1e4


def test_every_outline_lies_inside_the_polygon():
    """(T2's edge touches a 47 m2 notch of the mapped aerodrome boundary: under 0.2 % of it is outside.)"""
    g = _aerodrome()
    kx = 111320.0 * math.cos(math.radians(-33.4))
    for k, v in FIX["keys"].items():
        poly = Polygon([(lo, la) for la, lo in v["outline"]])
        assert poly.difference(g).area * kx * 111320.0 < 0.002 * v["area_m2"], k


def test_archetypes_reach_the_airport_land_now():
    """A plain building on the airport's land is in the area, so it gets a design (outside the area classify returns None)."""
    b = Building(ring=np.array([[0, 0], [20, 0], [20, 15], [0, 15]], float), lat=-33.3990, lon=-70.7940, seed=0.4)
    assert area.in_area(b.lat, b.lon) and classify.classify(b) is not None


def test_a_patch_is_what_makes_the_airport_draw_without_the_area(carved, reload_landmarks):
    """The mechanism of decision 025, with the aerodrome carved out of the area: the config keys change the output.
    Without `landmark_only` the nine airport landmarks are gone; without `outside_landmarks` the four older ones go too."""
    assert not area.in_area(*FIX["keys"]["scel_t2"]["centre"])
    assert not set(KEYS) & set(landmarks.keys()) and LEGACY <= set(landmarks.keys())
    cfg = area.config()
    keep = dict(cfg)
    try:
        cfg["landmark_only"] = [{"id": "scel", "name": "airport"}]
        reload_landmarks()
        assert set(KEYS) <= set(landmarks.keys()) and LEGACY <= set(landmarks.keys())
        assert not area.in_area(*FIX["keys"]["scel_t2"]["centre"])           # (archetypes, space, zones: still stock)
        assert area.in_landmark_area(*FIX["keys"]["scel_t2"]["centre"])
        cfg["outside_landmarks"] = []
        reload_landmarks()
        assert set(KEYS) <= set(landmarks.keys()) and not LEGACY & set(landmarks.keys())
    finally:
        cfg.clear()
        cfg.update(keep)


def test_the_airport_is_complex_tier_only(monkeypatch):
    """tiers.yaml's simple list does not name it: BNE_URBIQ_TIER=simple draws none of the airport (decision 016)."""
    monkeypatch.setenv("BNE_URBIQ_TIER", "simple")
    assert not set(KEYS) & set(landmarks.keys())
    monkeypatch.delenv("BNE_URBIQ_TIER")
    assert set(KEYS) <= set(landmarks.keys())


def test_corridor_mode_keeps_every_landmark_as_before(reload_landmarks):
    cfg = area.config()
    keep = cfg["area"]
    try:
        cfg["area"] = "corridor"
        reload_landmarks()
        assert set(KEYS) <= set(landmarks.keys()) and LEGACY <= set(landmarks.keys())
    finally:
        cfg["area"] = keep


def test_every_landmark_is_inside_the_area_the_patch_or_listed():
    cfg = area.config()
    listed = set(cfg["outside_landmarks"])
    for k in landmarks.keys():
        la, lo = landmarks.entry(k)["match"]
        assert area.in_landmark_area(la, lo) or k in listed, k
        if k in listed:
            assert not area.in_landmark_area(la, lo), f"{k} no longer needs its outside_landmarks entry"


# ---------------------------------------------------------------------------------------------------- the adapter's hook

@pytest.mark.parametrize("key", KEYS)
def test_the_hook_gives_each_live_outline_its_key(sant, key):
    assert hook_key(sant, FIX["keys"][key]["outline"]) == key


def test_no_neighbour_takes_a_key(sant):
    for i, ll in FIX["near"].items():
        assert hook_key(sant, ll) is None, i


def test_the_hook_matches_nothing_outside_the_area_and_the_patch(sant, carved, reload_landmarks):
    """With the aerodrome carved out of the area and no patch listed, the same outline matches no landmark: the stock output
    outside the area and the patches; listing the patch gives it its key back."""
    ll = FIX["keys"]["scel_t2"]["outline"]
    cfg = area.config()
    keep = cfg["landmark_only"]
    santiago_cache = getattr(sant, "_LM_XY")
    try:
        santiago_cache.clear()
        assert hook_key(sant, ll) is None
        cfg["landmark_only"] = [{"id": "scel", "name": "airport"}]
        reload_landmarks()
        santiago_cache.clear()
        assert hook_key(sant, ll) == "scel_t2"
    finally:
        cfg["landmark_only"] = keep
        reload_landmarks()
        santiago_cache.clear()


@pytest.mark.parametrize("key", KEYS)
def test_match_point_and_area_agree_with_the_live_outline(key):
    e = landmarks.entry(key)
    v = FIX["keys"][key]
    ring = ring_of(FIX, key)
    poly = Polygon(ring)
    assert e["overture_id"] == v["id"]
    assert poly.contains(Point(0.0, 0.0)) or key in ("scel_t2", "scel_t1")       # (the butterfly and the long block: the mean may fall outside)
    assert 0.97 < poly.area / float(e["area_m2"]) < 1.03
    assert [round(x, 5) for x in e["match"]] == [round(x, 5) for x in v["centre"]]


# ---------------------------------------------------------------------------------------------------- the models

@pytest.mark.parametrize("key", KEYS)
def test_draws_at_every_lod_within_budget_and_is_deterministic(key):
    ring = ring_of(FIX, key)
    full, lite, coll = (drawn(key, ring, lod) for lod in LODS)
    cap = FULL_MAX.get(key, PIER_MAX)
    assert 20 < full.tri_count <= cap, (key, full.tri_count)
    assert 0 < lite.tri_count <= max(LITE_MAX, cap // 8) and lite.tri_count < full.tri_count
    assert coll.tri_count > 0
    again = drawn(key, ring, "full")
    assert np.array_equal(np.array(again.P), np.array(full.P)) and again.T == full.T


def test_the_airport_stays_in_the_tile_budget():
    """Nine models, 256 m tiles: the sum is the worst case of all of them on one tile (they never are)."""
    assert sum(drawn(k, ring_of(FIX, k), "full").tri_count for k in KEYS) <= TOTAL_MAX


@pytest.mark.parametrize("key", KEYS)
def test_model_stays_on_its_footprint_but_for_its_bridges(key):
    """The lite and collision lods draw on a 16-corner ring (landmarks.LITE_VERTS), so they may cut a notch of the plan
    by up to 12 m (T2's round cut-outs); both stay inside that."""
    ring = ring_of(FIX, key)
    poly = Polygon(ring).buffer(12.0)
    for lod in ("lite", "collision"):
        P = np.array(drawn(key, ring, lod).P).reshape(-1, 3)
        assert all(poly.contains(Point(x, y)) for x, y, _ in P[::7]), (key, lod)
    P = np.array(drawn(key, ring, "full").P).reshape(-1, 3)
    far = Polygon(ring).buffer(46.0)           # (the full lod: the bridges reach 45 m from the walls)
    assert all(far.contains(Point(x, y)) for x, y, _ in P[::5]), key


def test_heights():
    h = landmarks.height
    assert h("scel_tower") == pytest.approx(60.0)                 # OSM and Overture: 60 m
    assert 16.0 <= h("scel_t2") <= 24.0
    assert 13.0 <= h("scel_t1") <= 18.0
    for k in PIERS:
        assert 11.0 <= h(k) <= 15.0, k
    for k in KEYS:                                              # (height() is the drawn top)
        top = max(z for _, _, z in np.array(drawn(k, ring_of(FIX, k), "full").P).reshape(-1, 3)) - BASE
        assert top == pytest.approx(h(k), abs=0.6), k


def test_only_existing_materials_and_pieces():
    mats = {m for m in __import__("urbiq").atlas.materials()}
    for k in KEYS:
        for p in landmarks.entry(k)["parts"]:
            assert p["type"] in pieces.PIECES, (k, p["type"])
            for f in ("mat", "glass"):
                if f in p:
                    pieces.material(p[f])
    for m in drawn("scel_pier_d", ring_of(FIX, "scel_pier_d"), "full").materials:
        assert m in mats


# ---------------------------------------------------------------------------------------------------- the boarding bridges

def test_every_osm_bridge_is_placed_once():
    n = sum(len(next(p for p in landmarks.entry(k)["parts"] if p["type"] == "scel_jets")["items"])
            for k in KEYS if any(p["type"] == "scel_jets" for p in landmarks.entry(k)["parts"]))
    assert n == len(JETS) == 65
    assert not any(p["type"] == "scel_jets" for p in landmarks.entry("scel_t2")["parts"])     # (T2's bridges are on its piers)


@pytest.mark.parametrize("key", PIERS + ("scel_t1",))
def test_each_bridge_root_stands_on_the_building_and_its_cab_on_the_apron(key):
    ring = ring_of(FIX, key)
    d = landmarks.design(key, Building(ring=ring, lat=-33.4, lon=-70.79, seed=0.37))
    _, fr = landmarks.prepared(key, ring, d)
    poly = Polygon(ring)
    for part in landmarks.entry(key)["parts"]:
        if part["type"] != "scel_jets":
            continue
        for s0, d0, s1, d1 in part["items"]:
            root, cab = Point(fr.xy(fr.smin + s0, d0)), Point(fr.xy(fr.smin + s1, d1))
            assert poly.exterior.distance(root) <= 7.5, (key, s0, d0)
            assert not poly.contains(cab), (key, s1, d1)
            assert 8.0 < root.distance(cab) < 45.0


def test_bridges_are_left_out_of_the_lite_and_collision_lods():
    ring = ring_of(FIX, "scel_pier_c")
    full, lite, coll = (drawn("scel_pier_c", ring, lod) for lod in LODS)
    with_jets = full.tri_count
    d = landmarks.entry("scel_pier_c")
    saved = d["parts"]
    d["parts"] = [p for p in saved if p["type"] != "scel_jets"]
    try:
        without = drawn("scel_pier_c", ring, "full").tri_count
    finally:
        d["parts"] = saved
    assert with_jets - without >= 10 * 20                         # (about 24 triangles a bridge, 10 on this pier)
    assert lite.tri_count < 100 and coll.tri_count < 100
