"""1930-60 modernist blocks, galerias, 1960-80 exposed concrete (bne_urbiq_scl_facade_mod)."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F, sd_arch, sd_circle


@band
def mod_shop(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.025, streak=0.04, grime_bottom=0.08)
    w_all = c.w_m
    # fascia band for the signs and the thin concrete marquee under it
    c.rect(0, 3.25, w_all, 4.22, mul=0.97, height=0.03)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "ms", k)
        pier = 0.45
        x0, x1 = x + pier / 2, x + w - pier / 2
        kind = var(k, "kind")
        if kind < 0.55:
            P.shopfront(c, x0, 0.0, x1, 3.0, s, frame_col=P.pick((P.ALU, P.STEEL_DARK, P.ALU_BRONZE), c.seed,
                                                                   var(k, "fr")), door=True, mullions=2)
        else:
            down = 1.0 if kind > 0.8 else 0.35 + 0.3 * var(k, "down")
            col = P.pick((P.GALV, P.GALV, (0.30, 0.42, 0.55), (0.55, 0.20, 0.16), (0.30, 0.45, 0.32)), c.seed,
                         var(k, "rc"))
            P.roller_shutter(c, x0, 0.0, x1, 3.0, down=down, color=col, seed=s,
                             behind=P.shop_interior(c, x0, 0, x1, 3.0, s, 0.45))
        sx0, sx1 = x + 0.35 + 0.3 * var(k, "sl"), x + w - 0.35 - 0.3 * var(k, "sr")
        P.sign(c, sx0, 3.42, sx1, 4.08, P.pick(P.SIGNS, c.seed, var(k, "sign")), s)
    for k, x, w in bays(c, b.bays):
        P.stone_panels(c, x - 0.225, 0, x + 0.225, 3.25, P.pick((P.STONE_DARK, P.STONE_LIGHT, (0.45, 0.30, 0.25)),
                                                                c.seed, "pier"),
                       _seed(c, "pier", k), pw=0.45, ph=0.55, height=0.05)
    # the marquee: a thin projecting slab and its shadow on the shopfronts
    P.moulding(c, 3.0, [(0.04, 0.55, 0.6, 0.55, 0.7), (0.14, 0.6, 0.6, 0.97, 0.97), (0.03, 0.6, 0.6, 1.08, 1.08)])
    P.shade_band(c, 0, w_all, 3.0, 0.9, 0.35)
    P.string_course(c, 4.25, 0.1, 0.03)


@band
def mod_arcade(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.025, streak=0.045)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "ma", k)
        col = 0.62
        x0, x1 = x + col / 2, x + w - col / 2
        # the arcade's depth: dark, a little lighter low down where the floor catches light
        P.dark_room(c, x0, 0, x1, 4.0, s, depth=-0.9, tone=1.0)
        c.rect(x0, 0, x1, 0.18, color=(0.42, 0.40, 0.37), height=-0.9)
        if var(k, "gal") > 0.6:  # a galeria: a corridor going in, lit shops down it, its end bright
            cx = (x0 + x1) / 2
            c.rect(cx - 1.0, 0.18, cx + 1.0, 3.3, color=(0.20, 0.19, 0.18), height=-1.0)
            for side in (-1, 1):
                for i in range(3):
                    fx = cx + side * (0.62 - i * 0.18)
                    c.rect(min(fx, fx + side * 0.15), 0.35 + i * 0.25, max(fx, fx + side * 0.15), 2.6 - i * 0.25,
                           color=P.shop_interior(c, cx - 1, 0, cx + 1, 3, s + i, 0.55), height=-1.0)
            c.rect(cx - 0.32, 0.9, cx + 0.32, 2.2, color=(0.80, 0.78, 0.70), height=-1.0)
            c.rect(cx - 0.32, 0.9, cx + 0.32, 1.15, color=(0.55, 0.52, 0.48), height=-1.0)
        else:                    # shop glazing at the back of the arcade, in its shade
            P.shopfront(c, x0 + 0.25, 0.18, x1 - 0.25, 3.2, s, frame_col=P.STEEL_DARK, door=var(k, "d") > 0.4,
                        mullions=2, lit=0.42)
            c.rect(x0 + 0.25, 0.18, x1 - 0.25, 3.2, mul=0.62)
            c.rect(x0 + 0.25, 3.2, x1 - 0.25, 3.7, color=P.pick(P.SIGNS, c.seed, var(k, "sg")), height=-0.9)
            c.rect(x0 + 0.25, 3.2, x1 - 0.25, 3.7, mul=0.45)
        for i in range(3):       # ceiling lights in the soffit
            lx = x0 + (x1 - x0) * (i + 0.5) / 3
            c.rect(lx - 0.18, 3.82, lx + 0.18, 3.88, color=(0.95, 0.93, 0.85), height=-0.85)
        P.shade_band(c, x0, x1, 4.0, 1.4, 0.5)
    for k, x, w in bays(c, b.bays):
        P.stone_panels(c, x - 0.31, 0, x + 0.31, 4.0, P.STONE_DARK, _seed(c, "col", k), pw=0.62, ph=0.8,
                       height=0.05, speck=0.12)
        c.rect(x - 0.31, 0, x - 0.27, 4.0, mul=1.25)
        c.rect(x + 0.26, 0, x + 0.31, 4.0, mul=0.7)
    # the beam over the arcade
    P.moulding(c, 4.0, [(0.06, 0.0, 0.05, 0.6, 0.8), (0.12, 0.05, 0.05, 0.98, 0.98)])
    P.string_course(c, 4.85, 0.1, 0.03)


@band
def mod_punched(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.022, streak=0.04)
    c.rect(0, 0.0, c.w_m, 0.012, mul=0.8, height=-0.004)        # the floor joint
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "mp", k)
        ww, z0, z1 = 1.5, 0.95, 2.4
        x0, x1 = cx - ww / 2, cx + ww / 2
        frame_col = P.pick((P.STEEL_DARK, P.STEEL_DARK, (0.85, 0.85, 0.82), (0.25, 0.32, 0.30)), c.seed,
                           var(k, "fc"))
        # a thin projecting concrete frame round the opening, as many 1940s blocks have
        P.frame(c, x0 - 0.08, z0 - 0.02, x1 + 0.08, z1 + 0.08, 0.08, P.scale(P.WALL, 1.01), 0.04)
        P.window(c, x0, z0, x1, z1, s, depth=0.18, jamb=0.04, ft=0.04, frame_col=frame_col, nx=1, nz=3,
                 bar_t=0.022, sill_proj=0.08)
        if var(k, "bl") > 0.8:          # exterior roller blind partly down
            P.roller_shutter(c, x0 + 0.04, z0 + 0.5, x1 - 0.04, z1, 1.0, (0.72, 0.68, 0.58), s, 0.05, 0.0, 0.01)


@band
def mod_ribbon(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.022, streak=0.035)
    z0, z1 = 0.95, 2.35
    w_all = c.w_m
    c.rect(0, z0, w_all, z1, mul=0.8, height=-0.14)
    for k, x, w in bays(c, b.bays):
        for i in range(4):
            px0 = x + i * 1.0
            s = _seed(c, "rb", k, i)
            P.glass(c, px0, z0, px0 + 1.0, z1, s, depth=-0.16, interior=P.pick(
                ("dark", "blind", "blind_half", "curtain", "net", "dark"), c.seed, var(k, "in", i)))
            c.rect(px0, 1.95, px0 + 1.0, 1.98, color=P.STEEL_DARK, height=-0.12)
    for k, x, w in bays(c, b.bays):
        for i in range(4):
            mx = x + i * 1.0
            c.rect(mx - 0.03, z0, mx + 0.03, z1, color=P.STEEL_DARK, height=-0.1, rough=0.5)
    c.rect(0, z1 - 0.04, w_all, z1, color=P.STEEL_DARK, height=-0.1)
    c.rect(0, z0, w_all, z0 + 0.04, color=P.STEEL_DARK, height=-0.1)
    # a projecting concrete sill line and a thin lintel line
    P.moulding(c, z0 - 0.07, [(0.04, 0.02, 0.08, 0.7, 0.9), (0.03, 0.08, 0.08, 1.05, 1.05)])
    P.streaks(c, 0, w_all, z0 - 0.07, 0.6, 0.07, _seed(c, "st"))
    c.rect(0, z1, w_all, z1 + 0.03, mul=0.9, height=0.01)


@band
def brutal_grid(c: Canvas, b, var):
    s0 = _seed(c, "conc")
    P.concrete(c, 0, 0, c.w_m, c.h_m, s0, board=0.145, ties=None)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "bg", k)
        x0, x1 = x + 0.2, x + w - 0.2
        # solid coloured panel under the window, recessed
        col = P.pick(((0.70, 0.45, 0.22), (0.62, 0.25, 0.18), (0.25, 0.42, 0.45), (0.78, 0.74, 0.66),
                      (0.70, 0.45, 0.22)), c.seed, var(k, "panel") if var(k, "pv") > 0.7 else 0)
        P.flat(c, x0, 0.34, x1, 1.0, col, s, var=0.05, height=-0.14, rough=0.6)
        for j in range(1, 4):
            jx = x0 + (x1 - x0) * j / 4
            c.rect(jx - 0.006, 0.34, jx + 0.006, 1.0, mul=0.7, height=-0.145)
        c.rect(x0, 0.96, x1, 1.0, mul=0.7)
        P.window(c, x0, 1.0, x1, 2.6, s, depth=0.26, jamb=0.03, ft=0.05, frame_col=P.ALU, nx=2, nz=0, bar_t=0.05,
                 sill=False)
        P.shade_band(c, x0, x1, 2.6, 0.25, 0.25)
    # the frame: slab edge and columns, board-marked, proud of the infill
    P.concrete(c, 0, 0, c.w_m, 0.34, s0 + 1, board=0.17, ties=(0.6, 0.17), height=0.22, tie_off=(0.15, 0.17))
    P.concrete(c, 0, 2.6, c.w_m, c.h_m, s0 + 3, board=0.15, ties=None, height=0.22)
    for k, x, w in bays(c, b.bays):
        P.concrete(c, x - 0.2, 0, x + 0.2, c.h_m, s0 + 2 + k, board=0.145, ties=None, height=0.24)
        c.rect(x + 0.17, 0.34, x + 0.2, 2.6, mul=0.85)
    P.streaks(c, 0, c.w_m, 0.34, 0.25, 0.10, s0 + 9)
    c.rect(0, 0.0, c.w_m, 0.02, mul=0.75)
