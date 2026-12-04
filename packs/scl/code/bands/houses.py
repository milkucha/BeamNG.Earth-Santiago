"""Suburban houses and garden walls (bne_urbiq_scl_facade_low)."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import low_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F, sd_arch, sd_circle


def _house_wall(c: Canvas, ground=False):
    s = _seed(c, "wall")
    K.wall(c, s, mottle=0.05, streak=0.06, grime=0.12 if ground else 0.0, relief=0.004)
    if ground:
        K.dado(c, 0, c.w_m, 0.45, s + 1, k=0.7)
        K.flaking(c, 0, c.w_m, 0, 1.4, s + 2, 0.35)
    P.shade_band(c, 0, c.w_m, c.h_m, 0.45, 0.4)          # the eave's shadow
    return s


def _house_window(c: Canvas, cx, var, k, frame=P.ALU, z0=1.0, z1=2.05, ww=None):
    """A villa window (1.1-1.4 m wide in the photos) with its reja; some with a roller blind or an AC unit."""
    s = _seed(c, "hw", k)
    ww = 1.1 + 0.3 * var(k, "ww") if ww is None else ww
    x0, x1 = cx - ww / 2, cx + ww / 2
    style = P.pick(("plain", "diamond", "sun", "plain", "lattice", None), c.seed, var(k, "reja"))
    col = P.pick((P.IRON, P.IRON, (0.92, 0.92, 0.90), (0.15, 0.25, 0.18)), c.seed, var(k, "rc"))
    K.small_window(c, x0, z0, x1, z1, s, style, frame=frame, reja_col=col,
                   blind=(0.2 + 0.6 * var(k, "bd")) if var(k, "bl") < 0.3 else None)
    if var(k, "ac") < 0.2:
        K.ac_unit(c, x1 + 0.2, z0 - 0.4, s)


@band
def house_window(c: Canvas, b, var):
    _house_wall(c)
    for k, x, w in bays(c, b.bays):
        _house_window(c, x + w / 2, var, k, P.pick((P.ALU, P.ALU_BRONZE, (0.92, 0.92, 0.9)), c.seed, "fr"))


@band(period=3)
def house_door(c: Canvas, b, var):
    s0 = _house_wall(c, ground=True)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "hd", k)
        if k == 0:               # front door, porch light, a small window beside it
            dx0, dx1 = x + 0.8, x + 1.75
            wood = P.pick((P.WOOD_MID, P.WOOD_DARK, P.WOOD_RED), c.seed, var(k, "wood"))
            P.panelled_door(c, dx0, 0.08, dx1, 2.1, s, wood, leaves=1, rows=(0.25, 0.5, 0.25), depth=0.15,
                            stile=0.12, glazed_top=var(k, "gl") > 0.5)
            P.frame(c, dx0 - 0.06, 0.08, dx1 + 0.06, 2.16, 0.06, P.scale(P.WALL, 0.97), 0.03, sides="lrt")
            c.rect(dx0 - 0.15, 0, dx1 + 0.15, 0.08, color=(0.62, 0.58, 0.52), height=0.04)
            P.light_fitting(c, dx1 + 0.3, 1.9, s)
            K.small_window(c, x + 2.3, 1.0, x + 3.4, 2.05, s + 1, "plain")
        elif k == 1:
            _house_window(c, x + w / 2, var, k)
        else:                    # garage-width sliding metal gate
            gx0, gx1 = x + 0.35, x + w - 0.35
            col = P.pick(((0.22, 0.23, 0.24), (0.15, 0.25, 0.18), (0.85, 0.85, 0.82), (0.22, 0.23, 0.24)), c.seed,
                         var(k, "gate"))
            P.reveal(c, gx0, 0, gx1, 2.25, 0.2, 0.05)
            P.metal_gate(c, gx0, 0.0, gx1, 2.2, col, s, rib=0.11, height=0.02,
                         style="ribs" if var(k, "gs") < 0.6 else "grille")
            c.rect(gx0 - 0.05, 2.2, gx1 + 0.05, 2.28, color=P.STEEL_DARK, height=0.05)
            c.rect(gx0, 0, gx1, 0.03, color=(0.35, 0.35, 0.35), height=0.03)
    K.graffiti(c, 0, c.w_m, 0.2, 1.6, s0 + 5, n=3)
    K.cables(c, s0 + 6, n=2, zlo=2.3, zhi=2.7)


@band
def house_brick(c: Canvas, b, var):
    s0 = _seed(c, "brick")
    P.plaster(c, s0)
    P.brickwork(c, 0, 0, c.w_m, c.h_m, s0, course=0.0875, length=0.30)
    # confined masonry: concrete tie-beam (cadena) at the window heads and the top, pillars at the bay edges
    for z0, z1 in ((2.1, 2.35), (2.6, 2.8)):
        P.concrete(c, 0, z0, c.w_m, z1, s0 + int(z0 * 10), color=(0.78, 0.77, 0.74), board=0.25, ties=None,
                   height=0.01)
    for k, x, w in bays(c, b.bays):
        P.concrete(c, x - 0.1, 0, x + 0.1, 2.8, s0 + 7 + k, color=(0.78, 0.77, 0.74), board=0.25, ties=None,
                   height=0.01)
        _house_window(c, x + w / 2, var, k, P.pick((P.ALU, P.ALU_BRONZE), c.seed, "fr"), z1=2.1)
    P.shade_band(c, 0, c.w_m, c.h_m, 0.45, 0.4)
    c.rect(0, 0, c.w_m, 0.3, mul=lambda X, Z: 0.85 + 0.15 * np.clip(Z / 0.3, 0, 1))
    P.streaks(c, 0, c.w_m, 2.1, 1.0, 0.12, s0 + 9)


@band(period=3)
def perimeter_wall(c: Canvas, b, var):
    s0 = _seed(c, "pw")
    P.plaster(c, s0, mottle=0.04, streak=0.05, grime_bottom=0.12)
    # behind the railing: the garden and the house beyond, in shade
    c.rect(0, 0.8, c.w_m, c.h_m, color=lambda X, Z: np.asarray((0.66, 0.64, 0.60), np.float32) * (
        0.75 + 0.25 * np.clip((Z - 0.8) / 1.4, 0, 1))[..., None] + 0 * X[..., None], height=-0.5, rough=0.9)
    P.foliage(c, 0, 1.4, c.w_m, c.h_m, s0 + 1, 0.55, color=(0.26, 0.40, 0.18), height=-0.45)
    P.foliage(c, 0, 0.8, c.w_m, 1.75, s0, 0.9, height=-0.3)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "pwb", k)
        if k == 2:
            P.metal_gate(c, x + 0.25, 0.02, x + w - 0.25, 2.0, P.pick(((0.15, 0.25, 0.18), (0.20, 0.20, 0.22),
                                                                      (0.35, 0.2, 0.12)), c.seed, "gate"), s,
                         rib=0.1)
        else:
            P.railing(c, x + 0.2, x + w - 0.2, 0.8, 2.0, 0.12, 0.02, 0.04, height=0.05,
                      style="plain" if var(k, "rs") < 0.6 else "diag")
            P.moulding(c, 0.74, [(0.03, 0.02, 0.06, 0.75, 0.9), (0.05, 0.06, 0.06, 1.04, 1.04)], x + 0.2,
                       x + w - 0.2)
    for k, x, w in bays(c, b.bays):
        c.rect(x - 0.2, 0, x + 0.2, 2.05, color=P.scale(P.WALL, 0.98), height=0.08)
        c.rect(x + 0.16, 0, x + 0.2, 2.05, mul=0.8)
        P.moulding(c, 2.05, [(0.04, 0.08, 0.12, 0.7, 0.9), (0.08, 0.12, 0.12, 1.04, 1.0),
                             (0.03, 0.08, 0.04, 1.08, 1.0)], x - 0.26, x + 0.26)
    c.rect(0, 0, c.w_m, 0.25, mul=lambda X, Z: 0.8 + 0.2 * np.clip(Z / 0.25, 0, 1))
    K.graffiti(c, 0, c.w_m, 0.1, 0.7, s0 + 4, n=2, scale_m=0.3)
