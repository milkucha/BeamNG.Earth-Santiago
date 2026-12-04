"""Wikidata items with coordinates in the area's bounding box and a height, floor count or inception date (CC0).

    python pipeline/wikidata_buildings.py            # fetch -> data/open_sources/wikidata/items.json
    python pipeline/wikidata_buildings.py --bbox W S E N

Any city: pass --bbox (lon/lat). Default is the bounding box of packs/scl/area.json. Items are not limited to
"building" classes here (the join step decides), only to having a coordinate and at least one of P2048 height,
P1101 floors above ground, P571 inception.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, USER_AGENT  # noqa: E402

OUT = DATA / "open_sources" / "wikidata"
ENDPOINT = "https://query.wikidata.org/sparql"

QUERY = """
SELECT ?item ?itemLabel ?coord ?height ?floors ?inception ?class ?classLabel ?comunaLabel WHERE {{
  SERVICE wikibase:box {{
    ?item wdt:P625 ?coord .
    bd:serviceParam wikibase:cornerSouthWest "Point({w} {s})"^^geo:wktLiteral .
    bd:serviceParam wikibase:cornerNorthEast "Point({e} {n})"^^geo:wktLiteral .
  }}
  OPTIONAL {{ ?item wdt:P2048 ?height . }}
  OPTIONAL {{ ?item wdt:P1101 ?floors . }}
  OPTIONAL {{ ?item wdt:P571 ?inception . }}
  OPTIONAL {{ ?item wdt:P31 ?class . }}
  OPTIONAL {{ ?item wdt:P131 ?comuna . }}
  FILTER(BOUND(?height) || BOUND(?floors) || BOUND(?inception))
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "es,en". }}
}}
"""


def fetch(w: float, s: float, e: float, n: float) -> list[dict]:
    q = QUERY.format(w=w, s=s, e=e, n=n)
    r = requests.get(ENDPOINT, params={"query": q, "format": "json"},
                     headers={"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"}, timeout=180)
    r.raise_for_status()
    return r.json()["results"]["bindings"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bbox", nargs=4, type=float)
    a = ap.parse_args()
    if a.bbox:
        w, s, e, n = a.bbox
    else:
        from shapely.geometry import shape
        d = json.loads((Path(__file__).resolve().parents[1] / "packs/scl/area.json").read_text(encoding="utf-8"))
        w, s, e, n = shape(d["features"][0]["geometry"]).bounds
    rows = fetch(w, s, e, n)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "items.json").write_text(json.dumps(rows), encoding="utf-8")
    print(len(rows), "rows ->", OUT / "items.json")


if __name__ == "__main__":
    main()
