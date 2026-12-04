"""Plan views of a park before and after the park ground and tree fill (assets/space/parks.yaml): what the game would
paint and plant, drawn as flat colours (no satellite pixels). Needs MAIN's data: the server's tile cache (read only) for
upstream's canopy trees (its own vegetation.py _build over the cached CHM and WorldCover rasters, no map-layer masks:
about 9 % more trees than the server keeps) and EOX 2023 for the "would this LAWN turn to bare dirt" test.

    .venv\\Scripts\\python.exe -W ignore tools/parks_plan.py <out dir> <park id> [<park id> ...]

Light: no Blender, no game. Run from the worktree root so `scl` is this checkout's.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from shapely.geometry import shape

from urbiq import parkfill, parks

ROOT = Path(__file__).resolve().parents[1]
MAIN = next(p for p in (ROOT, *ROOT.parents) if (p / "data" / "bne-cache").is_dir())
SERVER = MAIN / "upstream" / "server"
CACHE = MAIN / "data" / "bne-cache"


def upstream_trees(poly):
    """(lon, lat) of upstream's canopy trees inside a park polygon: vegetation._build over the cached rasters."""
    import os
    import shutil
    import tempfile
    import types
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(SERVER))
    import mapcells
    import maprasters
    import netfetch
    import vegetation
    raw = Path(tempfile.mkdtemp(prefix="parks_plan_")) / "raw"
    for sub in ("chm", "worldcover"):
        shutil.copytree(CACHE / "mapdata" / "raw" / sub, raw / sub)
    rasters = maprasters.Rasters(str(raw), netfetch.Fetcher(), None)

    class MD:
        release = "stub"

        def cell(self, key, layers=()):
            ck = mapcells.CellKey(*key)
            return types.SimpleNamespace(bounds=ck.bounds(), key=ck, center=ck.center(), layers={
                k: (rasters.canopy(ck) if k == "canopy" else rasters.worldcover(ck)) for k in layers
                if k in ("canopy", "landcover")})

    veg = vegetation.Vegetation(MD(), None)
    x0, y0, x1, y1 = poly.bounds
    ax, ay = mapcells.tile_xy(np.array([y0, y1]), np.array([x0, x1]))
    lon, lat = [], []
    for x in range(int(np.floor(ax.min())), int(np.floor(ax.max())) + 1):
        for y in range(int(np.floor(ay.min())), int(np.floor(ay.max())) + 1):
            it = veg._build(x, y)
            m = (it.kind == 0) & shapely.contains_xy(poly, it.lon, it.lat)
            lon += it.lon[m].tolist()
            lat += it.lat[m].tolist()
    shutil.rmtree(raw.parent, ignore_errors=True)
    return np.array(lon), np.array(lat)


def main(out, ids):
    from pipeline import parks as pp
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    lawns = json.loads((ROOT / "packs/scl/space/lawns.geojson").read_text(encoding="utf-8"))["features"]
    lg = [shape(f["geometry"]) for f in lawns]
    ltree = shapely.STRtree(lg)
    osm = np.array([p[:2] for p in json.loads((ROOT / "packs/scl/space/trees.json").read_text(encoding="utf-8"))["points"]])
    P = {p["id"]: p for p in parks.parks()}
    for pid in ids:
        p = P[pid]
        poly = p["poly"]
        ha = p["area_m2"] / 1e4
        lawn = shapely.union_all([lg[i] for i in ltree.query(poly, predicate="intersects")]).intersection(poly)
        x0, y0, x1, y1 = poly.bounds
        step = 8.0
        gx, gy = np.meshgrid(np.arange(x0, x1, step / parkfill.KX), np.arange(y0, y1, step / parkfill.KY))
        gx, gy = gx.ravel(), gy.ravel()
        inl = shapely.contains_xy(lawn, gx, gy)
        gx, gy = gx[inl], gy[inl]
        n = 2.0 ** 14
        fx, fy = (gx + 180) / 360 * n, (0.5 - np.arcsinh(np.tan(np.radians(gy))) / (2 * np.pi)) * n
        green = np.zeros(len(gx), bool)
        for a, b in set(zip(np.floor(fx).astype(int).tolist(), np.floor(fy).astype(int).tolist())):
            t = pp._eox(a, b)
            m = (np.floor(fx).astype(int) == a) & (np.floor(fy).astype(int) == b)
            if t is None:
                green[m] = True
                continue
            c = t[np.clip(((fy[m] - b) * 256).astype(int), 0, 255), np.clip(((fx[m] - a) * 256).astype(int), 0, 255)]
            green[m] = (2 * c[:, 1] - c[:, 0] - c[:, 2]) > pp.LAWN_GREEN
        ulon, ulat = upstream_trees(poly)
        m = shapely.contains_xy(poly, osm[:, 0], osm[:, 1])
        exl, exa = np.r_[ulon, osm[m, 0]], np.r_[ulat, osm[m, 1]]
        sites = [s for s in parkfill.sites(x0, y0, x1, y1, exl, exa) if shapely.contains_xy(poly, s[0], s[1])]
        cfg = json.loads(json.dumps(__import__("yaml").safe_load((ROOT / "packs/scl/space/parks.yaml").read_text(encoding="utf-8"))))["grass"]
        dry = p["kind"] == "park" and p["green"] is not None and p["green"] < cfg["max_green"] and p["area_m2"] >= cfg["min_m2"]
        fig, axs = plt.subplots(1, 2, figsize=(14, 7.4))
        X = lambda lo, la: parkfill.to_xy(lo, la)                                        # noqa: E731
        bx0, by0 = X(x0, y0)
        bx1, by1 = X(x1, y1)
        cell = (step * 6.4 * 72 / max(bx1 - bx0, by1 - by0) * 1.08) ** 2                # (points^2 of one 8 m square)
        for ax, after in zip(axs, (False, True)):
            ring = np.array(poly.exterior.coords)
            ax.fill(*X(ring[:, 0], ring[:, 1]), color="#eeeeee", zorder=0)
            px, py = X(gx, gy)
            if after and dry:
                ax.scatter(px, py, s=cell, marker="s", c="#4f9d3a", lw=0, zorder=1)
            else:
                ax.scatter(px[green], py[green], s=cell, marker="s", c="#8fc46a", lw=0, zorder=1)
                ax.scatter(px[~green], py[~green], s=cell, marker="s", c="#c9b48a", lw=0, zorder=1)
            ax.scatter(*X(ulon, ulat), s=5, c="#14501f", zorder=3, label=f"upstream canopy trees {len(ulon)}")
            ax.scatter(*X(osm[m, 0], osm[m, 1]), s=8, c="#2b4bd9", zorder=4, label=f"OSM trees {int(m.sum())}")
            if after:
                ax.scatter(*X(np.array([s[0] for s in sites]), np.array([s[1] for s in sites])), s=7, c="#e0402a", zorder=5,
                           label=f"added by the fill {len(sites)}")
            ax.set_aspect("equal")
            ax.set_xticks([])
            ax.set_yticks([])
            ax.legend(loc="lower right", fontsize=8)
            ground = ("GRASS everywhere (dry park)" if dry else "LAWN; tan = turns to bare dirt (photo not green)") if after else \
                "LAWN; tan = turns to bare dirt (photo not green)"
            tot = len(ulon) + int(m.sum()) + (len(sites) if after else 0)
            ax.set_title(f"{'After' if after else 'Before'}: {tot / ha:.0f} trees/ha, {ground}", fontsize=10)
        fig.suptitle(f"{p['name'] or pid} ({pid}), {ha:.1f} ha, {green.mean():.0%} of its lawn green in the satellite pixel",
                     fontsize=12)
        plt.tight_layout()
        fig.savefig(out / f"plan_{pid}.png", dpi=75)
        plt.close(fig)
        print(pid, p["name"], f"{ha:.1f} ha", "upstream", len(ulon), "osm", int(m.sum()), "added", len(sites), "dry", dry,
              f"green {green.mean():.2f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
