"""The eastern landmarks (task lm_east): their pieces (packs/scl/code/landmarks/pieces_east.py), their own textures
(bne_urbiq_scl_lm_east_*, tiles_lm_east.yaml), the live outlines' sizes, the San Cristobal outlines, and the far-patch
anchors (tools/far_landmarks_patch.py) against upstream's buildings.py when it is at hand."""
import math
import os
from pathlib import Path

import numpy as np
import pytest

from urbiq import atlas, landmarks, mesh, pack
from urbiq.landmarks import pieces, pieces_east
from urbiq.mesh.building import LODS
from urbiq.model import Building
from urbiq.textures import bands as B
from urbiq.textures import tiles as T

EAST = ("costanera", "costanera_mall", "costanera_t1", "costanera_t3", "costanera_t4", "titanium", "escuela_militar",
        "escuela_militar_frente", "los_dominicos", "san_cristobal_virgen", "san_cristobal_antenas")
FULL_MAX, COSTANERA_MAX, LITE_MAX = 3000, 5000, 400        # the brief's budgets
BASE, BOTTOM = 10.0, 8.5
LIVE_M2 = {"escuela_militar": 38000.0, "los_dominicos": 5300.0}     # the live map's outlines


def square(a, aspect=1.4):
    w = math.sqrt(a * aspect)
    d = a / w
    return np.array([(0, 0), (w, 0), (w, d), (0, d)]) + np.array([300.0, -200.0])


def notched(side=49.0, notch=3.2, fold=1.5):
    """The Gran Torre's plan: a square with each corner notched in and each side folded out at its centre line."""
    h = side / 2
    out = []
    for k in range(4):
        a = math.pi / 2 * k
        c, s = math.cos(a), math.sin(a)

        def rot(x, y):
            return (x * c - y * s, x * s + y * c)
        out += [rot(-h + notch, -h), rot(0.0, -h - fold), rot(h - notch, -h), rot(h - notch, -h + notch)]
    return np.array(out)


def design(key, ring):
    return landmarks.design(key, Building(ring=np.asarray(ring, float), lat=-33.42, lon=-70.6, seed=0.37))


def drawn(key, ring, lod):
    s = mesh.RecordingSink()
    landmarks.draw(s, ring, design(key, ring), BASE, BOTTOM, lod)
    return s


def rings_of(key):
    a = float(landmarks.entry(key)["area_m2"])
    out = {"real": square(a), "live": square(LIVE_M2.get(key, a))}
    if key == "costanera":
        out["notched"] = notched()
    return out


# ------------------------------------------------------------------------------------------------ the files

def test_east_landmarks_exist_and_use_known_pieces():
    for k in EAST:
        e = landmarks.entry(k)
        for p in e["parts"]:
            assert p["type"] in pieces.PIECES, (k, p["type"])
    assert set(pieces_east.PIECES) <= set(pieces.PIECES)


def test_outlines_are_their_match_points():
    """A given outline's vertex mean is the match point (the adapter's standalone outlines and the grid lookups' key)."""
    for k in EAST:
        e = landmarks.entry(k)
        if not e.get("outline"):
            continue
        ll = np.asarray(e["outline"], float)
        lat, lon = ll.mean(0)
        kx = 111320.0 * math.cos(math.radians(lat))
        assert math.hypot((lat - e["match"][0]) * 111320.0, (lon - e["match"][1]) * kx) < 1.0, k
    sa = landmarks.entry("san_cristobal_antenas")
    assert sa["standalone"] is True and sa["overture_id"] is None and len(sa["outline"]) >= 3
    v = landmarks.entry("san_cristobal_virgen")
    assert v["standalone"] is False and v["overture_id"]       # (the live map has her footprint)


def test_virgin_and_masts_are_where_osm_has_them():
    v = landmarks.entry("san_cristobal_virgen")["match"]
    a = landmarks.entry("san_cristobal_antenas")["match"]
    assert abs(v[0] + 33.4253) < 2e-4 and abs(v[1] + 70.6332) < 2e-4
    d = math.hypot((v[0] - a[0]) * 111320.0, (v[1] - a[1]) * 111320.0 * math.cos(math.radians(v[0])))
    assert 30.0 < d < 80.0
    assert 120.0 <= landmarks.height("san_cristobal_antenas") <= 140.0
    assert 21.0 <= landmarks.height("san_cristobal_virgen") <= 23.0


def test_heights_from_the_references():
    assert landmarks.height("costanera") == pytest.approx(300.0)
    assert 194.0 <= landmarks.height("titanium") <= 206.0
    assert landmarks.height("costanera_t4") == pytest.approx(109.0)
    assert 20.0 <= landmarks.height("escuela_militar_frente") <= 24.0
    assert 26.0 <= landmarks.height("los_dominicos") <= 32.0


# ------------------------------------------------------------------------------------------------ the models

@pytest.mark.parametrize("key", EAST)
def test_budgets_on_real_and_live_rings(key):
    for name, r in rings_of(key).items():
        full, lite = drawn(key, r, "full").tri_count, drawn(key, r, "lite").tri_count
        assert 0 < full <= (COSTANERA_MAX if key == "costanera" else FULL_MAX), (key, name, full)
        assert 0 < lite <= min(LITE_MAX, full), (key, name, lite)


@pytest.mark.parametrize("key", EAST)
def test_lite_keeps_the_silhouette(key):
    """The lite mesh (what is seen far away) reaches near the full top and stays within the full one's extent."""
    r = rings_of(key)["real"]
    full, lite = drawn(key, r, "full"), drawn(key, r, "lite")
    zf, zl = max(full.P[2::3]) - BASE, max(lite.P[2::3]) - BASE
    assert zl >= 0.85 * zf, (key, zl, zf)
    Pf, Pl = np.array(full.P).reshape(-1, 3), np.array(lite.P).reshape(-1, 3)
    assert (Pl[:, :2].min(0) >= Pf[:, :2].min(0) - 0.5).all() and (Pl[:, :2].max(0) <= Pf[:, :2].max(0) + 0.5).all()


@pytest.mark.parametrize("key", EAST)
def test_every_lod_draws_and_is_deterministic(key):
    for r in rings_of(key).values():
        for lod in LODS:
            a, b = drawn(key, r, lod), drawn(key, r.copy(), lod)
            assert a.tri_count > 0 and np.isfinite(np.array(a.P)).all()
            assert a.P == b.P and a.C == b.C and a.materials == b.materials


def _xy_extent_at(s, z, tol=0.6):
    P = np.array(s.P).reshape(-1, 3)
    m = np.abs(P[:, 2] - z) < tol
    q = P[m, :2]
    return float(np.ptp(q[:, 0]) + np.ptp(q[:, 1])) if len(q) else 0.0


def test_costanera_tapers_and_keeps_its_notches():
    r = notched()
    s = drawn("costanera", r, "full")
    low, roof = _xy_extent_at(s, BOTTOM, 0.05), _xy_extent_at(s, BASE + 261.0, 0.05)
    assert 0.65 < roof / low < 0.85, (low, roof)
    mats = s.tris_by_material()
    assert mats.get("bne_urbiq_scl_lm_costanera_notch", 0) > 0        # the notched corners' own glass
    assert mats.get("bne_urbiq_scl_lm_crown", 0) > 0
    assert abs(max(s.P[2::3]) - BASE - 300.0) < 0.05


def test_costanera_crown_leaves_the_corners_open():
    """No crown blade stands on a notch edge: the crown's vertices keep off the notched corners' lines."""
    r = notched()
    s = drawn("costanera", r, "full")
    P = np.array(s.P).reshape(-1, 3)
    crown = s.materials.index("bne_urbiq_scl_lm_crown")
    pts = P[np.array(s.T).reshape(-1, 3)[np.array(s.M) == crown].ravel()]
    # (at the very top the ring is scaled about the centroid: the corners are where |x| and |y| are both large)
    rad = np.hypot(pts[:, 0] - P[:, 0].mean(), pts[:, 1] - P[:, 1].mean())
    corner = np.hypot(*(np.array(r).max(0) - np.array(r).mean(0)))
    assert rad.max() < corner * 0.98


def test_masts_are_striped_red_and_white():
    e = landmarks.entry("san_cristobal_antenas")["colors"]
    for lod in ("full", "lite"):
        s = drawn("san_cristobal_antenas", square(144.0), lod)
        cols = {tuple(round(v, 3) for v in c) for c in np.array(s.C).reshape(-1, 3)}
        assert tuple(e["red"]) in cols and tuple(e["white"]) in cols, lod
        assert "bne_urbiq_scl_lm_lattice" in s.materials


def test_virgin_has_arms_out_past_her_robe():
    r = np.array([(math.cos(a) * 3.1, math.sin(a) * 3.1) for a in np.linspace(0, 2 * math.pi, 19)[:-1]])
    s = drawn("san_cristobal_virgen", r, "full")
    P = np.array(s.P).reshape(-1, 3)
    c = r.mean(0)
    arms = P[np.abs(P[:, 2] - (BASE + 16.8)) < 1.8]
    assert np.hypot(arms[:, 0] - c[0], arms[:, 1] - c[1]).max() > 3.0      # (the robe is ~1.6 m there)


def test_dominicos_towers_at_the_north_end_of_the_west_front():
    """On a rectangle facing west, the two domes stand near the front's left (north) end, 13.5 m apart."""
    e = landmarks.entry("los_dominicos")
    towers = [p for p in e["parts"] if p["type"] == "belltower"]
    assert len(towers) == 2 and abs(towers[1]["s"] - towers[0]["s"] - 13.5) < 0.6
    assert all(p["anchor"] == "left" and p["dome"]["mat"] == "lm_copper" for p in towers)


# ------------------------------------------------------------------------------------------------ textures

def test_own_sheets_and_tiles_have_drawings():
    sheets = [m for m in atlas.materials() if m.startswith("bne_urbiq_scl_lm_east_")]
    assert 1 <= len(sheets) <= 4
    for m in sheets:
        names = list(atlas.sheets()[m]["bands"])
        assert len(names) <= atlas.SLOTS and all(n in B.DRAW for n in names), m
    import yaml                             # (the east tiles file only: other agents have their own bne_urbiq_scl_lm_* names)
    tiles = list(yaml.safe_load((atlas.SHEETS_DIR / "tiles_lm_east.yaml").read_text(encoding="utf-8"))["tiles"])
    assert len(tiles) >= 8 and all(t in T.DRAW for t in tiles)


def test_east_landmarks_use_their_own_textures():
    used = set()
    for k in EAST:
        s = drawn(k, rings_of(k)["real"], "full")
        used |= set(s.materials)
    assert {"bne_urbiq_scl_lm_costanera_glass", "bne_urbiq_scl_lm_titanium_glass", "bne_urbiq_scl_lm_lattice", "bne_urbiq_scl_lm_copper",
            "bne_urbiq_scl_lm_east_a", "bne_urbiq_scl_lm_east_b"} <= used, used


# ------------------------------------------------------------------------------------------------ the far patch

UPSTREAM = Path(os.environ.get("SCL_MAIN") or pack.ROOT) / "upstream" / "server" / "buildings.py"


@pytest.mark.skipif(not UPSTREAM.exists(), reason="no upstream checkout")
def test_far_patch_anchors_are_found_once():
    import importlib.util
    spec = importlib.util.spec_from_file_location("far_patch", pack.ROOT / "tools" / "far_landmarks_patch.py")
    fp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fp)
    import subprocess                       # (the pristine file: the checkout itself is patched by adapter/apply.py)
    text = subprocess.run(["git", "-C", str(UPSTREAM.parents[1]), "show", "HEAD:server/buildings.py"],
                          capture_output=True, check=True).stdout.decode("utf-8")
    out = fp.apply_edits(text)
    t = text.replace("\r\n", "\n")
    for _f, old, new in fp.EDITS_FAR:
        assert t.count(old) == 1 and new in out.replace("\r\n", "\n")
    assert out.count("santiago.draw(m, spec, gmin, gmax, _Looks(spec.seed), lite=True)") == 1
