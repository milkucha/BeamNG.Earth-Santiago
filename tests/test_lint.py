import numpy as np

from urbiq import lint


def test_carriageway_and_grid_measure_overlap():
    road = lint.carriageways([(np.array([[0.0, 50.0], [100.0, 50.0]]), 5.0)])     # a 10 m road along y = 50
    assert abs(road.area - 1000.0) < 1e-6
    g = lint.Grid((0, 0, 100, 100))
    m = g.geom(road)
    assert abs(g.m2(m) - 1000.0) < 60                                             # (raster edges)
    paving = g.polys([[np.array([[40, 0], [60, 0], [60, 100], [40, 100]])]])       # a 20 m strip across it
    assert abs(g.m2(m & paving) - 200.0) < 30
    assert g.at(m, [[10, 50], [10, 80]]).tolist() == [True, False]
    assert abs(g.along(m, (20, 0), (20, 100)) - 10.0) < 1.5
    tri = g.tris(np.array([[0, 0], [100, 0], [0, 100]]), np.array([[0, 1, 2]]))
    assert abs(g.m2(tri) - 5000.0) < 150


def test_relief_of_a_tilted_plane():
    yy, xx = np.mgrid[0:20, 0:30] * 4.0
    z = 500.0 + 0.02 * xx
    z[0, 0] = np.nan
    r = lint.relief(z, 4.0)
    assert abs(r["plane_slope"] - 0.02) < 1e-6 and abs(r["max_slope"] - 0.02) < 1e-6
    assert abs(r["range_m"] - 0.02 * 116) < 0.01


def test_summary_counts_flags_and_dedupes_plazas():
    p = {"range_m": 2.0, "p5_p95_m": 1.5, "max_slope": 0.1, "plane_slope": 0.01, "n": 9}
    rows = [{"paving_on_road_m2": 10.0, "tris": 14000, "sign_records": 4, "sign_boards": 3, "plazas": {"a": p}},
            {"paving_on_road_m2": 0.0, "tris": 100, "sign_records": 0, "sign_boards": 0, "plazas": {"a": p}}]
    s, plazas = lint.summary(rows)
    assert s["paving_on_road_m2"] == 10.0 and s["paving_on_road_m2_tiles"] == 1
    assert s["sign_boards_share"] == 0.75 and s["tiles_over_13k"] == 1
    assert s["plazas"] == 1 and s["plazas_over_1m"] == 1
    assert lint.score(rows[0]) == 10.0
