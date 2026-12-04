"""Sheds, workshops and big boxes (gl_* on bne_urbiq_scl_low_b and bne_urbiq_scl_low_d). Brands are never drawn: the sign
bands are blank coloured panels. References: out/tex_low/observations.md."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import low_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas

CLAD = ((0.86, 0.86, 0.84), (0.66, 0.68, 0.70), (0.80, 0.81, 0.80), (0.34, 0.45, 0.60), (0.70, 0.72, 0.70))


def _plinth(c: Canvas, s, h=1.0, painted=None):
    P.block_plinth(c, 0, 0, c.w_m, h, s, color=painted or (0.70, 0.69, 0.66))
    c.rect(0, h - 0.04, c.w_m, h + 0.05, color=(0.55, 0.56, 0.57), height=0.05)        # flashing over the blocks
    c.rect(0, 0, c.w_m, 0.25, mul=lambda X, Z: 0.78 + 0.22 * np.clip(Z / 0.25, 0, 1))


@band
def gl_upper(c: Canvas, b, var):
    s = _seed(c, "glu")
    P.plaster(c, s)
    col = P.pick(CLAD, c.seed, var(0, "clad"))
    K.ribbed(c, 0, 0, c.w_m, c.h_m, col, s + 1, pitch=0.25, rib=0.06, rust=0.15 + 0.25 * var(0, "rust"))
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "glub", k)
        if var(k, "light") < 0.6:      # translucent roof-light sheets in the wall
            lz = 3.8 + 0.6 * var(0, "lz")
            c.rect(x + 0.5, lz, x + w - 0.5, lz + 0.8, color=lambda X, Z: K.rgb((0.84, 0.86, 0.78)) * (
                0.88 + 0.12 * np.cos((X % 0.25) / 0.25 * 2 * math.pi))[..., None] + 0 * Z[..., None], height=0.02,
                rough=0.3)
        if var(k, "vent") < 0.35:
            vx = x + 1.0 + 3.0 * var(k, "vx")
            c.rect(vx, 4.6, vx + 0.6, 5.2, color=(0.35, 0.36, 0.37), height=0.08)
            for i in range(6):
                c.rect(vx + 0.04, 4.65 + 0.09 * i, vx + 0.56, 4.68 + 0.09 * i, mul=0.5)
        c.rect(x - 0.02, 0, x + 0.02, c.h_m, mul=0.8)           # sheet lap
    _plinth(c, s + 2, 0.9)
    c.rect(0, c.h_m - 0.2, c.w_m, c.h_m, color=(0.66, 0.67, 0.68), height=0.08)          # eave flashing
    P.streaks(c, 0, c.w_m, c.h_m - 0.2, 2.0, 0.12, s + 3)
    K.graffiti(c, 0, c.w_m, 0.1, 2.2, s + 4, n=3, scale_m=0.7)


@band(period=2)
def gl_shed_b(c: Canvas, b, var):
    s = _seed(c, "gsb")
    P.plaster(c, s)
    col = P.pick(CLAD, c.seed, var(0, "clad"))
    K.ribbed(c, 0, 1.2, c.w_m, c.h_m, col, s + 1, pitch=0.25, rib=0.06, rust=0.2)
    _plinth(c, s + 2, 1.2)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "gsbb", k)
        if k == 0:              # the big sliding door on its top track
            dx0, dx1 = x + 0.6, x + 5.0
            c.rect(dx0 - 0.1, 4.45, dx1 + 1.2, 4.6, color=(0.30, 0.31, 0.32), height=0.12)
            P.metal_gate(c, dx0, 0.0, dx1, 4.45, P.pick(K.GATE_COLOURS + (P.GALV,), c.seed, var(k, "door")), sk,
                         rib=0.2, height=0.06)
            c.rect(dx0 + 0.5, 0.0, dx0 + 0.6, 4.4, mul=0.8)
            K.graffiti(c, dx0 + 0.3, dx1 - 0.3, 0.4, 2.4, sk + 1, n=2, scale_m=0.8)
        else:                   # office window with rejas and a personnel door in the plinth wall
            P.block_plinth(c, x + 0.4, 1.2, x + 3.6, 3.0, sk, color=(0.72, 0.71, 0.68))
            K.small_window(c, x + 0.8, 1.2, x + 2.3, 2.3, sk, "plain")
            K.steel_door(c, x + 2.6, 0.0, x + 3.5, 2.1, P.pick(K.GATE_COLOURS, c.seed, var(k, "pd")), sk,
                         style="panel")
            P.sign(c, x + 0.6, 4.6, x + w - 0.6, 5.5, P.pick(P.SIGNS, c.seed, var(k, "sign")), sk, height=0.1)
    c.rect(0, c.h_m - 0.2, c.w_m, c.h_m, color=(0.66, 0.67, 0.68), height=0.08)
    P.streaks(c, 0, c.w_m, c.h_m - 0.2, 2.0, 0.12, s + 3)


@band(period=4)
def gl_masonry(c: Canvas, b, var):
    s = _seed(c, "glm")
    K.wall(c, s, mottle=0.06, streak=0.09, grime=0.2)
    K.flaking(c, 0, c.w_m, 0, 4.0, s + 1, 0.4)
    brick = var(0, "brick") < 0.4
    if brick:                   # unrendered brick or block below the sign band
        P.brickwork(c, 0, 0, c.w_m, 3.9, s + 2, color=(0.58, 0.32, 0.24))
    K.coping(c, 5.75, 0.25, 0.08)
    P.streaks(c, 0, c.w_m, 5.75, 1.5, 0.15, s + 3)
    # the sign band: painted straight on the wall across the whole front (blank, own colour)
    col = P.pick(P.SIGNS, c.seed, var(0, "band"))
    P.sign(c, 0.05, 4.0, c.w_m - 0.05, 5.4, col, s + 4, height=0.02, style="plain")
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "glmb", k)
        if k in (0, 2):         # a workshop opening with a roller shutter or sheet doors
            x0, x1 = x + 0.8, x + w - 0.8
            P.reveal(c, x0, 0, x1, 3.6, 0.2, 0.06)
            if var(k, "kind") < 0.6:
                down = 1.0 if var(k, "open") < 0.6 else 0.35
                P.roller_shutter(c, x0, 0.0, x1, 3.6, down=down, seed=sk, slat=0.1, box=0.35,
                                 color=P.pick((P.GALV, (0.25, 0.40, 0.58), (0.58, 0.22, 0.16), (0.78, 0.74, 0.30)),
                                              c.seed, var(k, "sc")),
                                 behind=lambda X, Z: K.rgb((0.14, 0.13, 0.12)) * (0.8 + 0.3 * noise.at(
                                     X, Z, 0.5, 0.5, 9, c.w_m))[..., None] + 0 * Z[..., None])
            else:
                P.metal_gate(c, x0, 0, x1, 3.5, P.pick(K.GATE_COLOURS, c.seed, var(k, "gc")), sk, rib=0.15)
                c.rect((x0 + x1) / 2 - 0.01, 0, (x0 + x1) / 2 + 0.01, 3.5, mul=0.35)
            c.rect(x0 - 0.15, 3.6, x1 + 0.15, 3.85, color=(0.74, 0.73, 0.70), height=0.06)     # concrete lintel
        elif k == 1:            # barred high windows and a steel door
            for i in range(2):
                wx = x + 0.8 + 2.6 * i
                P.window(c, wx, 2.2, wx + 1.6, 3.5, sk + i, depth=0.2, frame_col=(0.2, 0.2, 0.2), nx=3, nz=1,
                         interior="dark")
                P.grille(c, wx - 0.03, 2.2, wx + 1.63, 3.5, "plain", 0.12, 0.02, height=0.07)
            K.steel_door(c, x + 2.0, 0.0, x + 3.0, 2.2, P.pick(K.GATE_COLOURS, c.seed, var(k, "dc")), sk,
                         style="ribs")
        else:                   # blank wall with a pier and a downpipe
            c.rect(x + 2.7, 0, x + 3.3, 3.95, color=P.scale(P.WALL, 0.95), height=0.08)
            P.downpipe(c, x + 5.6, 0, 5.75, 0.1, (0.6, 0.6, 0.6))
    K.graffiti(c, 0, c.w_m, 0.2, 2.4, s + 6, n=10, scale_m=0.9)


@band(period=4)
def gl_box(c: Canvas, b, var):
    s = _seed(c, "glb")
    P.plaster(c, s)
    col = P.pick(((0.70, 0.71, 0.72), (0.86, 0.86, 0.85), (0.55, 0.57, 0.59), (0.80, 0.78, 0.72)), c.seed,
                 var(0, "clad"))
    K.ribbed(c, 0, 0.8, c.w_m, 5.2, col, s + 1, pitch=0.6, rib=0.04, depth=0.02, horizontal=True, dirt=0.08)
    P.concrete(c, 0, 0, c.w_m, 0.8, s + 2, color=(0.42, 0.42, 0.42), board=0.4, ties=None, height=0.04)
    band_col = P.pick(((0.78, 0.14, 0.12), (0.12, 0.30, 0.66), (0.10, 0.50, 0.30), (0.95, 0.60, 0.10),
                       (0.20, 0.20, 0.22)), c.seed, var(0, "band"))
    c.rect(0, 5.2, c.w_m, 6.0, color=band_col, height=0.1, rough=0.4)          # the coloured band at the top
    c.rect(0, 5.2, c.w_m, 5.24, mul=0.6)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "glbb", k)
        if k == 0:              # the entrance: canopy, glass doors, trolley bay
            x0, x1 = x + 0.6, x + w - 0.6
            P.glass(c, x0, 0.0, x1, 3.0, sk, depth=-0.15, interior="dark", refl=0.8)
            c.rect(x0, 0, x1, 3.0, color=P.shop_interior(c, x0, 0, x1, 3.0, sk, 0.7), height=-0.2, opacity=0.5,
                   rough=0.1)
            P.bars(c, x0, 0.0, x1, 3.0, 3, 1, 0.06, P.ALU, -0.1)
            P.frame(c, x0, 0, x1, 3.0, 0.08, P.ALU, -0.08)
            c.rect(x0 - 0.8, 3.1, x1 + 0.8, 3.7, color=band_col, height=0.55, rough=0.4)          # canopy fascia
            P.shade_band(c, x0 - 0.8, x1 + 0.8, 3.1, 0.9, 0.55)
        elif k == 2:            # emergency door and a loading door
            K.steel_door(c, x + 1.0, 0.0, x + 2.0, 2.2, (0.30, 0.31, 0.32), sk, style="panel")
            c.rect(x + 0.9, 2.2, x + 2.1, 2.3, color=(0.3, 0.3, 0.3), height=0.15)
            c.rect(x + 1.35, 2.35, x + 1.65, 2.5, color=(0.1, 0.6, 0.25), height=0.05)       # exit light box
            P.roller_shutter(c, x + 2.8, 0.0, x + 5.6, 3.8, down=1.0, color=P.GALV, seed=sk, slat=0.1, box=0.35)
        else:                   # blank wall: a downpipe, a vent, scuffs
            P.downpipe(c, x + 5.8, 0.8, 5.2, 0.12, (0.6, 0.61, 0.62))
            if var(k, "vent") < 0.5:
                c.rect(x + 2.0, 4.2, x + 2.8, 4.8, color=(0.4, 0.41, 0.42), height=0.08)
    K.graffiti(c, 0, c.w_m, 0.1, 1.6, s + 5, n=4, scale_m=0.6)
