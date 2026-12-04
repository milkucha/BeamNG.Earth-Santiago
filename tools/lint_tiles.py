r"""Tile lint, fidelity check level 1: cheap 2D tests of each built road tile (urbiq/lint.py), any spot of the city.

    .venv\Scripts\python.exe tools/lint_tiles.py --lat -33.4420 --lon -70.6509 [--radius 1] [--json f.json]
    .venv\Scripts\python.exe tools/lint_tiles.py --corridor --out DIR [--step 700] [--extra]   (heavy: tools/heavy.py)
    .venv\Scripts\python.exe tools/lint_tiles.py --report DIR

Per tile, through upstream's own code (patched; --upstream) on flat ground, as tools/build_tiles.py: the buildings
with doors (front walls need them), the road lines and their chunks and road mesh (roads.build_tile, roadmesh.build),
our paving on that mesh (sclspace.with_paving), the ground paint (surface.paint_roads then our ground_under /
ground_over on a 1 m grid), the street kit and the vegetation rows. Then, against the carriageways (each road's
line buffered by its half width, as paint_roads paints the asphalt):
- paving_on_road_m2 (by material), ground_on_road_m2: our paving mesh / our ground paint on a carriageway;
- kit_on_road, trees_on_road: kit rows and tree rows (ours: scl_*) standing on one;
- wall_on_road_m, wall_in_bldg_m: front-wall runs (urbiq/frontwall.py's plan) on a carriageway / inside another
  building's footprint;
- sign_records, sign_boards: the shop-sign records of our buildings and the boards drawn;
- plazas: per mapped plaza (paving.json areas) with its centre in the tile, the ground's relief inside it (the DEM as
  the block samples it, with sclspace.level when the module has it): range, p5-p95, steepest slope, plane slope;
- tris, paving_tris, time_s: the budget (buildings plan + mesh, paving).
--corridor runs one process per spot (tools/build_corridor.py's spots), writes DIR/tiles.jsonl, then the report:
DIR/summary.json, summary.md, plazas.json, hotspots.png.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MAIN = next(d for d in (ROOT, *ROOT.parents) if (d / "upstream" / "server").is_dir() and (d / "data").is_dir())
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
GROUND_Z = 550.0
PLAZA_STEP_M = 4.0


def road_lines(frame, box, feats_list):
    """[(xy (k, 2), half width)] of the carriageways painted near box: surface's own list (roads.road_specs widths)."""
    import surface
    return [(xyz[:, :2], float(sp.width) / 2) for _fid, sp, xyz, _lon in
            surface._roads_list_enu(frame, feats_list, None, None, bounds=box) if getattr(sp, "width", 0)]


def lint_spot(a) -> list:
    sys.path.insert(0, str(Path(a.upstream) / "server"))
    import buildings as b
    import dem as demmod
    import geodesy
    import grading
    import mapcells
    import mapdata
    import netfetch
    import roadmesh
    import roads
    import sclspace
    import surface
    import vegetation
    from urbiq import frontwall, lint
    from urbiq.signs import sign

    md = mapdata.MapData(a.cache, fetcher=netfetch.Fetcher())
    frame = geodesy.EnuFrame(a.lat, a.lon, GROUND_Z)

    def flat(lat, lon):
        return np.full(np.shape(lat), GROUND_Z)

    walls, signs = [], [0, 0]
    plan0, draw0 = frontwall.plan, sign.draw

    def plan(ring, design):
        runs = plan0(ring, design)
        walls.append((np.asarray(ring, np.float64), runs))
        return runs

    def sdraw(sink, p, facade, ring, recs, *k):
        n = draw0(sink, p, facade, ring, recs, *k)
        signs[0] += len(recs or ())
        signs[1] += n
        return n
    frontwall.plan, sign.draw = plan, sdraw
    veg = vegetation.Vegetation(md, a.cache)
    names = sclspace.veg_groups([[len(vegetation.GROUPS)]])
    dem = demmod.Dem(a.cache, fetcher=netfetch.Fetcher())
    zoom = demmod.zoom_for(a.lat, 1.25, demmod.FINE_ZOOM)
    b.road_tile_items(frame, -a.radius, -a.radius, md, flat)       # (one-off loads, untimed)
    plazas = _plazas(sclspace, frame, a.radius)
    rows = []
    for tx in range(-a.radius, a.radius + 1):
        for ty in range(-a.radius, a.radius + 1):
            box = roads.tile_bbox(tx, ty)
            g = lint.Grid(box)
            origin = (box[0], box[1], 0.0)
            walls.clear()
            signs[:] = [0, 0]
            cells = [cd.layers.get("roads") for cd in mapcells.load_cells(md, roads.cells_of_tile(frame, tx, ty),
                                                                          ("roads",))]
            lines = []
            chunks = roads.build_tile(frame, tx, ty, cells, flat, None, lines=lines)
            rmesh = roadmesh.build(frame, chunks, flat, origin, 0.05, clip=box)
            cw = lint.carriageways(road_lines(frame, box, cells))
            road = g.geom(cw)
            t0 = time.perf_counter()
            items, _ = b.road_tile_items(frame, tx, ty, md, flat)
            if items:
                b.doors(items, lines, box[0], box[1], [])
            parts = b.build_parts([it[:3] for it in items]) if items else []
            t1 = time.perf_counter()
            pm = sclspace.with_paving(rmesh, frame, box, flat, origin, **_md_kw(sclspace, md))
            t2 = time.perf_counter()
            r = {"tile": [tx, ty], "buildings": len(items), "tris": int(sum(len(p[2]) for p in parts)),
                 "road_m2": round(g.m2(road))}
            fp = [np.asarray(b.drawn_ring(s), np.float64)[:, :2] + [box[0], box[1]] for s, *_ in items]
            bmask = g.polys([[x] for x in fp])
            # our paving on the carriageways (and in buildings)
            pav, inb, by = 0, 0, {}
            if pm is not None:
                mats = list(pm[3])
                ours = [i for i, m in enumerate(mats) if str(m).startswith("bne_urbiq_scl_paving")]
                sel = np.isin(np.asarray(pm[4]), ours)
                r["paving_tris"] = int(sel.sum())
                P = np.asarray(pm[0], np.float64)[:, :2] + [box[0], box[1]]
                T = np.asarray(pm[1], np.int64)
                for i in ours:
                    k = g.tris(P, T[np.asarray(pm[4]) == i])
                    by[mats[i].replace("bne_urbiq_scl_paving_", "")] = round(g.m2(k & road), 1)
                    pav += g.m2(k & road)
                    inb += g.m2(k & bmask)
            r["paving_on_road_m2"], r["paving_on_road_by"] = round(pav, 1), by
            r["paving_in_bldg_m2"] = round(inb, 1)
            r["time_s"] = round(t1 - t0 + t2 - t1, 3)
            r["paving_s"] = round(t2 - t1, 3)
            r["ground_on_road_m2"] = _ground(surface, sclspace, frame, box, cells, cw, lint)
            # kit and trees on the carriageways
            kit = sclspace.rows(frame, box, flat, [], **_md_kw(sclspace, md, "rows"))
            r["kit_rows"] = len(kit)
            r["kit_on_road"] = int(g.at(road, [k[1:3] for k in kit]).sum()) if kit else 0
            try:
                vr = vegetation.tile_items(frame, tx, ty, veg, lambda k: True, flat) or []
            except Exception as ex:
                vr, r["veg_error"] = [], f"{type(ex).__name__}: {ex}"[:160]
            trees = [v for v in vr if str(names[int(v[0])] if not isinstance(v[0], str) else v[0]).startswith("scl_")]
            r["trees_ours"] = len(trees)
            r["trees_on_road"] = int(g.at(road, [v[1:3] for v in trees]).sum()) if trees else 0
            # front walls
            on_road = in_bldg = 0.0
            nrun = 0
            for ring, runs in walls:
                own = g.polys([[ring + [box[0], box[1]]]])
                for run in runs:
                    nrun += 1
                    A = np.asarray(run.a) + [box[0], box[1]]
                    B = np.asarray(run.b) + [box[0], box[1]]
                    on_road += g.along(road, A, B)
                    in_bldg += g.along(bmask & ~own, A, B)
            r.update(wall_runs=nrun, wall_on_road_m=round(on_road, 1), wall_in_bldg_m=round(in_bldg, 1),
                     sign_records=signs[0], sign_boards=signs[1])
            if a.png:
                _png(Path(a.png) / f"lint_{a.lat:.4f}_{a.lon:.4f}_{tx}_{ty}.png", g, road, bmask, pm, box, walls)
            # plazas with their centre in this tile
            r["plazas"] = {}
            for pid, (cx, cy, rings) in plazas.items():
                if box[0] <= cx < box[2] and box[1] <= cy < box[3]:
                    rel = _relief(frame, rings, dem, zoom, grading, sclspace, lint)
                    if rel:
                        r["plazas"][pid] = rel
            c = frame.enu_to_geodetic(np.array([(box[0] + box[2]) / 2]), np.array([(box[1] + box[3]) / 2]), np.zeros(1))
            r["lat"], r["lon"] = round(float(c[0][0]), 6), round(float(c[1][0]), 6)
            r["in_area"] = bool(sclspace.in_corridor(c[0], c[1])[0])
            print(json.dumps(r), flush=True)
            rows.append(r)
    return rows


def _png(path, g, road, bmask, pm, box, walls):
    """A top view of the tile at the lint's raster: carriageways grey, buildings dark, our paving by material (on a
    carriageway: red), front-wall runs blue. North up."""
    from PIL import Image, ImageDraw
    rgb = np.full((g.h, g.w, 3), 235, np.uint8)
    rgb[road] = (150, 150, 150)
    rgb[bmask] = (60, 60, 70)
    if pm is not None:
        P = np.asarray(pm[0], np.float64)[:, :2] + [box[0], box[1]]
        T, M = np.asarray(pm[1], np.int64), np.asarray(pm[4])
        col = {"maicillo": (215, 170, 90), "adoquin": (120, 140, 200), "paseo": (90, 190, 120)}
        for i, m in enumerate(pm[3]):
            k = str(m).replace("bne_urbiq_scl_paving_", "")
            if k in col:
                mask = g.tris(P, T[M == i])
                rgb[mask] = col[k]
                rgb[mask & road] = (220, 30, 30)
    im = Image.fromarray(rgb[::-1])
    d = ImageDraw.Draw(im)
    for _ring, runs in walls:
        for run in runs:
            a = ((run.a[0]) / g.res, g.h - run.a[1] / g.res)
            b = ((run.b[0]) / g.res, g.h - run.b[1] / g.res)
            d.line([a, b], fill=(30, 60, 230), width=3)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def _md_kw(sclspace, md, fn="with_paving"):
    """The map argument of sclspace.<fn> when this module version takes one (the fix: its carriageway cut)."""
    import inspect
    return {"md": md} if "md" in inspect.signature(getattr(sclspace, fn)).parameters else {}


def _ground(surface, sclspace, frame, box, cells, cw, lint):
    """m2 of our ground paint (ground_under / ground_over over upstream's road paint, 1 m grid) on the carriageways."""
    x0, y0, x1, y1 = box
    xs, ys = np.arange(x0 + 0.5, x1, 1.0), np.arange(y1 - 0.5, y0, -1.0)      # (row 0 north, as the block's)
    X, Y = np.meshgrid(xs, ys)
    la, lo, _ = frame.enu_to_geodetic(X.ravel(), Y.ravel(), np.zeros(X.size))
    la, lo = np.asarray(la).reshape(X.shape), np.asarray(lo).reshape(X.shape)
    feats = [c for c in cells if c is not None]
    base = np.full(X.shape, surface.DIRT, np.uint8)
    idx = surface.paint_roads(base, la, lo, feats, 1.0)
    if getattr(sclspace, "UNDER_ROADS", False):        # (the fix: parks and pedestrian streets under the road paint)
        got = sclspace.ground_over(surface.paint_roads(sclspace.ground_under(base, la, lo), la, lo, feats, 1.0), la, lo)
    else:
        got = sclspace.ground_over(sclspace.ground_under(idx, la, lo), la, lo)
    changed = got != idx
    if not changed.any():
        return 0.0
    g = lint.Grid(box, 1.0)
    on = g.at(g.geom(cw), np.c_[X[changed], Y[changed]])
    return float(on.sum())


def _plazas(sclspace, frame, radius):
    """{id: (centre x, y, rings in the frame)} of paving.json's areas inside the area near the spot's tiles."""
    doc = json.loads((Path(sclspace.SPACE) / "paving.json").read_text(encoding="utf-8"))
    out = {}
    lim = (radius + 1) * 256.0 + 200.0
    for _mat, rings, fid in (x[:3] for x in doc.get("areas", [])):
        o = np.asarray(rings[0], np.float64)
        if not sclspace.in_corridor(o[:, 1], o[:, 0]).any():
            continue
        xy = []
        for ring in rings:
            ring = np.asarray(ring, np.float64)
            e, n, _ = frame.geodetic_to_enu(ring[:, 1], ring[:, 0], np.zeros(len(ring)))
            xy.append(np.c_[np.asarray(e), np.asarray(n)])
        c = xy[0].mean(0)
        if abs(c[0]) < lim and abs(c[1]) < lim:
            out[str(fid)] = (float(c[0]), float(c[1]), xy)
    return out


def _relief(frame, rings, dem, zoom, grading, sclspace, lint):
    """lint.relief of the ground inside rings (frame metres) on a PLAZA_STEP_M grid: the DEM at the block's zoom with
    the terrain bumps, then sclspace.level (the plaza flattening) when the module has it."""
    import shapely
    poly = shapely.Polygon(rings[0], rings[1:])
    x0, y0, x1, y1 = poly.bounds
    xs, ys = np.arange(x0, x1 + 1e-6, PLAZA_STEP_M), np.arange(y0, y1 + 1e-6, PLAZA_STEP_M)
    X, Y = np.meshgrid(xs, ys)
    inside = shapely.contains_xy(poly, X, Y)
    if inside.sum() < 3:
        return None
    la, lo, _ = frame.enu_to_geodetic(X[inside], Y[inside], np.zeros(int(inside.sum())))
    la, lo = np.asarray(la), np.asarray(lo)
    z = np.asarray(dem.sample(la, lo, zoom), np.float64) + grading.terrain_bumps(la, lo)
    if hasattr(sclspace, "level"):
        z = np.asarray(sclspace.level(dem, z, la, lo), np.float64)
    Z = np.full(X.shape, np.nan)
    Z[inside] = z
    out = lint.relief(Z, PLAZA_STEP_M)
    if out:
        out["area_m2"] = round(float(poly.area))
    return out


def corridor(a) -> None:
    import build_corridor
    from urbiq import corridor as corr
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tiles = out / "tiles.jsonl"
    tiles.write_text("", encoding="utf-8")
    for name, s, lat, lon in build_corridor._spots(corr.load(), a.step, a.extra):
        tmp = out / "_spot.json"
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--lat", f"{lat:.6f}", "--lon", f"{lon:.6f}",
                            "--radius", str(a.radius), "--json", str(tmp), "--upstream", a.upstream,
                            "--cache", a.cache],
                           capture_output=True, text=True)
        if r.returncode:
            print(json.dumps({"spot": name, "lat": lat, "lon": lon, "error": r.stderr.strip().splitlines()[-6:]}),
                  flush=True)
            continue
        with open(tiles, "a", encoding="utf-8") as f:
            for x in json.loads(tmp.read_text(encoding="utf-8")):
                x.update(spot=name, spot_chainage=None if s is None else round(s))
                f.write(json.dumps(x) + "\n")
        print(f"spot {name or round(s)} done", flush=True)
    report(out)


def report(out: Path) -> None:
    from urbiq import lint
    rows = [json.loads(x) for x in (out / "tiles.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = [r for r in rows if r.get("in_area", True)]
    s, plazas = lint.summary(rows)
    by = {}
    for r in rows:
        for k, v in (r.get("paving_on_road_by") or {}).items():
            by[k] = round(by.get(k, 0) + v, 1)
    s["paving_on_road_by"] = by
    (out / "summary.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    (out / "plazas.json").write_text(json.dumps(plazas, indent=1), encoding="utf-8")
    worst = sorted(rows, key=lambda r: -lint.score(r))[:15]
    L = [f"# Tile lint ({s['tiles']} tile samples in the area)", "", "| check | total | tiles flagged | worst tile |",
         "|---|---|---|---|"]
    for k in lint.KEYS:
        L.append(f"| {k} | {s[k]} | {s[k + '_tiles']} | {s[k + '_worst']} |")
    L += ["", f"Paving on carriageways by material (m2): {by}",
          f"Shop signs: {s['sign_records']} records, share with a board {s['sign_boards_share']}.",
          f"Plazas: {s['plazas']}, ground range median {s.get('plaza_range_median_m')} m, max "
          f"{s.get('plaza_range_max_m')} m, {s.get('plazas_over_1m')} over 1 m; plane slope median "
          f"{s.get('plaza_plane_slope_median')}.",
          f"Budget: {s['tiles_over_13k']} tiles over 13k (buildings + paving), median {s['tris_median']} tris, "
          f"median {s['time_s_median']} s (buildings + paving), worst paving {s['paving_tris_worst']} tris.",
          "", "## Worst tiles", "", "| lat, lon | spot | score | paving m2 | paint m2 | kit | trees | wall road m | "
          "wall bldg m |", "|---|---|---|---|---|---|---|---|---|"]
    for r in worst:
        L.append(f"| {r['lat']}, {r['lon']} | {r.get('spot', '')} | {lint.score(r):.0f} | {r['paving_on_road_m2']} | "
                 f"{r['ground_on_road_m2']} | {r['kit_on_road']} | {r['trees_on_road']} | {r['wall_on_road_m']} | "
                 f"{r['wall_in_bldg_m']} |")
    big = sorted(plazas.items(), key=lambda kv: -kv[1]["range_m"])[:12]
    L += ["", "## Plazas with the most relief", "", "| id | area m2 | range m | p5-p95 m | max slope | plane slope |",
          "|---|---|---|---|---|---|"]
    L += [f"| {k} | {p.get('area_m2')} | {p['range_m']} | {p['p5_p95_m']} | {p['max_slope']} | {p['plane_slope']} |"
          for k, p in big]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    lint.hotspot_map(rows, out / "hotspots.png", f"Tile lint: {out.name}")
    print("\n".join(L[:14]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--radius", type=int, default=1)
    ap.add_argument("--upstream", default=str(MAIN / "upstream"))
    ap.add_argument("--cache", default=str(MAIN / "data" / "bne-cache"))
    ap.add_argument("--json")
    ap.add_argument("--png", help="directory for a top view of each tile")
    ap.add_argument("--corridor", action="store_true")
    ap.add_argument("--step", type=float, default=700.0)
    ap.add_argument("--extra", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--report")
    a = ap.parse_args()
    if a.report:
        return report(Path(a.report))
    if a.corridor:
        return corridor(a)
    rows = lint_spot(a)
    if a.json:
        Path(a.json).write_text(json.dumps(rows), encoding="utf-8")


if __name__ == "__main__":
    main()
