r"""The automatic mix check: classify the area's footprints and compare, per zone type, the types it got with the mix
rules.yaml declares (urbiq/mixcheck.py; numbers and allowed exceptions in rules.yaml `mix_check:`). Each failure names the
zone, expected against got, and the steps that took the buildings. Exit 1 when something fails that is not allowed.

    SCL_DATA=<main>\data\area python tools/heavy.py -- <main>\.venv\Scripts\python.exe tools/check_mixes.py \
        --parquet <buildings.parquet> [--limit N] [--comuna NAME]

The same Building inputs as tools/classify_shares.py (and the adapter: `use` / `material` through classify.sourced).
"""
import argparse
import os
import sys
from pathlib import Path

os.environ["BNE_URBIQ_OPEN"] = "on"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402

from urbiq import classify, corridor, design, mixcheck, openheights  # noqa: E402
from urbiq.model import Building  # noqa: E402


def records(parquet: str, limit: int | None = None, comuna: str | None = None):
    c = corridor.load()
    where = "area_m2 >= 25" + (f" and comuna = '{comuna}'" if comuna else "")
    cur = duckdb.connect().execute(f"""select id, geometry, lower(coalesce("class", '')), name,
        coalesce(num_floors, osm_levels_num), coalesce(height, osm_height_num), osm_start_date, facade_material
        from '{Path(parquet).as_posix()}' where {where} {f'limit {limit}' if limit else ''}""")
    while rows := cur.fetchmany(20000):
        for oid, wkb, cls, name, fl, h, osd, fmat in rows:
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
            use, material = classify.sourced(cls, fmat)
            year = int(osd[:4]) if osd and osd[:4].isdigit() and 1500 < int(osd[:4]) < 2100 else None
            b = Building(ring=ring, lat=lat, lon=lon, seed=design.h01(0.0, oid), cls=cls, name=name or "",
                         floors=floors, height=height, year=year, use=use, material=material)
            t: dict = {}
            d = classify.classify(b, trace=t)
            if d and not d.landmark:
                yield {**t, "arch": d.archetype}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", required=True)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--comuna")
    a = ap.parse_args()
    recs = list(records(a.parquet, a.limit, a.comuna))
    fails = mixcheck.check(recs, classify.rules())
    bad = [f for f in fails if not f.allowed]
    print(f"{len(recs)} buildings of ours, {len(bad)} failures, {len(fails) - len(bad)} allowed")
    for f in fails:
        print(("allowed (" + f.allowed + "): " if f.allowed else "FAIL ") + str(f))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
