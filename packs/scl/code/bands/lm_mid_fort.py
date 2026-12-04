"""Castillo Hidalgo on Cerro Santa Lucía: its own bands (sheet bne_urbiq_scl_lm_mid_a). References:
data/reference/landmarks/castillo_hidalgo: the north approach is a terrace of bare brick (pilasters, stone
balustrades, iron vases and statues) climbed by a double stair to an iron gate with a crest; behind it the
castle proper: an ochre-orange house of two arcaded storeys with balustraded loggias under a dark roof."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.bands import lm_mid_util as U
from urbiq.textures.canvas import Canvas, sd_circle, sd_segment

BRICK = (0.62, 0.36, 0.25)
STONE = (0.74, 0.72, 0.66)
IRON = (0.09, 0.09, 0.10)
CASTLE_OCHRE = (0.78, 0.50, 0.22)


def _brick(c: Canvas, x0, z0, x1, z1, seed):
    P.brickwork(c, x0, z0, x1, z1, seed, course=0.075, length=0.28, color=BRICK, mortar=(0.70, 0.66, 0.58))


def _pier(c: Canvas, cx, z0, z1, seed, w=0.9, vase=True):
    _brick(c, cx - w / 2, z0, cx + w / 2, z1, seed)
    c.rect(cx - w / 2, z0, cx + w / 2, z1, height=0.25, hmode="add")
    c.rect(cx + w / 2 - 0.1, z0, cx + w / 2, z1, mul=0.75)
    c.rect(cx - w / 2 - 0.08, z1 - 0.25, cx + w / 2 + 0.08, z1, color=P.scale(BRICK, 1.05), height=0.32)
    if vase:
        c.shape(lambda X, Z: np.maximum(np.abs(X - cx) - 0.38 * np.sqrt(np.clip(1 - (Z - z1) / 0.5, 0, 1)),
                                        z1 - Z), cx - 0.5, z1,
                cx + 0.5, z1 + 0.45, color=IRON, height=0.4)


@band(period=2)
def ch_wall(c: Canvas, b, var):
    """Bay 0: the brick terrace wall, pilasters with iron vases, a stone balustrade on top; bay 1: the double
    stair rising to the iron gate with its crest between two tall piers."""
    w, h = c.w_m, c.h_m
    P.plaster(c, 1)
    _brick(c, 0, 0, w, h, _seed(c, "brick"))
    U.ashlar(c, 0, 0, w, 0.9, STONE, _seed(c, "base"), bw=1.1, bh=0.45, tone=0.08)
    bw = w / 2
    zt = h - 1.0
    # bay 0: two pilasters, balustrade
    for x in (bw * 0.25, bw * 0.75):
        _pier(c, x, 0.9, zt, _seed(c, "p", x))
    U.balustrade(c, 0.0, bw, zt, h - 0.05, STONE, pitch=0.35)
    # bay 1: stairs up from both sides to a landing at 3.2 m, the gate above it
    cx = bw * 1.5
    land = 3.2
    for sx in (-1, 1):
        x_end = cx + sx * 1.8
        x_start = cx + sx * (bw / 2 - 0.3)
        pts = [(x_start, 0.9), (x_end, land), (x_end, land - 0.35), (x_start, 0.55)]
        c.shape(lambda X, Z, xa=x_start, xb=x_end: np.maximum(
            sd_segment(X, Z, xa, 0.9 + 0.15, xb, land + 0.15, 0.28), -1e9 + 0 * X), min(x_start, x_end) - 0.4, 0.4,
            max(x_start, x_end) + 0.4, land + 0.6, color=P.scale(BRICK, 1.12), height=0.35)
        _pier(c, x_end + sx * 0.3, land, land + 4.2, _seed(c, "gp", sx), w=1.0)
        # a dark bronze statue on the stair's newel
        c.shape(lambda X, Z, xs=x_start: np.maximum(np.abs(X - xs) - 0.18 + 0.08 * (Z - 1.5),
                                                    np.abs(Z - 1.9) - 0.75), x_start - 0.4, 1.0, x_start + 0.4, 2.8,
                color=(0.15, 0.15, 0.14), height=0.4)
    # the gate: iron bars, a lantern-yellow courtyard behind, the crest above
    gx0, gx1 = cx - 1.3, cx + 1.3
    c.rect(gx0, land, gx1, zt - 0.3, color=CASTLE_OCHRE, height=-1.5)
    c.rect(gx0, land, gx1, land + 1.2, mul=0.7)
    P.grille(c, gx0, land, gx1, zt - 0.3, style="plain", pitch=0.14)
    P.railing(c, cx - 3.6, cx + 3.6, land, land + 1.0, pitch=0.12, style="scroll")
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, cx, zt + 0.1, 0.65)) - 0.05, cx - 0.8, zt - 0.6, cx + 0.8, h,
            color=IRON, height=0.1)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, zt + 0.1, 0.35), cx - 0.5, zt - 0.3, cx + 0.5, zt + 0.5,
            color=(0.25, 0.22, 0.15), height=0.1)
    U.balustrade(c, bw, cx - 2.2, zt, h - 0.05, STONE, pitch=0.35)
    U.balustrade(c, cx + 2.2, w, zt, h - 0.05, STONE, pitch=0.35)
    c.full(mul=lambda X, Z: 1 - 0.12 * np.clip(np.sin(X * 1.7) * np.sin(Z * 2.3), 0, 1))


@band(period=2)
def ch_house(c: Canvas, b, var):
    """The castle house: ochre-orange render, a ground storey of round arches and an upper loggia of square piers
    with stone-coloured balustrades and dark openings; crenels on the parapet (bay 1)."""
    w, h = c.w_m, c.h_m
    U.wall(c, CASTLE_OCHRE, _seed(c, "wall"), mottle=0.07, streak=0.08, grime_bottom=0.2)
    bw = w / 2
    for k in range(2):
        cx = (k + 0.5) * bw
        c.shape(U.arch_sdf(cx - 1.2, cx + 1.2, 0.0, 2.8), cx - 1.3, 0, cx + 1.3, 4.1, color=(0.16, 0.13, 0.10),
                height=-0.8)
        c.rect(cx - 1.5, 5.0, cx + 1.5, 8.2, color=(0.13, 0.11, 0.09), height=-0.8)
        P.window(c, cx - 1.1, 5.6, cx + 1.1, 8.0, _seed(c, "w", k), depth=0.5, frame_col=(0.2, 0.15, 0.1), nx=2,
                 nz=1, interior="dark", sill=False)
        U.balustrade(c, cx - 1.5, cx + 1.5, 4.6, 5.6, P.scale(CASTLE_OCHRE, 1.15), pitch=0.3)
    P.moulding(c, 4.2, [(0.15, 0.05, 0.15, 0.85, 1.0), (0.25, 0.15, 0.15, 1.0, 1.0)], base=CASTLE_OCHRE)
    U.recolor(c, 0, 4.2, w, 4.6, CASTLE_OCHRE)
    z = P.moulding(c, 8.6, [(0.15, 0.05, 0.2, 0.85, 1.0), (0.3, 0.2, 0.2, 1.0, 1.0)], base=CASTLE_OCHRE)
    U.recolor(c, 0, 8.6, w, z, CASTLE_OCHRE)
    # crenellated parapet over bay 1, a balustrade over bay 0
    U.balustrade(c, 0.2, bw - 0.2, z, h, P.scale(CASTLE_OCHRE, 1.15), pitch=0.3)
    n = 4
    for i in range(n):
        x0 = bw + (i + 0.15) * bw / n
        c.rect(x0, z, x0 + bw / n * 0.6, h, color=P.scale(CASTLE_OCHRE, 1.05), height=0.15)
        c.rect(x0, h - 0.12, x0 + bw / n * 0.6, h, color=(0.85, 0.78, 0.45), height=0.2)
    P.streaks(c, 0, w, z - 0.3, 3.0, 0.14, _seed(c, "streak"))
