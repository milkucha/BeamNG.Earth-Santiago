"""Add a landmark-only patch to the area: an OSM polygon (an airport, a stadium, a campus) inside which only landmark
models are drawn (docs/decisions/025-airport-landmark-area.md). Writes one feature into packs/scl/area_landmark_only.json
and prints the YAML line for packs/scl/area.yaml. Needs the network once (Overpass, ODbL), or --json with a saved
`out geom` answer.

    .venv\\Scripts\\python.exe tools\\landmark_area.py --id scel --relation 18591029
    .venv\\Scripts\\python.exe tools\\landmark_area.py --id scel --way 123456 [--json saved.json] [--simplify 2]

The polygon is the relation's outer ring with its inner rings as holes, simplified by --simplify metres (default 2).
"""
import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

from shapely.geometry import LineString, Polygon, mapping
from shapely.ops import polygonize, unary_union

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "packs" / "scl" / "area_landmark_only.json"


def overpass(query: str) -> dict:
    for wait in (0, 20, 40, 80):
        time.sleep(wait)
        r = subprocess.run(["curl", "-s", "-m", "120", "-A", "santiago-landmark-area/0.1", "--data-urlencode",
                            f"data={query}", "https://overpass-api.de/api/interpreter"], capture_output=True, text=True)
        if r.stdout.lstrip().startswith("{"):
            return json.loads(r.stdout)
    raise SystemExit("Overpass did not answer; retry later")


def polygon(el: dict, simplify_m: float) -> Polygon:
    if el["type"] == "way":
        lines = {"outer": [LineString([(p["lon"], p["lat"]) for p in el["geometry"]])], "inner": []}
    else:
        lines = {"outer": [], "inner": []}
        for m in el["members"]:
            if m["type"] == "way" and m["role"] in lines:
                lines[m["role"]].append(LineString([(p["lon"], p["lat"]) for p in m["geometry"]]))
    outer = list(polygonize(unary_union(lines["outer"])))
    if not outer:
        raise SystemExit("the outer ways do not close into a ring")
    g = max(outer, key=lambda p: p.area)
    holes = list(polygonize(unary_union(lines["inner"]))) if lines["inner"] else []
    g = Polygon(g.exterior, [h.exterior for h in holes if g.contains(h)])
    return g.simplify(simplify_m / 111320.0, preserve_topology=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True, help="the patch's key (the landmark files that belong to it name it)")
    ap.add_argument("--relation", type=int)
    ap.add_argument("--way", type=int)
    ap.add_argument("--json", help="a saved Overpass `out geom` answer instead of asking")
    ap.add_argument("--simplify", type=float, default=2.0)
    a = ap.parse_args()
    kind, oid = ("rel", a.relation) if a.relation else ("way", a.way)
    data = json.loads(Path(a.json).read_text(encoding="utf-8")) if a.json else overpass(
        f"[out:json][timeout:90];{kind}({oid});out geom;")
    el = data["elements"][0]
    g = polygon(el, a.simplify)
    feat = {"type": "Feature", "properties": {"id": a.id, "name": el.get("tags", {}).get("name", a.id),
                                              "osm": f"{'relation' if kind == 'rel' else 'way'}/{oid}"},
            "geometry": mapping(g)}
    feat["geometry"]["coordinates"] = json.loads(json.dumps(feat["geometry"]["coordinates"]))
    doc = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"type": "FeatureCollection", "features": []}
    doc["features"] = [f for f in doc["features"] if f["properties"]["id"] != a.id] + [feat]
    OUT.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    km2 = g.area * 111320.0 * 111320.0 * math.cos(math.radians(g.centroid.y)) / 1e6
    print(f"{OUT}: {a.id} {len(g.exterior.coords)} vertices, {km2:.1f} km2 (OSM {feat['properties']['osm']}, ODbL)")
    print(f"area.yaml:  landmark_only: [{{id: {a.id}, name: \"{feat['properties']['name']}\"}}]")


if __name__ == "__main__":
    sys.exit(main())
