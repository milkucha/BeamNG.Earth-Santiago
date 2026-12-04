"""Torre Entel (bne_urbiq_scl_lm_west_d): the fluted concrete shaft, the head's glazed ring, screen and blue glazed band,
an antenna deck's equipment core with its dishes and railing. In their own colours, wrapped round drums.

References: MAIN/data/reference/landmarks/entel/ (c01-c06): board-marked grey-beige concrete with shallow vertical
flutes; a smooth collar; a blue glazed band; open decks crowded with white and grey dishes behind a railing."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas, F, sd_circle

CONC = (0.70, 0.68, 0.63)
BLUE_GLASS = (0.20, 0.42, 0.68)


def _concrete(c, seed, x0=0.0, z0=0.0, x1=None, z1=None, color=CONC):
    x1 = c.w_m if x1 is None else x1
    z1 = c.h_m if z1 is None else z1

    def colf(X, Z):
        n = noise.fbm_at(X, Z, 1.2, 1.5, seed, 4, c.w_m)
        b = noise.at(X, Z, 0.08, 6.0, seed + 1, c.w_m)          # vertical board marks
        g = noise.at(X, Z, 0.006, 0.006, seed + 2, c.w_m) * 2 - 1
        v = 1 + 0.06 * n + 0.035 * (b - 0.5) + 0.025 * g
        return np.asarray(color, F) * v[..., None]
    c.rect(x0, z0, x1, z1, color=colf, height=0.0, rough=0.85)


@band
def en_shaft(c: Canvas, b, var):
    """10 m of the shaft (bays 8 round half its girth): shallow flutes, lift joints every 2.5 m, rain streaks."""
    s = _seed(c, "shaft")
    _concrete(c, s)
    for k in range(b.bays):
        x = (k + 0.5) * c.w_m / b.bays
        c.rect(x - 0.32, 0, x + 0.32, c.h_m, mul=0.94, height=-0.03)
        c.rect(x - 0.32, 0, x - 0.27, c.h_m, mul=0.86)
        c.rect(x + 0.27, 0, x + 0.32, c.h_m, mul=1.05)
    for z in (0.0, 2.5, 5.0, 7.5):
        c.rect(0, z, c.w_m, z + 0.025, mul=0.9, height=-0.01)
    c.rect(0, 0, c.w_m, c.h_m, mul=lambda X, Z: 1 - 0.10 * np.clip(noise.fbm_at(X, Z, 0.12, 3.0, s + 5, 3, c.w_m) - 0.1,
                                                                     0, 1))


@band
def en_head(c: Canvas, b, var):
    """The head from 85 to 97.5 m (bays 4): a dark glazed ring, the big screen in its frame, a deck's edge, the
    blue glazed band with mullions."""
    w = c.w_m
    s = _seed(c, "head")
    _concrete(c, s, color=(0.74, 0.73, 0.69))
    # 0-1.4: a ring of dark glazing
    P.glass(c, 0, 0.15, w, 1.35, s + 1, depth=-0.1, interior="dark", refl=0.8)
    for k in range(b.bays * 4):
        x = k * w / (b.bays * 4)
        c.rect(x - 0.03, 0.15, x + 0.03, 1.35, color=(0.3, 0.32, 0.34), height=0.02)
    # 1.5-7.4: the screen: a dark frame, a lit display of broad blue and white fields (no lettering)
    c.rect(0, 1.5, w, 7.4, color=(0.12, 0.13, 0.15), height=0.05)

    def screen(X, Z):
        u = (X % (w / b.bays)) / (w / b.bays)
        v = (Z - 1.7) / 5.5
        blue = np.asarray((0.10, 0.32, 0.78), F)
        white = np.asarray((0.88, 0.90, 0.95), F)
        t = np.clip(np.sin(u * math.pi * 2 + v * 2.2) * 1.4 + 0.2, 0, 1)
        out = blue[None, None, :] * (1 - t[..., None]) + white[None, None, :] * t[..., None] * 0.9
        px = ((X * 40) % 1.0 < 0.85) & ((Z * 40) % 1.0 < 0.85)
        return out * np.where(px, 1.0, 0.75)[..., None]
    c.rect(0.0, 1.7, w, 7.2, color=screen, height=0.06, rough=0.2)
    for k in range(b.bays):
        x = k * w / b.bays
        c.rect(x - 0.08, 1.5, x + 0.08, 7.4, color=(0.1, 0.1, 0.11), height=0.07)
    # 7.4-8.1: a deck edge, 8.1-12.5: the blue glazed band (its own slab above)
    c.rect(0, 7.4, w, 8.1, color=(0.80, 0.79, 0.76), height=0.2)
    c.rect(0, 7.4, w, 7.45, mul=0.6)

    def blue(X, Z):
        v = (Z - 8.2) / 4.0
        n = noise.fbm_at(X, Z, 2.0, 1.0, s + 3, 3, w)
        k = 0.75 + 0.35 * v + 0.08 * n
        return np.asarray(BLUE_GLASS, F) * k[..., None]
    c.rect(0, 8.2, w, 12.2, color=blue, height=-0.05, rough=0.08)
    for k in range(b.bays * 3):
        x = k * w / (b.bays * 3)
        c.rect(x - 0.04, 8.2, x + 0.04, 12.2, color=(0.75, 0.77, 0.80), height=0.0)
    c.rect(0, 10.15, w, 10.25, color=(0.75, 0.77, 0.80))
    c.rect(0, 12.2, w, c.h_m, color=(0.80, 0.79, 0.76), height=0.15)


@band
def en_antenna(c: Canvas, b, var):
    """One antenna deck (3 m, bays 6): the grey equipment core crowded with dishes, drums and boxes, a railing in
    front."""
    w = c.w_m
    s = _seed(c, "ant")
    _concrete(c, s, color=(0.55, 0.56, 0.57))
    c.rect(0, 0, w, c.h_m, mul=lambda X, Z: 0.8 + 0.2 * (Z / c.h_m))
    for k in range(b.bays):
        x0 = k * w / b.bays
        bw = w / b.bays
        sk = s + 19 * k
        # dishes: white parabolic faces (lit rims) of 0.6 to 1.8 m, some grey drum radomes
        n = 3 + int(3 * var(k, "n"))
        for i in range(n):
            r = 0.3 + 0.6 * var(k, i, "r")
            cx = x0 + r + (bw - 2 * r) * var(k, i, "x")
            cz = 0.5 + r + (c.h_m - 1.0 - 2 * r) * var(k, i, "z")
            if var(k, i, "kind") < 0.7:
                col = P.pick(((0.90, 0.90, 0.88), (0.80, 0.81, 0.80), (0.70, 0.71, 0.72)), sk, i)
                c.shape(lambda X, Z, cx=cx, cz=cz, r=r: sd_circle(X, Z, cx, cz, r), cx - r - 0.05, cz - r - 0.05,
                        cx + r + 0.05, cz + r + 0.05, color=col, height=0.3, rough=0.4)
                c.shape(lambda X, Z, cx=cx, cz=cz, r=r: np.abs(sd_circle(X, Z, cx, cz, r * 0.92)) - 0.03,
                        cx - r, cz - r, cx + r, cz + r, mul=0.8)
                c.shape(lambda X, Z, cx=cx, cz=cz, r=r: sd_circle(X, Z, cx - r * 0.25, cz + r * 0.25, r * 0.4),
                        cx - r, cz - r, cx + r, cz + r, mul=1.08)
            else:
                c.rect(cx - r * 0.7, cz - r, cx + r * 0.7, cz + r, color=(0.62, 0.63, 0.63), height=0.25)
                c.rect(cx + r * 0.4, cz - r, cx + r * 0.7, cz + r, mul=0.8)
        # a steel mast or two
        for i in range(2):
            mx = x0 + bw * (0.2 + 0.6 * var(k, i, "m"))
            c.rect(mx - 0.04, 0.3, mx + 0.04, c.h_m, color=(0.35, 0.36, 0.37), height=0.35)
    # the railing: a top rail, posts, two thin rails, its slab's edge under it
    c.rect(0, 0, w, 0.18, color=(0.78, 0.77, 0.74), height=0.4)
    for z in (0.55, 0.85):
        c.rect(0, z, w, z + 0.025, color=(0.32, 0.33, 0.34), height=0.45)
    c.rect(0, 1.12, w, 1.17, color=(0.38, 0.39, 0.40), height=0.45)
    for i in range(b.bays * 2):
        x = (i + 0.5) * w / (b.bays * 2)
        c.rect(x - 0.025, 0.18, x + 0.025, 1.17, color=(0.32, 0.33, 0.34), height=0.45)
