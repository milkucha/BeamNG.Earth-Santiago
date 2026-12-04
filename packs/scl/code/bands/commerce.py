"""Street commerce and the floors over it (bne_urbiq_scl_facade_low)."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import low_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F, sd_arch, sd_circle


@band
def shop_low(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.05, streak=0.07, grime_bottom=0.15)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "sl", k)
        x0, x1 = x + 0.18, x + w - 0.18
        down = 1.0 if var(k, "shut") < 0.45 else 0.15 + 0.45 * var(k, "down")
        col = P.pick((P.GALV, P.GALV, (0.25, 0.40, 0.58), (0.58, 0.22, 0.16), (0.78, 0.74, 0.30)), c.seed,
                     var(k, "rc"))
        inside = P.shop_interior(c, x0, 0, x1, 2.8, s, 0.55)
        P.roller_shutter(c, x0, 0.0, x1, 2.85, down=down, color=col, seed=s, behind=inside)
        if down >= 1.0:
            K.graffiti(c, x0 + 0.2, x1 - 0.2, 0.3, 2.2, s + 7, n=3, scale_m=0.6)
        for i in range(int(3 + 3 * var(k, "goods")) if down < 1.0 else 0):          # goods hung at the door
            gx = x0 + 0.1 + (x1 - x0 - 0.4) * var(k, "gx", i)
            gz = 1.2 + 0.6 * var(k, "gz", i)
            c.rect(gx, gz, gx + 0.18 + 0.2 * var(k, "gw", i), gz + 0.4 + 0.5 * var(k, "gh", i),
                   color=P.pick(P.CLOTHES, s, i), height=-0.2, rough=0.9)
        if down < 1.0 and var(k, "aw") > 0.55:
            P.awning(c, x0 - 0.05, x1 + 0.05, 2.75, 0.7, P.pick(P.FABRIC, c.seed, var(k, "fab")), s,
                     stripes=var(k, "str") > 0.5)
        if var(k, "two") > 0.5:  # tall fascia: one or two sign panels
            xm = x0 + (x1 - x0) * (0.4 + 0.2 * var(k, "xm"))
            P.sign(c, x0, 2.95, xm - 0.05, 3.9, P.pick(P.SIGNS, c.seed, var(k, "s1")), s)
            P.sign(c, xm + 0.05, 3.05, x1, 3.8, P.pick(P.SIGNS, c.seed, var(k, "s2")), s + 1)
        else:
            P.sign(c, x0, 2.95, x1, 3.9, P.pick(P.SIGNS, c.seed, var(k, "s1")), s)
    for k, x, w in bays(c, b.bays):
        c.rect(x - 0.18, 0, x + 0.18, c.h_m, color=P.scale(P.WALL, 0.93), height=0.04)
        c.rect(x - 0.18, 0, x + 0.18, 0.5, mul=0.8)
    K.cables(c, _seed(c, "cab"), n=2, zlo=3.3, zhi=3.95, sag=0.2)


@band
def shop_upper(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.05, streak=0.07, relief=0.003)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "su", k)
        cx = x + w / 2
        P.slider(c, cx - 0.6, 1.0, cx + 0.6, 2.1, s, P.pick((P.ALU, P.ALU_BRONZE), c.seed, var(k, "fc")))
        if var(k, "grl") > 0.5:
            P.grille(c, cx - 0.66, 0.95, cx + 0.66, 2.15, "plain", 0.12, 0.016, height=0.07)
        if var(k, "ac") > 0.55:
            P.ac_unit(c, cx + 0.68, 0.55 + 0.5 * var(k, "acz"), s, w=0.68, h=0.5)
        if var(k, "sign") > 0.7:
            P.sign(c, x + 0.15, 2.3, x + 1.3, 2.85, P.pick(P.SIGNS, c.seed, var(k, "sc")), s)
