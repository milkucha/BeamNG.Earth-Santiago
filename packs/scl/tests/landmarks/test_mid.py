"""The lm_mid landmarks and their pieces (packs/scl/code/landmarks/pieces_mid.py) on synthetic rings (no data files): every
skin names a band or tile that exists, faces map their bands as asked, the GAM's plazas stay open, the Telefónica
tower stands off the podium's middle, the UC fits the live map's larger outline, the extra footprints load."""
import math

import numpy as np
import pytest

from urbiq import atlas, landmarks, mesh
from urbiq.landmarks import pieces, pieces_mid
from urbiq.landmarks.frame import bearing_normal
from urbiq.model import Building

MID = ("san_francisco", "san_francisco_convento", "biblioteca", "castillo_hidalgo", "santa_lucia_torreon",
       "uc_casa_central", "gam", "gam_villavicencio", "telefonica", "divina_providencia")
BASE, BOTTOM = 10.0, 8.5


def rect(key, area=None, aspect=1.6):
    e = landmarks.entry(key)
    a = float(area or e["area_m2"])
    w = math.sqrt(a * aspect)
    d = a / w
    nx, ny = bearing_normal(e["bearing"])
    ux, uy = -ny, nx
    return np.array([(-ux * w / 2, -uy * w / 2), (ux * w / 2, uy * w / 2),
                     (ux * w / 2 - nx * d, uy * w / 2 - ny * d), (-ux * w / 2 - nx * d, -uy * w / 2 - ny * d)])


def draw(key, ring, lod="full"):
    s = mesh.RecordingSink()
    d = landmarks.design(key, Building(ring=np.asarray(ring, float), lat=-33.44, lon=-70.64, seed=0.5))
    landmarks.draw(s, ring, d, BASE, BOTTOM, lod)
    return s, d


def _skins(part):
    out = []
    if "skin" in part:
        out.append(part["skin"])
    out += list((part.get("skins") or {}).values())
    out += list((part.get("ends") or {}).values())
    return out


def test_piece_types_are_registered():
    for t in ("shell", "extrude", "stage", "gable", "decal", "slab", "crenels"):
        assert t in pieces.PIECES and pieces.PIECES[t] is pieces_mid.PIECES[t]


@pytest.mark.parametrize("key", MID)
def test_every_skin_exists(key):
    bands = {b for m in atlas.sheets().values() for b in m.get("bands", {})}
    for part in landmarks.entry(key)["parts"]:
        for sk in _skins(part):
            sp = pieces_mid._norm(sk)
            if "band" in sp:
                assert sp["band"] in bands, (key, sp)
                b = atlas.band(sp["band"])
                assert 0 <= int(sp.get("bay", 0)) < b.bays
            else:
                assert sp["tile"] in atlas.materials(), (key, sp)


@pytest.mark.parametrize("key", MID)
def test_budgets_on_real_size_rings(key):
    full, _ = draw(key, rect(key))
    lite, _ = draw(key, rect(key), "lite")
    assert 0 < lite.tri_count <= 300 < 3000
    assert lite.tri_count <= full.tri_count <= 1500


def test_lm_mid_bands_are_their_own():
    """Their bands live on the lm_mid sheets (at most four, eight bands each) and are drawn in colour (the
    landmark's band tint is white)."""
    mine = [m for m in atlas.materials() if m.startswith("bne_urbiq_scl_lm_mid_")]
    assert 1 <= len(mine) <= 4
    for m in mine:
        assert len(atlas.sheets()[m]["bands"]) <= atlas.SLOTS
    for key in MID:
        for part in landmarks.entry(key)["parts"]:
            for sk in _skins(part):
                sp = pieces_mid._norm(sk)
                if "band" in sp:
                    assert atlas.band(sp["band"]).material in mine, (key, sp)
                    assert "color" not in sp and "band_color" not in part     # (drawn in colour: tint white)


def _one_face(spec, L=20.0, z=(0.0, 10.0), full=True):
    """The quads face() draws for a wall of length L."""
    from urbiq.landmarks import frame as fr_
    ring = np.array([(0, 0), (L, 0), (L, 10.0), (0, 10.0)], float)
    p = fr_.prepare(ring)
    f = fr_.Frame(p, 0)
    s = mesh.RecordingSink()
    ctx = pieces.Ctx(s, "full" if full else "lite", 0.0, 0.0, f, p, {"wall": [1, 1, 1]})
    pieces_mid.face(ctx, {}, [(0.0, 0.0), (L, 0.0)], L, z[0], z[1], spec)
    return s


def test_face_whole_each_vrep():
    b = atlas.band("sf_nave")                    # 2 bays of 14 m
    s = _one_face({"band": "sf_nave", "bay": 1}, L=7.0)
    uv = np.array(s.UV).reshape(-1, 2)
    assert s.tri_count == 2 and abs(uv[:, 0].min() - 0.5) < 1e-9 and abs(uv[:, 0].max() - 1.0) < 1e-9
    v0, v1 = b.v
    assert abs(uv[:, 1].min() - v0) < 1e-9 and abs(uv[:, 1].max() - v1) < 1e-9
    s = _one_face({"band": "sf_nave", "bay": 0, "fit": "each"}, L=56.0)       # bay 0 four times
    uv = np.array(s.UV).reshape(-1, 2)
    assert s.tri_count == 8 and uv[:, 0].max() <= 0.5 + 1e-9
    s = _one_face({"band": "tf_glass", "fit": "repeat", "vrep": True}, L=33.0, z=(0.0, 75.6))
    assert s.tri_count == 2 * 4                  # four rows of one quad (two diamonds across each)
    uv = np.array(s.UV).reshape(-1, 2)
    assert abs(uv[:, 0].max() - 2.0) < 1e-9
    s = _one_face({"band": "sf_nave", "bay": 1, "u": [0.25, 0.75]}, L=7.0)
    uv = np.array(s.UV).reshape(-1, 2)
    assert abs(uv[:, 0].min() - 0.625) < 1e-9 and abs(uv[:, 0].max() - 0.875) < 1e-9


def test_lite_never_splits_a_face():
    s = _one_face({"band": "sf_nave", "bay": 0, "fit": "each"}, L=56.0, full=False)
    assert s.tri_count == 2


def test_bowed_edge_bulges_outward():
    from urbiq.landmarks import frame as fr_
    ring = np.array([(0, 0), (40.0, 0), (40.0, 30.0), (0, 30.0)], float)
    p = fr_.prepare(ring)
    f = fr_.Frame(p, 0)
    ctx = pieces.Ctx(mesh.RecordingSink(), "full", 0.0, 0.0, f, p, {})
    part = {"outline": [[-10, 0], [10, 0], [10, 10], [-10, 10]], "bow": {"edge": 0, "sag": 2.0, "n": 8}, "z1": 5}
    r, groups = pieces_mid._outline(ctx, part)
    assert len(r) == 4 + 7 and (0, 8) in groups or any(c == 8 for _, c in groups)
    # every bow point stands in front of the chord (d < 0), the deepest 2 m out
    ds = [f.F - (x * f.n[0] + y * f.n[1]) for x, y in r]
    assert min(ds) == pytest.approx(-2.0, abs=1e-6)


def test_gam_plazas_are_open_and_its_roof_closed():
    """No collision solid stands in the central plaza below the roof; the roof itself is a closed slab."""
    key = "gam"
    s, d = draw(key, rect(key), "collision")
    from urbiq.landmarks import frame as fr_
    p, f = landmarks.prepared(key, rect(key), d)
    P = np.array(s.P).reshape(-1, 3)
    a = f.anchor("facade")
    for x, y, z in P:
        if z - BASE < 17.4:
            sv = x * f.t[0] + y * f.t[1] - a
            dv = f.F - (x * f.n[0] + y * f.n[1])
            if 2.0 < dv < 46.0:
                assert not (-23.0 < sv < -10.0), (sv, dv, z)
    assert max(P[:, 2]) >= BASE + landmarks.height(key) - 1e-6


def test_telefonica_tower_is_off_the_podium_middle():
    """The tower (its tallest parts) stands 35-86 m west of the podium front's middle, as OSM's building parts and
    the aerial put it; the 143 m antenna at its west end."""
    parts = landmarks.entry("telefonica")["parts"]
    tall = [p for p in parts if p["type"] == "extrude" and float(p["z1"]) >= 100.0]
    assert tall
    for p in tall:
        ss = [s for s, _ in p["outline"]]
        assert min(ss) >= 30.0 and max(ss) <= 90.0
    assert landmarks.height("telefonica") == pytest.approx(143.0)


def test_uc_fits_the_live_outline():
    """The live map's outline (5,255 m2) is bigger than the offline one (3,960 m2): the model fits both."""
    for area in (3960.0, 5255.0):
        r = rect("uc_casa_central", area=area, aspect=97.0 / 55.0)
        for lod in ("full", "lite", "collision"):
            s, _ = draw("uc_casa_central", r, lod)
            assert s.tri_count > 0 and np.isfinite(np.array(s.P)).all()
        s, _ = draw("uc_casa_central", r)
        assert s.tri_count <= 1500


def test_new_footprints_match():
    for key, lat, lon in (("gam_villavicencio", -33.4388387, -70.640002),
                          ("san_francisco_convento", -33.4439688, -70.6472426),
                          ("santa_lucia_torreon", -33.4403061, -70.6434515)):
        assert landmarks.match(lat, lon) == key
