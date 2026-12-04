"""The landmarks_b group (Palacio Cousiño, Estación Mapocho, Mercado Central, La Merced, Santo Domingo, El Salvador,
Sacramentinos, Palacio Pereira, Gratitud Nacional, San Francisco de Borja) on synthetic rings and on their live-map
outlines (no data files): every skin names a band of their own sheets, the budgets hold, each match point is its
footprint's (the Overture outline's vertex mean, inside it), the Gratitud Nacional is a landmark before the
parish-church rule."""
import math

import numpy as np
import pytest

from urbiq import atlas, landmarks, mesh
from urbiq.landmarks import pieces_mid
from urbiq.landmarks.frame import bearing_normal
from urbiq.model import Building
from urbiq.textures import bands

KEYS = ("palacio_cousino", "estacion_mapocho", "mercado_central", "merced", "santo_domingo", "salvador",
        "sacramentinos", "palacio_pereira", "gratitud_nacional", "san_borja")
BASE, BOTTOM = 10.0, 8.5

# The live map's outlines (Overture 2026-10-21.0, the release BeamNG.Earth's pin reads; MAIN data/raw/overture),
# outer rings [lat, lon] simplified to at most 18 corners (within 3 % of the full ring's area).
OUTLINES = {
    "palacio_cousino": [[-33.452099, -70.656835], [-33.45236, -70.656779], [-33.45234, -70.656644],
                        [-33.452395, -70.656608], [-33.452328, -70.656563], [-33.452308, -70.656425],
                        [-33.452134, -70.656506], [-33.452046, -70.656481], [-33.452057, -70.656556],
                        [-33.451964, -70.656576], [-33.451953, -70.656639], [-33.451995, -70.65678],
                        [-33.452088, -70.656763]],
    "estacion_mapocho": [[-33.432416, -70.654783], [-33.432647, -70.65386], [-33.432108, -70.653676],
                         [-33.431902, -70.654571], [-33.431899, -70.654607], [-33.431968, -70.65463],
                         [-33.431821, -70.655246], [-33.43219, -70.655372], [-33.432168, -70.655463],
                         [-33.432257, -70.655493], [-33.432419, -70.654869], [-33.432418, -70.654814],
                         [-33.432336, -70.654785], [-33.432342, -70.654758]],
    "mercado_central": [[-33.434138, -70.651582], [-33.434162, -70.651318], [-33.434068, -70.651322],
                        [-33.434066, -70.651257], [-33.434159, -70.651238], [-33.434109, -70.651014],
                        [-33.434152, -70.651012], [-33.434145, -70.650788], [-33.43405, -70.650792],
                        [-33.434048, -70.650726], [-33.434143, -70.650723], [-33.434137, -70.650507],
                        [-33.433539, -70.650485], [-33.433533, -70.650733], [-33.433422, -70.650758],
                        [-33.433478, -70.651446], [-33.433386, -70.65145], [-33.43339, -70.651608]],
    "merced": [[-33.438112, -70.646946], [-33.438399, -70.646903], [-33.438335, -70.646256], [-33.438247, -70.646269],
               [-33.438232, -70.64612], [-33.438048, -70.646146], [-33.438062, -70.64629], [-33.438048, -70.646315]],
    "santo_domingo": [[-33.43597, -70.650121], [-33.435404, -70.6502], [-33.435406, -70.650216],
                      [-33.435397, -70.650217], [-33.435406, -70.650313], [-33.435257, -70.650333],
                      [-33.435266, -70.65043], [-33.435252, -70.650432], [-33.435256, -70.650508],
                      [-33.435422, -70.650486], [-33.435429, -70.650559], [-33.436004, -70.650481]],
    "salvador": [[-33.441133, -70.661628], [-33.440833, -70.661651], [-33.440867, -70.661993], [-33.441357, -70.661947],
                 [-33.441464, -70.661901], [-33.441474, -70.661799], [-33.441546, -70.661747],
                 [-33.44154, -70.661674], [-33.441462, -70.66164], [-33.441435, -70.661584],
                 [-33.441328, -70.661586], [-33.441325, -70.661553], [-33.441204, -70.661567],
                 [-33.441207, -70.661608]],
    "sacramentinos": [[-33.45119, -70.648989], [-33.451242, -70.649353], [-33.45119, -70.649363],
                      [-33.451215, -70.649535], [-33.451269, -70.649524], [-33.451305, -70.649637],
                      [-33.451422, -70.649655], [-33.451529, -70.64947], [-33.451504, -70.649299],
                      [-33.45145, -70.64931], [-33.451448, -70.649024], [-33.451393, -70.648944]],
    "palacio_pereira": [[-33.440331, -70.658422], [-33.44029, -70.658029], [-33.439767, -70.658103],
                        [-33.439804, -70.658494]],
    "gratitud_nacional": [[-33.447693, -70.668318], [-33.447686, -70.668091], [-33.447567, -70.667732],
                          [-33.44752, -70.667664], [-33.447424, -70.667695], [-33.44743, -70.668031],
                          [-33.447518, -70.668325], [-33.4476, -70.668392]],
    "san_borja": [[-33.439631, -70.637314], [-33.439802, -70.637138], [-33.439776, -70.637078],
                  [-33.439463, -70.637204], [-33.439374, -70.637282], [-33.439412, -70.637397],
                  [-33.439433, -70.637418]],
}
# ... and the full rings' vertex means (what the server computes, the grid lookups' key): the YAML's match points
OUTLINE_CENTRE = {
    "palacio_cousino": (-33.4521643, -70.6566627), "estacion_mapocho": (-33.4322373, -70.6544623),
    "mercado_central": (-33.4338593, -70.6510457), "merced": (-33.4381478, -70.6465906),
    "santo_domingo": (-33.4355248, -70.6503880), "salvador": (-33.4413159, -70.6617282),
    "sacramentinos": (-33.4513431, -70.6493102), "palacio_pereira": (-33.4399970, -70.6582857),
    "gratitud_nacional": (-33.4475529, -70.6680561), "san_borja": (-33.4395751, -70.6372496),
}


def rect(key, aspect=1.6):
    e = landmarks.entry(key)
    a = float(e["area_m2"])
    w = math.sqrt(a * aspect)
    d = a / w
    nx, ny = bearing_normal(e["bearing"])
    ux, uy = -ny, nx
    return np.array([(-ux * w / 2, -uy * w / 2), (ux * w / 2, uy * w / 2),
                     (ux * w / 2 - nx * d, uy * w / 2 - ny * d), (-ux * w / 2 - nx * d, -uy * w / 2 - ny * d)])


def draw(key, ring, lod="full"):
    s = mesh.RecordingSink()
    d = landmarks.design(key, Building(ring=np.asarray(ring, float), lat=-33.44, lon=-70.65, seed=0.5))
    landmarks.draw(s, ring, d, BASE, BOTTOM, lod)
    return s


def _skins(part):
    out = []
    if "skin" in part:
        out.append(part["skin"])
    out += list((part.get("skins") or {}).values())
    ends = part.get("ends") or {}
    out += [v for k, v in ends.items() if k in ("lo", "hi")]
    return out


def test_all_keys_exist():
    assert set(KEYS) <= set(landmarks.keys())


@pytest.mark.parametrize("key", KEYS)
def test_skins_are_ours_or_tiles(key):
    """Band skins name a band of the lm_b sheets (drawn by an lm_b_ module, in colour: no tint); tiles exist."""
    for part in landmarks.entry(key)["parts"]:
        for sk in _skins(part):
            sp = pieces_mid._norm(sk)
            if "band" in sp:
                b = atlas.band(sp["band"])
                assert b.material.startswith("bne_urbiq_scl_lm_b_"), (key, sp)
                assert bands.DRAW[sp["band"]].__module__.startswith("urbiq.textures.bands.lm_b_"), sp
                assert 0 <= int(sp.get("bay", 0)) < b.bays
                assert "color" not in sp and "band_color" not in part
            else:
                assert sp["tile"] in atlas.materials(), (key, sp)


def test_sheets_fit():
    mine = [m for m in atlas.materials() if m.startswith("bne_urbiq_scl_lm_b_")]
    assert 1 <= len(mine) <= 6
    for m in mine:
        assert len(atlas.sheets()[m]["bands"]) <= atlas.SLOTS


@pytest.mark.parametrize("key", KEYS)
def test_budgets(key):
    full, lite = draw(key, rect(key)), draw(key, rect(key), "lite")
    assert 0 < lite.tri_count <= 300
    assert lite.tri_count <= full.tri_count <= 1500


@pytest.mark.parametrize("key", KEYS)
def test_match_point_is_the_live_outline_centre(key):
    """The YAML's match point is the live outline's vertex mean (what the adapter computes) and finds its key."""
    lat, lon = OUTLINE_CENTRE[key]
    e = landmarks.entry(key)
    assert abs(e["match"][0] - lat) < 2e-6 and abs(e["match"][1] - lon) < 2e-6
    assert landmarks.match(lat, lon) == key
    assert e["overture_id"] and e["area_m2"] > 0


@pytest.mark.parametrize("key", KEYS)
def test_live_outline_takes_the_landmark(key):
    """The adapter's rule (adapter/santiago.py landmark_of): the match point inside the live outline, the outline
    not over AREA_MAX times the landmark's area; and the model draws on that outline at every lod."""
    from shapely.geometry import Point, Polygon
    e = landmarks.entry(key)
    lat0, lon0 = e["match"]
    kx = 111320.0 * math.cos(math.radians(lat0))
    xy = [((lo - lon0) * kx, (la - lat0) * 111320.0) for la, lo in OUTLINES[key]]
    poly = Polygon(xy)
    assert poly.contains(Point(0.0, 0.0)), key
    assert 0.8 < poly.area / float(e["area_m2"]) < 1.25, (key, poly.area)
    ring = np.array(xy)
    for lod in ("full", "lite", "collision"):
        s = draw(key, ring, lod)
        assert s.tri_count > 0 and np.isfinite(np.array(s.P)).all()
    assert draw(key, ring).tri_count <= 1500


def test_gratitud_is_a_landmark_before_the_parish_rule():
    """classify() hands the landmark's key on: the adapter asks landmarks before the archetype rules."""
    from urbiq import classify
    lat, lon = OUTLINE_CENTRE["gratitud_nacional"]
    b = Building(ring=rect("gratitud_nacional"), lat=lat, lon=lon, seed=0.3, cls="church",
                 name="Iglesia de la Gratitud Nacional")
    d = classify.classify(b, landmark="gratitud_nacional")
    assert d is not None and d.landmark == "gratitud_nacional"
