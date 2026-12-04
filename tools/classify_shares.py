r"""What the open setup would draw, counted: every footprint of the area's parquet (>= 25 m2) is classified with
BNE_URBIQ_OPEN=on (urbiq.classify.classify with the Building fields the adapter passes: Overture / OSM class, name, floors
or height, the Open Buildings band for a footprint with neither, OSM start_date as the year), and the result is
counted per comuna: archetype, archetype/family, exposed-brick facades (tools/design_bins.py FACADE_BRICK), kept-clean
buildings (urbiq.upkeep) and buildings whose year was inferred.

    SCL_DATA=<main>\data\area <main>\.venv\Scripts\python.exe tools/classify_shares.py --out shares.json \
        [--scl-root <dir holding urbiq/ and packs/>]        (a copy of an older urbiq/ gives the "before")

Heavy (about 5 min, one core): run it through tools/heavy.py. Prints the table; --out writes the counts as JSON.
"""
import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

os.environ["BNE_URBIQ_OPEN"] = "on"
ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--scl-root", default=str(ROOT))
ap.add_argument("--out", required=True)
ap.add_argument("--limit", type=int)
a = ap.parse_args()
sys.path.insert(0, str(Path(a.scl_root)))
sys.path.insert(1, str(ROOT / "tools"))

import duckdb  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402

from urbiq import classify, corridor, design, openheights  # noqa: E402
from urbiq.model import Building  # noqa: E402
import design_bins  # noqa: E402

assert Path(classify.__file__).resolve().is_relative_to(Path(a.scl_root).resolve()), classify.__file__


def year_of(s):
    return int(s[:4]) if s and s[:4].isdigit() and 1500 < int(s[:4]) < 2100 else None


def main():
    data = Path(os.environ["SCL_DATA"]).as_posix()
    c = corridor.load()
    lim = f"limit {a.limit}" if a.limit else ""
    cur = duckdb.connect().execute(f"""select b.id, b.geometry, b.comuna, lower(coalesce(b."class", '')), b.name,
        coalesce(b.num_floors, b.osm_levels_num), coalesce(b.height, b.osm_height_num), b.osm_start_date
        from '{data}/buildings/buildings.parquet' b where b.area_m2 >= 25 {lim}""")
    per = {}
    while rows := cur.fetchmany(20000):
        for oid, wkb, com, cls, name, fl, h, osd in rows:
            g = shapely.from_wkb(bytes(wkb))
            poly = max(getattr(g, "geoms", [g]), key=lambda p: p.area)
            ll = np.asarray(poly.exterior.coords)[:-1]
            lat, lon = float(ll[:, 1].mean()), float(ll[:, 0].mean())
            ring = c._to_xy(ll[:, 1], ll[:, 0])
            if shapely.Polygon(ring).exterior.is_ccw is False:
                ring = ring[::-1]
            floors = int(fl) if fl and fl == fl and fl > 0 else None
            height = float(h) if h and h == h and h > 0 else None
            if floors is None and height is None:
                floors = openheights.at(lat, lon)
            b = Building(ring=ring, lat=lat, lon=lon, seed=design.h01(0.0, oid), cls=cls, name=name or "",
                         floors=floors, height=height, year=year_of(osd))
            d = classify.classify(b)
            p = per.setdefault(com or "", {"footprints": 0, "ours": 0, "arch": Counter(), "fam": Counter(),
                                           "brick": 0, "clean": 0, "year_mapped": 0})
            p["footprints"] += 1
            p["year_mapped"] += b.year is not None
            if d and not d.landmark:
                p["ours"] += 1
                p["arch"][d.archetype] += 1
                p["fam"][f"{d.archetype}/{d.family}"] += 1
                p["brick"] += design_bins.is_brick_facade(d.archetype, d.family)
                p["clean"] += bool(d.extras.get("clean"))
    for p in per.values():
        p["arch"], p["fam"] = dict(p["arch"]), dict(p["fam"])
    Path(a.out).write_text(json.dumps(per, indent=1, ensure_ascii=False), encoding="utf-8")
    tot = sum(p["ours"] for p in per.values())
    print(f"ours {tot}  brick facade {100 * sum(p['brick'] for p in per.values()) / tot:.1f} %  "
          f"kept clean {100 * sum(p['clean'] for p in per.values()) / tot:.1f} %")
    for com, p in sorted(per.items()):
        if p["ours"]:
            print(f"{com:18} ours {p['ours']:6}  brick {100 * p['brick'] / p['ours']:5.1f} %  clean {100 * p['clean'] / p['ours']:5.1f} %")


if __name__ == "__main__":
    main()
