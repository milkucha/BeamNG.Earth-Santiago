r"""What the open setup draws in one place, in the bins of docs/zones/knowledge_predictions.md, to set beside the blind
predictions (docs/city_tool/ADD_PLACE.md step 7).

    SCL_DATA=<work root> .venv\Scripts\python.exe tools/score_place.py --parquet <buildings_<comuna>.parquet> \
        --comuna Pudahuel [--out out/pudahuel/score.json]

Every footprint of the parquet (>= 25 m2) is classified with BNE_URBIQ_OPEN=on as the adapter does (Overture / OSM
class, name, floors or height, the Open Buildings band for a footprint with neither, OSM start_date as the year), and
those the comuna's own zone holds (area.zone_at) are counted: archetype shares, and the era / floors / material / use
bins of tools/design_bins.py (what each archetype stands for; floors are the design's own). Rows: the comuna, each of its
neighbourhoods (packs/scl/neighbourhoods.yaml), each zone type.
"""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

os.environ["BNE_URBIQ_OPEN"] = "on"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(1, str(ROOT / "tools"))

import duckdb  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402
import yaml  # noqa: E402

from urbiq import area, classify, corridor, design, openheights  # noqa: E402
from urbiq.model import Building  # noqa: E402
import design_bins  # noqa: E402


def floors_bin(f):
    return 0 if f <= 2 else 1 if f <= 4 else 2 if f <= 9 else 3


def year_of(s):
    return int(s[:4]) if s and s[:4].isdigit() and 1500 < int(s[:4]) < 2100 else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", required=True)
    ap.add_argument("--comuna", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    c = corridor.load()
    rows = duckdb.sql(f"""select id, geometry, lower(coalesce("class", '')), name, coalesce(num_floors, osm_levels_num),
        coalesce(height, osm_height_num), osm_start_date from '{Path(a.parquet).as_posix()}' where area_m2 >= 25""").fetchall()
    nb = [(x["id"], shapely.polygons(np.array(x["ring"], float)))
          for x in yaml.safe_load((ROOT / "packs/scl/neighbourhoods.yaml").read_text(encoding="utf-8"))["areas"]
          if x["comuna"] == a.comuna]
    groups = defaultdict(lambda: {"n": 0, "arch": Counter(), "era": np.zeros(4), "material": np.zeros(4),
                                  "use": np.zeros(4), "floors": np.zeros(4)})
    seen = Counter()
    for oid, wkb, cls, name, fl, h, osd in rows:
        g = shapely.from_wkb(bytes(wkb))
        poly = max(getattr(g, "geoms", [g]), key=lambda p: p.area)
        ll = np.asarray(poly.exterior.coords)[:-1]
        lat, lon = float(ll[:, 1].mean()), float(ll[:, 0].mean())
        z = area.zone_at(lat, lon, open_=True)
        if not area.in_area(lat, lon) or (z or {}).get("comuna") != a.comuna:
            seen["outside the comuna's zones"] += 1
            continue
        ring = c._to_xy(ll[:, 1], ll[:, 0])
        if shapely.Polygon(ring).exterior.is_ccw is False:
            ring = ring[::-1]
        floors = int(fl) if fl and fl == fl and fl > 0 else None
        height = float(h) if h and h == h and h > 0 else None
        if floors is None and height is None:
            floors = openheights.at(lat, lon)
        d = classify.classify(Building(ring=ring, lat=lat, lon=lon, seed=design.h01(0.0, oid), cls=cls, name=name or "",
                                       floors=floors, height=height, year=year_of(osd)))
        if not d or d.landmark or d.archetype not in design_bins.BINS:
            seen["not ours (stock keeps it) or a landmark"] += 1
            continue
        era, mat, use = design_bins.bins(d.archetype, d.family)
        keys = [f"comuna {a.comuna}", f"zone {z['type']}"] + [f"area {i}" for i, p in nb if shapely.contains_xy(p, lon, lat)]
        for k in keys:
            r = groups[k]
            r["n"] += 1
            r["arch"][d.archetype] += 1
            r["era"] += era
            r["material"] += mat
            r["use"] += use
            r["floors"][floors_bin(d.floors)] += 1
    out = {}
    for k, r in sorted(groups.items()):
        n = r["n"]
        out[k] = {"n": n, "archetype": {q: round(100 * v / n, 1) for q, v in r["arch"].most_common() if v / n >= 0.01},
                  **{dim: [round(100 * x / n, 1) for x in r[dim]] for dim in ("era", "floors", "material", "use")}}
    out["_skipped"] = dict(seen)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for k, v in out.items():
        print(k, v)
    return 0


if __name__ == "__main__":
    sys.exit(main())
