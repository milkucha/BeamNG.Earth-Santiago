"""Pure geometry helpers: chainage/offset along the axis, corridor buffer, OSM id parsing, footprint matching.

Nothing here touches the network or the filesystem, so tests run on small synthetic fixtures.
Coordinates handed to the *_xy functions are metres in a projected CRS (EPSG:32719 in the pipeline).
"""
from __future__ import annotations

import heapq
import math
import re
from typing import Iterable, Sequence

import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.strtree import STRtree

METRIC_CRS = "EPSG:32719"

_TO_METRIC = Transformer.from_crs("EPSG:4326", METRIC_CRS, always_xy=True)
_TO_WGS = Transformer.from_crs(METRIC_CRS, "EPSG:4326", always_xy=True)


def lonlat_to_xy(lon, lat):
    """lon/lat (scalars or arrays) to metric x/y."""
    return _TO_METRIC.transform(lon, lat)


def xy_to_lonlat(x, y):
    return _TO_WGS.transform(x, y)


# --- chainage and offset ---------------------------------------------------------------------------------------

def cumulative_lengths(axis_xy: np.ndarray) -> np.ndarray:
    """Distance along the polyline at each vertex (first is 0)."""
    seg = np.hypot(*np.diff(axis_xy, axis=0).T)
    return np.concatenate([[0.0], np.cumsum(seg)])


def project_points(axis_xy: np.ndarray, pts_xy: np.ndarray, chunk: int = 4000) -> tuple[np.ndarray, np.ndarray]:
    """Chainage (m along the axis) and signed offset (m) of each point.

    The offset is positive on the left of the direction of travel. The axis runs west to east, so
    left is north. Each point uses its nearest segment; ties go to the earlier segment.
    """
    axis_xy = np.asarray(axis_xy, dtype=float)
    pts_xy = np.asarray(pts_xy, dtype=float).reshape(-1, 2)
    a = axis_xy[:-1]
    d = axis_xy[1:] - a
    seg_len2 = (d ** 2).sum(axis=1)
    seg_len = np.sqrt(seg_len2)
    cum = cumulative_lengths(axis_xy)
    safe = np.where(seg_len2 == 0, 1.0, seg_len2)
    ch = np.empty(len(pts_xy))
    off = np.empty(len(pts_xy))
    for s in range(0, len(pts_xy), chunk):
        p = pts_xy[s:s + chunk]
        rel = p[:, None, :] - a[None, :, :]                       # (n, m, 2)
        t = np.clip((rel * d[None]).sum(axis=2) / safe[None], 0.0, 1.0)
        foot = a[None] + t[..., None] * d[None]
        dist2 = ((p[:, None, :] - foot) ** 2).sum(axis=2)
        j = dist2.argmin(axis=1)
        rows = np.arange(len(p))
        tj = t[rows, j]
        ch[s:s + chunk] = cum[j] + tj * seg_len[j]
        cross = d[j, 0] * rel[rows, j, 1] - d[j, 1] * rel[rows, j, 0]
        dist = np.sqrt(dist2[rows, j])
        off[s:s + chunk] = np.where(cross >= 0, dist, -dist)
    return ch, off


def corridor_polygon(axis_xy: np.ndarray, buffer_m: float) -> Polygon:
    """The axis buffered by buffer_m on each side, in the axis's own (metric) coordinates."""
    return LineString(axis_xy).buffer(buffer_m, cap_style="round", join_style="round")


def segment_index(chainage_m: float, step_m: float = 1000.0) -> int:
    """Index of the chainage segment (0 = first km)."""
    return int(math.floor(chainage_m / step_m))


# --- OSM ids in Overture's `sources` ---------------------------------------------------------------------------

_OSM_RECORD = re.compile(r"^([nwr])(\d+)(?:@\d+)?$")
_KIND = {"n": "node", "w": "way", "r": "relation"}


def parse_osm_record_id(record_id: str | None) -> tuple[str, int] | None:
    """'w123456@7' -> ('way', 123456). Overture writes OSM records as <n|w|r><id>@<version>."""
    if not record_id:
        return None
    m = _OSM_RECORD.match(record_id.strip())
    if not m:
        return None
    return _KIND[m.group(1)], int(m.group(2))


def osm_id_from_sources(sources: Iterable[dict] | None) -> tuple[str, int] | None:
    """First OSM element referenced by a building's `sources` list (dicts with dataset/record_id)."""
    for s in sources or []:
        if not isinstance(s, dict):
            continue
        if str(s.get("dataset", "")).lower() != "openstreetmap":
            continue
        parsed = parse_osm_record_id(s.get("record_id"))
        if parsed:
            return parsed
    return None


# --- footprint matching ----------------------------------------------------------------------------------------

def match_footprints(
    candidates: Sequence[BaseGeometry],
    buildings: Sequence[BaseGeometry],
    min_overlap: float = 0.3,
) -> list[int | None]:
    """For each candidate footprint (or point) the index of the matching building, else None.

    A building that contains the candidate's representative point wins; among several, the one
    with the largest overlap. If none contains it, the building with the largest overlap is taken
    when that overlap is at least min_overlap of the candidate's area (polygons only).
    """
    tree = STRtree(list(buildings))
    out: list[int | None] = []
    for c in candidates:
        if c is None or c.is_empty:
            out.append(None)
            continue
        pt = c.representative_point()
        hits = [int(i) for i in tree.query(c)]
        best: int | None = None
        best_ov = -1.0
        contain: list[int] = [i for i in hits if buildings[i].contains(pt)]
        pool = contain or hits
        for i in pool:
            ov = c.intersection(buildings[i]).area if c.area > 0 else (1.0 if buildings[i].contains(c) else 0.0)
            if ov > best_ov:
                best, best_ov = i, ov
        if best is None:
            out.append(None)
        elif contain:
            out.append(best)
        elif c.area > 0 and best_ov / c.area >= min_overlap:
            out.append(best)
        else:
            out.append(None)
    return out


# --- axis routing ----------------------------------------------------------------------------------------------

def directed_route(
    edges: Sequence[tuple[int, int, float]],
    coords: dict[int, tuple[float, float]],
    start: int,
    end: int,
) -> list[int]:
    """Dijkstra over directed edges (u, v, cost). Returns the node path, or [] when unreachable."""
    adj: dict[int, list[tuple[int, float]]] = {}
    for u, v, c in edges:
        adj.setdefault(u, []).append((v, c))
    dist = {start: 0.0}
    prev: dict[int, int] = {}
    heap = [(0.0, start)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == end:
            break
        if d > dist.get(u, math.inf):
            continue
        for v, c in adj.get(u, ()):
            nd = d + c
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, v))
    if end not in dist:
        return []
    path = [end]
    while path[-1] != start:
        path.append(prev[path[-1]])
    return path[::-1]
