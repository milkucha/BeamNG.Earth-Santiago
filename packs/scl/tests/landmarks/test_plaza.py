"""Plaza de Armas: the landmarks on its four sides (packs/scl/landmarks/{catedral, parroquia_sagrario, palacio_arzobispal,
correo_central, museo_historico, municipalidad, portal_fernandez_concha, portal_bulnes, portal_bulnes_norte,
edificio_edwards, edificio_plaza_de_armas, odeon}.yaml, bands packs/scl/code/bands/lm_plaza.py, sheets
bne_urbiq_scl_lm_plaza_a / _b) and the plaza's statues (packs/scl/space/kit_aliases.yaml `items`).

plaza_outlines.json holds the footprints as BeamNG.Earth's map serves them (Overture 2026-10-21.0, OSM-derived, ODbL;
tools/landmark_outlines.py) and the live outlines near them. Proves: each outline gets its key from the adapter's own
hook and from nothing else; the hook matches nothing for the same outline moved outside the area and nothing in the simple
tier (so the landmarks change the output only in the complex tier, inside the 14 comunas); every model draws at every lod
within budget, deterministically, to its sourced height, with materials that exist and the plaza sheets' own bands; the
five named statues keep their kit pieces."""
import json
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from lm_kit import BASE, drawn, fixture, hook_key, load_adapter, ring_of
from test_space_integration import space  # noqa: F401  (the adapter/space.py fixture)
from urbiq import area, landmarks
from urbiq.landmarks import pieces
from urbiq.mesh.building import LODS

FIX = fixture("plaza_outlines.json")
KEYS = tuple(FIX["keys"])
NEW = ("palacio_arzobispal", "parroquia_sagrario", "portal_fernandez_concha", "portal_bulnes", "portal_bulnes_norte",
       "edificio_edwards", "edificio_plaza_de_armas", "odeon")
OLD = ("catedral", "correo_central", "museo_historico", "municipalidad")
MAIPU = (-33.5106, -70.7572)            # outside the 14 comunas
FULL_MAX, LITE_MAX = 1500, 350
HEIGHT = {                              # (low, high) m: the sources' range; the notes in each YAML say which
    "catedral": (43.5, 45.0), "correo_central": (17.0, 21.0), "museo_historico": (27.0, 31.0),
    "municipalidad": (17.5, 20.5), "palacio_arzobispal": (16.5, 19.0), "parroquia_sagrario": (11.0, 12.5),
    "portal_fernandez_concha": (21.0, 26.0), "portal_bulnes": (17.0, 20.0), "portal_bulnes_norte": (17.0, 20.0),
    "edificio_edwards": (18.0, 21.0), "edificio_plaza_de_armas": (58.0, 59.5), "odeon": (4.5, 7.0)}
STATUES = {"n4785305669": ("scl_statue", "scl_monument_equestrian"),         # Pedro de Valdivia
           "n7935581567": ("scl_monument", "scl_monument_standing"),         # Monumento a la Libertad Americana
           "n7935646895": ("scl_monument", "scl_monument_standing"),         # A los pueblos indigenas
           "n10882467335": ("scl_statue", "scl_monument_standing"),          # cardinal Caro
           "n10882467336": ("scl_statue", "scl_monument_standing")}          # cardinal Silva Henriquez


@pytest.fixture(scope="module")
def sant():
    return load_adapter()


def moved(outline, dlat=MAIPU[0] + 33.4378, dlon=MAIPU[1] + 70.6505):
    return [[la + dlat, lo + dlon] for la, lo in outline]


# ---------------------------------------------------------------------------------------------------- the hook

def test_every_key_is_a_file_inside_the_area_and_the_complex_tier():
    assert set(KEYS) == set(NEW) | set(OLD)
    for k in KEYS:
        assert k in landmarks.keys(), k
        assert area.in_area(*landmarks.entry(k)["match"]), k


@pytest.mark.parametrize("key", KEYS)
def test_the_hook_gives_each_live_outline_its_key(sant, key):
    assert hook_key(sant, FIX["keys"][key]["outline"]) == key


def test_no_neighbour_takes_one_of_our_keys(sant):
    for i, ll in FIX["near"].items():
        assert hook_key(sant, ll) not in KEYS, i


@pytest.mark.parametrize("key", KEYS)
def test_outside_the_area_the_hook_matches_nothing(sant, key):
    """The same shape standing in Maipu: nothing matches, so the stock generator draws it (docs/decisions/006)."""
    ll = moved(FIX["keys"][key]["outline"])
    assert hook_key(sant, ll) is None
    la, lo = landmarks.entry(key)["match"]
    assert area.landmark_allowed(key, la, lo)
    assert not area.landmark_allowed(key, la + MAIPU[0] + 33.4378, lo + MAIPU[1] + 70.6505)


def test_the_simple_tier_draws_none_of_them(sant, monkeypatch):
    """tiers.yaml's simple list names none of the twelve: the same outlines match nothing there (decision 016); the
    complex tier is what changes the output."""
    cache = getattr(sant, "_LM_XY")
    monkeypatch.setenv("BNE_URBIQ_TIER", "simple")
    cache.clear()
    try:
        assert not set(KEYS) & set(landmarks.keys())
        assert all(hook_key(sant, FIX["keys"][k]["outline"]) is None for k in KEYS)
    finally:
        monkeypatch.delenv("BNE_URBIQ_TIER")
        cache.clear()
    assert set(KEYS) <= set(landmarks.keys())
    assert all(hook_key(sant, FIX["keys"][k]["outline"]) == k for k in KEYS)


@pytest.mark.parametrize("key", KEYS)
def test_match_point_and_area_agree_with_the_live_outline(key):
    e = landmarks.entry(key)
    v = FIX["keys"][key]
    poly = Polygon(ring_of(FIX, key))
    assert e["overture_id"] == v["id"]
    assert 0.97 < poly.area / float(e["area_m2"]) < 1.03
    if key in NEW:
        assert [round(x, 5) for x in e["match"]] == [round(x, 5) for x in v["centre"]]
    assert abs(e["match"][0] - v["centre"][0]) < 1e-4 and abs(e["match"][1] - v["centre"][1]) < 1e-4


# ---------------------------------------------------------------------------------------------------- the models

@pytest.mark.parametrize("key", KEYS)
def test_draws_at_every_lod_within_budget_and_is_deterministic(key):
    ring = ring_of(FIX, key)
    full, lite, coll = (drawn(key, ring, lod) for lod in LODS)
    assert 20 < full.tri_count <= FULL_MAX, (key, full.tri_count)
    assert 0 < lite.tri_count <= LITE_MAX and lite.tri_count <= full.tri_count
    assert coll.tri_count > 0
    again = drawn(key, ring, "full")
    assert np.array_equal(np.array(again.P), np.array(full.P)) and again.T == full.T


@pytest.mark.parametrize("key", KEYS)
def test_height_is_in_the_sourced_range_and_is_the_drawn_top(key):
    lo, hi = HEIGHT[key]
    h = landmarks.height(key)
    assert lo <= h <= hi, (key, h)
    top = max(z for _, _, z in np.array(drawn(key, ring_of(FIX, key), "full").P).reshape(-1, 3)) - BASE
    assert top == pytest.approx(h, abs=0.6)


@pytest.mark.parametrize("key", NEW)
def test_model_stays_on_its_footprint(key):
    """Full lod within 3 m of the live outline (cornices, steps); the odeon's roof overhangs by its 8.2 m radius."""
    ring = ring_of(FIX, key)
    poly = Polygon(ring).buffer(3.0 if key != "odeon" else 4.0)
    P = np.array(drawn(key, ring, "full").P).reshape(-1, 3)
    assert all(poly.contains(Point(x, y)) for x, y, _ in P[::3]), key


def test_only_existing_materials_and_pieces_and_the_plazas_own_bands():
    mats = set(__import__("urbiq").atlas.materials())
    for k in NEW:
        for p in landmarks.entry(k)["parts"]:
            assert p["type"] in pieces.PIECES, (k, p["type"])
            for f in ("mat", "glass", "roof_mat"):
                if f in p:
                    pieces.material(p[f])
        assert set(drawn(k, ring_of(FIX, k), "full").materials) <= mats
    uses = {k: set(drawn(k, ring_of(FIX, k), "full").materials) for k in NEW}
    for k in ("palacio_arzobispal", "parroquia_sagrario", "portal_fernandez_concha"):
        assert "bne_urbiq_scl_lm_plaza_a" in uses[k], k
    for k in ("portal_bulnes", "portal_bulnes_norte", "edificio_edwards"):
        assert "bne_urbiq_scl_lm_plaza_b" in uses[k], k


def test_the_plaza_stays_in_the_tile_budget():
    """Twelve models in a 256 m tile: the sum is the worst case of all of them on one (they stand on four tiles)."""
    assert sum(drawn(k, ring_of(FIX, k), "full").tri_count for k in KEYS) <= 6000


def test_every_wall_band_of_the_new_models_exists_in_a_sheet():
    from urbiq import atlas
    for k in NEW:
        for p in landmarks.entry(k)["parts"]:
            for b in ((p.get("faces") or {}).values()):
                for name in ([b] if isinstance(b, str) else b):
                    if not name.startswith("@"):
                        assert atlas.band(name), (k, name)


# ---------------------------------------------------------------------------------------------------- the plaza's statues

def test_the_five_named_statues_keep_their_kit_pieces(space):
    """kit_aliases.yaml `items` gives each of them its piece: without it the hash puts a horse under two cardinals and the
    marble Libertad Americana and an obelisk where a Mapuche figure stands."""
    pts = {p[4]: p[0] for p in json.loads((Path(__file__).resolve().parents[2] / "space" / "kit.json").read_text(
        encoding="utf-8"))["points"]}
    groups = space._kit_groups()
    al = space._aliases()
    keep = dict(al["items"])
    differs = 0
    try:
        for fid, (grp, piece) in STATUES.items():
            assert pts[fid] == grp, fid
            assert space._resolve(grp, fid, groups) == piece, fid
        al["items"] = {}
        for fid, (grp, piece) in STATUES.items():
            differs += space._resolve(grp, fid, groups) != piece
    finally:
        al["items"] = keep
    assert differs >= 4                                  # (only the Valdivia horse was the hash's own pick)
    assert space._resolve("scl_statue", "n7570174548", groups) in groups      # the others stay on the hash
