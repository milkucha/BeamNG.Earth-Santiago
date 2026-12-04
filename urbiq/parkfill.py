"""Trees for the lawns of parks that the canopy model and OSM left bare (assets/space/parks.yaml `trees`).

Upstream places trees at the tops of the satellite canopy model; OSM adds the mapped ones. In a young or sparse park
neither has any, and the lawn is a bare green sheet. This adds the missing ones, as a pure function of position:

- candidate sites: a world-fixed lattice (`spacing_m`), each site jittered by a hash of its index, so a tile cut
  through a park gets the same sites as its neighbour;
- groves: a coarse lattice (`grove_m`), a share of its cells (`grove_share`) holds a disc of closely planted trees
  (kept with `p_grove`), the rest of the lawn stays open (`p_open`): parks have clumps and clearings, not a grid;
- only inside the open lawn of a park (lawns.geojson: park and garden, or grass inside a park, cut by paths, plazas
  and buildings, shrunk `inset_m`), so never on a path or against a wall;
- only where nothing grows: a site with more than `max_near` trees (canopy or mapped) within `near_m` is dropped.
  A lush park keeps upstream's trees and gets (almost) none of ours.
"""
import json
from functools import lru_cache

import numpy as np
import shapely
import yaml
from shapely.geometry import shape

from urbiq import area, parks
from urbiq.atlas import ASSETS

LON0, LAT0 = -70.6, -33.45                       # the local frame's origin (the area is 25 km across: < 0.5 % scale error)
KY = 111320.0
KX = KY * float(np.cos(np.radians(LAT0)))
RANK = (0.3, 0.9)                                # thinned before upstream's canopy trees (rank 0 is kept longest)


@lru_cache(maxsize=1)
def config() -> dict:
    return yaml.safe_load((ASSETS / "space" / "parks.yaml").read_text(encoding="utf-8"))


def to_xy(lon, lat):
    return (np.asarray(lon, np.float64) - LON0) * KX, (np.asarray(lat, np.float64) - LAT0) * KY


def to_ll(x, y):
    return np.asarray(x) / KX + LON0, np.asarray(y) / KY + LAT0


def hash01(i, j, salt) -> np.ndarray:
    """A [0, 1) hash of integer lattice indices (splitmix64 finalizer: the same on every platform)."""
    a = np.asarray(i, np.int64).astype(np.uint64)
    b = np.asarray(j, np.int64).astype(np.uint64)
    with np.errstate(over="ignore"):
        x = a * np.uint64(0x9E3779B97F4A7C15) ^ (b + np.uint64(salt)) * np.uint64(0xC2B2AE3D27D4EB4F)
        x ^= x >> np.uint64(31)
        x *= np.uint64(0xBF58476D1CE4E5B9)
        x ^= x >> np.uint64(29)
    return (x >> np.uint64(11)).astype(np.float64) / float(1 << 53)


@lru_cache(maxsize=1)
def _lawns():
    """(STRtree of the lawn polygons' lon/lat boxes, [feature properties], [geometry]) of lawns.geojson."""
    doc = json.loads((ASSETS / "space" / "lawns.geojson").read_text(encoding="utf-8"))["features"]
    geoms = [shape(f["geometry"]) for f in doc]
    return shapely.STRtree(geoms), [f["properties"] for f in doc], geoms


def plantable(lon0, lat0, lon1, lat1, cfg=None):
    """The open lawn of parks inside a lon/lat box, in the local metre frame, shrunk by `inset_m` (prepared
    geometry, or None). Lawn polygons of kind park and garden, and grass inside a park, where the park is not
    housing or a club (parks.at, rules.yaml `park.max_cover`); the Alameda's median strips and sports grounds
    are not parks' lawns."""
    from urbiq import classify
    if area.config()["area"] == "corridor":          # (the fill is for the comunas; and no work for a cell far from them)
        return None
    a0, b0, a1, b1 = area._bounds()
    if lon1 < a0 or lon0 > a1 or lat1 < b0 or lat0 > b1:
        return None
    t = (cfg or config())["trees"]
    cover = classify.rules()["park"]["max_cover"]
    tree, props, geoms = _lawns()
    keep = []
    for i in tree.query(shapely.box(lon0, lat0, lon1, lat1), predicate="intersects"):
        p = props[i]
        if p["median"] or p["kind"] == "recreation_ground" or p["area_m2"] < t["min_m2"]:
            continue
        c = geoms[i].representative_point()
        if parks.at(c.y, c.x, cover) is not None:
            keep.append(geoms[i])
    if not keep:
        return None
    g = shapely.transform(shapely.union_all(keep), lambda a: np.column_stack(to_xy(a[:, 0], a[:, 1]))) \
        .buffer(-t["inset_m"])
    if g.is_empty:
        return None
    shapely.prepare(g)
    return g


def sites(lon0, lat0, lon1, lat1, trees_lon, trees_lat, cfg=None):
    """[(lon, lat, height_m, u)] of the trees to add in the lon/lat box [lon0, lon1) x [lat0, lat1) (a map cell), given
    the lon/lat of the trees it already has (canopy and mapped). u: a hash of the site, for yaw, scale and rank."""
    t = (cfg or config())["trees"]
    g = plantable(lon0, lat0, lon1, lat1, cfg)
    if g is None:
        return []
    x0, y0, x1, y1 = (float(v) for v in g.bounds)
    s = float(t["spacing_m"])
    ii, jj = np.meshgrid(np.arange(int(np.floor(x0 / s)), int(np.ceil(x1 / s)) + 1),
                         np.arange(int(np.floor(y0 / s)), int(np.ceil(y1 / s)) + 1))
    ii, jj = ii.ravel(), jj.ravel()
    x = (ii + 0.15 + 0.7 * hash01(ii, jj, 101)) * s
    y = (jj + 0.15 + 0.7 * hash01(ii, jj, 102)) * s
    lon, lat = to_ll(x, y)
    ok = (lon >= lon0) & (lon < lon1) & (lat >= lat0) & (lat < lat1)
    ok[ok] = shapely.contains_xy(g, x[ok], y[ok])
    x, y, ii, jj = x[ok], y[ok], ii[ok], jj[ok]
    if not len(x):
        return []
    # groves: a disc in a share of the coarse lattice's cells
    G = float(t["grove_m"])
    ci, cj = np.floor(x / G).astype(np.int64), np.floor(y / G).astype(np.int64)
    in_grove = np.zeros(len(x), bool)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            a, b = ci + di, cj + dj
            has = hash01(a, b, 201) < t["grove_share"]
            cx, cy = (a + 0.2 + 0.6 * hash01(a, b, 202)) * G, (b + 0.2 + 0.6 * hash01(a, b, 203)) * G
            r = G * (0.35 + 0.2 * hash01(a, b, 204))
            in_grove |= has & (np.hypot(x - cx, y - cy) <= r)
    u = hash01(ii, jj, 103)
    take = u < np.where(in_grove, t["p_grove"], t["p_open"])
    x, y, ii, jj = x[take], y[take], ii[take], jj[take]
    if len(x) and len(trees_lon):
        tx, ty = to_xy(trees_lon, trees_lat)
        near = np.zeros(len(x), np.int64)
        for k in range(0, len(x), 64):
            near[k:k + 64] = ((x[k:k + 64, None] - tx) ** 2 + (y[k:k + 64, None] - ty) ** 2 <= t["near_m"] ** 2).sum(1)
        ok = near <= t["max_near"]
        x, y, ii, jj = x[ok], y[ok], ii[ok], jj[ok]
    lon, lat = to_ll(x, y)
    h = t["height_m"]
    v = hash01(ii, jj, 104)
    return list(zip(lon.tolist(), lat.tolist(), (h[0] + (h[1] - h[0]) * v).tolist(), hash01(ii, jj, 105).tolist()))
