"""urbiq.mesh.draw: every archetype on every footprint at every lod, determinism, closure, winding, UV rules."""
import math
from dataclasses import replace

import numpy as np
import pytest

from mesh_helpers import DEGENERATE, SEEDS, SHAPES, QuadSink, make, rect, ring_l, tri_normal
from urbiq import atlas, design, mesh
from urbiq.mesh import geom, sinks

ARCH = tuple(design.archetypes())
BASE, BOTTOM = 10.0, 6.5


def _draw(d, ring, lod="full", sink=None):
    s = sink if sink is not None else QuadSink()
    mesh.draw(s, ring, d, BASE, BOTTOM, lod)
    return s


@pytest.mark.parametrize("name", ARCH)
def test_every_archetype_every_shape_every_lod(name):
    for seed in SEEDS:
        for shape, ring in SHAPES.items():
            for lod in mesh.LODS:
                s = _draw(make(name, ring, seed), ring, lod)
                assert s.tri_count > 0, (name, shape, lod)
                P, UV, C, T, M, mats = s.arrays()
                assert np.isfinite(P).all() and np.isfinite(UV).all()
                assert T.max() < len(P)
                for k in range(s.tri_count):
                    assert sinks.tri_area(s, k) > 1e-6, (name, shape, lod, mats[M[k]])
        for shape, ring in DEGENERATE.items():
            for lod in mesh.LODS:
                s = _draw(make(name, rect(10, 10), seed), ring, lod)
                if shape not in ("bowtie", "spike"):
                    assert s.tri_count == 0, (name, shape)


def test_deterministic_bytes():
    for name in ARCH:
        for shape in ("rect", "L", "circle", "skew"):
            out = []
            for _ in range(2):
                s = _draw(make(name, SHAPES[shape]), SHAPES[shape])
                P, UV, C, T, M, mats = s.arrays()
                out.append((P.tobytes(), UV.tobytes(), C.tobytes(), T.tobytes(), M.tobytes(), mats))
            assert out[0] == out[1]


def test_landmark_draws_nothing():
    d = replace(make("neoclassic", SHAPES["rect"]), landmark="la_moneda")
    assert _draw(d, SHAPES["rect"]).tri_count == 0


def test_bad_lod_raises():
    with pytest.raises(ValueError):
        mesh.draw(QuadSink(), SHAPES["rect"], make("neoclassic", SHAPES["rect"]), 0, -3, "medium")


def _roof_z(d):
    return BASE + d.ground_h + (d.floors - 1) * d.floor_h


def _coverage(s, a, b):
    """The z intervals covered by outward faces standing on edge a-b."""
    P, _, _, T, _, _ = s.arrays()
    L, dv, nv = geom.edge_frame(a, b)
    iv = []
    for t in T:
        pts = P[t]
        ok = all(geom.seg_dist((p[0], p[1]), a, b) < 1e-6 for p in pts)
        if not ok:
            continue
        n = tri_normal(P, t)
        if abs(n[2]) > 1e-9 or n[0] * nv[0] + n[1] * nv[1] <= 0:
            continue
        iv.append((pts[:, 2].min(), pts[:, 2].max()))
    iv.sort()
    merged = []
    for z0, z1 in iv:
        if merged and z0 <= merged[-1][1] + 1e-6:
            merged[-1][1] = max(merged[-1][1], z1)
        else:
            merged.append([z0, z1])
    return merged


@pytest.mark.parametrize("lod", mesh.LODS)
def test_walls_reach_bottom_to_roof_and_lid(lod):
    for name in ARCH:
        for shape in ("rect", "L", "triangle", "clockwise"):
            ring = SHAPES[shape]
            d = make(name, ring, setback_top=0)
            s = _draw(d, ring, lod)
            roof = mesh.drawn_roof(ring, d)
            p = geom.clean(ring)
            if roof != "flat":
                p = geom.box_ring(*geom.oriented_box(p))
            zr = _roof_z(d)
            for j in range(len(p)):
                cov = _coverage(s, p[j], p[(j + 1) % len(p)])
                assert cov and cov[0][0] <= BOTTOM + 1e-6 and cov[0][1] >= zr - 1e-6, (name, shape, lod, j, cov)
            if roof == "flat" or lod == "collision":
                P, _, _, T, M, mats = s.arrays()
                lid = 0.0
                want = d.wall[0] if lod == "collision" else d.roof_look[0]
                for t, m in zip(T, M):
                    if mats[m] == want and np.allclose(P[t][:, 2], zr):
                        n = tri_normal(P, t)
                        assert n[2] > 0
                        lid += n[2] / 2
                assert lid == pytest.approx(geom.area(p), rel=1e-6), (name, shape, lod)


def test_signed_volume_positive():
    for name in ARCH:
        for shape in ("rect", "wide", "triangle", "clockwise", "skew"):
            ring = SHAPES[shape]
            d = make(name, ring, setback_top=0)
            p = geom.clean(ring)
            if mesh.drawn_roof(ring, d) != "flat":
                p = geom.box_ring(*geom.oriented_box(p))
            cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
            prism = geom.area(p) * (_roof_z(d) - BOTTOM)
            col = sinks.signed_volume(_draw(d, ring, "collision"), (cx, cy, BOTTOM))
            assert col == pytest.approx(prism, rel=1e-9)
            for lod in ("full", "lite"):
                v = sinks.signed_volume(_draw(d, ring, lod), (cx, cy, BOTTOM))
                assert v > 0.95 * prism, (name, shape, lod)


def test_lite_walls_face_outward_on_convex():
    for name in ARCH:
        ring = SHAPES["skew"]
        d = make(name, ring)
        s = _draw(d, ring, "lite")
        P, _, _, T, M, mats = s.arrays()
        c = P.mean(0)
        for t in T:
            n = tri_normal(P, t)
            m = P[t].mean(0)
            if abs(n[2]) < 1e-9:
                assert n[0] * (m[0] - c[0]) + n[1] * (m[1] - c[1]) > 0, name
            else:
                assert n[2] > 0, name       # (no undersides in lite)


def _band_of(material, vb, vt):
    for b in (atlas.band(n) for sheet in atlas.sheets().values() for n in sheet.get("bands", {})):
        if b.material == material and abs(b.v[0] - vb) < 1e-12 and abs(b.v[1] - vt) < 1e-12:
            return b
    return None


def test_band_quads_span_whole_bays_and_tiles_whole_repeats():
    sheets = atlas.sheets()
    seen = set()
    for name in design.archetypes():      # (the frozen v1 set, tests/conftest.py)
        for seed in SEEDS:
            for shape in ("rect", "L", "U", "skew", "circle"):
                ring = SHAPES[shape]
                s = _draw(make(name, ring, seed), ring)
                for pts, uvs, mat in s.quads:
                    kind = sheets.get(mat, {}).get("kind")
                    L = math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
                    vert = abs(pts[0][2] - pts[1][2]) < 1e-9 and abs(pts[0][2] - pts[3][2]) > 1e-6
                    if kind == "bands":
                        b = _band_of(mat, uvs[0][1], uvs[2][1])
                        assert b is not None, (mat, uvs)
                        assert uvs[0][0] == uvs[3][0] and uvs[1][0] == uvs[2][0]
                        k = uvs[0][0] * b.bays              # the wall's hashed first bay
                        assert abs(k - round(k)) < 1e-9 and 0 <= round(k) < b.bays
                        bays = (uvs[1][0] - uvs[0][0]) * b.bays
                        assert abs(bays - round(bays)) < 1e-9 and round(bays) >= 1
                        assert L >= mesh.building.SHORT_WALL_M
                        stretch = L / (round(bays) * b.bay_m)
                        assert 0.6 < stretch < 1.6 or round(bays) == 1
                        seen.add(b.name)
                    elif mat == "bne_urbiq_scl_glass" and vert:
                        for k in (1, 2):
                            assert abs(uvs[k][0] - round(uvs[k][0])) < 1e-9
                            assert abs(uvs[2][1] - round(uvs[2][1])) < 1e-9
                        seen.add("@glass")
    assert {"neo_upper", "neo_top", "lobby", "midrise_plain", "@glass", "colonial_window"} <= seen


def _facade_edges(s, ring_clean):
    """Edges of the clean ring carrying a ground-floor band quad."""
    out = set()
    for pts, uvs, mat in s.quads:
        if atlas.sheets().get(mat, {}).get("kind") != "bands" or abs(pts[0][2] - BASE) > 1e-9:
            continue
        for j in range(len(ring_clean)):
            a, b = ring_clean[j], ring_clean[(j + 1) % len(ring_clean)]
            if geom.seg_dist(pts[0][:2], a, b) < 1e-6 and geom.seg_dist(pts[1][:2], a, b) < 1e-6:
                out.add(j)
    return out


def test_front_rule_and_continuous_party_walls():
    ring = rect(10.0, 25.0)                             # edge 0 faces south (the street)
    d = make("rowhouse_1900", ring, front=0, roof="flat")
    assert _facade_edges(_draw(d, ring), geom.clean(ring)) == {0}
    d = make("midrise_res", ring, front=0)              # not continuous: the sides get side_band
    s = _draw(d, ring)
    assert _facade_edges(s, geom.clean(ring)) == {0, 1, 2, 3}       # (sides: midrise_plain from the ground)
    assert sum(1 for q in s.quads if q[2] == "bne_urbiq_scl_facade_apt" and abs(q[1][0][1] - atlas.band("lobby").v[0]) < 1e-12) == 1


def test_fronts_override():
    ring = rect(20.0, 20.0)
    d = make("neoclassic", ring)
    d2 = replace(d, extras={**d.extras, "fronts": (1, 2)})
    assert _facade_edges(_draw(d2, ring), geom.clean(ring)) == {1, 2}
    d3 = replace(d, front=3, extras={**d.extras, "fronts": (3,), "door": (3, 4.0)})
    assert _facade_edges(_draw(d3, ring), geom.clean(ring)) == {3}
    # indices of the ring as passed: a duplicate vertex and clockwise winding do not shift them
    dup = np.array([[0, 0], [0, 0], [20, 0], [20, 20], [0, 20]], float)     # edge 2: x = 20 (east)
    s = _draw(replace(d, extras={**d.extras, "fronts": (2,)}), dup)
    c = geom.clean(dup)
    (j,) = _facade_edges(s, c)
    assert geom.edge_frame(c[j], c[(j + 1) % 4])[2] == pytest.approx((1.0, 0.0))
    cw = rect(20.0, 20.0)[::-1].copy()          # (0,20) (20,20) (20,0) (0,0): edge 0 is the north side
    s = _draw(replace(d, extras={**d.extras, "fronts": (0,)}), cw)
    c = geom.clean(cw)
    (j,) = _facade_edges(s, c)
    assert geom.edge_frame(c[j], c[(j + 1) % 4])[2] == pytest.approx((0.0, 1.0))
    # bad indices are ignored (the 60 degree rule from the longest edge then)
    s = _draw(replace(d, extras={**d.extras, "fronts": (9, -1)}), ring)
    assert len(_facade_edges(s, geom.clean(ring))) == 1


def test_fronts_on_a_pitched_box():
    ring = np.array([[0, 0], [20, 0.4], [20, 10], [0.2, 10.2]], float)
    d = make("galpon", ring, roof="gabled", front=None)
    d = replace(d, side_band=None, extras={**d.extras, "fronts": (1,)})      # the east end
    s = _draw(d, ring)
    box = geom.box_ring(*geom.oriented_box(geom.clean(ring)))
    (j,) = _facade_edges(s, box)
    assert geom.edge_frame(box[j], box[(j + 1) % 4])[2][0] > 0.99


def test_drawn_roof_fallback_and_idempotence():
    for name in ("colonial_row", "suburban_house", "galpon", "social_block"):
        for shape in ("rect", "L", "triangle", "circle"):
            ring = SHAPES[shape]
            d = make(name, ring, roof="gabled")
            r = mesh.drawn_roof(ring, d)
            assert r == ("gabled" if shape == "rect" else "flat")
            d2 = replace(d, roof=r)
            assert mesh.drawn_roof(ring, d2) == r
            a, b = _draw(d, ring).arrays(), _draw(d2, ring).arrays()
            assert all(np.array_equal(x, y) for x, y in zip(a[:5], b[:5]))
    d = make("neoclassic", SHAPES["L"])
    assert mesh.drawn_roof(SHAPES["L"], d) == "flat"
    assert mesh.drawn_roof(DEGENERATE["two"], make("galpon", rect(10, 10), roof="gabled")) == "flat"


def test_parapet_kept_on_flat_fallback():
    ring = SHAPES["L"]
    d = replace(make("social_block", ring, roof="gabled"), parapet=0.7)
    s = _draw(d, ring, "lite")
    zr = _roof_z(d)
    assert max(p[2] for q in s.quads for p in q[0]) == pytest.approx(zr + 0.7)


def test_pitched_roof_meets_walls():
    ring = rect(8.0, 16.0)
    for roof in ("gabled", "hipped"):
        d = make("suburban_house", ring, roof=roof)
        s = _draw(d, ring, "lite")
        P, _, _, T, M, mats = s.arrays()
        roof_tris = [t for t, m in zip(T, M) if mats[m] == d.roof_look[0]]
        assert roof_tris
        zr = _roof_z(d)
        pitch = math.tan(math.radians(d.pitch))
        assert P[np.unique(np.array(roof_tris))][:, 2].max() == pytest.approx(zr + 4.0 * pitch)
        for t in roof_tris:
            assert tri_normal(P, t)[2] > 0
        # the roof plane over the long wall's line is at the eave height
        e = mesh.building.EAVE_M
        assert P[np.unique(np.array(roof_tris))][:, 2].min() == pytest.approx(zr - e * pitch)


def test_lite_drops_details_and_collision_is_minimal():
    ring = SHAPES["wide"]
    d = make("neoclassic", ring, floors=5)
    full, lite, col = (_draw(d, ring, lod) for lod in mesh.LODS)
    assert "bne_urbiq_scl_trim" in full.materials and "bne_urbiq_scl_trim" not in lite.materials
    assert lite.tri_count < full.tri_count
    assert col.tri_count == 4 * 2 + 2 and set(col.materials) == {d.wall[0]}
    d = make("midrise_res", ring, floors=10, setback_top=0)
    assert _draw(d, ring, "full").tri_count > _draw(d, ring, "lite").tri_count + 9 * 14


def test_setback_top_floor():
    ring = rect(24.0, 30.0)
    d = make("highrise_res", ring, floors=20, setback_top=1)
    s = _draw(d, ring, "lite")
    P = s.arrays()[0]
    zr = _roof_z(d)
    high = P[P[:, 2] > zr - d.floor_h + mesh.building.TERRACE_PARAPET_M + 1e-6]
    assert len(high) and high[:, 0].min() >= 2.5 - 1e-6 and high[:, 0].max() <= 24 - 2.5 + 1e-6
    assert P[:, 2].max() == pytest.approx(zr + d.parapet)
    small = rect(5.0, 6.0)          # the inset would be empty: no setback, the top at the roof line + parapet
    s = _draw(make("highrise_res", small, floors=20, setback_top=1), small, "lite")
    assert s.arrays()[0][:, 2].max() == pytest.approx(zr + d.parapet)


def test_short_walls_are_plain():
    ring = np.array([[0, 0], [12, 0], [12, 8], [11, 8], [11, 9], [0, 9]], float)
    s = _draw(make("neoclassic", ring, front=0), ring)
    for pts, uvs, mat in s.quads:
        if atlas.sheets().get(mat, {}).get("kind") == "bands":
            assert math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]) >= 1.5
