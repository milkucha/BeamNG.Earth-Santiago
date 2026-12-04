r"""Archetype map of the whole area from open data: every footprint of the area's parquet is
classified from the live map's own attributes and zones_open.json, and drawn as the dominant archetype per CELL metres.

    .venv\Scripts\python.exe tools/classify_area_map.py --parquet <data root>\buildings\buildings.parquet [--out out/classify_area]
        [--cache out/classify_area/designs.json] [--cell 150]

Writes map.png (dominant archetype per cell), zones.png (the open zone type per cell), stats.md (archetype shares per
comuna and per zone type). Counts and colours only.
"""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "pipeline"))
from urbiq import area, classify  # noqa: E402
from area_equiv import designs  # noqa: E402
import geo  # noqa: E402


def palette(names: list[str]) -> dict:
    import matplotlib
    cm = matplotlib.colormaps["tab20"]
    return {n: cm(i % 20) for i, n in enumerate(names)}


def main() -> int:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", required=True)
    ap.add_argument("--out", default=str(ROOT / "out" / "classify_area"))
    ap.add_argument("--cache")
    ap.add_argument("--cell", type=float, default=150.0)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cache = Path(a.cache) if a.cache else None
    if cache and cache.exists():
        got = json.loads(cache.read_text(encoding="utf-8"))
    else:
        got = designs(a.parquet)
        if cache:
            cache.write_text(json.dumps(got), encoding="utf-8")
    rows = [(v[0], v[2], v[3]) for v in got.values() if v[0]]
    arch = np.array([r[0] for r in rows], object)
    lat, lon = np.array([r[1] for r in rows]), np.array([r[2] for r in rows])
    print(len(got), "footprints,", len(rows), "ours")
    x, y = (np.asarray(v) for v in geo.lonlat_to_xy(lon, lat))
    names = sorted(set(arch))
    col = palette(names)
    cell = a.cell
    x0, y0 = x.min(), y.min()
    ix, iy = ((x - x0) // cell).astype(int), ((y - y0) // cell).astype(int)
    nx, ny = ix.max() + 1, iy.max() + 1
    cnt = defaultdict(Counter)
    for i, j, k in zip(ix.tolist(), iy.tolist(), arch.tolist()):
        cnt[(i, j)][k] += 1
    img = np.ones((ny, nx, 4))
    for (i, j), c in cnt.items():
        img[j, i] = col[c.most_common(1)[0][0]]
    fig, ax = plt.subplots(figsize=(14, 12))
    ax.imshow(img, origin="lower", extent=(x0, x0 + nx * cell, y0, y0 + ny * cell), interpolation="nearest")
    ax.legend(handles=[Patch(color=col[n], label=f"{n} ({(arch == n).sum()})") for n in names], loc="lower left",
              fontsize=7, ncol=2)
    ax.set_title("Dominant archetype per %d m cell, open data" % cell)
    ax.set_aspect("equal")
    ax.set_axis_off()
    fig.savefig(out / "map.png", dpi=90, bbox_inches="tight")
    # zones
    props, _ = area.zones()
    gx = x0 + (np.arange(nx) + 0.5) * cell
    gy = y0 + (np.arange(ny) + 0.5) * cell
    GX, GY = np.meshgrid(gx, gy)
    glon, glat = geo.xy_to_lonlat(GX.ravel(), GY.ravel())
    zi = area.zones_at(glat, glon).reshape(GX.shape)
    ztypes = sorted({p["type"] for p in props})
    zc = palette(ztypes)
    zimg = np.ones((ny, nx, 4))
    for k, p in enumerate(props):
        zimg[zi == k] = zc[p["type"]]
    fig, ax = plt.subplots(figsize=(14, 12))
    ax.imshow(zimg, origin="lower", extent=(x0, x0 + nx * cell, y0, y0 + ny * cell), interpolation="nearest")
    ax.legend(handles=[Patch(color=zc[t], label=t) for t in ztypes], loc="lower left", fontsize=7, ncol=2)
    ax.set_title("Zone type (corridor zones, then zones_open.json)")
    ax.set_aspect("equal")
    ax.set_axis_off()
    fig.savefig(out / "zones.png", dpi=90, bbox_inches="tight")
    # stats
    by_comuna, by_zone = defaultdict(Counter), defaultdict(Counter)
    for aa, la, lo in rows:
        z = area.zone_at(la, lo) or {}
        by_comuna[z.get("comuna") or "(corridor)"][aa] += 1
        by_zone[z.get("type") or "(none)"][aa] += 1
    lines = ["# Archetype shares, open data\n"]
    for title, by in (("per comuna", by_comuna), ("per zone type", by_zone)):
        lines.append(f"\n## {title}\n")
        for k in sorted(by):
            n = sum(by[k].values())
            top = ", ".join(f"{q} {v / n:.0%}" for q, v in by[k].most_common() if v / n >= 0.03)
            lines.append(f"- {k} ({n}): {top}")
    (out / "stats.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
