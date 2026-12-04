"""Tile materials of the eastern landmarks (packs/scl/sheets/tiles_lm_east.yaml): the Gran Torre Costanera's
curtain wall, its dark notched corners and open crown, Titanium La Portada's blue flank and white-finned ends, the
Costanera Center podium's cladding, a lattice mast's face, oxidised copper. Registered into urbiq.textures.tiles.DRAW
(this module is imported with the band modules). Every pattern fits a whole number of repeats of its tile."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures import tiles as T
from urbiq.textures.canvas import Canvas, F


def _tile(fn):
    T.DRAW["bne_urbiq_scl_" + fn.__name__] = fn
    return fn


def _units(c, X, unit):
    """(unit index, 0..1 across the unit) of X for units of about `unit` m fitted to the tile."""
    n = max(1, round(c.w_m / unit))
    u = c.w_m / n
    return np.floor(X / u).astype(np.int64) % n, (X % u) / u, n, u


def _curtain(c: Canvas, unit, base, sky, spread, transom, seed_k, mull=(0.74, 0.76, 0.78), mull_w=0.035,
             floor_line=None, dark_row=None):
    """A reflective curtain wall: units `unit` m wide, one storey a repeat (c.h_m), sky gradient up each unit and a
    tone per unit (the panes are not all set at the same angle), a transom at `transom` m."""
    w, h = c.w_m, c.h_m
    seed = c.seed + seed_k
    rows = [0.0] + ([transom] if transom else [])

    def colf(X, Z):
        i, fu, n, u = _units(c, X, unit)
        # (the tone of a pane: per unit, per row of the storey)
        row = (Z >= (transom or 0.0)).astype(np.int64)
        # (mostly per unit column, as a faceted wall catches the sky in vertical strips; a little per row)
        tone = (noise.hash01(i, 0, seed) - 0.5) * spread + (noise.hash01(i, row + 3, seed) - 0.5) * spread * 0.3
        v = (Z % h) / h
        ref = np.asarray(base, F)[None, None, :] + (np.asarray(sky, F) - np.asarray(base, F))[None, None, :] * \
            (0.35 + 0.65 * v[..., None] ** 0.8)
        cloud = 0.05 * noise.fbm_at(X, Z, 3.0, 2.0, seed + 3, 3, w, h)
        streak = 0.025 * np.exp(-((fu - 0.3 - 0.4 * noise.hash01(i, 7, seed)) + (v - 0.5) * 0.5) ** 2 / 0.03)
        out = ref * (1.0 + tone + cloud + streak)[..., None]
        if dark_row is not None:
            z0, z1, k = dark_row
            m = ((Z >= z0) & (Z < z1)).astype(F)[..., None]
            out = out * (1 - m) + out * k * m
        return out.astype(F)
    c.full(color=colf, height=-0.02, rough=0.06)
    n = max(1, round(w / unit))
    uu = w / n
    for k in range(n):
        x = k * uu
        c.rect(x - mull_w, 0, x + mull_w, h, color=mull, height=0.04, rough=0.35)
        c.rect(x + mull_w * 0.3, 0, x + mull_w, h, mul=0.78)
    for z in rows:
        c.rect(0, z - mull_w, w, z + mull_w, color=mull, height=0.04, rough=0.35)
        c.rect(0, z - mull_w, w, z - mull_w * 0.3, mul=0.75)
    if floor_line is not None:
        z0, z1, col = floor_line
        c.rect(0, z0, w, z1, color=col, height=0.01, rough=0.3)


@_tile
def lm_costanera_glass(c: Canvas):
    """Gran Torre Costanera: blue-grey reflective units 1.5 m wide, a slim transom 1.3 m over the floor line (the
    references show two rows of panes a storey), the units' tones shifting (the faceted walls)."""
    _curtain(c, 1.5, base=(0.36, 0.45, 0.55), sky=(0.60, 0.69, 0.78), spread=0.07, transom=1.3, seed_k=1,
             mull=(0.58, 0.63, 0.68), mull_w=0.02,
             floor_line=(0.0, 0.07, (0.40, 0.45, 0.51)))


@_tile
def lm_costanera_notch(c: Canvas):
    """The notched corners: darker recessed glass, deep mullions, a grey louvre strip at the floor line."""
    _curtain(c, 1.5, base=(0.13, 0.17, 0.21), sky=(0.32, 0.38, 0.45), spread=0.12, transom=None, seed_k=2,
             mull=(0.38, 0.40, 0.43), mull_w=0.06)
    w = c.w_m
    c.rect(0, 0.0, w, 0.55, color=(0.46, 0.48, 0.50), height=0.02, rough=0.5)
    for k in range(int(round(w / 0.1))):
        x = k * w / round(w / 0.1)
        c.rect(x, 0.02, x + 0.035, 0.53, mul=0.62)


@_tile
def lm_crown(c: Canvas):
    """The crown: pale sky-grey glass with the steel lattice behind (two verticals a repeat, X bracing a storey)."""
    w, h = c.w_m, c.h_m
    seed = c.seed

    def colf(X, Z):
        g = 0.75 - 0.05 * np.cos(2 * math.pi * Z / h) + 0.04 * noise.fbm_at(X, Z, 2.0, 2.0, seed + 1, 3, w, h)
        return np.stack([g * 0.86, g * 0.92, g * 1.0], -1).astype(F)
    c.full(color=colf, height=-0.05, rough=0.08)
    steel = (0.30, 0.32, 0.35)
    half = w / 2
    for k in range(2):
        x = k * half
        c.rect(x - 0.12, 0, x + 0.12, h, color=steel, height=-0.02, rough=0.5)
    for k in range(2):
        x0 = k * half
        for sg in (1, -1):
            a, b = (x0, 0.0), (x0 + half, h)
            if sg < 0:
                a, b = (x0, h), (x0 + half, 0.0)
            c.shape(lambda X, Z, a=a, b=b: _sd_seg(X, Z, a, b, 0.07), min(a[0], b[0]), 0, max(a[0], b[0]), h,
                    color=steel, height=-0.03, rough=0.5)
    c.rect(0, -0.09, w, 0.09, color=steel, height=-0.02, rough=0.5)
    for k in range(3):                          # the glass's own mullions over it
        x = k * w / 3
        c.rect(x - 0.025, 0, x + 0.025, h, color=(0.78, 0.80, 0.82), height=0.03, rough=0.3)


def _sd_seg(X, Z, a, b, r):
    ax, az = a
    bx, bz = b
    px, pz = X - ax, Z - az
    dx, dz = bx - ax, bz - az
    t = np.clip((px * dx + pz * dz) / (dx * dx + dz * dz), 0, 1)
    return np.hypot(px - dx * t, pz - dz * t) - r


@_tile
def lm_titanium_glass(c: Canvas):
    """Titanium's curved flank: bright blue reflective glass, slim mullions every 1.2 m, a dark spandrel line at each
    3.5 m storey (the horizontal banding the references show from afar)."""
    _curtain(c, 1.2, base=(0.20, 0.42, 0.70), sky=(0.55, 0.72, 0.90), spread=0.08, transom=None, seed_k=3,
             mull=(0.62, 0.70, 0.78), mull_w=0.02,
             dark_row=(0.0, 0.85, 0.72))
    c.rect(0, 0.80, c.w_m, 0.86, color=(0.60, 0.68, 0.76), height=0.03, rough=0.3)


@_tile
def lm_titanium_end(c: Canvas):
    """Titanium's narrow ends: blue glass recessed behind a white frame, a deep white sunshade blade at each storey
    (seen edge-on as thick white lines) and white piers every 3 m."""
    w, h = c.w_m, c.h_m
    _curtain(c, 1.5, base=(0.10, 0.25, 0.45), sky=(0.32, 0.50, 0.70), spread=0.10, transom=None, seed_k=4,
             mull=(0.55, 0.60, 0.66), mull_w=0.03)
    white = (0.90, 0.90, 0.88)
    c.rect(0, 0.0, w, 0.55, color=white, height=0.25, rough=0.7)            # the slab edge and blade
    c.rect(0, 0.0, w, 0.10, mul=0.75)
    P.shade_band(c, 0, w, 0.0, 0.5, 0.35)
    c.rect(0, 2.35, w, 2.50, color=white, height=0.15, rough=0.7)           # a lighter blade at the transom
    P.shade_band(c, 0, w, 2.35, 0.3, 0.25)
    for k in range(2):
        x = k * w / 2
        c.rect(x - 0.22, 0, x + 0.22, h, color=white, height=0.3, rough=0.7)
        c.rect(x + 0.12, 0, x + 0.22, h, mul=0.82)
    c.full(mul=lambda X, Z: (1.0 + 0.03 * noise.fbm_at(X, Z, 1.0, 1.0, c.seed + 9, 3, w, h)) + 0 * X)


@_tile
def lm_mall_panel(c: Canvas):
    """The Costanera Center podium's cladding: light grey panels 1.5 x 1.5 m with dark open joints, faint dirt."""
    w, h = c.w_m, c.h_m
    nx, nz = round(w / 1.5), round(h / 1.5)
    pw, ph = w / nx, h / nz
    seed = c.seed

    def colf(X, Z):
        i = np.floor(X / pw).astype(np.int64) % nx
        j = np.floor(Z / ph).astype(np.int64) % nz
        tone = 0.86 + 0.06 * noise.hash01(i, j, seed)
        dirt = 0.04 * noise.fbm_at(X, Z, 1.2, 2.5, seed + 2, 3, w, h)
        v = tone + dirt - 0.04 * ((Z % ph) / ph < 0.2)
        return np.stack([v * 0.98, v * 0.99, v * 1.0], -1).astype(F)
    c.full(color=colf, height=0.0, rough=0.5)
    for k in range(nx):
        c.rect(k * pw - 0.012, 0, k * pw + 0.012, h, color=(0.25, 0.26, 0.27), height=-0.02)
    for k in range(nz):
        c.rect(0, k * ph - 0.012, w, k * ph + 0.012, color=(0.25, 0.26, 0.27), height=-0.02)
        P.streaks(c, 0, w, k * ph, 0.5, 0.03, seed + k)


@_tile
def lm_lattice(c: Canvas):
    """A lattice mast's face: two near-white legs at the edges, a horizontal every 1.5 m and X bracing between, over
    a hazy sky-grey (opaque: from afar it reads as the open lattice); the tint paints red or white."""
    w, h = c.w_m, c.h_m
    c.full(color=lambda X, Z: (np.stack([0.50 + 0 * X, 0.54 + 0 * X, 0.60 + 0 * X], -1)
                               * (1.0 + 0.04 * noise.fbm_at(X, Z, 1.0, 1.0, c.seed, 2, w, h))[..., None]).astype(F),
           height=-0.1, rough=0.6)
    steel = (0.93, 0.93, 0.91)
    c.rect(-0.14, 0, 0.14, h, color=steel, height=0.05, rough=0.4)
    nz = max(1, round(h / 1.5))
    ph = h / nz
    for k in range(nz):
        z = k * ph
        c.rect(0, z - 0.05, w, z + 0.05, color=steel, height=0.04, rough=0.4)
        for a, b in (((0.0, z), (w, z + ph)), ((0.0, z + ph), (w, z))):
            c.shape(lambda X, Z, a=a, b=b: _sd_seg(X, Z, a, b, 0.045), 0, min(a[1], b[1]), w, max(a[1], b[1]),
                    color=steel, height=0.03, rough=0.4)


@_tile
def lm_copper(c: Canvas):
    """Oxidised copper: verdigris standing seams every 0.5 m (vertical: they run down a dome's slope), darker runs."""
    w, h = c.w_m, c.h_m
    seed = c.seed
    n = round(w / 0.5)

    def colf(X, Z):
        g = noise.fbm_at(X, Z, 0.4, 0.8, seed + 1, 4, w, h)
        runs = 0.08 * noise.fbm_at(X, Z, 0.08, 1.2, seed + 2, 3, w, h)
        base = np.asarray((0.40, 0.66, 0.58), F)
        v = (1.0 + 0.10 * g - runs)[..., None]
        out = base * v
        bronze = np.clip(noise.fbm_at(X, Z, 0.6, 0.6, seed + 3, 3, w, h) * 2 - 1.1, 0, 1)[..., None] * 0.5
        return (out * (1 - bronze) + np.asarray((0.35, 0.33, 0.25), F) * bronze).astype(F)
    c.full(color=colf, rough=0.55)
    for k in range(n):
        x = k * w / n
        c.rect(x - 0.02, 0, x + 0.02, h, color=(0.48, 0.72, 0.64), height=0.03, rough=0.5)
        c.rect(x + 0.01, 0, x + 0.04, h, mul=0.8)


@_tile
def lm_t4_facade(c: Canvas):
    """Costanera Center's Torre 4 (the AC hotel): a grid of light grey metal panel frames, a band of blue glass in
    each 3.4 m storey, a pier every 3.6 m."""
    w, h = c.w_m, c.h_m
    _curtain(c, 1.2, base=(0.14, 0.27, 0.45), sky=(0.40, 0.56, 0.74), spread=0.08, transom=None, seed_k=5,
             mull=(0.55, 0.60, 0.66), mull_w=0.025)
    grey = (0.80, 0.81, 0.82)
    c.rect(0, -0.5, w, 0.55, color=grey, height=0.08, rough=0.45)           # the spandrel panels (over the wrap)
    c.rect(0, 0.5, w, 0.55, mul=0.7)
    for k in range(round(w / 3.6)):
        x = k * w / round(w / 3.6)
        c.rect(x - 0.3, 0, x + 0.3, h, color=grey, height=0.12, rough=0.45)
        c.rect(x + 0.18, 0, x + 0.3, h, mul=0.8)
    c.full(mul=lambda X, Z: (1.0 + 0.03 * noise.fbm_at(X, Z, 2.0, 2.0, c.seed + 4, 3, w, h)) + 0 * X)
