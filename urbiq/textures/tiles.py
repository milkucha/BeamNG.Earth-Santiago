"""One function per tile of packs/scl/sheets/tiles.yaml (1024 x 1024, repeating both ways over `m` metres).

Every pattern is fitted to a whole number of repeats of the tile (panes, boards, bricks, ribs, dentils) and all
noise is periodic over the tile, so it repeats without a seam. On roofs v runs up the slope (z up = upslope)."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.canvas import Canvas, F

DRAW = {}
LIGHT = {"bne_urbiq_scl_roof_flat": {"shadow": 0.3, "ao": 0.4}, "bne_urbiq_scl_metal": {"ao": 0.3},
         "bne_urbiq_scl_trim": {"shadow": 0.3, "ao": 0.4}}
NORMAL = {"bne_urbiq_scl_plaster": 1.0, "bne_urbiq_scl_metal": 0.6}


def tile(fn):
    DRAW["bne_urbiq_scl_" + fn.__name__] = fn
    return fn


@tile
def glass(c: Canvas):
    """Curtain wall: 1.5 m panes, a dark spandrel at each floor line, thin aluminium mullions. Light grey so a
    blue / green / bronze tint sets the glass colour."""
    w, h = c.w_m, c.h_m
    pane = w / max(1, round(w / 1.5))
    spandrel = 0.85
    seed = c.seed

    def colf(X, Z):
        i = np.floor(X / pane).astype(np.int64) % 64
        tone = 1 + 0.07 * (noise.hash01(i, 0, seed) - 0.5)
        u = (X % pane) / pane
        v = np.clip((Z - spandrel) / (h - spandrel), 0, 1)
        sky = 0.60 + 0.16 * v ** 0.7 + 0.05 * np.sin(u * math.pi)
        streak = 0.07 * np.exp(-((u - 0.25 - 0.4 * noise.hash01(i, 1, seed)) + (v - 0.5) * 0.6) ** 2 / 0.02)
        cloud = 0.05 * noise.fbm_at(X, Z, 1.5, 0.8, seed + 3, 3, w, h)
        room = noise.hash01(i, 2, seed)
        blind = np.where((room > 0.6) & (v > 0.55 + 0.3 * room) & (((Z * 30) % 1.0) < 0.6), 0.06, 0.0)
        val = (sky + streak + cloud + blind) * tone
        out = np.stack([val * 0.97, val * 0.99, val * 1.0], -1)
        spd = Z < spandrel
        sp = (0.30 + 0.04 * noise.fbm_at(X, Z, 1.0, 0.4, seed + 5, 2, w, h) + 0.05 * (Z / spandrel))
        return np.where(spd[..., None], np.stack([sp, sp, sp * 1.03], -1), out).astype(F)
    c.full(color=colf, height=lambda X, Z: np.where(Z < spandrel, -0.01, -0.02) + 0 * X,
           rough=lambda X, Z: np.where(Z < spandrel, 0.15, 0.05) + 0 * X)
    alu = (0.80, 0.81, 0.82)
    for k in range(round(w / pane)):                 # (x = w is x = 0 again: the canvas wraps)
        x = k * pane
        c.rect(x - 0.03, 0, x + 0.03, h, color=alu, height=0.05, rough=0.35)
        c.rect(x - 0.03, 0, x - 0.015, h, mul=1.08)
        c.rect(x + 0.015, 0, x + 0.03, h, mul=0.8)
    for z in (0.0, spandrel):
        c.rect(0, z - 0.035, w, z + 0.035, color=alu, height=0.05, rough=0.35)
        c.rect(0, z - 0.035, w, z - 0.02, mul=0.78)


@tile
def plaster(c: Canvas):
    P.plaster(c, 11, mottle=0.035, streak=0.045, relief=0.0015)


@tile
def concrete(c: Canvas):
    P.concrete(c, 0, 0, c.w_m, c.h_m, 21, board=0.15, ties=(0.6, 0.5), tie_off=(0.3, 0.25))


@tile
def brick(c: Canvas):
    n = round(c.h_m / 0.0875 / 2) * 2               # an even number of courses, for the bond to repeat
    P.plaster(c, 31)
    P.brickwork(c, 0, 0, c.w_m, c.h_m, 31, course=c.h_m / n, length=c.w_m / round(c.w_m / 0.30))


@tile
def roof_tile(c: Canvas):
    """Teja colonial: alternating convex caps and concave channels running down the slope, courses overlapping;
    near-white with per-tile shading so the tint makes the terracotta."""
    w, h = c.w_m, c.h_m
    pair = w / max(1, round(w / 0.26))               # a channel (canal) and a cap (cobija)
    course = h / max(1, round(h / 0.34))             # the exposed length of a tile
    ncol, nrow = round(w / pair), round(h / course)
    seed = c.seed
    capw = 0.62                                      # share of the pair the cap covers

    def parts(X, Z):
        t = (X % pair) / pair - 0.5                  # -0.5..0.5, the cap centred on 0
        col = np.floor(X / pair).astype(np.int64) % ncol
        tc = np.clip(t / capw + 0.5, 0, 1)           # 0..1 across the cap
        # the cap's lower end is rounded: it reaches lower at its crown
        lower = 0.10 * (1 - np.sin(tc * math.pi))
        cs = ((Z / course) - lower) % 1.0            # 0 at a cap's lower end, 1 at the next one's
        crow = np.floor((Z / course) - lower).astype(np.int64) % nrow
        cap = np.abs(t) < capw / 2
        zz = Z / course + 0.45                       # channels lap half a course off the caps
        chs = zz % 1.0
        chrow = np.floor(zz).astype(np.int64) % nrow
        tch = np.clip((np.abs(t) - capw / 2) / (0.5 - capw / 2), 0, 1)   # 0 at the cap's edge
        return t, col, cap, tc, cs, crow, chs, chrow, tch

    def colf(X, Z):
        t, col, cap, tc, cs, crow, chs, chrow, tch = parts(X, Z)
        row = np.where(cap, crow, chrow)
        key = col * 2 + cap
        tone = 0.84 + 0.22 * noise.hash01(key, row, seed)
        tone = tone * np.where(noise.hash01(key, row, seed + 1) > 0.9, 0.78, 1.0)
        s = np.where(cap, cs, chs)
        cyl = np.where(cap, 0.74 + 0.30 * np.clip(np.sin(tc * math.pi), 0, 1) ** 0.6 - 0.10 * tc,
                       0.50 + 0.10 * (1 - tch))
        lip = np.where(s < 0.05, 0.86, 1.0) * (0.90 + 0.10 * np.clip(s * 3, 0, 1))
        n = noise.fbm_at(X, Z, 0.10, 0.10, seed + 2, 3, w, h)
        lich = np.clip(noise.fbm_at(X, Z, 0.3, 0.3, seed + 4, 4, w, h) * 2.4 - 1.0, 0, 1) * 0.3
        dirt = np.where(cap, 0.0, 0.12 * np.clip(1 - s * 2, 0, 1))
        v = cyl * lip * tone * (1 + 0.07 * n) * (1 - dirt)
        rgb = np.stack([v * 0.97, v * 0.92, v * 0.87], -1)
        moss = np.asarray((0.40, 0.41, 0.30), F)
        return (rgb * (1 - lich[..., None]) + moss * lich[..., None]).astype(F)

    def hf(X, Z):
        t, col, cap, tc, cs, crow, chs, chrow, tch = parts(X, Z)
        capped = 0.05 + 0.07 * np.clip(np.sin(tc * math.pi), 0, 1) + 0.035 * (1 - cs)
        chan = -0.02 * (1 - tch) + 0.02 * (1 - chs)
        return np.where(cap, capped, chan)

    c.full(color=colf, height=hf, rough=0.8)


@tile
def roof_zinc(c: Canvas):
    """Calamina: galvanised corrugated sheet, ribs down the slope, a lap across, screw rows with rust runs."""
    w, h = c.w_m, c.h_m
    pitch = w / round(w / 0.076)
    P.plaster(c, 41)
    P.corrugated(c, 0, 0, w, h, pitch, (0.80, 0.81, 0.81), c.seed, 0.02, True, 0.45, rust=0.22)
    lap = h * 0.55
    c.rect(0, lap - 0.02, w, lap, color=(0.70, 0.71, 0.71), height=0.03)
    P.shade_band(c, 0, w, lap - 0.02, 0.08, 0.35)
    for zr in (0.12, lap + 0.12):
        for i in range(0, round(w / pitch), 4):
            x = (i + 0.5) * pitch - pitch * 0.5
            c.shape(lambda X, Z, x=x, zr=zr: np.hypot(X - x, Z - zr) - 0.008, x - 0.02, zr - 0.02, x + 0.02,
                    zr + 0.02, color=(0.55, 0.55, 0.55), height=0.03)
            if noise.h01(c.seed, i, zr) > 0.5:
                P.streaks(c, x - 0.015, x + 0.015, zr, 0.25 + 0.4 * noise.h01(c.seed, i, zr, 1), 0.35, i)
    xs = w / 2
    c.rect(xs - 0.01, 0, xs + 0.01, h, mul=0.85)


@tile
def roof_flat(c: Canvas):
    """Flat roof: grey bitumen membrane in 1 m rolls with welded laps, gravel patches and water stains."""
    w, h = c.w_m, c.h_m
    roll = h / round(h / 1.0)
    seed = c.seed

    def colf(X, Z):
        n = noise.fbm_at(X, Z, 0.8, 0.8, seed, 4, w, h)
        g = noise.at(X, Z, 0.004, 0.004, seed + 1, w, h) * 2 - 1
        stain = np.clip(noise.fbm_at(X, Z, 1.2, 1.2, seed + 2, 4, w, h) * 2 - 0.5, 0, 1)
        v = 0.56 * (1 + 0.06 * n + 0.05 * g) * (1 - 0.18 * stain)
        gravel = np.clip(noise.fbm_at(X, Z, 1.0, 1.0, seed + 3, 5, w, h) * 2 - 0.3, 0, 1) * 0.8
        stones = 0.50 + 0.22 * noise.at(X, Z, 0.01, 0.01, seed + 4, w, h)
        v = v * (1 - gravel) + stones * gravel
        return np.stack([v, v, v * 1.02], -1).astype(F)

    def hf(X, Z):
        gravel = np.clip(noise.fbm_at(X, Z, 1.0, 1.0, seed + 3, 5, w, h) * 2 - 0.3, 0, 1) * 0.8
        return 0.004 * gravel * noise.at(X, Z, 0.01, 0.01, seed + 4, w, h)
    c.full(color=colf, height=hf, rough=0.95)
    for j in range(round(h / roll)):
        z = j * roll
        c.rect(0, z, w, z + 0.05, mul=1.07, height=0.004)
        c.rect(0, z - 0.012, w, z, mul=0.8)
        xe = (noise.h01(seed, j) * w)
        c.rect(xe, z, xe + 0.04, z + roll, mul=0.9, height=0.003)


@tile
def trim(c: Canvas):
    """Moulded cornice running horizontally: fillets, cyma, dentils, corona with its drip, cymatium; near-white."""
    w = c.w_m
    P.plaster(c, 51, mottle=0.025, streak=0.03)
    z = P.moulding(c, 0.0, [(0.04, 0.02, 0.02, 0.95, 0.95), (0.06, 0.02, 0.08, 0.7, 1.0),
                            (0.02, 0.08, 0.08, 1.03, 1.03)])
    P.dentils(c, 0, w, z, 0.09, 0.06, 0.04, proj=0.16, back=0.1)
    z += 0.09
    z = P.moulding(c, z, [(0.02, 0.16, 0.16, 0.95, 0.95), (0.05, 0.16, 0.24, 0.6, 1.0),
                          (0.16, 0.30, 0.30, 0.97, 0.99), (0.08, 0.30, 0.38, 0.85, 1.07),
                          (0.06, 0.38, 0.38, 1.02, 1.02)])
    c.rect(0, 0.24 + 0.02, w, 0.24 + 0.04, mul=0.6)               # the drip under the corona


@tile
def metal(c: Canvas):
    """Brushed dark metal: fine streaks along x, a faint mottle."""
    w, h = c.w_m, c.h_m
    seed = c.seed

    def colf(X, Z):
        s = noise.fbm_at(X, Z, 0.6, 0.0025, seed, 3, w, h)
        m = noise.fbm_at(X, Z, 0.4, 0.4, seed + 1, 3, w, h)
        v = 0.42 * (1 + 0.07 * s + 0.04 * m)
        return np.stack([v, v * 1.01, v * 1.03], -1).astype(F)
    c.full(color=colf, height=lambda X, Z: 0.0003 * noise.at(X, Z, 0.5, 0.002, seed, w, h), rough=0.38)
