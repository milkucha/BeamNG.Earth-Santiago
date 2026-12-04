"""Santiago Metro's elevated sections: OSM's railway=subway ways inside the area that are bridges (bridge=* or
layer >= 1), and the stations on them (railway=station + subway=yes), for adapter/metro.py.

    .venv\\Scripts\\python.exe -m pipeline.metro fetch    (one Overpass request: data/metro/osm.json)
    .venv\\Scripts\\python.exe -m pipeline.metro build    (packs/scl/metro.json, ODbL)

The viaduct is one centreline per line: a line's two tracks (two ways ~4 m apart) are averaged into one
(pairing each track point with the nearest point of the other track), so one deck on one row of piers carries both.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import shapely
import shapely.geometry
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import linemerge

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
from geo import lonlat_to_xy, xy_to_lonlat                # noqa: E402
from space_scope import MAIN, post                        # noqa: E402

OUT = MAIN / "data" / "metro"
ASSET = HERE.parents[1] / "packs" / "scl" / "metro.json"
AREA = HERE.parents[1] / "packs" / "scl" / "area.json"
PAIR_M = 12.0           # m: a track within this of another of its line is the same viaduct's other track
STATION_M = 60.0        # m: a station within this of an elevated centreline is an elevated station
STEP_M = 4.0            # m: the centreline's resampling
BORDER_M = 40.0        # m: Vicuña Mackenna's median is the Macul - San Joaquín border: the viaduct runs on it


def area_wgs():
    """The area as scl draws it (packs/scl/area.json; pipeline/area.py's comunas file can be older)."""
    return shapely.union_all([shapely.geometry.shape(f["geometry"]) for f in
                              json.loads(AREA.read_text(encoding="utf-8"))["features"]])


def area_xy():
    return shapely.transform(area_wgs(), lambda a: np.array([lonlat_to_xy(x, y) for x, y in a]))


def fetch() -> None:
    minx, miny, maxx, maxy = area_wgs().bounds
    box = f"({miny:.5f},{minx:.5f},{maxy:.5f},{maxx:.5f})"
    q = (f'[out:json][timeout:300];\n(way["railway"="subway"]{box};\nnode["railway"="station"]{box};\n'
         f'nwr["public_transport"="station"]["subway"="yes"]{box};\n);\nout tags geom;')
    OUT.mkdir(parents=True, exist_ok=True)
    d = post(q, "metro")
    (OUT / "osm.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(len(d["elements"]), "elements")


def elevated(tags: dict) -> bool:
    try:
        layer = int(str(tags.get("layer", "0")).split(";")[0])
    except ValueError:
        layer = 0
    return tags.get("bridge", "no") not in ("no", "") or layer >= 1


def _xy(geom) -> np.ndarray:
    return np.array([lonlat_to_xy(p["lon"], p["lat"]) for p in geom], np.float64)


def centrelines(tracks: list[np.ndarray]) -> list[np.ndarray]:
    """One xy line per viaduct: the tracks merged per side, then each pair of parallel tracks averaged."""
    merged = linemerge(MultiLineString([LineString(t) for t in tracks]))
    lines = list(merged.geoms) if hasattr(merged, "geoms") else [merged]
    lines.sort(key=lambda g: -g.length)
    used, out = set(), []
    for i, a in enumerate(lines):
        if i in used:
            continue
        used.add(i)
        others = [b for j, b in enumerate(lines) if j not in used and a.hausdorff_distance(b) < 3 * PAIR_M
                  or (j not in used and a.buffer(PAIR_M).intersection(b).length > 0.5 * b.length)]
        pts = [a.interpolate(s) for s in np.arange(0.0, a.length + 1e-6, STEP_M)]
        if others:
            for j, b in enumerate(lines):
                if any(b is o for o in others):
                    used.add(j)
            other = shapely.union_all(others)
            mid = []
            for p in pts:
                q = other.interpolate(other.project(p))
                if p.distance(q) < PAIR_M:
                    mid.append(((p.x + q.x) / 2, (p.y + q.y) / 2))
                else:
                    mid.append((p.x, p.y))
            xy = np.array(mid)
        else:
            xy = np.array([(p.x, p.y) for p in pts])
        if len(xy) >= 2 and LineString(xy).length > 30:
            out.append(np.asarray(LineString(xy).simplify(0.3).coords))
    return out


def build() -> None:
    d = json.loads((OUT / "osm.json").read_text(encoding="utf-8"))
    area = area_xy()
    by_line: dict[str, list[np.ndarray]] = {}
    for el in d["elements"]:
        t = el.get("tags", {})
        if el["type"] != "way" or t.get("railway") != "subway" or not elevated(t) or "geometry" not in el:
            continue
        if t.get("tunnel", "no") not in ("no", ""):
            continue
        xy = _xy(el["geometry"])
        if not area.intersects(LineString(xy)):
            continue
        name = t.get("name", "") or t.get("ref", "")
        key = next((f"L{k}" for k in ("4A", "1", "2", "3", "4", "5", "6") if f"ínea {k}" in name or f"L{k}" in name
                    or t.get("ref") == k), "L?")
        by_line.setdefault(key, []).append(xy)
    lines = []
    for key, tracks in sorted(by_line.items()):
        for xy in centrelines(tracks):
            g = LineString(xy).intersection(area.buffer(BORDER_M))
            for part in (g.geoms if hasattr(g, "geoms") else [g]):
                if part.length > 1000:     # (short bridges over a canal or a street are not viaducts)
                    ll = [xy_to_lonlat(x, y) for x, y in part.coords]
                    lines.append({"line": key, "length_m": round(part.length, 1),
                                  "lonlat": [[round(lo, 7), round(la, 7)] for lo, la in ll]})
    union = shapely.union_all([LineString([lonlat_to_xy(*p) for p in ln["lonlat"]]) for ln in lines])
    stations, seen = [], set()
    for el in d["elements"]:
        t = el.get("tags", {})
        if el["type"] != "node" or t.get("railway") != "station":
            continue
        if t.get("subway") != "yes" and t.get("station") != "subway":
            continue
        p = Point(lonlat_to_xy(el["lon"], el["lat"]))
        name = t.get("name", "")
        if union.distance(p) > STATION_M or name in seen:
            continue
        seen.add(name)
        stations.append({"name": name, "lonlat": [round(el["lon"], 7), round(el["lat"], 7)]})
    out = {"attribution": "© OpenStreetMap contributors (ODbL 1.0, https://www.openstreetmap.org/copyright)",
           "lines": lines, "stations": stations}
    ASSET.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(len(lines), "lines", round(sum(ln["length_m"] for ln in lines) / 1000, 2), "km;", len(stations), "stations")


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
