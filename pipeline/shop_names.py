"""Named shops and places for the shop signs: match them to a building and the facade edge facing their street.

    .venv\\Scripts\\python.exe pipeline\\shop_names.py fetch     # OSM (Overpass) + Overture places, cached under data/raw/
    .venv\\Scripts\\python.exe pipeline\\shop_names.py build     # match -> packs/scl/signs/signs.json

Sources: OpenStreetMap named shop / amenity / office features and Overture places (release 2026-10-21.0; OSM is ODbL, Overture places CDLA Permissive 2.0);
the output is a derived database under the same licence (the README of the pipeline says how to attribute it).

Output `packs/scl/signs/signs.json`: {"signs": [{"lat", "lon", "name", "cat", "dx", "dy", "nx", "ny", "w"}]} where
(lat, lon) is the building's centre as the server computes it (the mean of the outer ring's vertices),
(dx, dy) the middle of the facade edge in metres east / north of that centre, (nx, ny) the edge's outward normal,
w the edge's length. The runtime (urbiq/signs) finds the matching edge of the ring it is given, so no ring index is
stored (the server's ring is cleaned and may be cut differently).
"""
from __future__ import annotations

import json
import math
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import common                                                          # noqa: E402

# a git worktree has no data/: the gitignored data lives in the main checkout above .claude/worktrees/
if not (common.DATA / "corridor").exists():
    _main = next(p for p in common.ROOT.parents if (p / "data" / "corridor").exists())
    common.DATA, common.RAW, common.ROOT_MAIN = _main / "data", _main / "data" / "raw", _main
from common import DATA, RAW, ROOT, ensure, overpass, write_json     # noqa: E402

OUT = ROOT / "packs" / "scl" / "signs" / "signs.json"
RAW_PLACES = RAW / "overture" / "places_corridor_bbox.parquet"
MIN_CONFIDENCE = 0.5
OSM_FILTER = ('["name"]["shop"],["name"]["amenity"~"^(restaurant|cafe|fast_food|pharmacy|bank|bar|pub|ice_cream|'
              'clinic|dentist|doctors|optician|cinema|theatre|nightclub|food_court|marketplace|bureau_de_change|'
              'post_office|veterinary|car_rental|fuel)$"],'
              '["name"]["office"~"^(travel_agent)$"],'
              '["name"]["tourism"~"^(hotel|hostel|museum|gallery)$"]')

# shopfront widths the sign can use (m)
MIN_FRONT_M = 3.0
MAX_STREET_M = 28.0         # the facade edge must be within this of a street, else the POI is inside a block
MATCH_NEAR_M = 14.0         # a POI outside every footprint takes the nearest one within this
MAX_SIGNS_PER_EDGE = 2      # (a building with several shops on one edge: the nearest two to its middle)


# --- fetch ---------------------------------------------------------------------------------------------------------

def fetch_overture_places(bounds) -> Path:
    if RAW_PLACES.exists():
        return RAW_PLACES
    import gzip
    import duckdb
    with gzip.open(getattr(common, "ROOT_MAIN", common.MAIN) / "upstream" / "server" / "overture_stac_2026-10-21.0.json.gz", "rt", encoding="utf-8") as f:
        idx = json.load(f)
    minx, miny, maxx, maxy = bounds
    urls = [srcs[0] for _n, bb, srcs, _s in idx["collections"]["places/place"]["files"]
            if bb[0] <= maxx and bb[2] >= minx and bb[1] <= maxy and bb[3] >= miny]
    print(f"Overture places: {len(urls)} file(s)")
    ensure(RAW_PLACES)
    con = duckdb.connect()
    con.execute("SET threads=2; SET memory_limit='2GB'")
    con.execute("INSTALL httpfs; LOAD httpfs")
    files = ", ".join(f"'{u}'" for u in urls)
    tmp = RAW_PLACES.with_suffix(".tmp.parquet")
    con.execute(f"""
        COPY (SELECT id, names."primary" AS name, taxonomy."primary" AS category, confidence,
                     bbox.xmin AS lon, bbox.ymin AS lat
              FROM read_parquet([{files}])
              WHERE bbox.xmin BETWEEN {minx} AND {maxx} AND bbox.ymin BETWEEN {miny} AND {maxy}
                AND names."primary" IS NOT NULL AND coalesce(operating_status, 'open') <> 'closed'
        ) TO '{tmp.as_posix()}' (FORMAT parquet, COMPRESSION zstd)""")
    con.close()
    tmp.replace(RAW_PLACES)
    return RAW_PLACES


def fetch_osm_pois(bounds, step=0.03) -> list[dict]:
    minx, miny, maxx, maxy = bounds
    out, x = [], minx
    while x < maxx:
        x2 = min(x + step, maxx)
        box = f"({miny},{x:.5f},{maxy},{x2:.5f})"
        body = "".join(f"nwr{sel}{box};" for sel in OSM_FILTER.split(","))
        for el in overpass(f"[out:json][timeout:300];({body});out center tags;", f"osm_pois_{x:.3f}")["elements"]:
            c = el if el["type"] == "node" else el.get("center")
            if c:
                t = el.get("tags", {})
                out.append({"name": t["name"], "lat": c["lat"], "lon": c["lon"], "src": "osm",
                            "cat": t.get("shop") or t.get("amenity") or t.get("office") or t.get("tourism")})
        x = x2
    return out


def fetch() -> None:
    import area as the_area
    bounds = the_area.bounds()      # the area (area.yaml): the comunas, or the corridor in corridor mode
    p = fetch_overture_places(bounds)
    print("places:", p)
    print("OSM pois:", len(fetch_osm_pois(bounds)))


# --- names ---------------------------------------------------------------------------------------------------------

_SKIP = re.compile(r"^(\W|\d)*$|^(sin nombre|s/n|n/a)$|\.(cl|com|net|org)|www\.|@", re.I)
# Overture categories that are a shopfront at street level (shops, food, personal services, banks, hotels, cinemas).
# Offices, clinics, schools, churches and the like are kept out: their sign is a brass plate, not a shop sign.
_CAT_IN = re.compile(r"(store|shop|restaurant|cafe|coffee|bakery|bar$|^bar|pub$|pharmacy|bank|credit_union|"
                     r"barber|hair|beauty|nail|spa$|salon|massage|tattoo|optical|eyewear|jewel|florist|flower|"
                     r"supermarket|grocery|convenience|market|butcher|deli|ice_cream|pizza|burger|sandwich|fast_food|"
                     r"food|sushi|chicken|bistro|brewery|wine|liquor|candy|chocolate|tea_room|juice|"
                     r"clothing|shoe|fashion|lingerie|toy|gift|book|music|video|game|electronic|phone|computer|"
                     r"furniture|hardware|home_goods|pet|laundry|dry_clean|cinema|theat|hotel|hostel|motel|lodging|"
                     r"travel|gym|fitness|yoga|dance|car_wash|bicycle|print|copy|photo|locksmith|key|tailor|"
                     r"sewing|shipping|money|exchange|casino|bowling|billiard|night|disco|lounge|arcade)", re.I)
_CAT_OUT = re.compile(r"(hospital|school|university|college|church|worship|real_estate|government|dental|doctor|"
                      r"lawyer|attorney|accountant|insurance_agent|engineering|software|advertising|business|"
                      r"corporate|professional|consulting|medical|clinic|therapist|specialty_school)", re.I)


def clean_name(s: str) -> str:
    """One line of printable text: whitespace folded, no control characters, at most 40 characters."""
    s = unicodedata.normalize("NFC", re.sub(r"\s+", " ", str(s))).strip()
    s = "".join(ch for ch in s if ch.isprintable())
    return s[:40].strip()


def norm_key(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def load_pois() -> list[dict]:
    import area as the_area
    import pyarrow.parquet as pq
    bounds = the_area.bounds()
    pois = fetch_osm_pois(bounds)
    t = pq.read_table(fetch_overture_places(bounds)).to_pylist()
    for r in t:
        cat = r["category"] or ""
        if (r["confidence"] or 0) < MIN_CONFIDENCE or _CAT_OUT.search(cat) or not _CAT_IN.search(cat):
            continue
        pois.append({"name": r["name"], "lat": r["lat"], "lon": r["lon"], "src": "overture", "cat": r["category"]})
    out, seen = [], {}
    for p in pois:
        n = clean_name(p["name"])
        if len(n) < 2 or _SKIP.search(n):
            continue
        p = dict(p, name=n)
        k = norm_key(n)
        if not k:
            continue
        # the same name within 30 m is one place (OSM and Overture list the same shop)
        if any(math.hypot((q["lat"] - p["lat"]) * 111320.0, (q["lon"] - p["lon"]) * 92800.0) < 30.0
               for q in seen.get(k, ())):
            continue
        seen.setdefault(k, []).append(p)
        out.append(p)
    return out


# --- matching ------------------------------------------------------------------------------------------------------

def _streets():
    """Street centrelines (metric LineStrings) from the OSM street ways already downloaded to data/raw/overpass."""
    import glob
    import geo
    from shapely.geometry import LineString
    lines, seen = [], set()
    for f in sorted(glob.glob(str(RAW / "overpass" / "*osm_streets_*.json"))):
        for el in json.loads(Path(f).read_text(encoding="utf-8"))["elements"]:
            if el["type"] != "way" or el["id"] in seen or "geometry" not in el:
                continue
            if el.get("tags", {}).get("highway") in {"footway", "path", "steps", "cycleway", "track", "service"}:
                continue
            seen.add(el["id"])
            xs, ys = geo.lonlat_to_xy([p["lon"] for p in el["geometry"]], [p["lat"] for p in el["geometry"]])
            if len(xs) >= 2:
                lines.append(LineString(list(zip(xs, ys))))
    return lines


def match(pois: list[dict], buildings: list[tuple[str, list[tuple[float, float]], float, float]], streets) -> list[dict]:
    """pois (lat, lon, name, cat) -> sign records. buildings: [(id, outer ring in lon/lat, centre lat, centre lon)];
    streets: metric LineStrings. A POI goes to the footprint that contains it (else the nearest within MATCH_NEAR_M),
    on that footprint's edge nearest a street (and near the POI), when the edge is at least MIN_FRONT_M long."""
    import geo
    import numpy as np
    from shapely.geometry import Point, Polygon
    from shapely.strtree import STRtree
    polys = []
    for _id, ring, _la, _lo in buildings:
        xs, ys = geo.lonlat_to_xy([p[0] for p in ring], [p[1] for p in ring])
        polys.append(Polygon(list(zip(xs, ys))))
    btree = STRtree(polys)
    stree = STRtree(streets)
    out = []
    for p in pois:
        px, py = geo.lonlat_to_xy(p["lon"], p["lat"])
        pt = Point(px, py)
        hit = [i for i in btree.query(pt, predicate="within")]
        if not hit:
            near = btree.query(pt.buffer(MATCH_NEAR_M))
            near = sorted((polys[i].distance(pt), int(i)) for i in near)
            if not near:
                continue
            hit = [near[0][1]]
        bi = int(hit[0])
        poly = polys[bi]
        if not poly.is_valid or poly.area < 20.0:
            continue
        ring = np.asarray(poly.exterior.coords)[:-1]
        if poly.exterior.is_ccw is False:
            ring = ring[::-1]
        n = len(ring)
        best = None
        for j in range(n):
            a, b = ring[j], ring[(j + 1) % n]
            L = float(np.hypot(*(b - a)))
            if L < MIN_FRONT_M:
                continue
            m = (a + b) / 2
            d = (b - a) / L
            nrm = np.array([d[1], -d[0]])          # outward for a counter-clockwise ring
            # the street: nearest line, and the edge must face it (the street lies on the outward side)
            cand = stree.query(Point(m).buffer(MAX_STREET_M))
            if not len(cand):
                continue
            sd, sl = min((streets[k].distance(Point(m)), int(k)) for k in cand)
            sp = streets[sl].interpolate(streets[sl].project(Point(m)))
            if (sp.x - m[0]) * nrm[0] + (sp.y - m[1]) * nrm[1] < 0.2 * sd:
                continue                           # the street is behind this wall
            score = sd + 0.5 * float(np.hypot(*(m - [px, py])))
            if best is None or score < best[0]:
                best = (score, j, m, nrm, L)
        if best is None:
            continue
        _s, j, m, nrm, L = best
        _id, _r, clat, clon = buildings[bi]
        cx, cy = geo.lonlat_to_xy(clon, clat)
        # centre as the server has it is the mean of the ring's vertices: recomputed in the caller's lon/lat; the
        # offset is in the metric frame, which differs from the local east/north frame by < 0.1 % over 200 m
        out.append({"lat": clat, "lon": clon, "name": p["name"], "cat": p.get("cat") or "",
                    "dx": round(float(m[0] - cx), 2), "dy": round(float(m[1] - cy), 2),
                    "nx": round(float(nrm[0]), 3), "ny": round(float(nrm[1]), 3), "w": round(L, 1),
                    "px": round(float(px - cx), 1), "py": round(float(py - cy), 1)})
    return out


# names of chains: their sign is a plain board in a neutral colour unless urbiq/brands.py knows the brand (see urbiq/signs)
BRANDS = ("ahumada", "cruzverde", "salcobrand", "drsimi", "simi", "maicao", "bancoestado", "bancodechile", "santander",
          "scotiabank", "bci", "itau", "bice", "security", "unimarc", "lider", "jumbo", "tottus", "santaisabel",
          "okmarket", "oxxo", "starbucks", "subway", "mcdonald", "burgerking", "dunkin", "kfc", "telepizza",
          "doggis", "juanmaestro", "copec", "shell", "petrobras", "falabella", "ripley", "paris", "hites",
          "chilexpress", "correos", "entel", "movistar", "claro", "wom", "cinemark", "cinehoyts", "easy", "sodimac")
MIN_CHAIN = 4               # a name this many times in the corridor is a chain too


def mark_chains(recs: list[dict]) -> None:
    from collections import Counter
    n = Counter(norm_key(r["name"]) for r in recs)
    for r in recs:
        k = norm_key(r["name"])
        if n[k] >= MIN_CHAIN or any(k.startswith(b) or k.startswith("farmacias" + b) for b in BRANDS):
            r["chain"] = 1


def thin(recs: list[dict]) -> list[dict]:
    """At most MAX_SIGNS_PER_EDGE per edge (the ones whose point is nearest the edge's middle, then by name)."""
    groups: dict[tuple, list[dict]] = {}
    for r in recs:
        groups.setdefault((r["lat"], r["lon"], r["dx"], r["dy"]), []).append(r)
    out = []
    for g in groups.values():
        g.sort(key=lambda r: (math.hypot(r["px"] - r["dx"], r["py"] - r["dy"]), r["name"]))
        out += g[:MAX_SIGNS_PER_EDGE]
    return sorted(out, key=lambda r: (r["lat"], r["lon"], r["name"]))


def build() -> dict:
    import numpy as np
    import pyarrow.parquet as pq
    import shapely
    pois = load_pois()
    t = pq.read_table(DATA / "buildings" / "buildings.parquet", columns=["id", "geometry"]).to_pylist()
    bl = []
    for r in t:
        g = shapely.from_wkb(bytes(r["geometry"]))
        poly = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
        ring = [(x, y) for x, y in list(poly.exterior.coords)[:-1]]
        xs, ys = zip(*ring)
        bl.append((r["id"], ring, round(sum(ys) / len(ys), 7), round(sum(xs) / len(xs), 7)))
    recs = match(pois, bl, _streets())
    mark_chains(recs)
    recs = thin(recs)
    ensure(OUT)
    write_json(OUT, {"signs": recs})
    OUT.write_text(json.dumps({"signs": recs}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    stats = {"pois": len(pois), "signs": len(recs), "buildings": len({(r["lat"], r["lon"]) for r in recs})}
    print(stats)
    return stats


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1] if len(sys.argv) > 1 else "build"]()
