"""Step 5: ranked landmark candidates inside the corridor, and a check of the landmarks we expect.

Output: data/landmarks/candidates.json. Sources: OpenStreetMap (Overpass), the Overture buildings table. Every candidate says why it is on the list.
"""
from __future__ import annotations

import datetime as dt
import re

import numpy as np
import shapely
from shapely.geometry import Point
from shapely.strtree import STRtree

import buildings
import corridor
import geo
from common import ATTRIBUTION_OSM, DATA, overpass, write_json

OUT = DATA / "landmarks"
WIDE_BBOX = (-33.48, -70.73, -33.38, -70.52)  # south, west, north, east: a bit wider than the corridor
EXCLUDED_KEYS = ("highway", "railway", "boundary", "route", "waterway", "landuse", "admin_level", "place")
TALL_M, TALL_FLOORS = 100.0, 30

# What we expect to find: key -> (name regex on the OSM name tag, short description)
EXPECTED = {
    "Estación Central": (r"^Estación Central( de Santiago)?$|Estación Alameda|Estación de Ferrocarriles", "railway station building, Estación Central"),
    "Universidad de Santiago": (r"Universidad de Santiago|Planetario", "USACH / Planetario"),
    "La Moneda": (r"Palacio de La Moneda|Palacio de la Moneda", "presidential palace"),
    "Torre Entel": (r"Torre Entel|Torre de Telecomunicaciones", "Torre Entel"),
    "Biblioteca Nacional": (r"Biblioteca Nacional", "national library"),
    "Iglesia San Francisco": (r"(Iglesia|Basílica|Convento|Templo).*San Francisco|San Francisco.*(Iglesia|Basílica|Convento)", "Iglesia y convento de San Francisco"),
    "Universidad de Chile Casa Central": (r"Casa Central.*Universidad de Chile|Universidad de Chile.*Casa Central|"
                                          r"Casa Central de la Universidad de Chile", "Universidad de Chile main building"),
    "Universidad Católica Casa Central": (r"Casa Central.*Cat[óo]lica|Cat[óo]lica.*Casa Central", "UC main building"),
    "Cerro Santa Lucía": (r"Santa Luc[ií]a|Castillo Hidalgo", "Cerro Santa Lucía and its structures"),
    "Catedral Metropolitana": (r"Catedral Metropolitana|Catedral de Santiago", "cathedral"),
    "Centro GAM": (r"Gabriela Mistral|Centro GAM", "Centro Cultural Gabriela Mistral"),
    "Torre Telefónica": (r"Torre Telef[óo]nica|Edificio Telef[óo]nica", "Telefónica tower"),
    "Costanera Center / Gran Torre": (r"Gran Torre|Costanera Center", "Costanera Center and Gran Torre Santiago"),
    "Titanium La Portada": (r"Titanium", "Titanium La Portada"),
    "Iglesia de la Divina Providencia": (r"Divina Providencia", "church"),
    "Escuela Militar": (r"Escuela Militar", "military academy"),
    "Iglesia Los Dominicos": (r"San Vicente Ferrer|Iglesia.*Los Dominicos|Los Dominicos.*Iglesia", "church at Los Dominicos"),
}
WELL_KNOWN = re.compile("|".join(v[0] for v in EXPECTED.values()), re.I)
# plain substrings for the Overpass regex (no lookarounds or word boundaries); WELL_KNOWN filters again in Python
OVERPASS_NAMES = ("Estación Central|Estación Alameda|Universidad de Santiago|Planetario|La Moneda|Torre Entel|"
                  "Biblioteca Nacional|San Francisco|Casa Central|Santa Lucía|Catedral|Gabriela Mistral|Centro GAM|"
                  "Torre Telef|Edificio Telef|Gran Torre|Costanera Center|Titanium|Divina Providencia|Escuela Militar|"
                  "Los Dominicos|San Vicente Ferrer|Castillo Hidalgo")


def fetch_osm(wide) -> list[dict]:
    s, w, n, e = wide
    bb = f"({s},{w},{n},{e})"
    q = ("[out:json][timeout:300];("
         f'nwr["wikidata"]["name"]{bb};nwr["wikipedia"]["name"]{bb};nwr["tourism"="attraction"]["name"]{bb};'
         f'nwr["historic"]["name"]{bb};nwr["amenity"="place_of_worship"]["name"]{bb};'
         f'nwr["heritage"]["name"]{bb};nwr["name"~"{OVERPASS_NAMES}",i]{bb};'
         ");out tags center;")
    return [el for el in overpass(q, "landmarks_osm")["elements"] if "tags" in el]


def element_point(el: dict) -> tuple[float, float] | None:
    if el["type"] == "node":
        return el["lon"], el["lat"]
    c = el.get("center")
    return (c["lon"], c["lat"]) if c else None


def kind_of(tags: dict, in_building: bool) -> str:
    if "building" in tags or in_building:
        return "building"
    if tags.get("amenity") == "place_of_worship":
        return "worship"
    if tags.get("tourism") == "attraction":
        return "attraction"
    if "historic" in tags:
        return "historic"
    return "other"


def run() -> None:
    corr_xy = corridor.load_corridor_xy()
    axis = corridor.load_axis_xy()
    tbl = buildings.load_table()
    ids = tbl["id"].to_pylist()
    geoms = shapely.from_wkb(tbl["geometry"].to_numpy(zero_copy_only=False))
    tree = STRtree(geoms)
    by_osm = {}
    for i, (t, oid) in enumerate(zip(tbl["osm_type"].to_pylist(), tbl["osm_id"].to_pylist())):
        if t:
            by_osm[(t, oid)] = i
    col = {c: tbl[c].to_numpy(zero_copy_only=False) for c in
           ("height", "num_floors", "osm_height_num", "osm_levels_num", "area_m2",
            "lat", "lon", "chainage_m", "offset_m")}
    names = tbl["name"].to_pylist()
    osm_names = tbl["osm_name"].to_pylist()
    wikidata = tbl["osm_wikidata"].to_pylist()

    def heights(i: int) -> tuple[float | None, float | None]:
        h = [col[k][i] for k in ("height", "osm_height_num")]
        f = [col[k][i] for k in ("num_floors", "osm_levels_num")]
        h = [float(x) for x in h if x is not None and not np.isnan(x)]
        f = [float(x) for x in f if x is not None and not np.isnan(x)]
        return (max(h) if h else None, max(f) if f else None)

    cands: dict[str, dict] = {}  # keyed by Overture id, or osm:<type><id> when no footprint

    def add(key: str, rec: dict, reason: str, score: float) -> None:
        c = cands.setdefault(key, {**rec, "reasons": [], "score": 0.0})
        for k, v in rec.items():
            if c.get(k) in (None, "") and v not in (None, ""):
                c[k] = v
        if reason not in c["reasons"]:
            c["reasons"].append(reason)
            c["score"] += score

    wide_hits: list[dict] = []
    for el in fetch_osm(WIDE_BBOX):
        pt = element_point(el)
        if not pt:
            continue
        tags = el["tags"]
        if any(k in tags for k in EXCLUDED_KEYS) and "building" not in tags:
            continue
        # building footprint for this element: same OSM id, else the footprint that contains its centre
        bi = by_osm.get((el["type"], el["id"]))
        direct = bi is not None
        if bi is None:
            hit = tree.query(Point(pt), predicate="within")
            if len(hit):
                bi = int(hit[0])
        x, y = geo.lonlat_to_xy(pt[0], pt[1])
        ch, off = geo.project_points(axis, np.array([[x, y]]))
        inside = bool(corr_xy.contains(Point(x, y)))
        name = tags.get("name")
        rec = {
            "name": name, "osm_type": el["type"], "osm_id": el["id"],
            "overture_id": ids[bi] if bi is not None else None,
            "lat": pt[1], "lon": pt[0],
            "footprint_area_m2": round(float(col["area_m2"][bi]), 1) if bi is not None else None,
            "wikidata": tags.get("wikidata"), "wikipedia": tags.get("wikipedia"),
            "chainage_m": round(float(ch[0]), 1), "offset_m": round(float(off[0]), 1), "in_corridor": inside,
            "kind": kind_of(tags, bi is not None),
        }
        if bi is not None:
            h, f = heights(bi)
            rec["height_m"], rec["floors"] = h, f
        wide_hits.append({"el": el, "rec": rec})
        if not inside:
            continue
        # an element is merged into its footprint's candidate only when it is that footprint's own OSM feature;
        # a point that merely falls inside a big footprint (Cerro Santa Lucía) stays a candidate of its own
        key = rec["overture_id"] if direct else f"osm:{el['type'][0]}{el['id']}"
        if tags.get("wikidata"):
            add(key, rec, "has a wikidata tag", 5)
        if tags.get("wikipedia"):
            add(key, rec, "has a wikipedia tag", 3)
        if tags.get("tourism") == "attraction":
            add(key, rec, "tourism=attraction", 3)
        if "historic" in tags:
            add(key, rec, f"historic={tags['historic']}", 2)
        if tags.get("heritage"):
            add(key, rec, "OSM heritage tag", 2)
        if tags.get("amenity") == "place_of_worship":
            add(key, rec, "named place of worship", 1.5)
        if name and WELL_KNOWN.search(name):
            add(key, rec, "well-known name", 4)

    # tall buildings from the table itself (no OSM tag needed)
    for i in range(len(tbl)):
        h, f = heights(i)
        if (h is not None and h >= TALL_M) or (f is not None and f >= TALL_FLOORS):
            nm = names[i] or osm_names[i]
            key = ids[i]
            rec = {"name": nm, "osm_type": tbl["osm_type"][i].as_py(), "osm_id": tbl["osm_id"][i].as_py(),
                   "overture_id": key, "lat": float(col["lat"][i]), "lon": float(col["lon"][i]),
                   "footprint_area_m2": round(float(col["area_m2"][i]), 1), "wikidata": wikidata[i],
                   "wikipedia": None, "chainage_m": float(col["chainage_m"][i]),
                   "offset_m": float(col["offset_m"][i]), "in_corridor": True, "kind": "building",
                   "height_m": h, "floors": f}
            parts = []
            if h is not None and h >= TALL_M:
                parts.append(f"height {h:.0f} m")
            if f is not None and f >= TALL_FLOORS:
                parts.append(f"{f:.0f} floors")
            add(key, rec, "tall building: " + ", ".join(parts), 4)

    for key, c in cands.items():
        if c["kind"] == "building":
            c["score"] += 1
        if c.get("footprint_area_m2"):
            c["score"] += min(c["footprint_area_m2"] / 5000.0, 1.0)

    ranked = sorted(cands.values(), key=lambda c: -c["score"])
    out_c = []
    for r, c in enumerate(ranked, 1):
        out_c.append({"rank": r, "score": round(c["score"], 2), "name": c["name"], "kind": c["kind"],
                      "osm_type": c["osm_type"], "osm_id": c["osm_id"], "overture_id": c["overture_id"],
                      "lat": round(c["lat"], 6), "lon": round(c["lon"], 6),
                      "footprint_area_m2": c.get("footprint_area_m2"), "height_m": c.get("height_m"),
                      "floors": c.get("floors"), "wikidata": c.get("wikidata"), "wikipedia": c.get("wikipedia"),
                      "chainage_m": c["chainage_m"], "offset_m": c["offset_m"],
                      "reason": "; ".join(c["reasons"])})

    expected = []
    for key, (pattern, desc) in EXPECTED.items():
        rx = re.compile(pattern, re.I)
        found = [h["rec"] | {"tags_name": h["el"]["tags"].get("name")} for h in wide_hits
                 if rx.search(h["el"]["tags"].get("name", ""))]
        # prefer buildings with a footprint, then wikidata, then the one closest to the axis
        found.sort(key=lambda r: (r["overture_id"] is None, not r.get("wikidata"), len(r["tags_name"]), abs(r["offset_m"])))
        best = found[0] if found else None
        expected.append({
            "expected": key, "description": desc, "found_in_osm": best is not None,
            "inside_buffer": best["in_corridor"] if best else None,
            "name": best["tags_name"] if best else None,
            "osm": f"{best['osm_type']}/{best['osm_id']}" if best else None,
            "overture_id": best["overture_id"] if best else None,
            "lat": best["lat"] if best else None, "lon": best["lon"] if best else None,
            "chainage_m": best["chainage_m"] if best else None, "offset_m": best["offset_m"] if best else None,
            "other_matches": len(found) - 1 if found else 0,
        })

    write_json(OUT / "candidates.json", {
        "generated": dt.date.today().isoformat(),
        "attribution": ATTRIBUTION_OSM + "; Overture Maps Foundation",
        "criteria": ["wikidata/wikipedia tag", "tourism=attraction", "historic=* with a name",
                     "named place_of_worship", f"height >= {TALL_M:.0f} m or >= {TALL_FLOORS} floors",
                     "well-known name"],
        "notes": "Only candidates whose centre is inside the 600 m corridor are listed. 'expected' checks a fixed list "
                 "against OSM in a wider box and says whether each falls inside the buffer.",
        "candidates": out_c, "expected": expected,
    })
    inside = [e for e in expected if e["inside_buffer"]]
    print(f"landmark candidates: {len(out_c)}; expected inside buffer: {len(inside)}/{len(expected)}")
    for e in expected:
        print(f"  {e['expected']:36s} found={e['found_in_osm']!s:5} inside={e['inside_buffer']!s:5} "
              f"off={e['offset_m']} ch={e['chainage_m']}")


if __name__ == "__main__":
    run()
