"""Build BeamNG.Earth building tiles without the game, through upstream's own code (patched or not).

    .venv\\Scripts\\python.exe tools/build_tiles.py --lat -33.4429 --lon -70.6506 --radius 1 [--obj out/tiles]

Builds the (2 * radius + 1)^2 road tiles (256 m each) around the point on flat ground and prints, per tile:
buildings, how many are Santiago designs, triangles (full detail) and seconds. Map data is downloaded into
data/bne-cache (its own cache, not the game's). --obj writes each tile's mesh as OBJ for a look in Blender.
--digest prints a hash of all geometry, to compare two runs, and (without --no-extras) `digest_space`, a hash of the
public-space extras below (the paving mesh, the kit rows, the vegetation rows).

Budget fields per tile (see docs/progress/10-budget): wall_tris / sign_tris (front walls and shop signs, counted as
they are drawn, inside tris), by_mat (tris per material), and what the game's road tile adds, built here by calling
the same functions on the same box over flat ground: paving_tris / paving_s (sclspace.with_paving on an empty road
mesh, so roads are not cut out: an upper bound), kit_rows (sclspace.rows, by group), veg_rows (vegetation.tile_items
with the cached cells, by group). Not measured: upstream's own furniture rows, road mesh, sky / far meshes.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import budget_count as bc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GROUND_Z = 550.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--radius", type=int, default=0)
    ap.add_argument("--upstream", default=str(ROOT / "upstream"))
    ap.add_argument("--cache", default=str(ROOT / "data" / "bne-cache"))
    ap.add_argument("--obj")
    ap.add_argument("--json")
    ap.add_argument("--digest", action="store_true")
    ap.add_argument("--no-extras", action="store_true", help="skip the paving / kit / vegetation measurements")
    ap.add_argument("--doors", action="store_true", help="run the road build and buildings.doors first, as the game's "
                    "road tile does (front walls need it; it changes the meshes, so not with --digest checks)")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.upstream) / "server"))
    import buildings as b
    import geodesy
    import mapdata
    import netfetch
    import mapcells
    import roads
    import sclspace
    import vegetation
    from urbiq import frontwall
    from urbiq.signs import sign

    Path(a.cache).mkdir(parents=True, exist_ok=True)
    md = mapdata.MapData(a.cache, fetcher=netfetch.Fetcher())
    frame = geodesy.EnuFrame(a.lat, a.lon, GROUND_Z)

    def ground(lat, lon):
        return np.full(np.shape(lat), GROUND_Z)

    drawn = {"wall": 0, "sign": 0}
    bc.count_calls(frontwall, "draw", drawn, "wall")
    bc.count_calls(sign, "draw", drawn, "sign")
    veg = vegetation.Vegetation(md, a.cache)
    names = sclspace.veg_groups([[len(vegetation.GROUPS)]])       # (the stock groups, then ours)
    w = b.road_tile_items(frame, -a.radius, -a.radius, md, ground)      # (untimed: one-off loads of the first tile)
    if a.doors:
        _doors(b, roads, mapcells, md, frame, -a.radius, -a.radius, ground, w[0])
    space = hashlib.sha256()
    if not a.no_extras:
        _extras(frame, -a.radius, -a.radius, ground, sclspace, vegetation, roads, veg, [])
    digest, rows = hashlib.sha256(), []
    for tx in range(-a.radius, a.radius + 1):
        for ty in range(-a.radius, a.radius + 1):
            drawn.update(wall=0, sign=0)
            t0 = time.perf_counter()
            items, _custom = b.road_tile_items(frame, tx, ty, md, ground)
            tp = time.perf_counter()
            roads_s, doors_s = _doors(b, roads, mapcells, md, frame, tx, ty, ground, items) if a.doors else (0.0, 0.0)
            t1 = time.perf_counter()
            specs = [it[0] for it in items]
            parts = b.build_parts([it[:3] for it in items]) if items else []
            t2 = time.perf_counter()
            tris = sum(len(p[2]) for p in parts)
            ours = sum(1 for s in specs if getattr(s, "scl", None))
            rows.append({"tile": [tx, ty], "buildings": len(specs), "scl": ours, "tris": tris,
                         "plan_s": round(tp - t0, 3), "roads_s": roads_s, "doors_s": doors_s, "mesh_s": round(t2 - t1, 3),
                         "wall_tris": drawn["wall"], "sign_tris": drawn["sign"],
                         "by_mat": bc.tris_by_material(parts)})
            if not a.no_extras:
                rows[-1].update(_extras(frame, tx, ty, ground, sclspace, vegetation, roads, veg, names, space))
            rows[-1]["total_s"] = round(sum(rows[-1][k] for k in ("plan_s", "doors_s", "mesh_s", "paving_s", "kit_s", "veg_s")
                                            if k in rows[-1]), 3)
            c = frame.enu_to_geodetic(np.array([tx * 256.0 + 128]), np.array([ty * 256.0 + 128]), np.zeros(1))
            rows[-1]["lat"], rows[-1]["lon"] = round(float(c[0][0]), 6), round(float(c[1][0]), 6)
            print(json.dumps(rows[-1]), flush=True)
            for p in parts:
                for arr in p[:4]:
                    digest.update(np.ascontiguousarray(arr).tobytes())
                digest.update(np.ascontiguousarray(p[5]).tobytes())
            if a.obj and parts:
                _write_obj(Path(a.obj) / f"tile_{tx}_{ty}.obj", parts, tx, ty)
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(rows), encoding="utf-8")
    if a.digest:
        print("digest", digest.hexdigest())
        if not a.no_extras:
            print("digest_space", space.hexdigest())


def _doors(b, roads, mapcells, md, frame, tx, ty, ground, items):
    """What the game's road tile does to the buildings before they are meshed: the tile's road lines (roads.build_tile,
    no landcover: no 'urban main street') and buildings.doors on them (front door, shopfront, the front walls' road gap).
    Returns (seconds of the road build, seconds of doors); the first is not part of the budget."""
    if not items:
        return 0.0, 0.0
    t = time.perf_counter()
    cells = [cd.layers.get("roads") for cd in mapcells.load_cells(md, roads.cells_of_tile(frame, tx, ty), ("roads",))]
    lines = []
    roads.build_tile(frame, tx, ty, cells, ground, None, lines=lines)
    t1 = time.perf_counter()
    b.doors(items, lines, *roads.tile_bbox(tx, ty)[:2], [])
    return round(t1 - t, 3), round(time.perf_counter() - t1, 3)


def _extras(frame, tx, ty, ground, sclspace, vegetation, roads, veg, names, space=None) -> dict:
    """What the game's road tile adds to the buildings, from the same functions on the same box (flat ground). space:
    a hash updated with the paving mesh, the kit rows and the vegetation rows (--digest's digest_space)."""
    box = roads.tile_bbox(tx, ty)
    out = {}
    t = time.perf_counter()
    mesh = sclspace.with_paving(None, frame, box, ground, (box[0], box[1], 0.0))
    out["paving_s"] = round(time.perf_counter() - t, 3)
    out["paving_tris"] = int(len(mesh[1])) if mesh is not None else 0
    if space is not None and mesh is not None:
        for arr in (mesh[0], mesh[1], mesh[2], mesh[4]):
            space.update(np.ascontiguousarray(arr).tobytes())
        space.update(json.dumps(list(mesh[3])).encode())
    t = time.perf_counter()
    kit = sclspace.rows(frame, box, ground, [])
    out["kit_s"] = round(time.perf_counter() - t, 3)
    out["kit_rows"] = bc.rows_by_group(kit, names)
    if space is not None:
        space.update(json.dumps(kit).encode())
    try:
        vegetation.tile_items(frame, tx, ty, veg, lambda k: True, ground)      # (builds the cells: not timed)
        t = time.perf_counter()
        vr = vegetation.tile_items(frame, tx, ty, veg, lambda k: True, ground)
        out["veg_s"] = round(time.perf_counter() - t, 3)
        if vr is not None:
            out["veg_rows"] = bc.rows_by_group(vr, names)
            if space is not None:
                space.update((vr if isinstance(vr, str) else json.dumps(vr, default=float)).encode())
    except Exception as ex:                   # (no canopy data for the cell: say so, go on)
        out["veg_error"] = f"{type(ex).__name__}: {ex}"[:200]
    return out


def _write_obj(path: Path, parts, tx: int, ty: int) -> None:
    """Positions, UVs, vertex colours (the "v x y z r g b" extension) and one group per material."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        base = 0
        for P, UV, T, M, mats, C in (p[:6] for p in parts):
            P = np.asarray(P) + [tx * 256.0, ty * 256.0, 0.0]
            for (x, y, z), c in zip(P, np.asarray(C)):
                f.write(f"v {x:.3f} {y:.3f} {z:.3f} {c[0] / 255:.3f} {c[1] / 255:.3f} {c[2] / 255:.3f}\n")
            for u, v in np.asarray(UV):
                f.write(f"vt {u:.5f} {v:.5f}\n")
            M, T = np.asarray(M), np.asarray(T)
            for mi in np.unique(M):
                f.write(f"usemtl {mats[int(mi)]}\n")
                for i, j, k in T[M == mi] + base + 1:
                    f.write(f"f {i}/{i} {j}/{j} {k}/{k}\n")
            base += len(P)


if __name__ == "__main__":
    main()
