"""The live map's building footprints in a box, straight from Overture (the release BeamNG.Earth pins), for a landmark
that lies where MAIN's `data/bne-cache` has no cells yet. Writes only the file you name; touches nothing in MAIN.

    .venv\\Scripts\\python.exe tools\\landmark_outlines.py --bbox W S E N                  list every footprint
    .venv\\Scripts\\python.exe tools\\landmark_outlines.py --bbox W S E N --name terminal  only names matching
    .venv\\Scripts\\python.exe tools\\landmark_outlines.py --bbox W S E N --out packs/scl/tests/landmarks/<batch>_outlines.json
        --key terminal_2=<overture id> --key tower=<overture id> --near 150

--out writes the fixture the landmark tests read (same shape as packs/scl/tests/landmarks/lx_outlines.json): `keys` {key: {id,
centre (the ring's vertex mean: the landmark's `match`), outline [[lat, lon], ...], area_m2, name}} and `near` {id:
outline} for every other footprint within --near m of a key's centre (the wrong-key check). Overture data is
ODbL (OSM-derived) or CC BY 4.0: say so in the test's docstring.
"""
import os
import argparse
import gzip
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[1])    # the main checkout (data/, out/, upstream/, .venv/)
STAC = MAIN / "upstream" / "server" / "overture_stac_2026-10-21.0.json.gz"


def files(bbox):
    idx = json.load(gzip.open(STAC, "rt", encoding="utf-8"))
    w, s, e, n = bbox
    urls = [src[0] for _, bb, src, _ in idx["collections"]["buildings/building"]["files"]
            if bb[0] <= e and bb[2] >= w and bb[1] <= n and bb[3] >= s]
    return idx["release"], urls


def fetch(bbox):
    """[(id, name, class, height, num_floors, ring [[lon, lat], ...])] of every footprint whose box meets bbox."""
    import duckdb
    import shapely
    release, urls = files(bbox)
    w, s, e, n = bbox
    con = duckdb.connect()
    con.execute("SET threads=2; SET memory_limit='2GB'; INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial")
    src = ", ".join(f"'{u}'" for u in urls)
    rows = con.execute(f"""SELECT id, names."primary", class, height, num_floors, ST_AsWKB(geometry)
        FROM read_parquet([{src}]) WHERE bbox.xmin <= {e} AND bbox.xmax >= {w} AND bbox.ymin <= {n} AND bbox.ymax >= {s}
        """).fetchall()
    out = []
    for i, name, cls, h, nf, wkb in rows:
        g = shapely.from_wkb(bytes(wkb))
        for p in ([g] if g.geom_type == "Polygon" else list(g.geoms)):
            out.append((i, name, cls, h, nf, [list(c) for c in p.exterior.coords]))
    print(f"Overture {release}: {len(out)} footprints in the box", file=sys.stderr)
    return out


def metrics(ring):
    lat0 = sum(p[1] for p in ring[:-1]) / (len(ring) - 1)
    lon0 = sum(p[0] for p in ring[:-1]) / (len(ring) - 1)
    kx = 111320.0 * math.cos(math.radians(lat0))
    xy = [((p[0] - lon0) * kx, (p[1] - lat0) * 111320.0) for p in ring]
    a = abs(sum(xy[i][0] * xy[i + 1][1] - xy[i + 1][0] * xy[i][1] for i in range(len(xy) - 1))) / 2.0
    return lat0, lon0, a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bbox", nargs=4, type=float, required=True, metavar=("W", "S", "E", "N"))
    ap.add_argument("--name", help="only footprints whose name contains this (case-insensitive)")
    ap.add_argument("--min-area", type=float, default=0.0)
    ap.add_argument("--out")
    ap.add_argument("--key", action="append", default=[], help="landmark_key=overture_id (repeat)")
    ap.add_argument("--near", type=float, default=150.0)
    a = ap.parse_args()
    rows = fetch(tuple(a.bbox))
    info = {}
    for i, name, cls, h, nf, ring in rows:
        la, lo, ar = metrics(ring)
        info[i] = dict(id=i, name=name, cls=cls, height=h, floors=nf, area_m2=round(ar), centre=[round(la, 7), round(lo, 7)],
                       outline=[[round(p[1], 7), round(p[0], 7)] for p in ring])
    if not a.out:
        for o in sorted(info.values(), key=lambda o: -o["area_m2"]):
            if o["area_m2"] >= a.min_area and (not a.name or a.name.lower() in (o["name"] or "").lower()):
                print(json.dumps({k: o[k] for k in ("id", "name", "cls", "height", "floors", "area_m2", "centre")},
                                 ensure_ascii=False))
        return
    keys = dict(k.split("=", 1) for k in a.key)
    fix = {"keys": {}, "near": {}}
    for k, i in keys.items():
        o = info[i]
        fix["keys"][k] = {"id": i, "centre": o["centre"], "outline": o["outline"], "area_m2": o["area_m2"],
                          "name": o["name"]}
    for i, o in info.items():
        if i in keys.values():
            continue
        for k in fix["keys"].values():
            kx = 111320.0 * math.cos(math.radians(k["centre"][0]))
            if math.hypot((o["centre"][1] - k["centre"][1]) * kx, (o["centre"][0] - k["centre"][0]) * 111320.0) <= a.near:
                fix["near"][i] = o["outline"]
                break
    Path(a.out).write_text(json.dumps(fix, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {a.out}: {len(fix['keys'])} keys, {len(fix['near'])} neighbours")


if __name__ == "__main__":
    main()
