"""Step 2: the comunas of packs/scl/area.yaml (OSM admin_level=8) in the area.

Output under data/zones/: comunas.geojson.
"""
from __future__ import annotations

import datetime as dt
import json
import re

import requests
import yaml
from shapely.geometry import MultiPolygon, Polygon, mapping, shape
from shapely.ops import linemerge, polygonize, unary_union

from common import ATTRIBUTION_OSM, DATA, RAW, ROOT, USER_AGENT, ensure, overpass, read_json, write_json

OUT = DATA / "zones"


# --- comunas ---------------------------------------------------------------------------------------------------

def relation_to_polygon(rel: dict):
    """Assemble a boundary relation (Overpass `out geom`) into a (Multi)Polygon, or None if the rings do not close."""
    def lines(role: str):
        out = []
        for m in rel.get("members", []):
            if m.get("type") == "way" and m.get("role") == role and m.get("geometry"):
                pts = [(p["lon"], p["lat"]) for p in m["geometry"]]
                if len(pts) >= 2:
                    out.append(pts)
        return out
    from shapely.geometry import LineString
    outer = list(polygonize(linemerge([LineString(p) for p in lines("outer")]))) if lines("outer") else []
    if not outer:
        return None
    shell = unary_union(outer)
    inner = lines("inner")
    if inner:
        holes = unary_union(list(polygonize(linemerge([LineString(p) for p in inner]))))
        shell = shell.difference(holes)
    return shell if isinstance(shell, (Polygon, MultiPolygon)) else None


SANTIAGO_BBOX = (-33.75, -71.05, -33.25, -70.30)     # south, west, north, east: the comunas of Gran Santiago


def area_comunas() -> list[str]:
    return list(yaml.safe_load((ROOT / "packs/scl/area.yaml").read_text(encoding="utf-8"))["comunas"])


def fetch_comunas(names: list[str]) -> dict:
    """The named comunas (admin_level 8 relations of Gran Santiago), unsimplified but for ~1 m."""
    s, w, n, e = SANTIAGO_BBOX
    pat = "|".join(re.escape(x) for x in sorted(names))
    q = (f'[out:json][timeout:180];relation["boundary"="administrative"]["admin_level"="8"]["name"~"^({pat})$"]'
         f"({s},{w},{n},{e});out geom;")
    feats = []
    for rel in overpass(q, "area_comunas")["elements"]:
        tags = rel.get("tags", {})
        if rel["type"] != "relation" or tags.get("name") not in names:
            continue
        poly = relation_to_polygon(rel)
        if poly is None:
            raise RuntimeError(f"comuna {tags.get('name')}: its boundary rings do not close")
        feats.append({
            "type": "Feature",
            "geometry": mapping(poly.simplify(0.00001)),
            "properties": {
                "name": tags.get("name"), "admin_level": 8, "osm_relation": rel["id"],
                "ine_code": tags.get("ref:INE") or tags.get("ref:INE:comuna") or tags.get("ref"),
                "wikidata": tags.get("wikidata"),
                "source": f"OpenStreetMap relation {rel['id']}", "attribution": ATTRIBUTION_OSM,
            },
        })
    missing = set(names) - {f["properties"]["name"] for f in feats}
    if missing:
        raise RuntimeError(f"comunas not found in OSM: {sorted(missing)}")
    feats.sort(key=lambda f: f["properties"]["name"] or "")
    return {"type": "FeatureCollection", "features": feats}


def add(names: list[str]) -> list[str]:
    """Add comunas to an area that exists: fetch only `names` and merge them into data/zones/comunas.geojson, so the
    boundaries of the comunas already there are not re-read from OSM (they may have been edited since)."""
    path = OUT / "comunas.geojson"
    have = read_json(path)
    new = fetch_comunas(names)["features"]
    keep = [f for f in have["features"] if f["properties"]["name"] not in names]
    have["features"] = sorted(keep + new, key=lambda f: f["properties"]["name"] or "")
    write_json(path, have)
    return [f["properties"]["name"] for f in new]


def run() -> None:
    import area
    com = fetch_comunas(area_comunas())
    write_json(OUT / "comunas.geojson", com)
    area.load_area_xy.cache_clear()
    area.load_area_wgs.cache_clear()
    print("comunas:", [f["properties"]["name"] for f in com["features"]])


def load_comunas() -> list[tuple[str, object]]:
    return [(f["properties"]["name"], shape(f["geometry"])) for f in read_json(OUT / "comunas.geojson")["features"]]


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["add"]:
        print("added", add(sys.argv[2:]))
    else:
        run()
