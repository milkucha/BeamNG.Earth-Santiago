"""One map image of the public-space data (packs/scl/space/) in four west-east panels.

    .venv\\Scripts\\python.exe -m pipeline.space_map
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon as MPoly

from pipeline.space_data import MAIN, OUT, lonlat_to_xy

DST = MAIN / "out" / "space-data"
CLASS_COLOR = dict(plane="#2e7d32", palm="#e0a800", eucalyptus="#00897b", cypress="#1b3a1b", pine="#5d4037", other_broadleaf="#7cb342")


def load(n):
    return json.loads((OUT / n).read_text(encoding="utf-8"))


def xy(coords):
    a, b = lonlat_to_xy([c[0] for c in coords], [c[1] for c in coords])
    return list(zip(a, b))


def rings(g):
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    return [xy(r) for p in polys for r in p[:1]]


def main():
    DST.mkdir(parents=True, exist_ok=True)
    layers = [("lawns.geojson", "#9ccc65"), ("flowerbeds.geojson", "#e91e63"), ("plazas.geojson", "#b0bec5"),
              ("pedestrian_streets.geojson", "#8d6e63"), ("paths.geojson", "#d7b98e")]
    patches = {}
    for n, col in layers:
        patches[n] = [MPoly(r, closed=True) for f in load(n)["features"] for r in rings(f["geometry"])]
    tr = load("trees.json")["points"]
    tc = load("trees_class.json")["classes"]
    tx, ty = lonlat_to_xy([p[0] for p in tr], [p[1] for p in tr])
    kit = load("kit.json")
    allx = [v for ps in patches.values() for p in ps for v in p.get_xy()[:, 0]]
    x0, x1 = min(allx), max(allx)
    n = 4
    step = (x1 - x0) / n
    fig, axs = plt.subplots(n, 1, figsize=(24, 7 * n), dpi=110)
    for i, ax in enumerate(axs):
        for (name, col), _ in zip(layers, layers):
            ax.add_collection(PatchCollection(patches[name], facecolor=col, edgecolor="none"))
        for cl, col in CLASS_COLOR.items():
            sel = [k for k, c in enumerate(tc) if c == cl]
            ax.scatter([tx[k] for k in sel], [ty[k] for k in sel], s=3, c=col, label=cl, linewidths=0)
        for g, mk, col, sz in (("scl_fountain", "o", "#1565c0", 28), ("scl_monument", "^", "#c62828", 22), ("scl_statue", "^", "#6a1b9a", 26),
                               ("bench", "s", "#000000", 5), ("streetlight", "x", "#555555", 6)):
            pts = [p for p in kit["points"] if p[0] == g]
            if pts:
                a, b = lonlat_to_xy([p[1] for p in pts], [p[2] for p in pts])
                ax.scatter(a, b, s=sz, marker=mk, c=col, label=g, linewidths=0.6)
        for ln in kit["lines"]:
            a = xy(ln[1])
            ax.plot([p[0] for p in a], [p[1] for p in a], c="#ff6f00", lw=1.0)
        ax.set_xlim(x0 + i * step, x0 + (i + 1) * step)
        ax.set_aspect("equal")
        ys = [t for t, x in zip(ty, tx) if x0 + i * step <= x <= x0 + (i + 1) * step]
        ax.set_ylim(min(ys) - 150, max(ys) + 150)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_facecolor("#f7f5ef")
    axs[0].legend(loc="upper left", ncol=6, fontsize=8, markerscale=3)
    fig.suptitle("Public-space data: lawns, plazas, pedestrian streets, paths, trees by class, kit (c) OpenStreetMap contributors, ODbL", fontsize=11)
    fig.tight_layout()
    fig.savefig(DST / "space_map.png")
    print(DST / "space_map.png")


if __name__ == "__main__":
    main()
