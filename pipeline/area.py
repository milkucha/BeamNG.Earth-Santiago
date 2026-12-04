"""The area every pipeline step works on (packs/scl/area.yaml): the corridor, or the union of the listed comunas.

load_area_wgs() is the polygon (WGS84 lon/lat), load_area_xy() the same in EPSG:32719. In comunas mode it is the
union of data/zones/comunas.geojson (pipeline/zones.py fetches the listed comunas from OSM) closed by CLOSE_M, so
the slivers between two independently mapped borders are inside.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml
from shapely.ops import transform, unary_union

import corridor
import geo
import zones

AREA_YAML = Path(__file__).resolve().parents[1] / "packs" / "scl" / "area.yaml"
CLOSE_M = 5.0


def config() -> dict:
    return yaml.safe_load(AREA_YAML.read_text(encoding="utf-8"))


def mode() -> str:
    return config()["area"]


@lru_cache(maxsize=1)
def comunas_xy():
    """The union of the comunas, closed by CLOSE_M (metric)."""
    polys = [transform(lambda x, y, z=None: geo.lonlat_to_xy(x, y), g) for _, g in zones.load_comunas()]
    return unary_union(polys).buffer(CLOSE_M, quad_segs=2).buffer(-CLOSE_M, quad_segs=2)


def comunas_wgs():
    return transform(lambda x, y, z=None: geo.xy_to_lonlat(x, y), comunas_xy())


@lru_cache(maxsize=1)
def load_area_xy():
    return corridor.load_corridor_xy() if mode() == "corridor" else comunas_xy()


@lru_cache(maxsize=1)
def load_area_wgs():
    return corridor.load_corridor_wgs() if mode() == "corridor" else comunas_wgs()


def bounds() -> tuple[float, float, float, float]:
    """(minx, miny, maxx, maxy) lon/lat of the area."""
    return tuple(load_area_wgs().bounds)

