"""Classify every footprint of a buildings parquet and save or compare the result: the proof that a change of the
area / zone code keeps the corridor's classification.

    .venv\\Scripts\\python.exe tools/area_equiv.py --parquet <buildings.parquet> --save out/area/before.json
    .venv\\Scripts\\python.exe tools/area_equiv.py --parquet <buildings.parquet> --compare out/area/before.json

Only classify.classify(Building) is called, so the same script runs on the old (chainage) and the new (polygon)
code. Every difference is listed with its distance to the nearest zone cut and to the corridor edge.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import duckdb
import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from urbiq import area, classify, corridor, design, known  # noqa: E402
from urbiq.model import Building  # noqa: E402


def designs(parquet: str) -> dict:
    c = corridor.load()
    rows = duckdb.sql(f"select id, geometry, class, name, num_floors, height from '{Path(parquet).as_posix()}'").fetchall()
    out = {}
    for oid, wkb, cls, name, floors, height in rows:
        g = shapely.from_wkb(bytes(wkb))
        poly = max(getattr(g, "geoms", [g]), key=lambda p: p.area)
        ll = np.asarray(poly.exterior.coords)[:-1]
        lat, lon = float(ll[:, 1].mean()), float(ll[:, 0].mean())
        ring = c._to_xy(ll[:, 1], ll[:, 0])
        if shapely.Polygon(ring).exterior.is_ccw is False:
            ring = ring[::-1]
        more = known.at(lat, lon) or {}
        b = Building(ring=ring, lat=lat, lon=lon, seed=design.h01(0.0, oid), cls=(cls or "").lower(), name=name or "",
                     floors=floors or more.get("floors"), height=height, year=more.get("year"),
                     material=more.get("material", ""), use=more.get("use", ""))
        d = classify.classify(b, landmark=more.get("landmark"))
        out[oid] = [d.archetype, d.family, lat, lon] if d else [None, None, lat, lon]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", required=True)
    ap.add_argument("--save")
    ap.add_argument("--compare")
    ap.add_argument("--mode", choices=("corridor", "comunas"), help="override area.yaml's `area:`")
    ap.add_argument("--only-ours", action="store_true", help="compare only the footprints the saved run classified")
    a = ap.parse_args()
    if a.mode:
        area.config()["area"] = a.mode
    got = designs(a.parquet)
    if a.save:
        Path(a.save).parent.mkdir(parents=True, exist_ok=True)
        Path(a.save).write_text(json.dumps(got), encoding="utf-8")
        print(f"{len(got)} footprints, {sum(v[0] is not None for v in got.values())} ours, saved to {a.save}")
    if a.compare:
        old = json.loads(Path(a.compare).read_text(encoding="utf-8"))
        c = corridor.load()
        cuts = sorted(c.refs.values())
        diff = []
        for k, v in old.items():
            if a.only_ours and v[0] is None:
                continue
            n = got.get(k)
            if n is None or n[:2] != v[:2]:
                at = c.locate(v[2], v[3])
                p = c._to_xy([v[2]], [v[3]])[0]
                edge = float(np.hypot(*(c.xy - p).T).min())
                diff.append((k, v[:2], n[:2] if n else None, at and round(min(abs(at[0] - s) for s in cuts), 1),
                             round(edge, 1)))
        print(f"{len(old)} footprints compared, {sum(v[0] is not None for v in old.values())} ours before, "
              f"{sum(v[0] is not None for v in got.values())} after, {len(diff)} differ")
        print("changes:", Counter((str(d[1][0]), str(d[2][0] if d[2] else None)) for d in diff).most_common(20))
        for d in diff:
            print("  ", d)
        return 1 if diff else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
