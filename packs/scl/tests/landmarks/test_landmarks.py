"""urbiq.landmarks: every model of landmarks.yaml on synthetic rings (no data files): it draws at every lod on its
real-size footprint and on awkward ones, keeps its triangle budget, is deterministic, its collision is closed and as
tall as height(), and height() is the drawn top."""
import math

import numpy as np
import pytest

from urbiq import atlas, landmarks, mesh
from urbiq.landmarks import pieces
from urbiq.landmarks.frame import Frame, bearing_normal, front_edge, prepare
from urbiq.mesh.building import LODS
from urbiq.model import Building

KEYS = landmarks.keys()
BASE, BOTTOM = 10.0, 8.5
BIG = {"costanera", "titanium"}         # towers allowed a larger budget
FULL_MAX, BIG_MAX, LITE_MAX = 1500, 2500, 300


def rect_ring(key, aspect=1.6):
    """A rectangle of the landmark's mapped area, its long edge 0 facing the landmark's bearing."""
    e = landmarks.entry(key)
    a = float(e["area_m2"])
    w = math.sqrt(a * aspect)
    d = a / w
    nx, ny = bearing_normal(e.get("bearing", 180.0))
    ux, uy = -ny, nx            # edge 0 runs along u with n outward (counter-clockwise ring)
    r = np.array([(-ux * w / 2, -uy * w / 2), (ux * w / 2, uy * w / 2),
                  (ux * w / 2 - nx * d, uy * w / 2 - ny * d), (-ux * w / 2 - nx * d, -uy * w / 2 - ny * d)])
    return r + np.array([500.0, -300.0])


def l_ring(key):
    e = landmarks.entry(key)
    s = math.sqrt(float(e["area_m2"]) / 3.0)
    return np.array([(0, 0), (2 * s, 0), (2 * s, s), (s, s), (s, 2 * s), (0, 2 * s)], float)


def awkward(key):
    r = rect_ring(key)
    return {
        "L": l_ring(key),
        "clockwise": r[::-1].copy(),
        "closed": np.vstack([r, r[:1]]),
        "tiny": np.array([(0, 0), (4.0, 0), (4.0, 3.0), (0, 3.0)]),
        "sliver": np.array([(0, 0), (60.0, 0), (60.0, 2.5), (0, 2.5)]),
        "jagged": np.array([(math.cos(a) * (20 + 6 * (k % 2)), math.sin(a) * (20 + 6 * (k % 2)))
                            for k, a in enumerate(np.linspace(0, 2 * math.pi, 40, endpoint=False))]),
    }


def design(key, ring, front=None):
    b = Building(ring=np.asarray(ring, float), lat=-33.44, lon=-70.65, seed=0.37, front=front)
    return landmarks.design(key, b)


def drawn(key, ring, lod, front=None, extras=None):
    s = mesh.RecordingSink()
    d = design(key, ring, front)
    if extras:
        d.extras.update(extras)
    landmarks.draw(s, ring, d, BASE, BOTTOM, lod)
    return s


# ------------------------------------------------------------------------------------------------ the YAML

def test_yaml_is_complete():
    bands = {b for m in atlas.sheets().values() for b in m.get("bands", {})}
    for k in KEYS:
        e = landmarks.entry(k)
        for f in ("name", "overture_id", "area_m2", "match", "bearing", "parts", "colors"):
            assert f in e, (k, f)
        assert len(e["match"]) == 2 and -34 < e["match"][0] < -33 and -71 < e["match"][1] < -70.5
        for p in e["parts"]:
            assert p["type"] in pieces.PIECES, (k, p)
            for name in (p.get("bands") or {}).values():
                if name.startswith("@"):
                    pieces.material(name[1:])
                else:
                    assert name in bands, (k, name)
            for f in ("mat", "wall", "roof_mat"):
                if isinstance(p.get(f), str):
                    pieces.material(p[f])
            for f in ("color", "roof_color", "trim"):
                c = p.get(f)
                if isinstance(c, str):
                    assert c in e["colors"], (k, f, c)
            if p["type"] == "body" or (p["type"] == "box" and p.get("bands")):
                assert int(p.get("floors", 1)) <= pieces.MAX_MESHER_FLOORS, (k, p)


def test_match_points_find_their_landmark():
    for k, lat, lon in landmarks.points():
        assert landmarks.match(lat, lon) == k
        assert landmarks.match(lat + 0.0003, lon) is None or landmarks.match(lat + 0.0003, lon) != k


def test_unknown_key_draws_the_archetype():
    r = rect_ring("moneda")
    d = design("moneda", r)
    d.landmark = "no_such_landmark"
    s = mesh.RecordingSink()
    landmarks.draw(s, r, d, BASE, BOTTOM, "full")
    assert s.tri_count > 0


def test_bad_lod_raises():
    r = rect_ring("moneda")
    with pytest.raises(ValueError):
        landmarks.draw(mesh.RecordingSink(), r, design("moneda", r), BASE, BOTTOM, "medium")


# ------------------------------------------------------------------------------------------------ every landmark

@pytest.mark.parametrize("key", KEYS)
def test_draws_every_lod_on_every_ring(key):
    rings = {"real": rect_ring(key), **awkward(key)}
    for name, r in rings.items():
        for lod in LODS:
            s = drawn(key, r, lod)
            P = np.array(s.P).reshape(-1, 3)
            assert np.isfinite(P).all(), (key, name, lod)
            if name != "tiny":
                assert s.tri_count > 0, (key, name, lod)
    # degenerate rings draw nothing and do not raise
    for r in (np.zeros((0, 2)), np.array([(0, 0), (1, 0)]), np.array([(0, 0), (1, 0), (2, 0)])):
        for lod in LODS:
            drawn(key, r, lod)


@pytest.mark.parametrize("key", KEYS)
def test_triangle_budget(key):
    cap = BIG_MAX if key in BIG else FULL_MAX
    for name, r in {"real": rect_ring(key), "L": l_ring(key), "jagged": awkward(key)["jagged"]}.items():
        full = drawn(key, r, "full").tri_count
        lite = drawn(key, r, "lite").tri_count
        assert full <= cap, (key, name, full)
        assert lite <= LITE_MAX, (key, name, lite)
        assert lite <= full


@pytest.mark.parametrize("key", KEYS)
def test_deterministic(key):
    for r in (rect_ring(key), l_ring(key)):
        for lod in LODS:
            a, b = drawn(key, r, lod), drawn(key, r.copy(), lod)
            assert a.P == b.P and a.T == b.T and a.UV == b.UV and a.C == b.C and a.materials == b.materials


def _open_edges(s):
    """Directed-edge balance per welded edge: the edges where the mesh is not closed."""
    P = np.round(np.array(s.P).reshape(-1, 3), 4)
    keys = {}
    vid = []
    for p in map(tuple, P):
        vid.append(keys.setdefault(p, len(keys)))
    bal = {}
    T = s.T
    for k in range(0, len(T), 3):
        a, b, c = vid[T[k]], vid[T[k + 1]], vid[T[k + 2]]
        for u, v in ((a, b), (b, c), (c, a)):
            if u == v:
                continue
            key = (min(u, v), max(u, v))
            bal[key] = bal.get(key, 0) + (1 if u < v else -1)
    pos = {i: p for p, i in keys.items()}
    return [(pos[u], pos[v]) for (u, v), n in bal.items() if n != 0]


def _on_segment(p, a, b, tol=1e-3):
    a, b, p = np.asarray(a), np.asarray(b), np.asarray(p)
    ab = b - a
    L2 = float(ab @ ab)
    if L2 < 1e-12:
        return False
    t = float((p - a) @ ab) / L2
    return -1e-6 <= t <= 1 + 1e-6 and np.linalg.norm(a + ab * t - p) < tol


def _vector_area(s):
    P = np.array(s.P).reshape(-1, 3)
    T = np.array(s.T).reshape(-1, 3)
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    return np.cross(b - a, c - a).sum(0) / 2


@pytest.mark.parametrize("key", KEYS)
def test_collision_closed_and_tall(key):
    """Closed but for the bottom: the triangles' vector area has no horizontal part, and every open edge is at
    bottom_z or a T-junction (a lid's triangle edge passing through a wall's corner on it)."""
    for r in (rect_ring(key), l_ring(key)):
        s = drawn(key, r, "collision")
        assert s.tri_count > 0
        va = _vector_area(s)
        assert abs(va[0]) < 1e-3 and abs(va[1]) < 1e-3 and va[2] > 0, (key, va)
        opened = [(a, b) for a, b in _open_edges(s) if not (abs(a[2] - BOTTOM) < 1e-3 and abs(b[2] - BOTTOM) < 1e-3)]
        for a, b in opened:
            assert any(f != (a, b) and ((_on_segment(a, *f) and _on_segment(b, *f))
                                        or (_on_segment(f[0], a, b) and _on_segment(f[1], a, b))) for f in opened),                 (key, a, b)
        top = max(s.P[2::3])
        if not landmarks.entry(key).get("bridge"):     # (a bridge collides only at its ends: packs/scl/tests/landmarks/test_lx.py)
            assert top >= BASE + landmarks.height(key) - 1e-6, (key, top - BASE, landmarks.height(key))
        assert min(s.P[2::3]) >= BOTTOM - 1e-6


@pytest.mark.parametrize("key", KEYS)
def test_height_is_the_drawn_top(key):
    s = drawn(key, rect_ring(key), "full")
    top = max(s.P[2::3]) - BASE
    assert abs(top - landmarks.height(key)) < 0.05, (key, top, landmarks.height(key))
    assert min(s.P[2::3]) >= BOTTOM - 1e-6


@pytest.mark.parametrize("key", KEYS)
def test_front_faces_the_bearing(key):
    r = rect_ring(key)
    d = design(key, r)
    p = prepare(r, 0.0, 64)
    fr = Frame(p, front_edge(r, p, d, landmarks.entry(key)["bearing"]))
    nb = bearing_normal(landmarks.entry(key)["bearing"])
    assert fr.n[0] * nb[0] + fr.n[1] * nb[1] > 0.99


def test_map_front_used_when_it_agrees():
    key = "moneda"
    r = rect_ring(key)                  # edge 0 faces the bearing; edge 2 the opposite way
    p = prepare(r, 0.0, 64)
    nb = bearing_normal(landmarks.entry(key)["bearing"])
    for k in range(4):
        d = design(key, r, front=k)
        fr = Frame(p, front_edge(r, p, d, landmarks.entry(key)["bearing"]))
        assert fr.n[0] * nb[0] + fr.n[1] * nb[1] > 0.99       # only edge 0 agrees: always the bearing's edge
    # a square: two edges within 45 degrees of a diagonal bearing; the map's choice wins
    sq = np.array([(0, 0), (30.0, 0), (30.0, 30.0), (0, 30.0)])
    d = design(key, sq, front=1)
    e = dict(landmarks.entry(key))
    p = prepare(sq, 0.0, 64)
    f = front_edge(sq, p, d, 135.0)    # south-east: edge 0 (south) and edge 1 (east) both within 45 degrees
    assert abs(Frame(p, f).n[0] - 1.0) < 1e-9
    assert e["bearing"] == landmarks.entry(key)["bearing"]


def test_whole_corridor_set_is_cheap():
    total = sum(drawn(k, rect_ring(k), "full").tri_count for k in KEYS)
    assert total < 34000        # (raised from 30000 for the Plaza de Armas batch's 8 keys, from 20000 for landmarks_d's 35 keys, from 24000 for landmarks_e's 9;
                                # spread over the area, not one tile)
