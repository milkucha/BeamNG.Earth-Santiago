"""OSM parks, gardens and recreation grounds (assets/space/parks.json, written by pipeline/parks.py).

Each park is a polygon (lon/lat, holes kept) with `cover`: the share of its ground the footprints take. `at` gives the
park holding a point, so the classifier can leave a park's kiosks and toilets to the stock generator and the space
adapter can find parks that are short of trees.
"""
import json
from functools import lru_cache

import shapely
from shapely.geometry import Polygon

from urbiq.atlas import ASSETS


@lru_cache(maxsize=1)
def parks() -> list[dict]:
    """[{id, kind, name, area_m2, cover, poly}]: `poly` the shapely polygon (prepared)."""
    p = ASSETS / "space" / "parks.json"
    if not p.exists():
        return []
    rows = json.loads(p.read_text(encoding="utf-8"))["parks"]
    for r in rows:
        rings = r.pop("rings")
        r["poly"] = Polygon(rings[0], rings[1:])
        shapely.prepare(r["poly"])
    return rows


def dry(max_green: float, min_m2: float) -> list[list]:
    """The rings (lon/lat, outer first) of the parks (kind park) whose lawn pixels are green for less than max_green
    of their area, at least min_m2 big and not housing: they would turn to bare dirt in game (assets/space/parks.yaml)."""
    from urbiq import classify
    cover = classify.rules()["park"]["max_cover"]
    return [[list(q.coords) for q in (r["poly"].exterior, *r["poly"].interiors)]
            for r in parks() if r["kind"] == "park" and r["green"] is not None and r["green"] < max_green
            and r["area_m2"] >= min_m2 and r["cover"] <= cover]


@lru_cache(maxsize=1)
def _tree() -> shapely.STRtree:
    return shapely.STRtree([r["poly"] for r in parks()])


def at(lat: float, lon: float, max_cover: float = 1.0) -> dict | None:
    """The park (the least built-up of those holding the point) with `cover` at most max_cover, or None."""
    hit = [parks()[i] for i in _tree().query(shapely.Point(lon, lat), predicate="within")]
    hit = [r for r in hit if r["cover"] <= max_cover]
    return min(hit, key=lambda r: (r["cover"], r["id"])) if hit else None
