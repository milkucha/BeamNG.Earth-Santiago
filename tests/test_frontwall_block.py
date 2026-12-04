"""urbiq.frontwall.link_tile: the walls of a whole tile follow the block (shared line, joined neighbours, clipped)."""
import numpy as np

from urbiq import frontwall
from urbiq.mesh import RecordingSink
from test_frontwall import design


def distinct_walled(k):
    out = []
    for s in range(200):
        s = s / 200 + 0.0013
        if frontwall.style_of(design(seed=s)):
            out.append(s)
        if len(out) == k:
            return out
    raise AssertionError("not enough seeds take a wall")


def ring_at(x, w=10.0, y=0.0):
    return np.array([(x, y), (x + w, y), (x + w, y + 8.0), (x, y + 8.0)])      # edge 0 faces south


def row(gaps, xs, **ex):
    return [(design(seed=s, gaps=(g, None, None, None), **ex), ring_at(x))
            for s, g, x in zip(distinct_walled(len(xs)), gaps, xs)]


def street(y=-9.5):
    return np.array([[-40.0, y, 100.0, y]]), np.array([2.0])


def inside(a, b, ring):
    return frontwall._inside_or_near(np.linspace(a, b, 300), ring, 0.0).any()


def test_block_shares_one_wall_line_and_neighbours_join():
    es = row((7.0, 6.0, 7.0), (0.0, 11.0, 22.0))
    frontwall.link_tile(es, *street(), [r for _, r in es])
    runs = sorted((r for d, _ in es for r in d.extras["fw_runs"]), key=lambda r: r.a[0])
    assert len(runs) == 3
    assert len({round(p[1], 6) for r in runs for p in (r.a, r.b)}) == 1      # the median of -4.5, -3.5, -4.5
    assert abs(runs[0].b[0] - runs[1].a[0]) < 0.2 and abs(runs[1].b[0] - runs[2].a[0]) < 0.2     # joined, no overlap


def test_runs_stay_off_footprints_and_carriageways():
    es = row((7.0, 7.0), (0.0, 20.0))
    kiosk = np.array([(8.0, -8.0), (14.0, -8.0), (14.0, -3.0), (8.0, -3.0)])         # in the wall's line
    segs = np.array([[-40.0, -9.5, 100.0, -9.5], [16.0, -30.0, 16.0, -4.0]])         # the street and a side street
    frontwall.link_tile(es, segs, np.array([2.0, 3.0]), [r for _, r in es] + [kiosk])
    runs = [r for d, _ in es for r in d.extras["fw_runs"]]
    assert runs
    for r in runs:
        assert not inside(r.a, r.b, kiosk)
        for p in np.linspace(r.a, r.b, 60):
            assert not (12.9 < p[0] < 19.1 and p[1] < -4.0 - 1e-6 + 0.0 and p[1] < -4.0)     # off the side street (x 13..19)


def test_perpendicular_runs_of_two_lots_do_not_cross():
    s1, s2 = distinct_walled(2)
    a, b = design(seed=s1, gaps=(7.0, 9.0, None, None)), design(seed=s2, gaps=(7.0, None, None, 9.0))
    es = [(a, ring_at(0.0)), (b, ring_at(14.0))]
    frontwall.link_tile(es, *street(), [r for _, r in es])
    runs = [(i, r) for i, (d, _) in enumerate(es) for r in d.extras["fw_runs"]]
    assert len(runs) >= 2
    for k, (i, p) in enumerate(runs):
        for j, q in runs[k + 1:]:
            den = (p.b[0] - p.a[0]) * (q.b[1] - q.a[1]) - (p.b[1] - p.a[1]) * (q.b[0] - q.a[0])
            if i == j or abs(den) < 1e-9:
                continue
            t = ((q.a[0] - p.a[0]) * (q.b[1] - q.a[1]) - (q.a[1] - p.a[1]) * (q.b[0] - q.a[0])) / den
            u = ((q.a[0] - p.a[0]) * (p.b[1] - p.a[1]) - (q.a[1] - p.a[1]) * (p.b[0] - p.a[0])) / den
            assert not (0.03 < t < 0.97 and 0.03 < u < 0.97)


def test_alley_and_back_edges_get_no_wall():
    mids, edges = [(5.0, 0.0), (5.0, 8.0)], [(10.0, 0.0), (-10.0, 0.0)]
    assert frontwall.edge_gaps(mids, edges, [(5.0, -9.0)] * 2, [9.0, 17.0], [2.0, 2.0], [False, False]) == [7.0, None]
    assert frontwall.edge_gaps(mids, edges, [(5.0, -9.0)] * 2, [9.0, 17.0], [2.0, 2.0], [True, True]) == [None, None]
    es = row((7.0,), (0.0,))
    es[0][0].extras["road_gap"] = [None, None, None, None]
    frontwall.link_tile(es, *street(), [es[0][1]])
    assert es[0][0].extras["fw_runs"] == []


def test_block_walls_are_deterministic_and_draw_uses_them():
    def build():
        es = row((7.0, 6.5), (0.0, 11.0))
        frontwall.link_tile(es, *street(), [r for _, r in es], origin=(100.0, 0.0))
        return es
    a, b = build(), build()
    for (da, _), (db, _) in zip(a, b):
        assert [(r.a, r.b, r.band, r.gate) for r in da.extras["fw_runs"]] == \
               [(r.a, r.b, r.band, r.gate) for r in db.extras["fw_runs"]]
    d, ring = a[0]
    r = d.extras["fw_runs"][0]
    assert abs(r.a[1] + 4.25) < 0.3 and r.a[0] < 5       # (in the ring's frame: the origin taken off: y is not shifted)
    s = RecordingSink()
    frontwall.draw(s, ring, d, 0.0)
    assert s.tri_count > 0


def test_rejas_lead_for_mid_century_houses_and_solid_walls_for_the_new_east():
    def mix(fam):
        out = {}
        for k in range(400):
            st = frontwall.style_of(design(seed=k / 400 + 0.0007, family=fam))
            out[st] = out.get(st, 0) + 1
        return out
    mid = mix("providencia")
    rejas = sum(v for k, v in mid.items() if k and k.startswith("pw_reja"))
    assert rejas > max(v for k, v in mid.items() if k and not k.startswith("pw_reja"))
    east = mix("las_condes")
    assert east.get("pw_security", 0) + east.get("pw_solid", 0) > sum(v for k, v in east.items() if k and k.startswith("pw_reja"))
