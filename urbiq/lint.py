"""Tile lint (fidelity check level 1): cheap 2D tests of a built tile, pure numpy + Pillow + shapely.

Everything is measured on rasters of the tile box at RES_M (0.5 m): a carriageway mask (the roads' lines buffered by
their half widths, as upstream paints the asphalt), then what lies on it. tools/lint_tiles.py builds the tile through
upstream and feeds these; summary() and hotspot_map() turn its rows into the report.
"""
import math

import numpy as np

RES_M = 0.5


def carriageways(lines, margin=0.0):
    """Union (shapely) of the carriageways: lines [(xy (k, 2), half width m)] buffered by half width + margin, flat
    ends (a road's end is its drawn end), round joins."""
    import shapely
    geoms = [shapely.LineString(np.asarray(xy, np.float64)[:, :2]).buffer(float(h) + margin, cap_style="flat")
             for xy, h in lines if len(xy) >= 2 and h > 0]
    return shapely.union_all(geoms) if geoms else shapely.Polygon()


class Grid:
    """A raster of box (x0, y0, x1, y1) at res m; row 0 is y0 (south), col 0 is x0."""

    def __init__(self, box, res=RES_M):
        self.x0, self.y0 = float(box[0]), float(box[1])
        self.res = float(res)
        self.w = max(1, int(math.ceil((float(box[2]) - self.x0) / res)))
        self.h = max(1, int(math.ceil((float(box[3]) - self.y0) / res)))

    def _px(self, xy):
        xy = np.asarray(xy, np.float64).reshape(-1, 2)
        return [((x - self.x0) / self.res, (y - self.y0) / self.res) for x, y in xy]

    def polys(self, rings_list):
        """Mask of polygons [[outer (k, 2), hole, ...], ...] (holes cleared)."""
        from PIL import Image, ImageDraw
        im = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(im)
        for rings in rings_list:
            for k, r in enumerate(rings):
                if len(r) >= 3:
                    d.polygon(self._px(r), fill=0 if k else 1)
        return np.asarray(im, bool)

    def geom(self, g):
        """Mask of a shapely (Multi)Polygon."""
        import shapely
        rings = []
        for p in shapely.get_parts(g):
            if p.geom_type == "Polygon" and not p.is_empty:
                rings.append([np.asarray(p.exterior.coords)] + [np.asarray(i.coords) for i in p.interiors])
        return self.polys(rings) if rings else np.zeros((self.h, self.w), bool)

    def tris(self, P, T):
        """Mask of triangles T (m, 3) of points P (n, >= 2)."""
        from PIL import Image, ImageDraw
        im = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(im)
        P = np.asarray(P, np.float64)[:, :2]
        for t in np.asarray(T, np.int64):
            d.polygon(self._px(P[t]), fill=1)
        return np.asarray(im, bool)

    def at(self, mask, xy):
        """Per point (k, 2): the mask there (False outside the box)."""
        xy = np.asarray(xy, np.float64).reshape(-1, 2)
        c = np.floor((xy[:, 0] - self.x0) / self.res).astype(np.int64)
        r = np.floor((xy[:, 1] - self.y0) / self.res).astype(np.int64)
        ok = (c >= 0) & (c < self.w) & (r >= 0) & (r < self.h)
        out = np.zeros(len(xy), bool)
        out[ok] = mask[r[ok], c[ok]]
        return out

    def along(self, mask, a, b):
        """Metres of the segment a-b that lie on the mask (sampled every res)."""
        L = math.dist(a, b)
        n = max(2, int(L / self.res) + 1)
        t = (np.arange(n) + 0.5) / n
        pts = np.asarray(a, np.float64) + t[:, None] * (np.asarray(b, np.float64) - np.asarray(a, np.float64))
        return float(self.at(mask, pts).sum()) * L / n

    def m2(self, mask):
        return float(np.count_nonzero(mask)) * self.res * self.res


def relief(z, step_m):
    """Of a height grid z (rows, cols; NaN outside the polygon) sampled every step_m: range, p95 - p5, the steepest
    slope between neighbours (rise / run), the best-fit plane's slope, n samples."""
    v = z[np.isfinite(z)]
    if len(v) < 3:
        return None
    gy, gx = np.gradient(z, step_m)
    s = np.hypot(gx, gy)
    s = s[np.isfinite(s)]
    yy, xx = np.nonzero(np.isfinite(z))
    A = np.c_[xx * step_m, yy * step_m, np.ones(len(xx))]
    coef = np.linalg.lstsq(A, z[yy, xx], rcond=None)[0]
    return {"range_m": round(float(v.max() - v.min()), 2),
            "p5_p95_m": round(float(np.percentile(v, 95) - np.percentile(v, 5)), 2),
            "max_slope": round(float(s.max()), 3) if len(s) else 0.0,
            "plane_slope": round(float(math.hypot(coef[0], coef[1])), 4), "n": int(len(v))}


# --- the report ----------------------------------------------------------------------------------------------------
KEYS = ("paving_on_road_m2", "paving_in_bldg_m2", "ground_on_road_m2", "kit_on_road", "trees_on_road", "wall_on_road_m",
        "wall_in_bldg_m")


def score(r):
    """One hotspot number per tile: m2 of paving and paint on the roads, items x5 and wall metres there (not paving
    under buildings: hidden in them, or right under an arcade)."""
    return (r.get("paving_on_road_m2", 0) + r.get("ground_on_road_m2", 0) + 5 * r.get("kit_on_road", 0)
            + 5 * r.get("trees_on_road", 0) + r.get("wall_on_road_m", 0) + r.get("wall_in_bldg_m", 0))


def summary(rows):
    """{totals of KEYS, tiles flagged per key, signs drawn share, plazas' relief (one per id), budget}."""
    out = {"tiles": len(rows)}
    for k in KEYS:
        v = [r.get(k, 0) for r in rows]
        out[k] = round(float(sum(v)), 1)
        out[k + "_tiles"] = int(sum(1 for x in v if x > 0))
        out[k + "_worst"] = round(float(max(v, default=0)), 1)
    rec = sum(r.get("sign_records", 0) for r in rows)
    out["sign_records"] = rec
    out["sign_boards_share"] = round(sum(r.get("sign_boards", 0) for r in rows) / rec, 3) if rec else None
    plazas = {}
    for r in rows:
        for pid, p in (r.get("plazas") or {}).items():
            plazas[pid] = p
    out["plazas"] = len(plazas)
    if plazas:
        rng = [p["range_m"] for p in plazas.values()]
        out["plaza_range_median_m"] = round(float(np.median(rng)), 2)
        out["plaza_range_max_m"] = round(float(max(rng)), 2)
        out["plaza_plane_slope_median"] = round(float(np.median([p["plane_slope"] for p in plazas.values()])), 4)
        out["plazas_over_1m"] = int(sum(1 for x in rng if x > 1.0))
    tris = [r.get("tris", 0) + r.get("paving_tris", 0) for r in rows]
    out["tiles_over_13k"] = int(sum(1 for t in tris if t > 13000))
    out["tris_median"] = int(np.median(tris)) if tris else 0
    out["time_s_median"] = round(float(np.median([r.get("time_s", 0) for r in rows])), 3) if rows else 0
    out["paving_tris_worst"] = int(max((r.get("paving_tris", 0) for r in rows), default=0))
    return out, plazas


def hotspot_map(rows, path, title="Tile lint"):
    """A map of the tiles (centre lon, lat) coloured by score, the worst ten labelled."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if not rows:
        return
    lon = np.array([r["lon"] for r in rows])
    lat = np.array([r["lat"] for r in rows])
    s = np.array([score(r) for r in rows])
    fig, axes = plt.subplots(3, 1, figsize=(14, 11), sharex=True)
    panels = (("paving + paint on carriageways (m2), items x5, wall m", s),
              ("paving on carriageways (m2)", np.array([r.get("paving_on_road_m2", 0) for r in rows])),
              ("front walls on roads or in buildings (m)",
               np.array([r.get("wall_on_road_m", 0) + r.get("wall_in_bldg_m", 0) for r in rows])))
    for ax, (name, v) in zip(axes, panels):
        o = np.argsort(v)
        sc = ax.scatter(lon[o], lat[o], c=v[o], s=18 + 60 * (v[o] > 0), cmap="inferno_r", vmin=0,
                        vmax=max(float(np.percentile(v, 98)), 1.0), marker="s", edgecolors="none")
        fig.colorbar(sc, ax=ax, pad=0.01)
        ax.set_title(name, fontsize=9)
        ax.set_aspect(1 / math.cos(math.radians(float(lat.mean()))))
        for i in np.argsort(-v)[:6]:
            if v[i] > 0:
                ax.annotate(f"{v[i]:.0f}", (lon[i], lat[i]), fontsize=7, xytext=(3, 3), textcoords="offset points")
    axes[0].figure.suptitle(title)
    axes[-1].set_xlabel("lon")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)
