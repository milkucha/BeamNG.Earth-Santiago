"""Step 1: the corridor axis (Alameda - Providencia - Apoquindo), its 600 m buffer and named chainage points.

Outputs under data/corridor/: axis.geojson, corridor.geojson, chainage.json.
The axis follows the eastbound carriageway of the twin one-way roads (a directed shortest path), so it is one
consistent centreline. Source: OpenStreetMap via Overpass (ODbL).
"""
from __future__ import annotations

import math
import sys

import numpy as np
from shapely.geometry import LineString, Point, mapping, shape
from shapely.ops import transform

import geo
from common import (ATTRIBUTION_OSM, BUFFER_M, DATA, LOS_DOMINICOS, PAJARITOS, ensure, overpass, read_json,
                    write_json)

OUT = DATA / "corridor"
# West of this longitude only the Alameda continues; Providencia of Maipu (a different street) is further west.
WAYS_BBOX = (-33.50, -70.72, -33.37, -70.52)  # south, west, north, east
AVENUE_NAMES = "Libertador Bernardo O.Higgins|Providencia|Nueva Providencia|Apoquindo|11 de Septiembre"
EXCLUDED_HIGHWAYS = {"footway", "cycleway", "service", "living_street", "residential", "pedestrian", "path", "steps",
                     "track"}
# Chainage points: output name -> (OSM name regex for the Metro station, note)
STATIONS = {
    "Pajaritos": "Pajaritos",
    "Las Rejas": "Las Rejas",
    "Estación Central": "Estación Central",
    "Av. Brasil / Los Héroes": "Los Héroes",
    "La Moneda": "La Moneda",
    "Santa Lucía": "Santa Lucía",
    "Plaza Baquedano": "Baquedano",
    "Pedro de Valdivia": "Pedro de Valdivia",
    "Los Leones": "Los Leones",
    "Tobalaba": "Tobalaba",
    "El Golf": "El Golf",
    "Escuela Militar": "Escuela Militar",
    "Manquehue": "Manquehue",
    "Hernando de Magallanes": "Hernando de Magallanes",
    "Los Dominicos": "Los Dominicos",
}


def fetch_ways() -> list[dict]:
    s, w, n, e = WAYS_BBOX
    q = (f'[out:json][timeout:120];way["highway"]["name"~"^(Avenida )?({AVENUE_NAMES})$"]'
         f"({s},{w},{n},{e});out body geom;")
    return [el for el in overpass(q, "corridor_ways")["elements"] if el["type"] == "way"]


def build_graph(ways: list[dict]):
    """Directed edges between OSM node ids, with metric coordinates per node."""
    coords: dict[int, tuple[float, float]] = {}
    edges: list[tuple[int, int, float]] = []
    way_of: dict[tuple[int, int], int] = {}
    for w in ways:
        tags = w.get("tags", {})
        if tags.get("highway") in EXCLUDED_HIGHWAYS:
            continue
        nodes = w["nodes"]
        geom = w["geometry"]
        xs, ys = geo.lonlat_to_xy([p["lon"] for p in geom], [p["lat"] for p in geom])
        for nid, x, y in zip(nodes, xs, ys):
            coords[nid] = (x, y)
        oneway = tags.get("oneway", "no")
        if oneway in ("yes", "true", "1"):
            fwd, bwd = True, False
        elif oneway in ("-1", "reverse"):
            fwd, bwd = False, True
        else:
            fwd, bwd = True, True
        for a, b in zip(nodes[:-1], nodes[1:]):
            length = math.hypot(coords[a][0] - coords[b][0], coords[a][1] - coords[b][1])
            if fwd:
                edges.append((a, b, length))
                way_of[(a, b)] = w["id"]
            if bwd:
                edges.append((b, a, length))
                way_of[(b, a)] = w["id"]
    return coords, edges, way_of


def bridge_gaps(coords, edges, max_gap_m: float = 40.0):
    """Join unconnected carriageway ends that are within max_gap_m (cost x3 so real edges win)."""
    outdeg: dict[int, int] = {}
    indeg: dict[int, int] = {}
    for u, v, _ in edges:
        outdeg[u] = outdeg.get(u, 0) + 1
        indeg[v] = indeg.get(v, 0) + 1
    tails = [n for n in coords if indeg.get(n, 0) > 0 and outdeg.get(n, 0) == 0]   # roads end here
    heads = [n for n in coords if outdeg.get(n, 0) > 0 and indeg.get(n, 0) == 0]   # roads start here
    extra = []
    for t in tails:
        for h in heads:
            d = math.hypot(coords[t][0] - coords[h][0], coords[t][1] - coords[h][1])
            if 0 < d <= max_gap_m:
                extra.append((t, h, d * 3))
    return edges + extra, len(extra)


def build_axis(ways: list[dict]):
    coords, edges, way_of = build_graph(ways)
    edges, n_bridges = bridge_gaps(coords, edges)
    out_nodes = {u for u, _, _ in edges}
    in_nodes = {v for _, v, _ in edges}
    start = min(out_nodes, key=lambda n: coords[n][0])  # westmost node a car can leave from
    ex, ey = geo.lonlat_to_xy(*LOS_DOMINICOS)
    end = min(in_nodes, key=lambda n: math.hypot(coords[n][0] - ex, coords[n][1] - ey))
    path = geo.directed_route(edges, coords, start, end)
    if not path:
        raise RuntimeError("no eastbound route from the Alameda west end to Los Dominicos")
    xy = np.array([coords[n] for n in path])
    used = []
    for a, b in zip(path[:-1], path[1:]):
        wid = way_of.get((a, b))
        if wid is not None and (not used or used[-1] != wid):
            used.append(wid)
    return xy, used, n_bridges


def fetch_stations() -> list[dict]:
    s, w, n, e = WAYS_BBOX
    names = "|".join(STATIONS.values())
    q = (f'[out:json][timeout:90];(node["railway"="station"]["name"~"^({names})$"]({s},{w},{n},{e});'
         f'node["public_transport"="station"]["name"~"^({names})$"]({s},{w},{n},{e}););out body;')
    return [el for el in overpass(q, "corridor_stations")["elements"] if el["type"] == "node"]


def chainage_points(axis_xy: np.ndarray, stations: list[dict]) -> dict:
    out = {}
    for label, osm_name in STATIONS.items():
        cands = [s for s in stations if s["tags"].get("name") == osm_name]
        if not cands:
            out[label] = {"error": f"no OSM node named {osm_name}"}
            continue
        x, y = geo.lonlat_to_xy([c["lon"] for c in cands], [c["lat"] for c in cands])
        ch, off = geo.project_points(axis_xy, np.column_stack([x, y]))
        i = int(np.argmin(np.abs(off)))
        c = cands[i]
        out[label] = {
            "name": label, "osm_name": osm_name, "lat": c["lat"], "lon": c["lon"],
            "chainage_m": round(float(ch[i]), 1), "offset_m": round(float(off[i]), 1),
            "source": f"OSM node {c['id']} (Metro de Santiago station)",
        }
    return out


def run() -> None:
    ways = fetch_ways()
    axis_xy, used, n_bridges = build_axis(ways)
    lon, lat = geo.xy_to_lonlat(axis_xy[:, 0], axis_xy[:, 1])
    line = LineString(list(zip(lon, lat)))
    length = float(geo.cumulative_lengths(axis_xy)[-1])
    ensure(OUT / "axis.geojson")
    write_json(OUT / "axis.geojson", {
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "geometry": mapping(line),
                      "properties": {"name": "Alameda - Providencia - Apoquindo axis (eastbound carriageway)",
                                     "length_m": round(length, 1), "direction": "west to east",
                                     "osm_way_ids": used, "gap_bridges": n_bridges,
                                     "attribution": ATTRIBUTION_OSM}}],
    })
    poly = geo.corridor_polygon(axis_xy, BUFFER_M)
    poly_wgs = transform(lambda x, y, z=None: geo.xy_to_lonlat(x, y), poly)
    write_json(OUT / "corridor.geojson", {
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "geometry": mapping(poly_wgs),
                      "properties": {"buffer_m": BUFFER_M, "area_km2": round(poly.area / 1e6, 3),
                                     "metric_crs": geo.METRIC_CRS, "attribution": ATTRIBUTION_OSM}}],
    })
    points = chainage_points(axis_xy, fetch_stations())
    write_json(OUT / "chainage.json", {"axis_length_m": round(length, 1), "points": points,
                                       "note": "chainage_m is metres along the axis from its west end; "
                                               "offset_m is positive to the north (left of travel)."})
    print(f"axis {length / 1000:.2f} km, {len(axis_xy)} vertices, {n_bridges} gap bridges; "
          f"corridor {poly.area / 1e6:.2f} km2")


def load_axis_xy() -> np.ndarray:
    """The axis as metric coordinates (used by the other steps)."""
    feat = read_json(OUT / "axis.geojson")["features"][0]
    coords = np.array(shape(feat["geometry"]).coords)
    x, y = geo.lonlat_to_xy(coords[:, 0], coords[:, 1])
    return np.column_stack([x, y])


def load_corridor_wgs():
    return shape(read_json(OUT / "corridor.geojson")["features"][0]["geometry"])


def load_corridor_xy():
    wgs = load_corridor_wgs()
    return transform(lambda x, y, z=None: geo.lonlat_to_xy(x, y), wgs)


if __name__ == "__main__":
    run()
    sys.exit(0)
