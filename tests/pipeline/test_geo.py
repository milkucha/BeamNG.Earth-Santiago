import numpy as np
import pytest
from shapely.geometry import Point, box

import geo


def straight_axis():
    # 3 km, west to east, along y = 0
    return np.array([[0.0, 0.0], [1000.0, 0.0], [2000.0, 0.0], [3000.0, 0.0]])


def test_cumulative_lengths():
    cum = geo.cumulative_lengths(np.array([[0, 0], [3, 4], [3, 10]], dtype=float))
    assert cum.tolist() == [0.0, 5.0, 11.0]


def test_chainage_and_signed_offset():
    pts = np.array([[500.0, 100.0], [1500.0, -50.0], [2900.0, 0.0]])
    ch, off = geo.project_points(straight_axis(), pts)
    assert ch.tolist() == pytest.approx([500.0, 1500.0, 2900.0])
    # north (left of an eastbound axis) is positive
    assert off.tolist() == pytest.approx([100.0, -50.0, 0.0])


def test_points_beyond_the_ends_clamp_to_the_end():
    ch, off = geo.project_points(straight_axis(), np.array([[-200.0, 30.0], [3500.0, -40.0]]))
    assert ch[0] == pytest.approx(0.0)
    assert ch[1] == pytest.approx(3000.0)
    assert off[0] > 0 > off[1]


def test_chainage_on_a_bend_uses_the_nearest_segment():
    axis = np.array([[0.0, 0.0], [1000.0, 0.0], [1000.0, 1000.0]])  # turns north at x=1000
    ch, off = geo.project_points(axis, np.array([[1100.0, 500.0]]))
    assert ch[0] == pytest.approx(1500.0)
    # a point east of a northbound segment is on the right of travel
    assert off[0] == pytest.approx(-100.0)


def test_chunking_gives_the_same_answer():
    rng = np.random.default_rng(1)
    pts = rng.uniform([0, -300], [3000, 300], size=(50, 2))
    a = geo.project_points(straight_axis(), pts, chunk=7)
    b = geo.project_points(straight_axis(), pts, chunk=1000)
    assert np.allclose(a[0], b[0]) and np.allclose(a[1], b[1])


def test_corridor_buffer_area_and_membership():
    poly = geo.corridor_polygon(straight_axis(), 600.0)
    # a 3 km strip 1.2 km wide plus two round caps
    expected = 3000 * 1200 + np.pi * 600 ** 2
    assert poly.area == pytest.approx(expected, rel=0.01)
    assert poly.contains(Point(1500, 599))
    assert not poly.contains(Point(1500, 601))
    assert not poly.contains(Point(-601, 0))


def test_segment_index():
    assert geo.segment_index(0.0) == 0
    assert geo.segment_index(999.9) == 0
    assert geo.segment_index(1000.0) == 1
    assert geo.segment_index(21500.0) == 21


@pytest.mark.parametrize("rid,expected", [
    ("w123456@7", ("way", 123456)),
    ("r42@1", ("relation", 42)),
    ("n9", ("node", 9)),
    ("W123", None),
    ("123456", None),
    ("", None),
    (None, None),
])
def test_parse_osm_record_id(rid, expected):
    assert geo.parse_osm_record_id(rid) == expected


def test_osm_id_from_sources_skips_other_datasets():
    sources = [
        {"property": "", "dataset": "Microsoft ML Buildings", "record_id": None},
        {"property": "", "dataset": "OpenStreetMap", "record_id": "w555@3"},
        {"property": "/properties/height", "dataset": "OpenStreetMap", "record_id": "r9@1"},
    ]
    assert geo.osm_id_from_sources(sources) == ("way", 555)
    assert geo.osm_id_from_sources([{"dataset": "Esri Community Maps", "record_id": "x"}]) is None
    assert geo.osm_id_from_sources(None) is None


def test_match_footprints_prefers_containing_building():
    buildings = [box(0, 0, 10, 10), box(20, 0, 30, 10), box(5, 0, 25, 10)]
    cands = [box(1, 1, 4, 4), Point(27, 5), Point(500, 500)]
    got = geo.match_footprints(cands, buildings)
    assert got[0] == 0
    # point (27, 5) lies in buildings 1 and 2 (a point has no area, so the first containing one wins)
    assert got[1] in (1, 2)
    assert got[2] is None


def test_match_footprints_by_overlap_when_centroid_misses():
    buildings = [box(0, 0, 10, 10)]
    # representative point is outside the building but 60 % of the footprint overlaps
    cand = box(4, 0, 14, 10)
    assert geo.match_footprints([cand], buildings, min_overlap=0.3) == [0]
    weak = box(9, 0, 29, 10)
    assert geo.match_footprints([weak], buildings, min_overlap=0.3) == [None]


def test_directed_route_follows_one_way_edges():
    # two parallel carriageways: 1->2->3 eastbound, 6->5->4 westbound; a cross link 2->5 must not be used going east
    edges = [(1, 2, 10), (2, 3, 10), (6, 5, 10), (5, 4, 10), (2, 5, 1), (5, 2, 1)]
    coords = {i: (0, 0) for i in range(1, 7)}
    assert geo.directed_route(edges, coords, 1, 3) == [1, 2, 3]
    assert geo.directed_route(edges, coords, 3, 1) == []


def test_lonlat_roundtrip_is_metric():
    x, y = geo.lonlat_to_xy(-70.65, -33.45)
    x2, _ = geo.lonlat_to_xy(-70.64, -33.45)
    # 0.01 degrees of longitude at this latitude is about 930 m
    assert 900 < x2 - x < 960
    lon, lat = geo.xy_to_lonlat(x, y)
    assert lon == pytest.approx(-70.65, abs=1e-6) and lat == pytest.approx(-33.45, abs=1e-6)


def test_relation_to_polygon_assembles_rings_and_holes():
    import zones

    def way(role, pts):
        return {"type": "way", "role": role, "geometry": [{"lon": x, "lat": y} for x, y in pts]}

    rel = {"members": [
        way("outer", [(0, 0), (10, 0), (10, 10)]),          # an outer ring split over two ways
        way("outer", [(10, 10), (0, 10), (0, 0)]),
        way("inner", [(4, 4), (6, 4), (6, 6), (4, 6), (4, 4)]),
        {"type": "node", "role": "admin_centre"},
    ]}
    poly = zones.relation_to_polygon(rel)
    assert poly is not None
    assert poly.area == pytest.approx(100 - 4)
    assert zones.relation_to_polygon({"members": []}) is None


def test_parse_number():
    import buildings

    assert buildings.parse_number("12") == 12.0
    assert buildings.parse_number("12,5 m") == 12.5
    assert buildings.parse_number("approx 30 floors") == 30.0
    assert buildings.parse_number("tall") is None
    assert buildings.parse_number(None) is None
