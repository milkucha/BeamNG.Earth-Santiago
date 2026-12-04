"""Named neighbourhoods from the Spanish Wikipedia list, with article intro, coordinates and era cues, and the share of
the footprints they cover. Wikipedia text is CC BY-SA: it is read here as knowledge to write rules from, never copied
into the project; the output stays in data/open_sources/wikipedia (gitignored).

    python pipeline/wikipedia_barrios.py fetch    # list page -> articles -> data/open_sources/wikipedia/barrios.json
    python pipeline/wikipedia_barrios.py cover    # footprint share inside a RADIUS_M disc around each article's point

Other cities: change PAGE and COMUNAS (the list page's headings).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, USER_AGENT  # noqa: E402

API = "https://es.wikipedia.org/w/api.php"
PAGE = "Anexo:Barrios de Santiago de Chile"
COMUNAS = ["Santiago Centro", "Recoleta", "Quinta Normal", "Lo Prado", "Estación Central", "Providencia", "Ñuñoa",
           "Las Condes", "La Florida", "La Reina", "Macul", "Peñalolén", "Vitacura", "Puente Alto"]
OUT = DATA / "open_sources" / "wikipedia"
RADIUS_M = {"barrio": 350.0, "población": 250.0, "villa": 200.0}
ERA = re.compile(r"\b(1[5-9]\d\d|20[0-2]\d)\b|siglo (XVI|XVII|XVIII|XIX|XX)|década de (19\d0|\d0)", re.I)
CHAR = re.compile(r"art d[eé]co|neocl[aá]sic|moderno|racional|residencial|obrer|conventillo|cit[eé]|quinta|"
                  r"edificios? de (altura|oficinas)|torres?|remodelaci[oó]n|cooperativa|casas? (pareadas|continuas|quinta)|"
                  r"vivienda social|poblaci[oó]n|patrimonial|zona t[ií]pica|monumento", re.I)


def api(**p):
    import time
    for wait in (2, 10, 30, 60, 0):
        r = requests.get(API, params={"format": "json", "formatversion": 2, **p}, headers={"User-Agent": USER_AGENT}, timeout=60)
        if r.status_code != 429 or not wait:
            break
        time.sleep(wait)
    r.raise_for_status()
    time.sleep(1)
    return r.json()


def list_links() -> list[tuple[str, str]]:
    text = api(action="parse", page=PAGE, prop="wikitext")["parse"]["wikitext"]
    comuna, out = None, []
    for line in text.splitlines():
        m = re.match(r"^=+\s*([^=<]+?)\s*(?:<ref.*)?=+\s*$", line)
        if m:
            comuna = m.group(1).strip() if m.group(1).strip() in COMUNAS else None
            continue
        if comuna:
            for t in re.findall(r"\[\[([^\]|#]+)", line):
                out.append((comuna, t.strip()))
    return out


def fetch() -> None:
    links = list_links()
    titles = sorted({t for _, t in links if not t.startswith(("Archivo", "File"))})
    info: dict[str, dict] = {}
    for i in range(0, len(titles), 20):
        chunk = titles[i:i + 20]
        d = api(action="query", titles="|".join(chunk), prop="extracts|coordinates", exintro=1, explaintext=1,
                exlimit=20, colimit=20, redirects=1)["query"]
        redirect = {r["from"]: r["to"] for r in d.get("redirects", [])}
        for p in d["pages"]:
            if p.get("missing"):
                continue
            info[p["title"]] = {"extract": p.get("extract", ""), "coord": (p.get("coordinates") or [{}])[0]}
        for k, v in redirect.items():
            if v in info:
                info[k] = info[v]
    rows = []
    for comuna, t in links:
        d = info.get(t)
        if not d:
            continue
        ex = d["extract"]
        rows.append({"comuna": comuna, "title": t, "lat": d["coord"].get("lat"), "lon": d["coord"].get("lon"),
                     "extract": ex, "years": sorted({m.group(0) for m in ERA.finditer(ex)})[:12],
                     "cues": sorted({m.group(0).lower() for m in CHAR.finditer(ex)})})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "barrios.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(links), "links,", len(rows), "with an article;", sum(1 for r in rows if r["lat"]), "with coordinates;",
          sum(1 for r in rows if r["years"] or r["cues"]), "with an era or character cue")


def kind(title: str) -> str:
    t = title.lower()
    return "población" if "poblaci" in t else "villa" if t.startswith("villa") else "barrio"


def cover() -> None:
    import duckdb
    from pyproj import Transformer
    from shapely.geometry import Point
    from shapely.ops import unary_union
    from shapely.prepared import prep
    rows = [r for r in json.loads((OUT / "barrios.json").read_text(encoding="utf-8")) if r["lat"] and (r["years"] or r["cues"])]
    tr = Transformer.from_crs(4326, 32719, always_xy=True)
    discs = [Point(*tr.transform(r["lon"], r["lat"])).buffer(RADIUS_M[kind(r["title"])]) for r in rows]
    u = prep(unary_union(discs))
    con = duckdb.connect()
    pts = con.execute(f"select comuna, lon, lat from '{DATA / 'area' / 'buildings' / 'buildings.parquet'}'").fetchall()
    tot, hit, per = len(pts), 0, {}
    for c, lon, lat in pts:
        x, y = tr.transform(lon, lat)
        h = u.contains(Point(x, y))
        hit += h
        a = per.setdefault(c, [0, 0])
        a[0] += 1
        a[1] += h
    print(len(rows), "articles with coordinates and a cue; footprints inside their discs:", hit, "of", tot, f"({hit / tot:.1%})")
    for c, (n, h) in sorted(per.items(), key=lambda kv: -kv[1][0]):
        print(f"  {c}: {h / n:.0%} of {n}")


if __name__ == "__main__":
    {"fetch": fetch, "cover": cover}[sys.argv[1]]()
