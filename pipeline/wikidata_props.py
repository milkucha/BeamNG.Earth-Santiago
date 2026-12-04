"""Count Wikidata items in the area's bounding box that carry P186 (made from material) / P149 (architectural style).

    python pipeline/wikidata_props.py [W S E N]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import USER_AGENT  # noqa: E402
from wikidata_buildings import ENDPOINT  # noqa: E402

Q = """
SELECT ?item ?itemLabel ?mat ?matLabel ?style ?styleLabel WHERE {{
  SERVICE wikibase:box {{
    ?item wdt:P625 ?coord .
    bd:serviceParam wikibase:cornerSouthWest "Point({w} {s})"^^geo:wktLiteral .
    bd:serviceParam wikibase:cornerNorthEast "Point({e} {n})"^^geo:wktLiteral .
  }}
  OPTIONAL {{ ?item wdt:P186 ?mat . }}
  OPTIONAL {{ ?item wdt:P149 ?style . }}
  FILTER(BOUND(?mat) || BOUND(?style))
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "es,en". }}
}}
"""


def main() -> None:
    w, s, e, n = (float(v) for v in sys.argv[1:5]) if len(sys.argv) > 4 else (-70.740895, -33.6433849, -70.4277225, -33.3507691)
    r = requests.get(ENDPOINT, params={"query": Q.format(w=w, s=s, e=e, n=n), "format": "json"},
                     headers={"User-Agent": USER_AGENT}, timeout=180)
    r.raise_for_status()
    rows = r.json()["results"]["bindings"]
    items: dict = {}
    for b in rows:
        d = items.setdefault(b["item"]["value"], {"label": b.get("itemLabel", {}).get("value"), "mat": set(), "style": set()})
        if "matLabel" in b: d["mat"].add(b["matLabel"]["value"])
        if "styleLabel" in b: d["style"].add(b["styleLabel"]["value"])
    mat = {k: v for k, v in items.items() if v["mat"]}
    sty = {k: v for k, v in items.items() if v["style"]}
    print("items with P186:", len(mat), "| P149:", len(sty), "| either:", len(items))
    for name, sub in (("P186", mat), ("P149", sty)):
        for v in list(sub.values())[:4]:
            print(name, v["label"], sorted(v["mat"] or v["style"]))


if __name__ == "__main__":
    main()
