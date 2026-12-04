"""Tile materials of task landmarks_c (packs/scl/sheets/tiles_lm_c.yaml): Torre Santa María's bronze curtain wall,
a grandstand's tiers, fountain water, a mown pitch, a stadium's dark roof sheeting. Registered into
urbiq.textures.tiles.DRAW. Every pattern fits a whole number of repeats of its tile."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import tiles as T
from urbiq.textures.canvas import Canvas, F


def _tile(fn):
    T.DRAW["bne_urbiq_scl_" + fn.__name__] = fn
    return fn


@_tile
def lm_sm_glass(c: Canvas):
    """Torre Santa María: near-black bronze glass, deep dark mullion fins every 1.5 m running the whole height (the
    tower reads as vertical stripes), a slightly lighter spandrel at each 3.3 m storey."""
    w, h = c.w_m, c.h_m
    seed = c.seed + 11

    def f(X, Z):
        i = np.floor(X / 1.5).astype(np.int64) % 2
        v = (Z % h) / h
        t = 1 + 0.08 * (noise.hash01(i, 0, seed) - 0.5)
        base = np.asarray((0.17, 0.15, 0.13), F)
        sky = np.asarray((0.36, 0.36, 0.36), F)
        k = 0.45 - 0.25 * np.cos(2 * np.pi * v)          # (periodic in z: the tile wraps both ways)
        return (base + (sky - base) * k[..., None]) * t[..., None]
    c.full(color=f, height=-0.05, rough=0.06)
    c.rect(0, 0, w, 0.7, color=(0.24, 0.21, 0.17), height=-0.04, rough=0.3)
    for k in range(round(w / 1.5)):
        x = k * 1.5
        c.rect(x - 0.08, 0, x + 0.08, h, color=(0.10, 0.09, 0.08), height=0.2, rough=0.4)
        c.rect(x + 0.03, 0, x + 0.08, h, mul=0.6)


@_tile
def lm_steps(c: Canvas):
    """A grandstand's tiers, laid on the rake: concrete risers and treads, a row of plastic seats in blue and white
    on each (a hint, the seats are not modelled)."""
    w, h = c.w_m, c.h_m
    c.full(color=(0.62, 0.62, 0.60), height=0.0, rough=0.9)
    # (the tile's top and bottom edges fall inside a tread, so it wraps without a seam)
    c.rect(0, h * 0.25, w, h * 0.55, color=(0.40, 0.40, 0.39), height=-0.05)   # the riser in shade
    n = round(w / 0.5)
    for k in range(n):
        x = k * w / n
        col = (0.12, 0.25, 0.60) if (k // 3) % 2 else (0.90, 0.91, 0.93)
        c.rect(x + 0.06, h * 0.56, x + w / n - 0.06, h * 0.90, color=col, height=0.06, rough=0.5)
        c.rect(x + 0.06, h * 0.56, x + w / n - 0.06, h * 0.62, mul=0.6)


@_tile
def lm_water(c: Canvas):
    """Fountain water: green-grey, ripples and bright glints."""
    seed = c.seed + 3

    def f(X, Z):
        n = noise.fbm_at(X, Z, 0.4, 0.4, seed, 4, c.w_m, c.h_m)
        r = noise.fbm_at(X, Z, 0.08, 0.12, seed + 1, 3, c.w_m, c.h_m)
        base = np.asarray((0.25, 0.36, 0.36), F)
        return base * (0.85 + 0.2 * n + 0.25 * np.clip(r - 0.3, 0, 1) * 3)[..., None]
    c.full(color=f, height=0.0, rough=0.03)


@_tile
def lm_pitch(c: Canvas):
    """A football pitch's turf, mown in 5 m stripes."""
    seed = c.seed + 5

    def f(X, Z):
        s = (np.floor(X / 5.0) % 2).astype(F)
        n = noise.fbm_at(X, Z, 0.6, 0.6, seed, 3, c.w_m, c.h_m)
        g = noise.at(X, Z, 0.02, 0.02, seed + 1, c.w_m, c.h_m)
        base = np.asarray((0.20, 0.42, 0.16), F)
        return base * (0.92 + 0.12 * s + 0.06 * n + 0.05 * g)[..., None]
    c.full(color=f, height=0.0, rough=0.9)


@_tile
def lm_stadium_roof(c: Canvas):
    """Dark grey standing-seam roof sheeting (no strips across it: the bowl's roof quads are lofted, their uv runs
    diagonally)."""
    w, h = c.w_m, c.h_m
    seed = c.seed + 7
    c.full(color=lambda X, Z: np.asarray((0.17, 0.18, 0.19), F) *
           (1 + 0.06 * noise.fbm_at(X, Z, 1.0, 1.0, seed, 3, w, h))[..., None], height=0.0, rough=0.45)
    for k in range(round(w / 0.5)):
        x = k * 0.5
        c.rect(x, 0, x + 0.04, h, color=(0.24, 0.25, 0.26), height=0.03)
