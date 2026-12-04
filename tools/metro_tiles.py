"""Build the Metro viaduct's pieces (adapter/metro.py) for road tiles round a point, without the game, on flat ground,
through a patched upstream clone; print triangles and seconds per tile; --obj writes them (and the carriageways, as
flat dark ribbons) as one OBJ + JSON of cameras for tools/render/metro_render.py.

    .venv\\Scripts\\python.exe tools/metro_tiles.py --upstream <patched clone> --lat -33.50795 --lon -70.61245
        [--tiles -1,0 0,0] [--obj out/metro/pedrero.obj]
"""
import os
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[1])    # the main checkout (data/, out/, upstream/, .venv/)
GROUND_Z = 550.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", required=True)
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--tiles", nargs="+", default=["-1,0", "0,0"])
    ap.add_argument("--cache", default=str(MAIN / "data" / "bne-cache"))
    ap.add_argument("--obj")
    a = ap.parse_args()
    sys.path[:0] = [str(ROOT), str(Path(a.upstream) / "server")]
    import geodesy
    import mapdata
    import netfetch
    import sclmetro
    import sclspace
    from urbiq import lint

    md = mapdata.MapData(a.cache, fetcher=netfetch.Fetcher())
    frame = geodesy.EnuFrame(a.lat, a.lon, GROUND_Z)
    ground = lambda xy: np.full(len(np.atleast_2d(xy)), GROUND_Z)
    V, UV, F, roads = [], [], [], []
    for t in a.tiles:
        tx, ty = (int(v) for v in t.split(","))
        t0 = time.perf_counter()
        m = sclmetro.with_metro(None, frame, tx, ty, ground, md)
        dt = time.perf_counter() - t0
        print(json.dumps({"tile": [tx, ty], "tris": 0 if m is None else int(len(m[1])), "s": round(dt, 3)}), flush=True)
        if m is not None:
            P = m[0] + np.array([tx * 256.0, ty * 256.0, -GROUND_Z])
            n0 = len(V)
            V += P.tolist()
            UV += np.asarray(m[2]).tolist()
            F += (np.asarray(m[1]) + n0).tolist()
        box = (tx * 256.0, ty * 256.0, tx * 256.0 + 256, ty * 256.0 + 256)
        import shapely
        g = lint.carriageways(sclspace.road_lines(frame, box, md)).intersection(shapely.box(*box))
        roads.append(g)
    if a.obj:
        import shapely
        out = Path(a.obj)
        out.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"mtllib {out.stem}.mtl"]
        lines += [f"v {x:.3f} {y:.3f} {z:.3f} 1 1 1" for x, y, z in V]
        lines += [f"vt {u:.5f} {v:.5f}" for u, v in UV]
        lines += ["usemtl bne_urbiq_scl_metro"] + [f"f {i + 1}/{i + 1} {j + 1}/{j + 1} {k + 1}/{k + 1}" for i, j, k in F]
        tri = shapely.constrained_delaunay_triangles(shapely.union_all(roads))
        nv = len(V)
        rv, rf = [], []
        for t in getattr(tri, "geoms", []):
            c = list(t.exterior.coords)[:3]
            rf.append([nv + len(rv) + 1, nv + len(rv) + 2, nv + len(rv) + 3])
            rv += [(x, y, 0.02) for x, y in c]
        lines += [f"v {x:.3f} {y:.3f} {z:.3f} 1 1 1" for x, y, z in rv]
        lines += ["vt 0 0", "usemtl scl_road"] + [f"f {i}/{len(UV) + 1} {j}/{len(UV) + 1} {k}/{len(UV) + 1}"
                                                   for i, j, k in rf]
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        out.with_suffix(".mtl").write_text("newmtl bne_urbiq_scl_metro\nnewmtl scl_road\n", encoding="utf-8")
        Vn = np.asarray(V)
        c = Vn.mean(0)
        out.with_suffix(".json").write_text(json.dumps({"ground_z": 0.0, "cameras": {
            "aerial": {"loc": [float(c[0]) - 140, float(c[1]) - 160, 110.0], "target": [float(c[0]), float(c[1]), 5.0],
                       "lens": 30},
            "street": {"loc": [float(c[0]) + 70, float(c[1]) - 110, 1.6], "target": [float(c[0]), float(c[1]), 8.0],
                       "lens": 22}}}), encoding="utf-8")
        print("wrote", out)


if __name__ == "__main__":
    main()
