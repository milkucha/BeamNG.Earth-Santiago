"""Public-space scoping data for the whole area: Overpass answers for the area's bounding box (strips of STEP degrees of
longitude, cached under data/public_space/raw/ as <name>_area<lon>_<hash>.json) and data/public_space/spaces.geojson
widened from the corridor to the area.

The corridor's spaces.geojson (made by data/public_space/build_spaces.py: OSM plus Overture land use and points, the
Alameda median flags, the emblems) is kept as it is, backed up once as spaces_corridor.geojson. Features of the new
raw files that it lacks are added from OSM alone (kind_of below, as build_spaces has it); Overture's land use and
infrastructure outside the corridor are not read. Trees, paths and street furniture are read from raw/ by
pipeline/space_data.py, not from spaces.geojson.

    .venv\\Scripts\\python.exe -m pipeline.space_scope fetch     (about 80 Overpass requests, 10 s apart)
    .venv\\Scripts\\python.exe -m pipeline.space_scope build
"""
from __future__ import annotations

import glob
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import requests
import shapely
from shapely.geometry import LineString, Point, Polygon, mapping
from shapely.ops import linemerge, polygonize, unary_union

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))          # (the pipeline steps import each other by bare name)
import area as the_area                                   # noqa: E402
from geo import lonlat_to_xy                              # noqa: E402

MAIN = next(p for p in HERE.parents if (p / "data" / "public_space" / "spaces.geojson").exists())
PS = MAIN / "data" / "public_space"
RAW = PS / "raw"
UA = "santiago-corridor-pipeline/0.1"
EP = ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter")
STEP = 0.02
TAGS = ("surface", "leisure", "landuse", "place", "highway", "area", "historic", "memorial", "tourism", "artwork_type",
        "wikidata", "start_date", "heritage", "access", "operator", "species", "genus", "description", "width")

QUERIES = {      # as data/public_space/fetch_osm.py, with {P} the strip's bbox
    "areas": '''nwr["leisure"~"^(park|garden|playground|recreation_ground|common|bandstand|dog_park|pitch)$"]{P};
nwr["place"="square"]{P};
nwr["landuse"~"^(grass|recreation_ground|village_green|flowerbed|greenery)$"]{P};
nwr["natural"~"^(grassland|wood)$"]{P};
nwr["amenity"="marketplace"]["name"]{P};''',
    "pedestrian": '''nwr["highway"="pedestrian"]{P};
way["highway"="footway"]["area"="yes"]{P};
way["highway"="living_street"]["name"]{P};
way["area:highway"~"pedestrian|footway"]{P};''',
    "monuments": '''nwr["amenity"="fountain"]{P};
nwr["man_made"="fountain"]{P};
nwr["tourism"="artwork"]{P};
nwr["historic"~"^(monument|memorial|yes|fountain|statue)$"]{P};
nwr["memorial"]{P};
nwr["amenity"="bandstand"]{P};
nwr["leisure"="bandstand"]{P};''',
    "trees": '''way["natural"="tree_row"]{P};
node["natural"="tree"]{P};''',
    "paths_furniture": '''way["highway"~"^(footway|path|steps|cycleway)$"]["area"!="yes"]{P};
node["amenity"~"^(bench|drinking_water|toilets)$"]{P};
node["leisure"~"^(picnic_table)$"]{P};
node["highway"="street_lamp"]{P};
way["barrier"~"^(fence|wall|hedge)$"]["name"!~"."]["access"!~"."]{P};''',
}


def post(q: str, label: str) -> dict:
    delay = 30.0
    for ep in EP:
        for _ in range(5):
            try:
                r = requests.post(ep, data={"data": q}, headers={"User-Agent": UA}, timeout=400)
            except requests.RequestException as e:
                print(label, "error", e, file=sys.stderr)
                time.sleep(delay)
                delay = min(delay * 2, 240)
                continue
            if r.status_code == 200:
                d = r.json()
                if "remark" in d and not d.get("elements"):
                    print(label, "remark", d["remark"], file=sys.stderr)
                else:
                    return d
            else:
                print(label, "HTTP", r.status_code, file=sys.stderr)
            time.sleep(delay)
            delay = min(delay * 2, 240)
    raise SystemExit(f"{label} failed")


def fetch() -> None:
    minx, miny, maxx, maxy = the_area.bounds()
    x = minx
    while x < maxx:
        x2 = min(x + STEP, maxx)
        box = f"({miny:.5f},{x:.5f},{maxy:.5f},{x2:.5f})"
        for name, body in QUERIES.items():
            q = "[out:json][timeout:300];\n(\n" + body.replace("{P}", box) + "\n);\nout tags center geom;"
            path = RAW / f"{name}_area{x:.3f}_{hashlib.sha1(q.encode()).hexdigest()[:8]}.json"
            if path.exists():
                continue
            d = post(q, f"{name} {x:.3f}")
            path.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            print(path.name, len(d["elements"]), "elements", flush=True)
            time.sleep(10)
        x = x2


# --- the kinds, as data/public_space/build_spaces.py has them ---------------------------------------------------------
def geom_of(e):
    t = e["type"]
    if t == "node":
        return Point(e["lon"], e["lat"])
    if t == "way":
        pts = [(n["lon"], n["lat"]) for n in e.get("geometry", [])]
        if len(pts) < 2:
            return None
        closed = pts[0] == pts[-1] and len(pts) >= 4
        tags = e.get("tags", {})
        area_like = closed and (tags.get("area") == "yes" or not any(k in tags for k in ("highway", "barrier", "natural"))
                                or tags.get("natural") in ("wood", "grassland") or tags.get("highway") in ("pedestrian", "footway") and tags.get("area") == "yes")
        if closed and tags.get("highway") and tags.get("area") != "yes":
            area_like = False
        if closed and tags.get("natural") == "tree_row":
            area_like = False
        return Polygon(pts) if area_like else LineString(pts)
    if t == "relation":
        outers, inners = [], []
        for mem in e.get("members", []):
            pts = [(n["lon"], n["lat"]) for n in mem.get("geometry", []) or []]
            if len(pts) >= 2:
                (inners if mem.get("role") == "inner" else outers).append(LineString(pts))
        if not outers:
            return None
        o = unary_union(list(polygonize(linemerge(outers))))
        if o.is_empty:
            return None
        if inners:
            o = o.difference(unary_union(list(polygonize(linemerge(inners)))))
        return o
    return None


def kind_of(tags):
    g = tags.get
    if g("highway") == "pedestrian":
        return "pedestrian_area" if g("area") == "yes" else "pedestrian_street"
    if g("highway") == "footway" and g("area") == "yes":
        return "pedestrian_area"
    if g("place") == "square":
        return "square"
    if g("leisure") in ("park", "dog_park", "common"):
        return "park"
    if g("leisure") == "garden":
        return "garden"
    if g("landuse") in ("grass", "village_green", "greenery"):
        return "grass"
    if g("landuse") == "flowerbed":
        return "flowerbed"
    if g("landuse") == "recreation_ground" or g("leisure") == "recreation_ground":
        return "recreation_ground"
    if g("leisure") == "playground":
        return "playground"
    if g("amenity") == "fountain" or g("man_made") == "fountain" or g("historic") == "fountain":
        return "fountain"
    if g("amenity") == "bandstand" or g("leisure") == "bandstand":
        return "bandstand"
    if g("tourism") == "artwork":
        return "artwork"
    if g("historic") in ("monument", "memorial", "statue") or g("memorial"):
        return "monument"
    return None         # (trees, paths, benches, lamps and woods: space_data reads them from raw/)


def build() -> None:
    area = the_area.load_area_wgs()
    old = PS / "spaces.geojson"
    keep = PS / "spaces_corridor.geojson"
    if not keep.exists():
        keep.write_bytes(old.read_bytes())
    doc = json.loads(keep.read_text(encoding="utf-8"))
    have = {f["properties"]["id"] for f in doc["features"]}
    els = {}
    for p in sorted(glob.glob(str(RAW / "*_area*.json"))):
        for e in json.loads(Path(p).read_text(encoding="utf-8")).get("elements", []):
            els[(e["type"], e["id"])] = e
    shapely.prepare(area)
    added = 0
    for (t, i), e in sorted(els.items()):
        key = f"{t[0]}{i}"
        k = kind_of(e.get("tags", {}))
        if k is None or key in have:
            continue
        g = geom_of(e)
        if g is None or g.is_empty:
            continue
        if not g.is_valid:
            g = shapely.make_valid(g)
        if not area.intersects(g):
            continue
        tags = e.get("tags", {})
        p = dict(id=key, kind=k, name=tags.get("name", ""), in_corridor=False, source="osm-overpass-2026-11-29",
                 tags={a: b for a, b in tags.items() if a in TAGS})
        gm = shapely.transform(g, lambda a: np.column_stack(lonlat_to_xy(a[:, 0], a[:, 1])))
        if gm.geom_type in ("Polygon", "MultiPolygon"):
            p["area_m2"] = round(gm.area)
        elif gm.geom_type in ("LineString", "MultiLineString"):
            p["length_m"] = round(gm.length)
        doc["features"].append(dict(type="Feature", properties=p, geometry=mapping(g)))
        added += 1
    old.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    print(len(els), "OSM elements,", added, "spaces added,", len(doc["features"]), "in all")


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
