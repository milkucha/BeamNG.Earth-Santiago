"""Where the Santiago module draws (the area) and which zone of rules.yaml a point is in. Interface:
docs/scope/area_interface.md.

In the pack (packs/scl/):
area.yaml            `area: comunas | corridor` and the comunas
area.json            GeoJSON: the union of the comunas (OSM admin boundaries, ODbL), lon/lat
zones_corridor.json  GeoJSON: the corridor's 10 zones, the 600 m corridor cut at the old chainages (committed)
zones_open.json      GeoJSON: the rest of the area typed from open data only (pipeline/zoning.py `open_zones`,
                     committed), read after the corridor's zones
neighbourhoods.yaml  hand-drawn named areas (Yungay, Villa Frei, ...) written from open knowledge: they come after
                     the corridor's zones and before zones_open.json, so they win over its 250 m cells
area_landmark_only.json GeoJSON: patches outside the area where only landmark models are drawn (the airport:
                     docs/decisions/025-airport-landmark-area.md); area.yaml `landmark_only:` lists the ones in use
A zone feature's properties: id (unique), type (the rules.yaml zone it takes), comuna. Zones are tried in file
order, corridor first: the first polygon holding the point wins.
"""
import json
from functools import lru_cache

import numpy as np
import shapely
import yaml
from shapely.geometry import Polygon, shape

from urbiq import corridor
from urbiq.atlas import ASSETS


@lru_cache(maxsize=1)
def config() -> dict:
    return yaml.safe_load((ASSETS / "area.yaml").read_text(encoding="utf-8"))


def _geoms(path) -> list[tuple[dict, object]]:
    if not path.exists():
        return []
    return [(f["properties"], shape(f["geometry"]))
            for f in json.loads(path.read_text(encoding="utf-8"))["features"]]


def neighbourhoods(path=None) -> list[tuple[dict, object]]:
    """[(zone properties, polygon)] of packs/scl/neighbourhoods.yaml in file order ([] if absent). Properties: id, type,
    comuna, as every zone, plus `neighbourhood` (the area's name)."""
    path = path or ASSETS / "neighbourhoods.yaml"
    if not path.exists():
        return []
    return [({"id": a["id"], "type": a["type"], "comuna": a["comuna"], "neighbourhood": a["name"],
              "era": a.get("era"), "floors": a.get("floors"), "materials": a.get("materials")},
             Polygon([tuple(p) for p in a["ring"]]))
            for a in yaml.safe_load(path.read_text(encoding="utf-8"))["areas"]]


@lru_cache(maxsize=1)
def _area():
    """The area polygon (prepared), or None in corridor mode."""
    if config()["area"] == "corridor":
        return None
    g = shapely.union_all([g for _, g in _geoms(ASSETS / "area.json")])
    shapely.prepare(g)
    return g


def in_area(lat, lon):
    """Per point (scalars or arrays, vectorized): inside the area. Corridor mode: urbiq.corridor's axis + buffer_m,
    exactly as before the area existed."""
    lat, lon = np.asarray(lat, np.float64), np.asarray(lon, np.float64)
    g = _area()
    if g is None:
        return _in_corridor(lat, lon)
    x0, y0, x1, y1 = _bounds()
    out = np.atleast_1d((lon >= x0) & (lon <= x1) & (lat >= y0) & (lat <= y1))
    if out.any():
        out[out] = shapely.contains_xy(g, np.atleast_1d(lon)[out], np.atleast_1d(lat)[out])
    return out.reshape(lat.shape)


@lru_cache(maxsize=1)
def _landmark_only():
    """The union of the landmark-only patches area.yaml names (prepared), or None."""
    want = {p["id"] for p in config().get("landmark_only") or ()}
    gs = [g for pr, g in _geoms(ASSETS / "area_landmark_only.json") if pr["id"] in want]
    if not gs:
        return None
    g = shapely.union_all(gs)
    shapely.prepare(g)
    return g


def in_landmark_area(lat, lon) -> bool:
    """Inside the area or a landmark-only patch: where a landmark may be drawn. Only landmarks: archetypes, public
    space, bridges, the Metro and the zones stay with in_area."""
    if bool(np.all(in_area(lat, lon))):
        return True
    g = _landmark_only()
    return g is not None and bool(shapely.contains_xy(g, float(lon), float(lat)))


def landmark_allowed(key: str, lat: float, lon: float) -> bool:
    """May landmark `key` (its match point lat, lon) be drawn? Corridor mode: as before the area, everywhere. Else in the
    area, in a landmark-only patch, or listed under area.yaml `outside_landmarks` (drawn before the patches existed)."""
    if config()["area"] == "corridor" or key in (config().get("outside_landmarks") or ()):
        return True
    return in_landmark_area(lat, lon)


@lru_cache(maxsize=1)
def _bounds():
    return shapely.bounds(_area())


def _in_corridor(lat, lon):
    c = corridor.load()
    if lat.ndim == 0:
        return np.bool_(c.locate(float(lat), float(lon)) is not None)
    return np.array([c.locate(float(a), float(o)) is not None for a, o in zip(lat.ravel(), lon.ravel())],
                    bool).reshape(lat.shape)


@lru_cache(maxsize=4)
def zones(open_: bool = False) -> tuple[list[dict], object]:
    """([zone properties], STRtree of their polygons) in priority order: the corridor's zones, then (comunas mode only)
    the hand-drawn neighbourhoods, then zones_open.json's. open_ (BNE_URBIQ_OPEN=on): the corridor's own zones are left
    out, so the neighbourhoods and zones_open.json hold the corridor too."""
    z = [] if open_ and config()["area"] != "corridor" else _geoms(ASSETS / "zones_corridor.json")
    if config()["area"] != "corridor":
        z += neighbourhoods(ASSETS / "neighbourhoods.yaml")
        z += _geoms(ASSETS / "zones_open.json")
    for _, g in z:
        shapely.prepare(g)
    return [p for p, _ in z], shapely.STRtree([g for _, g in z])


def zone_at(lat: float, lon: float, open_: bool = False) -> dict | None:
    """The properties of the first zone holding the point, or None. open_: as zones()."""
    props, tree = zones(open_)
    hit = tree.query(shapely.Point(lon, lat), predicate="intersects")
    return props[int(hit.min())] if len(hit) else None


def zones_at(lat, lon, open_: bool = False) -> np.ndarray:
    """Vectorized zone_at: per point the index into zones(open_)[0], -1 where no zone holds it."""
    props, tree = zones(open_)
    lat, lon = np.atleast_1d(np.asarray(lat, np.float64)), np.atleast_1d(np.asarray(lon, np.float64))
    out = np.full(len(lat), len(props), np.int64)
    ip, iz = tree.query(shapely.points(lon, lat), predicate="intersects")
    np.minimum.at(out, ip, iz)
    out[out == len(props)] = -1
    return out
