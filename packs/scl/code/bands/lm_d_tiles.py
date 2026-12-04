"""Tile materials of task landmarks_d (packs/scl/sheets/tiles_lm_d.yaml): the Monumental's black and white tiers,
La Vega's green canopy fascia, the Bahai temple's petals, an athletics track. Registered into urbiq.textures.tiles.DRAW.
Every pattern fits a whole number of repeats of its tile."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import tiles as T
from urbiq.textures.canvas import Canvas, F


def _tile(fn):
    T.DRAW["bne_urbiq_scl_" + fn.__name__] = fn
    return fn


@_tile
def ld_steps_bw(c: Canvas):
    """A stand's tiers on the rake: grey concrete risers and treads, a row of seats on each in Colo-Colo's black and
    white, in blocks (a hint: the seats are not modelled)."""
    w, h = c.w_m, c.h_m
    c.full(color=(0.60, 0.60, 0.58), height=0.0, rough=0.9)
    c.rect(0, h * 0.25, w, h * 0.55, color=(0.38, 0.38, 0.37), height=-0.05)
    n = round(w / 0.5)
    for k in range(n):
        x = k * w / n
        col = (0.10, 0.10, 0.11) if (k // 2) % 3 == 0 else (0.90, 0.90, 0.90)
        c.rect(x + 0.05, h * 0.55, x + w / n - 0.05, h * 0.85, color=col, height=0.08, rough=0.5)


@_tile
def ld_vega_fascia(c: Canvas):
    """La Vega's canopy fascia: green-painted sheet, a white line along the top, joints every 3 m, dirt streaks."""
    w, h = c.w_m, c.h_m
    seed = c.seed + 3

    def col(X, Z):
        n = noise.fbm_at(X, Z, 1.0, 0.6, seed, 3, w, h)
        s = noise.fbm_at(X, Z, 0.3, 2.0, seed + 1, 3, w, h)
        return np.asarray((0.16, 0.44, 0.24), F)[None, None, :] * (0.92 + 0.10 * n - 0.10 * np.clip(s, 0, 1))[..., None]
    c.full(color=col, height=0.0, rough=0.5)
    c.rect(0, h - 0.5, w, h - 0.3, color=(0.92, 0.93, 0.90), height=0.02)
    c.rect(0, 0.3, w, 0.43, color=(0.85, 0.87, 0.84), height=0.02)
    for k in range(round(w / 3.0)):
        x = k * 3.0 + 1.5
        c.rect(x - 0.02, 0, x + 0.02, h, mul=0.6, height=-0.01)


@_tile
def ld_bahai_petal(c: Canvas):
    """The Bahai temple's petals: translucent white cast-glass panels with a faint marble veining, held in a fine
    grid of pale steel (0.75 m)."""
    w, h = c.w_m, c.h_m
    seed = c.seed + 5

    def col(X, Z):
        n = noise.fbm_at(X, Z, 0.8, 0.8, seed, 4, w, h)
        v = np.abs(noise.fbm_at(X, Z, 0.5, 1.5, seed + 1, 3, w, h))
        t = 0.95 + 0.04 * n - 0.06 * np.clip(0.08 - v, 0, 1) * 10
        return np.asarray((0.95, 0.94, 0.91), F)[None, None, :] * t[..., None]
    c.full(color=col, height=0.0, rough=0.25)
    m = 0.75
    for k in range(round(w / m)):
        c.rect(k * m - 0.015, 0, k * m + 0.015, h, color=(0.80, 0.80, 0.79), height=0.02)
    for k in range(round(h / m)):
        c.rect(0, k * m - 0.015, w, k * m + 0.015, color=(0.80, 0.80, 0.79), height=0.02)


@_tile
def ld_track(c: Canvas):
    """An athletics track: brick-red rubber, white lane lines every 1.22 m (one way: the lid's u)."""
    w, h = c.w_m, c.h_m
    seed = c.seed + 7

    def col(X, Z):
        n = noise.fbm_at(X, Z, 0.5, 0.5, seed, 3, w, h)
        return np.asarray((0.62, 0.24, 0.18), F)[None, None, :] * (0.94 + 0.08 * n)[..., None]
    c.full(color=col, height=0.0, rough=0.85)
    lane = w / round(w / 1.22)
    for k in range(round(w / 1.22)):
        c.rect(k * lane, 0, k * lane + 0.05, h, color=(0.93, 0.93, 0.91), height=0.002)
