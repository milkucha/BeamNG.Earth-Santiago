"""What a Santiago landmark becomes in BeamNG.Earth's far packs and skyline, before and after the far patch
(tools/far_landmarks_patch.py): plans the landmark as tile_buildings would (its outline in the tile frame, attrs
carrying _scl_landmark / _scl_location), then builds it with the stock buildings.py (MAIN/upstream, patched by
adapter/apply.py) and with the scratch copy carrying the far patch, through far_tile's mesh (build_parts lite),
pack_meshes ("sky", the default) and the skyline (_sky_simplify + _sky_mesh). Prints vertices, triangles, top and
the width at the foot and near the top (a box keeps its width; the model tapers). Runs in a child process per
module so the two buildings.py never meet; writes nothing in MAIN.

    .venv\\Scripts\\python.exe tools\\far_landmarks_check.py [costanera titanium ...]
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[1])    # the main checkout (data/, out/, upstream/, .venv/)
SERVER = MAIN / "upstream" / "server"

CHILD = r'''
import importlib.util, json, sys, copy
import numpy as np
mod_path, server, keys, root_dir = sys.argv[1], sys.argv[2], sys.argv[3].split(","), sys.argv[4]
sys.path.insert(0, server)
sys.path.insert(0, root_dir)          # (this checkout's urbiq and packs: the landmarks as they are now)
spec_ = importlib.util.spec_from_file_location("buildings", mod_path)
bld = importlib.util.module_from_spec(spec_)
sys.modules["buildings"] = bld
spec_.loader.exec_module(bld)
import santiago
from urbiq import landmarks
out = {}
for key in keys:
    e = landmarks.entry(key)
    lat, lon = e["match"]
    if e.get("outline"):
        ll = np.asarray(e["outline"], float)
        kx = 111320.0 * np.cos(np.radians(lat))
        ring = np.column_stack([(ll[:, 1] - lon) * kx, (ll[:, 0] - lat) * 111320.0]) + 128.0
    else:
        import duckdb, shapely
        wkb, = duckdb.sql(f"select geometry from '{server}/../../data/buildings/buildings.parquet' "
                          f"where id='{e['overture_id']}'").fetchone()
        g = shapely.from_wkb(bytes(wkb)); g = max(getattr(g, "geoms", [g]), key=lambda p: p.area)
        r = np.asarray(g.exterior.coords)[:-1, :2]
        kx = 111320.0 * np.cos(np.radians(lat))
        ring = np.column_stack([(r[:, 0] - lon) * kx, (r[:, 1] - lat) * 111320.0]) + 128.0
    ring = bld.clean_ring(ring)
    at = {"class": "", "height": landmarks.height(key), "_scl_landmark": key, "_scl_location": (lat, lon),
          "seed_id": "scl:" + key}
    sp = bld.plan(ring, at, 0, lat, lon)
    if sp.scl is None or sp.scl.landmark != key:
        out[key] = {"error": "not planned as the landmark (is it in this install's pack?)"}
        continue
    items = [(sp, 0.0, 0.0)]
    def stats(meshes):
        if not meshes:
            return None
        P = np.vstack([np.asarray(m[0]) for m in meshes]); T = sum(len(m[2]) for m in meshes)
        top = float(P[:, 2].max())
        def width(z, tol):
            q = P[np.abs(P[:, 2] - z) < tol][:, :2]
            return round(float(np.ptp(q[:, 0]) + np.ptp(q[:, 1])) / 2, 1) if len(q) else None
        return {"verts": int(len(P)), "tris": int(T), "top": round(top, 1), "width_foot": width(float(P[:, 2].min()), 0.5),
                "width_0.9": width(0.9 * top, 0.06 * top)}
    far = bld.build_parts(items, lite=True)
    pack = bld.pack_meshes([(copy.copy(sp), 0.0, 0.0)], "sky")
    sky_items = bld._sky_simplify([(copy.copy(sp), 0.0, 0.0)], copy=True)
    sky = bld._sky_mesh(sky_items)
    out[key] = {"far_tile (lite)": stats(far), "pack (sky style)": stats(pack), "skyline": stats(sky)}
print(json.dumps(out))
'''


def run(mod_path, keys):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([str(MAIN / ".venv" / "Scripts" / "python.exe"), "-c", CHILD, str(mod_path), str(SERVER),
                        ",".join(keys), str(ROOT)], cwd=str(SERVER), env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(r.stderr[-3000:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def main():
    keys = sys.argv[1:] or ["costanera", "titanium", "telefonica"]
    sys.path.insert(0, str(ROOT / "tools"))
    import far_landmarks_patch as fp
    scratch = fp.scratch(ROOT / "out" / "far_patch")
    before = run(SERVER / "buildings.py", keys)
    after = run(scratch, keys)
    for k in keys:
        print(f"== {k}")
        for what in ("far_tile (lite)", "pack (sky style)", "skyline"):
            print(f"  {what:18s} stock: {before[k].get(what) if 'error' not in before[k] else before[k]}")
            print(f"  {'':18s} patch: {after[k].get(what) if 'error' not in after[k] else after[k]}")


if __name__ == "__main__":
    main()
