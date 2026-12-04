import numpy as np

from urbiq import frontwall
from urbiq.mesh import RecordingSink
from urbiq.model import Design

RING = np.array([(0.0, 0.0), (10.0, 0.0), (10.0, 8.0), (0.0, 8.0)])      # edge 0 faces south


def design(seed=0.1, gaps=(7.0, None, None, None), arch="suburban_house", family="las_condes", **ex):
    d = Design(archetype=arch, seed=seed, floors=2, floor_h=2.8, ground_h=2.8, roof="flat", pitch=0.0,
               wall=("bne_urbiq_scl_plaster", (0.9, 0.9, 0.85)), roof_look=("bne_urbiq_scl_roof_flat", (0.5, 0.5, 0.5)),
               trim=("bne_urbiq_scl_trim", (0.9, 0.9, 0.9)), ground_band="house_door", upper_band="house_window",
               family=family)
    d.extras = {"road_gap": list(gaps), **ex}
    return d


def seeds():
    return [k / 60 + 0.003 for k in range(60)]


def walled(**kw):
    """The first seed that takes a wall, as a design."""
    for s in seeds():
        d = design(seed=s, **kw)
        if frontwall.style_of(d):
            return d
    raise AssertionError("no seed takes a wall")


def test_wall_lies_between_facade_and_street():
    runs = frontwall.plan(RING, walled())
    assert runs
    for run in runs:
        for p in (run.a, run.b):
            assert abs(p[1] + 4.5) < 1e-9        # the road's edge is at y = -7, the sidewalk 2.5 m wide: wall at -4.5
            assert -7.0 < p[1] < 0.0


def test_skips_small_and_large_gaps_other_floors_and_other_archetypes():
    d = walled()
    for g in (3.0, 3.4, 17.6, 40.0, None):
        d.extras["road_gap"] = [g, None, None, None]
        assert frontwall.plan(RING, d) == [], g
    for g in (3.6, 17.4):
        d.extras["road_gap"] = [g, None, None, None]
        assert len(frontwall.plan(RING, d)) == 1, g
    d.extras["road_gap"] = [7.0, None, None, None]
    d.floors = 5
    assert frontwall.plan(RING, d) == []
    assert frontwall.plan(RING, design(arch="midrise_res", seed=d.seed)) == []
    d = walled()
    d.extras = {}
    assert frontwall.plan(RING, d) == []


def test_corner_lot_wraps_and_has_one_gate():
    d = walled(gaps=(7.0, 6.0, None, None))
    runs = frontwall.plan(RING, d)
    assert [r.edge for r in runs] == [0, 1]
    assert np.allclose(runs[0].b, runs[1].a)
    assert np.allclose(runs[0].b, (13.5, -4.5))            # edge 1's wall is 3.5 m east of the facade
    assert sum(r.gate is not None for r in runs) == 1


def test_gate_follows_the_door_and_stays_in_the_run():
    for s in seeds():
        d = design(seed=s, door=(0, 1.0))
        if frontwall.style_of(d):
            r = frontwall.plan(RING, d)[0]
            assert r.gate == 0                              # the door is 1 m from the edge's start
            d.extras["door"] = (0, 9.0)
            r = frontwall.plan(RING, d)[0]
            assert r.gate == max(1, round(r.length / 4)) - 1
            return
    raise AssertionError("no seed takes a wall")


def test_quads_and_triangle_budget():
    s = RecordingSink()
    frontwall.draw(s, RING, walled(), 550.0)
    assert 0 < s.tri_count <= 3 * 2 * 2             # at most three pieces (wall, gate, wall), two faces, two triangles
    P = s.arrays()[0]
    assert P[:, 2].min() < 550.0 and 551.5 < P[:, 2].max() < 552.5
    s2 = RecordingSink()
    frontwall.draw(s2, RING, walled(), 550.0, "lite")
    assert s2.tri_count == 0


def test_deterministic_and_every_style_appears():
    d = walled()
    a, b = RecordingSink(), RecordingSink()
    frontwall.draw(a, RING, d, 0.0)
    frontwall.draw(b, RING, d, 0.0)
    assert all(np.array_equal(x, y) for x, y in zip(a.arrays()[:5], b.arrays()[:5]))
    styles = {frontwall.style_of(design(seed=k / 200 + 0.001)) for k in range(200)}
    assert {"pw_security", "pw_solid", "pw_brick_hedge", "pw_wood", "pw_reja_top", "pw_reja_mixed", "pw_reja_low", None} == styles


def test_edge_gaps_faces_and_squareness():
    mids = [(5.0, 0.0), (5.0, 8.0)]
    edges = [(10.0, 0.0), (-10.0, 0.0)]
    # a road 9 m south of the first edge, half width 2: gap 7; the second edge faces away from it
    assert frontwall.edge_gaps(mids, edges, [(5.0, -9.0)] * 2, [9.0, 17.0], [2.0, 2.0]) == [7.0, None]
    # a road point far off to the side of the edge's normal: not a frontage
    assert frontwall.edge_gaps(mids, edges, [(20.0, -3.0)] * 2, [15.3, 25.0], [1.0, 1.0])[0] is None
