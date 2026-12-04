"""Supermarkets of the 14 comunas -> Liber / Jambo (packs/scl/supermarkets.json).

    .venv\\Scripts\\python.exe pipeline\\supermarkets.py fetch    # comunas, OSM + Overture places, Overture footprints
    .venv\\Scripts\\python.exe pipeline\\supermarkets.py build    # match, size rule -> packs/scl/supermarkets.json (+ report)
    .venv\\Scripts\\python.exe pipeline\\supermarkets.py signs    # rename the Lider / Jumbo shop signs of signs.json

Sources: OpenStreetMap `shop=supermarket` (ODbL) and Overture places of grocery / supermarket categories (CDLA
Permissive 2.0); footprints from Overture buildings (ODbL). The output is a derived database under the same licence.

Output {"stores": [{"lat", "lon", "brand", "format", "chain", "area", "comuna"}]}: (lat, lon) is the footprint's centre as
the server computes it (mean of the outer ring's vertices); brand is "liber" or "jambo" (the invented
names; see urbiq/supermarkets.py), format "express" (a shopfront in a mixed building), "box" (Liber's mid box) or "big"
(Jambo's big box); chain is the real chain, kept only for the report and for the shop sign (never drawn on a Liber or
Jambo).
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import common                                                          # noqa: E402

# a git worktree has no data/: the gitignored data lives in the main checkout above .claude/worktrees/
if not (common.DATA / "corridor").exists():
    _main = next(p for p in common.ROOT.parents if (p / "data" / "corridor").exists())
    common.DATA, common.RAW, common.ROOT_MAIN = _main / "data", _main / "data" / "raw", _main
from common import DATA, RAW, ROOT, ensure, overpass, write_json     # noqa: E402

OUT = ROOT / "packs" / "scl" / "supermarkets.json"
SIGNS = ROOT / "packs" / "scl" / "signs" / "signs.json"
RAW_DIR = RAW / "supermarkets"
COMUNAS = ["Santiago", "Recoleta", "Lo Prado", "Estación Central", "Providencia", "Las Condes", "Quinta Normal",
           "Ñuñoa", "La Florida", "La Reina", "Macul", "Peñalolén", "Vitacura", "Puente Alto"]
SEARCH_BBOX = (-33.75, -70.85, -33.30, -70.40)         # s, w, n, e: wide enough for all 14, cut to them later
MIN_CONFIDENCE = 0.5

# --- the size rule (m2 of footprint) --------------------------------------------------------------------------------
# From the data (see `build` report): the 14 comunas' chain stores split into a cluster of corner / mid stores and a
# cluster of big boxes with a gap between; BIG_MIN sits in that gap. Below EXPRESS_MAX a shop is a ground-floor
# shopfront of a mixed building rather than a building of its own. Above MALL_MIN the footprint is a mall or a
# whole block: the store is one tenant, the stock generator keeps the building.
EXPRESS_MAX = 900.0
BIG_MIN = 4000.0
MALL_MIN = 25000.0

# real chain -> (regex on the place name or brand, default format hint); first match wins
CHAINS = (
    ("lider", re.compile(r"^(hiper |super |supermercado |express de |hipermercado )?l[ií]der\b(?! en| de| y)|"
                         r"^lider( |$)|lider express", re.I)),
    ("jumbo", re.compile(r"^(supermercado |hipermercado )?jumbo\b", re.I)),
    ("unimarc", re.compile(r"^(supermercado )?unimarc\b", re.I)),
    ("santa isabel", re.compile(r"^(supermercado )?santa isabel\b(?! (con|\d))", re.I)),
    ("tottus", re.compile(r"\btottus\b", re.I)),
    ("acuenta", re.compile(r"\ba ?cuenta\b", re.I)),
    ("mayorista 10", re.compile(r"mayorista 10|supermercado diez|super 10", re.I)),
    ("alvi", re.compile(r"^(supermercado )?alvi\b", re.I)),
    ("ok market", re.compile(r"^ok ?market", re.I)),
    ("montserrat", re.compile(r"^supermercados? montserrat", re.I)),
    ("erbi", re.compile(r"^supermercados? erbi", re.I)),
    ("other", re.compile(r"^(supermercado|supermercados|hipermercado|hiper) ", re.I)),
)
_NOT = re.compile(r"estacionamiento|recepci|sindicato|zumba|gym|gimnasio|restaurant|sabores|rinc[oó]n|multiservice|"
                  r"tabaquer|metro |ropa|neum|sill[oó]n|natural si|coreano|asia|paisas|libr|mascota|farmacia", re.I)
_CAT_OK = re.compile(r"grocery|supermarket|hypermarket|superstore|convenience|warehouse_club|shopping|department", re.I)


def chain_of(name: str, cat: str = "") -> str | None:
    if _NOT.search(name or "") or (cat and not _CAT_OK.search(cat) and not cat.startswith("osm:")):
        return None
    for key, rx in CHAINS:
        if rx.search(name or ""):
            return key
    return None


# --- fetch ---------------------------------------------------------------------------------------------------------

def fetch_comunas() -> dict[str, object]:
    """{comuna: shapely polygon (lon/lat)} from the OSM admin_level 8 relations."""
    from shapely.geometry import LineString, MultiPolygon
    from shapely.ops import linemerge, polygonize, unary_union
    s, w, n, e = SEARCH_BBOX
    names = "|".join(COMUNAS)
    q = f'[out:json][timeout:300];rel["boundary"="administrative"]["admin_level"="8"]["name"~"^({names})$"]({s},{w},{n},{e});out geom;'
    out = {}
    for el in overpass(q, "sm_comunas")["elements"]:
        lines = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in el["members"]
                 if m["type"] == "way" and m.get("role") in ("outer", "") and len(m.get("geometry", ())) > 1]
        polys = list(polygonize(linemerge(lines)))
        if polys:
            out[el["tags"]["name"]] = unary_union(polys)
    missing = set(COMUNAS) - set(out)
    if missing:
        raise RuntimeError(f"comunas not found: {missing}")
    return out


def fetch_osm(bounds, step=0.08) -> list[dict]:
    s, w, n, e = bounds
    out, x = [], w
    brand = "|".join(["L[ií]der", "Jumbo", "Unimarc", "Santa Isabel", "Tottus", "aCuenta", "Mayorista 10", "OK Market"])
    while x < e:
        x2 = min(x + step, e)
        box = f"({s},{x:.5f},{n},{x2:.5f})"
        body = (f'nwr["shop"~"^(supermarket|wholesale)$"]{box};'
                f'nwr["shop"="convenience"]["name"~"{brand}",i]{box};nwr["shop"="supermarket"]["brand"]{box};')
        for el in overpass(f"[out:json][timeout:300];({body});out center tags;", f"sm_osm_{x:.3f}")["elements"]:
            c = el if el["type"] == "node" else el.get("center")
            t = el.get("tags", {})
            nm = t.get("name") or t.get("brand") or ""
            if c and nm:
                out.append({"name": nm, "lat": c["lat"], "lon": c["lon"], "src": "osm", "cat": "osm:" + t.get("shop", ""),
                            "conf": 1.0})
        x = x2
    return out


def fetch_overture_places(bounds) -> list[dict]:
    import duckdb
    s, w, n, e = bounds
    cache = ensure(RAW_DIR / "places.json")
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    import gzip
    with gzip.open(getattr(common, "ROOT_MAIN", ROOT) / "upstream" / "server" / "overture_stac_2026-10-21.0.json.gz", "rt",
                   encoding="utf-8") as f:
        idx = json.load(f)
    urls = [srcs[0] for _n, bb, srcs, _s in idx["collections"]["places/place"]["files"]
            if bb[0] <= e and bb[2] >= w and bb[1] <= n and bb[3] >= s]
    con = duckdb.connect()
    con.execute("SET threads=2; SET memory_limit='2GB'")
    con.execute("INSTALL httpfs; LOAD httpfs")
    files = ", ".join(f"'{u}'" for u in urls)
    rows = con.execute(f"""
        SELECT names."primary", bbox.ymin, bbox.xmin, taxonomy."primary", confidence
        FROM read_parquet([{files}])
        WHERE bbox.xmin BETWEEN {w} AND {e} AND bbox.ymin BETWEEN {s} AND {n} AND names."primary" IS NOT NULL
          AND coalesce(operating_status, 'open') <> 'closed'
          AND taxonomy."primary" SIMILAR TO '.*(grocery|supermarket|hypermarket|superstore|convenience|warehouse_club|shopping|department_store).*'
    """).fetchall()
    con.close()
    out = [{"name": r[0], "lat": r[1], "lon": r[2], "src": "overture", "cat": r[3] or "", "conf": float(r[4] or 0)}
           for r in rows if (r[4] or 0) >= MIN_CONFIDENCE]
    cache.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def fetch_footprints(pois: list[dict]) -> list[dict]:
    """Overture building footprints within 40 m of each POI: [{"id", "ring": [[lon, lat]...]}] (cached)."""
    import duckdb
    import gzip
    import shapely
    cache = ensure(RAW_DIR / "footprints.json")
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    with gzip.open(getattr(common, "ROOT_MAIN", ROOT) / "upstream" / "server" / "overture_stac_2026-10-21.0.json.gz", "rt",
                   encoding="utf-8") as f:
        idx = json.load(f)
    d = 0.0004
    boxes = " OR ".join(f"(bbox.xmin <= {p['lon'] + d:.6f} AND bbox.xmax >= {p['lon'] - d:.6f} AND "
                        f"bbox.ymin <= {p['lat'] + d:.6f} AND bbox.ymax >= {p['lat'] - d:.6f})" for p in pois)
    xs, ys = [p["lon"] for p in pois], [p["lat"] for p in pois]
    urls = [srcs[0] for _n, bb, srcs, _s in idx["collections"]["buildings/building"]["files"]
            if bb[0] <= max(xs) and bb[2] >= min(xs) and bb[1] <= max(ys) and bb[3] >= min(ys)]
    print(f"Overture buildings: {len(urls)} file(s), {len(pois)} places")
    con = duckdb.connect()
    con.execute("SET threads=2; SET memory_limit='3GB'")
    con.execute("INSTALL httpfs; LOAD httpfs")
    files = ", ".join(f"'{u}'" for u in urls)
    rows = con.execute(f"SELECT id, ST_AsWKB(geometry), num_floors FROM read_parquet([{files}]) WHERE {boxes}").fetchall()
    con.close()
    out = []
    for i, wkb, fl in rows:
        g = shapely.from_wkb(bytes(wkb))
        poly = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
        out.append({"id": i, "ring": [[x, y] for x, y in list(poly.exterior.coords)[:-1]], "floors": fl})
    cache.write_text(json.dumps(out), encoding="utf-8")
    return out


def candidates(comunas) -> list[dict]:
    """The supermarket places inside the comunas, deduplicated (the same chain within 60 m is one store)."""
    from shapely.geometry import Point
    b = SEARCH_BBOX
    pois = fetch_osm(b) + fetch_overture_places(b)
    out = []
    for p in sorted(pois, key=lambda p: (p["src"] != "osm", -p["conf"], p["name"])):
        ch = chain_of(p["name"], p["cat"])
        if not ch:
            continue
        pt = Point(p["lon"], p["lat"])
        cm = next((n for n, poly in comunas.items() if poly.contains(pt)), None)
        if cm is None:
            continue
        if any(q["chain"] == ch and math.hypot((q["lat"] - p["lat"]) * 111320, (q["lon"] - p["lon"]) * 92800) < 60 for q in out):
            continue
        out.append(dict(p, chain=ch, comuna=cm))
    return out


def fetch() -> None:
    cm = fetch_comunas()
    c = candidates(cm)
    print(len(c), "candidate stores", Counter(p["chain"] for p in c))
    print("footprints:", len(fetch_footprints(c)))


# --- build ---------------------------------------------------------------------------------------------------------

def format_of(chain: str, name: str, area: float, floors: int | None) -> tuple[str, str] | None:
    """(brand, format) of a store whose footprint is `area` m2, or None: leave the building to the stock rules.
    Lider takes Liber (express for its Express shops and for any shop smaller than EXPRESS_MAX), Jumbo takes Jambo; every
    other chain takes Liber or Jambo by BIG_MIN."""
    if area >= MALL_MIN or area < 60:
        return None
    if chain == "jumbo":
        return ("jambo", "big") if area >= EXPRESS_MAX else None
    if area < EXPRESS_MAX:
        return "liber", "express"
    if chain == "lider":
        return ("liber", "express") if re.search(r"express", name, re.I) and area < 2500 else ("liber", "box")
    return ("jambo", "big") if area >= BIG_MIN else ("liber", "box")


def build() -> dict:
    import geo
    from shapely.geometry import Point, Polygon
    from shapely.strtree import STRtree
    cm = fetch_comunas()
    stores = candidates(cm)
    fps = fetch_footprints(stores)
    polys = []
    for f in fps:
        xs, ys = geo.lonlat_to_xy([p[0] for p in f["ring"]], [p[1] for p in f["ring"]])
        polys.append(Polygon(list(zip(xs, ys))))
    tree = STRtree(polys)
    best: dict[int, dict] = {}
    unmatched = Counter()
    for s in stores:
        x, y = geo.lonlat_to_xy(s["lon"], s["lat"])
        pt = Point(x, y)
        hit = [int(i) for i in tree.query(pt, predicate="within")]
        if not hit:
            near = sorted((polys[int(i)].distance(pt), int(i)) for i in tree.query(pt.buffer(25.0)))
            hit = [near[0][1]] if near and near[0][0] <= 25.0 else []
        if not hit:
            unmatched[s["chain"]] += 1
            continue
        i = max(hit, key=lambda k: polys[k].area)
        s["area"] = round(polys[i].area)
        s["bi"] = i
        # one store per building: a non-express shop outranks an express one, then the bigger chain order of CHAINS
        rank = (("express" in s["name"].lower()), [k for k, _ in CHAINS].index(s["chain"]))
        if i not in best or rank < best[i]["rank"]:
            best[i] = dict(s, rank=rank)
    recs = []
    for i, s in best.items():
        bf = format_of(s["chain"], s["name"], s["area"], fps[i].get("floors"))
        if not bf:
            continue
        ring = fps[i]["ring"]
        recs.append({"lat": round(sum(p[1] for p in ring) / len(ring), 7), "lon": round(sum(p[0] for p in ring) / len(ring), 7),
                     "brand": bf[0], "format": bf[1], "chain": s["chain"], "area": s["area"], "comuna": s["comuna"]})
    recs.sort(key=lambda r: (r["lat"], r["lon"]))
    ensure(OUT)
    OUT.write_text(json.dumps({"stores": recs}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    rep = {"stores": len(recs), "unmatched": dict(unmatched),
           "by_format": dict(Counter(f"{r['brand']}/{r['format']}" for r in recs)),
           "by_chain": dict(Counter(r["chain"] for r in recs)),
           "by_comuna": {c: dict(Counter(f"{r['brand']}/{r['format']}" for r in recs if r["comuna"] == c)) for c in COMUNAS}}
    write_json(DATA / "report" / "supermarkets.json", rep)
    (DATA / "report" / "supermarkets_areas.json").write_text(
        json.dumps(sorted((s["chain"], s["area"]) for s in best.values()), ensure_ascii=False), encoding="utf-8")
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return rep


# --- signs ---------------------------------------------------------------------------------------------------------

def own_name(name: str, cat: str = "") -> str | None:
    """The sign text of a Lider / Jumbo shop (Liber, Liber Express, Jambo), or None: another place."""
    ch = chain_of(name, cat)
    if ch not in ("lider", "jumbo"):
        return None
    return ("Jambo" if ch == "jumbo" else "Liber") + (" Express" if "express" in name.lower() else "")


def rename_signs() -> tuple[int, int]:
    """The shop signs of Lider and Jumbo stores read Liber / Jambo (the user's names); other chains keep theirs. A
    Liber box or a Jambo big box carries its wordmark in its own texture (packs/scl/code/bands/super.py), so its sign is
    dropped. Returns (renamed, dropped)."""
    sys.path.insert(0, str(ROOT))
    from urbiq import supermarkets
    d = json.loads(SIGNS.read_text(encoding="utf-8"))
    keep, renamed, dropped = [], 0, 0
    for r in d["signs"]:
        new = own_name(r["name"], r.get("cat", ""))
        if new:
            sm = supermarkets.at(r["lat"], r["lon"])
            if sm and sm["format"] in supermarkets.ARCHETYPE and sm["chain"] in ("lider", "jumbo"):
                dropped += 1
                continue
            renamed += r["name"] != new
            r["name"] = new
        keep.append(r)
    d["signs"] = keep
    SIGNS.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return renamed, dropped


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "signs": lambda: print("signs (renamed, dropped):", rename_signs())}[
        sys.argv[1] if len(sys.argv) > 1 else "build"]()
