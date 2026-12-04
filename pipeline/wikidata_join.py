"""Join the Wikidata items (pipeline/wikidata_buildings.py) to the footprints and measure coverage.

    python pipeline/wikidata_join.py

Join: the footprint that contains the item's point; else the nearest within SNAP_M. Writes
data/open_sources/wikidata/joined.parquet (item, building id, floors, height, inception). Other cities: point --buildings at any parquet with id, geometry (WKB lon/lat), lat, lon, comuna.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import duckdb
from shapely import wkb
from shapely.geometry import Point

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA  # noqa: E402

SNAP_M = 15.0
DEG = 0.0009  # candidate window, about 100 m


def load_items(path: Path) -> dict:
    items: dict = {}
    for r in json.loads(path.read_text(encoding="utf-8")):
        q = r["item"]["value"].rsplit("/", 1)[1]
        d = items.setdefault(q, {"label": r.get("itemLabel", {}).get("value"), "h": [], "f": [], "inc": [],
                                 "cls": set(), "xy": r["coord"]["value"]})
        if "classLabel" in r: d["cls"].add(r["classLabel"]["value"])
        if "height" in r: d["h"].append(float(r["height"]["value"]))
        if "floors" in r: d["f"].append(float(r["floors"]["value"]))
        if "inception" in r: d["inc"].append(r["inception"]["value"][:4])
    for d in items.values():
        lon, lat = (float(v) for v in d["xy"].removeprefix("Point(").removesuffix(")").split())
        d["lon"], d["lat"] = lon, lat
    return items


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--buildings", default=str(DATA / "area" / "buildings" / "buildings.parquet"))
    a = ap.parse_args()
    items = load_items(DATA / "open_sources" / "wikidata" / "items.json")
    con = duckdb.connect()
    B = f"'{a.buildings}'"
    joined = []
    for q, d in items.items():
        cand = con.execute(f"select id, geometry, comuna, area_m2 from {B} where lat between ? and ? and lon between ? and ?",
                           [d["lat"] - DEG, d["lat"] + DEG, d["lon"] - DEG, d["lon"] + DEG]).fetchall()
        p = Point(d["lon"], d["lat"])
        best = None
        for bid, g, comuna, area in cand:
            geom = wkb.loads(bytes(g))
            dist = 0.0 if geom.contains(p) else geom.distance(p) * 92000.0
            if dist <= SNAP_M and (best is None or (dist, -area) < (best[0], -best[3])):
                best = (dist, bid, comuna, area)
        if best:
            joined.append((q, d["label"], best[1], best[2], best[0], max(d["f"], default=None), max(d["h"], default=None),
                           min(d["inc"], default=None)))
    out = DATA / "open_sources" / "wikidata" / "joined.parquet"
    con.execute("create table j(item varchar, label varchar, building_id varchar, comuna varchar, dist_m double, "
                "floors double, height double, inception varchar)")
    con.executemany("insert into j values (?,?,?,?,?,?,?,?)", joined)
    con.execute(f"copy j to '{out}' (format parquet)")
    n = len(con.execute(f"select 1 from {B}").fetchall()) if False else con.execute(f"select count(*) from {B}").fetchone()[0]
    print("items", len(items), "joined", len(joined), "of", n, "footprints")
    print("joined with floors or height:", con.execute("select count(*) from j where floors is not null or height is not null").fetchone()[0])
    print("joined with inception:", con.execute("select count(*) from j where inception is not null").fetchone()[0])
    print(con.execute("select comuna, count(*), count(floors), count(height), count(inception) from j group by 1 order by 2 desc").fetchall())
    print("floors>=5 items:", con.execute("select count(*) from j where floors>=5").fetchone()[0])


if __name__ == "__main__":
    main()
