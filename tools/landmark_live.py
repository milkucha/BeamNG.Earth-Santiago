"""The live map's footprints round a point or a landmark, as BeamNG.Earth reads them (MAIN/upstream's mapdata, its
cache in MAIN/data/bne-cache), and which Santiago landmark each matches (santiago.landmark_of with this checkout's urbiq).

    .venv\\Scripts\\python.exe tools\\landmark_live.py KEY [KEY ...]           each landmark: the building it matches
    .venv\\Scripts\\python.exe tools\\landmark_live.py --at LAT LON [--r 80]   every building within r m of a point

Prints per building: its id, name, area (m2), the mean of its outer ring's vertices (the match point) and the
landmark it matches. Writes nothing."""
import os
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[1])    # the main checkout (data/, out/, upstream/, .venv/)
sys.path.insert(0, str(MAIN / "upstream" / "server"))
sys.path.insert(0, str(ROOT))           # (this checkout's urbiq before upstream's copy)


def around(lat, lon, r):
    import geodesy
    import mapdata
    import mapgeom
    import netfetch
    import roads
    import santiago
    md = mapdata.MapData(str(MAIN / "data" / "bne-cache"), fetcher=netfetch.Fetcher())
    frame = geodesy.EnuFrame(lat, lon, 0.0)
    keys = set()
    for tx in (-1, 0):
        for ty in (-1, 0):
            keys.update(roads.cells_of_tile(frame, tx, ty, margin=0.0))
    out, seen = [], set()
    for k in sorted(keys):
        f = md.cell(k, layers=("buildings",), kind="demand").layers.get("buildings")
        if f is None or len(f.kind) == 0:
            continue
        ids = getattr(f, "ids", None)
        for i in range(len(f.kind)):
            key = str(ids[i]) if ids is not None else None
            if key in seen:
                continue
            seen.add(key)
            parts = f.parts(i)
            if not parts or not parts[0]:
                continue
            e, n = mapgeom.enu_xy(f, frame, np.asarray(parts[0][0], np.float64))
            cx, cy = float(e[:-1].mean()), float(n[:-1].mean())
            if math.hypot(cx, cy) > r:
                continue
            area = abs(float(np.dot(e[:-1], n[1:]) - np.dot(e[1:], n[:-1]))) / 2.0
            la, lo, _ = frame.enu_to_geodetic(np.array([cx]), np.array([cy]), np.zeros(1))
            name = f.attrs.get("name")[i] if f.attrs.get("name") is not None else None
            out.append({"id": key, "name": name, "area_m2": round(area), "match": [round(float(la[0]), 7),
                        round(float(lo[0]), 7)], "dist_m": round(math.hypot(cx, cy), 1),
                        "landmark": santiago.landmark_of(frame, cx, cy, e, n),
                        "ring_lonlat": [[round(float(a), 7), round(float(b), 7)] for a, b in
                                        zip(*frame.enu_to_geodetic(e, n, np.zeros(len(e)))[1::-1])]})
    return sorted(out, key=lambda o: o["dist_m"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--at", nargs=2, type=float)
    ap.add_argument("--r", type=float, default=80.0)
    ap.add_argument("--rings", help="write {key: ring [[lon, lat], ...]} of the matched buildings to this json")
    a = ap.parse_args()
    from urbiq import landmarks
    if a.at:
        for o in around(*a.at, a.r):
            o.pop("ring_lonlat")
            print(json.dumps(o, ensure_ascii=False))
        return
    rings = {}
    for k in a.keys:
        e = landmarks.entry(k)
        hit = [o for o in around(*e["match"], 60.0) if o["landmark"] == k]
        if not hit:
            print(json.dumps({"key": k, "matched": None}))
            continue
        o = hit[0]
        rings[k] = o.pop("ring_lonlat")
        print(json.dumps({"key": k, **o, "yaml_area_m2": e["area_m2"]}, ensure_ascii=False))
    if a.rings:
        Path(a.rings).write_text(json.dumps(rings), encoding="utf-8")


if __name__ == "__main__":
    main()
