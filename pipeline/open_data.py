"""OSM land use and place names of the area, in strips (Overpass, cached under data/raw/overpass/), for the open-data
zones (pipeline/zoning.py `open_zones`). ODbL: © OpenStreetMap contributors.

    set SCL_DATA=<data root with zones/comunas.geojson>     (MAIN\\data\\area)
    .venv\\Scripts\\python.exe -m pipeline.open_data
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import shapely
from shapely.geometry import Point, shape
from shapely.ops import polygonize, unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

STEP_LON = 0.04
LANDUSE = ("residential|industrial|commercial|retail|railway|military|cemetery|farmland|farmyard|orchard|vineyard|"
           "meadow|quarry|landfill|construction|brownfield|education|religious|garages|depot")
LANDUSE_Q = ('[out:json][timeout:300];(way["landuse"~"^(' + LANDUSE + ')$"]({s},{w},{n},{e});'
             'relation["landuse"~"^(' + LANDUSE + ')$"]({s},{w},{n},{e}););out tags geom;')
PLACES_Q = ('[out:json][timeout:120];(node["place"~"^(suburb|neighbourhood|quarter|locality)$"]({s},{w},{n},{e});'
            'way["place"~"^(suburb|neighbourhood|quarter)$"]({s},{w},{n},{e});'
            'relation["place"~"^(suburb|neighbourhood|quarter)$"]({s},{w},{n},{e}););out tags center;')


_HK = ("heritage", "heritage:operator", "protection_title", "historic")
HERITAGE_Q = ('[out:json][timeout:300];(' + "".join(f'way["{k}"]({{s}},{{w}},{{n}},{{e}});relation["{k}"]({{s}},{{w}},{{n}},{{e}});'
                                                    for k in _HK)
              + 'relation["boundary"="protected_area"]({s},{w},{n},{e}););out tags geom;')


def fetch(only: list[str] | None = None) -> int:
    """Fetch the strips of the whole area, or (only) of the bounding box of the named comunas, so a comuna added later
    costs its own strips and nothing already cached is asked again."""
    import area
    import zones
    if only:
        minx, miny, maxx, maxy = unary_union([g for n, g in zones.load_comunas() if n in only]).bounds
    else:
        minx, miny, maxx, maxy = area.bounds()
    x, k = minx, 0
    while x < maxx:
        x2 = min(x + STEP_LON, maxx)
        box = dict(s=f"{miny:.4f}", w=f"{x:.4f}", n=f"{maxy:.4f}", e=f"{x2:.4f}")
        common.overpass(LANDUSE_Q.format(**box), f"zl_landuse_{x:.3f}")
        common.overpass(HERITAGE_Q.format(**box), f"zl_heritage_{x:.3f}")
        x, k = x2, k + 1
    common.overpass(PLACES_Q.format(s=f"{miny:.4f}", w=f"{minx:.4f}", n=f"{maxy:.4f}", e=f"{maxx:.4f}"),
                    f"zl_places_{minx:.3f}")
    return k


def _files(prefix: str) -> list[Path]:
    return sorted((common.RAW / "overpass").glob(f"{prefix}_*.json"))


def _element_polygons(el: dict) -> list:
    """The polygons of an Overpass `out geom` way or multipolygon relation (outer rings, inner rings cut out)."""
    from shapely.geometry import LineString, Polygon
    if el["type"] == "way":
        pts = [(p["lon"], p["lat"]) for p in el.get("geometry") or []]
        return [Polygon(pts)] if len(pts) >= 4 and pts[0] == pts[-1] else []
    lines = {"outer": [], "inner": []}
    for m in el.get("members", []):
        if m.get("type") == "way" and m.get("role") in lines and m.get("geometry"):
            lines[m["role"]].append(LineString([(p["lon"], p["lat"]) for p in m["geometry"]]))
    if not lines["outer"]:
        return []
    outer = unary_union(list(polygonize(unary_union(lines["outer"]))))
    if lines["inner"]:
        outer = outer.difference(unary_union(list(polygonize(unary_union(lines["inner"])))))
    return [p for p in getattr(outer, "geoms", [outer]) if p.geom_type == "Polygon"]


def load_landuse() -> list[dict]:
    """[{landuse, name, geom}] over every strip (a way met in two strips is kept once, by id)."""
    seen: dict[tuple, dict] = {}
    for f in _files("zl_landuse"):
        for el in json.loads(f.read_text(encoding="utf-8"))["elements"]:
            key = (el["type"], el["id"])
            if key in seen:
                continue
            tags = el.get("tags", {})
            polys = [p for p in _element_polygons(el) if p.is_valid and not p.is_empty]
            if polys:
                seen[key] = {"landuse": tags.get("landuse"), "name": tags.get("name") or "",
                             "geom": unary_union(polys)}
    return list(seen.values())


# OSM protection titles that are about nature, not built heritage (Humedal Urbano, Santuario de la Naturaleza, ...)
NATURE_TITLE = re.compile(r"humedal|naturaleza|biodiversidad|ecol[oó]gic|protected_site", re.I)


def load_heritage() -> list[dict]:
    """[{name, title, geom}] of the area's heritage polygons in OSM:
    ways and relations tagged heritage, heritage:operator, protection_title or historic, minus the nature reserves.
    `title` is the protection_title, else the heritage / historic value. Sparse: a few dozen (Zonas Tipicas that OSM
    has: two parks; the rest are single protected buildings)."""
    seen: dict[tuple, dict] = {}
    for f in _files("zl_heritage"):
        for el in json.loads(f.read_text(encoding="utf-8"))["elements"]:
            key = (el["type"], el["id"])
            t = el.get("tags", {})
            title = t.get("protection_title") or t.get("heritage") or t.get("historic") or t.get("heritage:operator") or ""
            if key in seen or NATURE_TITLE.search(title) or t.get("boundary") == "protected_area" and not (
                    t.get("heritage") or t.get("historic")):
                continue
            polys = [p for p in _element_polygons(el) if p.is_valid and not p.is_empty]
            if polys:
                seen[key] = {"name": t.get("name") or "", "title": title, "geom": unary_union(polys)}
    return list(seen.values())


def load_places() -> list[dict]:
    """[{place, name, x, y}] (lon, lat): neighbourhood, suburb and quarter names of the area."""
    out, seen = [], set()
    for f in _files("zl_places"):
        for el in json.loads(f.read_text(encoding="utf-8"))["elements"]:
            key = (el["type"], el["id"])
            c = el if el["type"] == "node" else el.get("center")
            name = (el.get("tags") or {}).get("name")
            if key in seen or not c or not name:
                continue
            seen.add(key)
            out.append({"place": el["tags"].get("place"), "name": name, "x": c["lon"], "y": c["lat"]})
    return out


ESTATE_NAME = re.compile(r"^(villa|poblaci[oó]n|pob\.|conjunto|condominio|loteo|parcelaci[oó]n|cit[eé]|barrio)\b", re.I)


def is_estate_name(name: str) -> bool:
    """A name that marks a planned estate (Villa X, Poblacion X, Conjunto Habitacional X, ...), not 'Barrio' alone:
    Barrio names are old neighbourhoods and are handled apart (`is_barrio_name`)."""
    return bool(ESTATE_NAME.match(name.strip())) and not is_barrio_name(name)


def is_barrio_name(name: str) -> bool:
    return bool(re.match(r"^barrio\b", name.strip(), re.I))


if __name__ == "__main__":
    print("land use strips fetched:", fetch(sys.argv[2:] if sys.argv[1:2] == ["--only"] else None))
    print("land use polygons:", len(load_landuse()), "places:", len(load_places()))
