"""Garden and street-front walls (pw_* on bne_urbiq_scl_low_d): every band is 2.2 m high, 12 m in 3 bays of 4 m, so the
mesher can run any of them along one front and change type at a bay boundary. Bay roles are fixed (period 3):
the gate, where a band has one, is always bay 2 (pw_gates: bay 0 pedestrian, 1 sliding vehicle, 2 swing vehicle).
References: out/tex_low/observations.md (west, Providencia and Las Condes street fronts)."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands import low_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas


def _sliding_gate(c: Canvas, x0, x1, top, col, seed, solid=True):
    """A sliding vehicle gate on a ground track: sheet steel (ribbed) or bars, frame and the track."""
    if solid:
        P.metal_gate(c, x0, 0.04, x1, top, col, seed, rib=0.12, height=0.03)
    else:
        P.frame(c, x0, 0.04, x1, top, 0.05, col, 0.04)
        K.behind(c, 0.04, seed)
        P.railing(c, x0, x1, 0.04, top, 0.11, 0.022, 0.05, color=col, height=0.05)
    c.rect(x0 - 0.1, 0, x1 + 0.6, 0.04, color=(0.3, 0.3, 0.3), height=0.02)


@band(period=3)
def pw_solid(c: Canvas, b, var):
    s = _seed(c, "pws")
    K.wall(c, s, mottle=0.06, streak=0.07, grime=0.16)
    K.coping(c, 2.08, 0.12, 0.05)
    col = P.pick(K.GATE_COLOURS, c.seed, var(0, "gate"))
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "pwsb", k)
        if k == 2:
            P.reveal(c, x + 0.25, 0, x + w - 0.25, 2.08, 0.06, 0.04)
            _sliding_gate(c, x + 0.3, x + w - 0.3, 2.05, col, sk)
            if var(k, "mural") < 0.4:          # a painted gate (abstract mural, no letters)
                K.graffiti(c, x + 0.5, x + w - 0.5, 0.4, 1.8, sk + 1, n=6, scale_m=0.9)
        else:
            if var(k, "patch") < 0.5:
                K.repaint(c, x + 0.4 + 1.5 * var(k, "px"), 0.2, x + 2.4 + 1.5 * var(k, "px"), 1.6,
                          0.94 + 0.1 * var(k, "pk"))
        c.rect(x - 0.18, 0, x + 0.18, 2.08, color=P.scale(P.WALL, 0.97), height=0.05)     # pilaster
    K.flaking(c, 0, c.w_m, 0, 1.0, s + 2, 0.4)
    K.graffiti(c, 0, c.w_m * 2 / 3, 0.3, 1.9, s + 3, n=5, scale_m=0.7)


@band
def pw_brick_hedge(c: Canvas, b, var):
    s = _seed(c, "pwb")
    P.plaster(c, s)
    K.behind(c, 0.9, s + 1, garden=False, tone=(0.16, 0.24, 0.12))
    P.foliage(c, 0, 0.85, c.w_m, 2.12, s + 2, 0.95, color=K.HEDGE, height=None)
    P.foliage(c, 0, 0.85, c.w_m, 2.05, s + 3, 0.7, color=(0.20, 0.34, 0.14), height=None)
    brick = P.pick(((0.58, 0.30, 0.21), (0.66, 0.38, 0.26), (0.52, 0.27, 0.20)), c.seed, var(0, "brick"))
    P.brickwork(c, 0, 0, c.w_m, 0.9, s + 4, color=brick, height=0.02)
    c.rect(0, 0.9, c.w_m, 0.97, color=(0.72, 0.71, 0.68), height=0.06)                 # coping
    for k, x, w in bays(c, b.bays):
        K.pier(c, x, 1.25, w=0.42, brick=brick, seed=_seed(c, "pwbp", k))
    c.rect(0, 0, c.w_m, 0.2, mul=lambda X, Z: 0.82 + 0.18 * np.clip(Z / 0.2, 0, 1))


@band(period=3)
def pw_security(c: Canvas, b, var):
    s = _seed(c, "pwx")
    P.plaster(c, s)
    K.behind(c, 1.75, s + 1)
    K.wall(c, s, mottle=0.04, streak=0.06, grime=0.1)
    c.rect(0, 1.72, c.w_m, c.h_m, color=(0.13, 0.20, 0.10), height=-0.6)      # the garden's trees over the wall
    P.foliage(c, 0, 1.72, c.w_m, c.h_m, s + 2, 0.8, color=(0.20, 0.33, 0.15), height=-0.5)
    K.coping(c, 1.62, 0.1, 0.05)
    K.electric_fence(c, 0, c.w_m, 1.72, posts=2.0, wires=4, gap=0.11)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "pwxb", k)
        if k == 2:              # a steel pedestrian door, intercom, a camera bracket
            K.steel_door(c, x + 1.5, 0.0, x + 2.5, 1.62, P.pick(K.GATE_COLOURS, c.seed, var(k, "d")), sk,
                         style="ribs", depth=0.06)
            c.rect(x + 2.7, 1.1, x + 2.85, 1.3, color=(0.25, 0.25, 0.26), height=0.05)
        c.rect(x - 0.2, 0, x + 0.2, 1.62, color=P.scale(P.WALL, 0.97), height=0.05)
    c.rect(0, 0, c.w_m, 0.2, mul=lambda X, Z: 0.82 + 0.18 * np.clip(Z / 0.2, 0, 1))


@band(period=3)
def pw_wood(c: Canvas, b, var):
    s = _seed(c, "pwt")
    P.plaster(c, s)
    K.behind(c, 0.5, s + 1)
    wood = P.pick((P.WOOD_MID, (0.55, 0.40, 0.26), (0.45, 0.20, 0.14), (0.30, 0.22, 0.17)), c.seed, var(0, "wood"))
    gap = 0.012 if var(0, "tight") < 0.6 else 0.04
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "pwtb", k)
        if k == 2:              # the timber gate, vertical boards in a frame
            K.slats(c, x + 0.25, 0.03, x + w - 0.25, 1.95, wood, sk, slat=0.1, gap=0.01, horizontal=False,
                    height=0.05)
            P.frame(c, x + 0.25, 0.03, x + w - 0.25, 1.95, 0.06, P.scale(wood, 0.85), 0.06)
            c.rect(x + w / 2 - 0.01, 0.03, x + w / 2 + 0.01, 1.95, mul=0.4)
        else:
            c.rect(x, 0, x + w, 0.5, color=P.scale(P.WALL, 0.95), height=0.04)
            c.rect(x, 0.48, x + w, 0.52, color=P.scale(P.WALL, 1.0), height=0.07)
            K.slats(c, x + 0.2, 0.52, x + w - 0.2, 1.95, wood, sk, slat=0.09, gap=gap, horizontal=True,
                    height=0.04)
        K.pier(c, x, 2.0, w=0.4, seed=sk)
    c.rect(0, 0, c.w_m, 0.2, mul=lambda X, Z: 0.82 + 0.18 * np.clip(Z / 0.2, 0, 1))


@band(period=3)
def pw_gates(c: Canvas, b, var):
    s = _seed(c, "pwg")
    K.wall(c, s, mottle=0.05, streak=0.06, grime=0.14)
    K.coping(c, 2.0, 0.12, 0.05)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "pwgb", k)
        col = P.pick(K.GATE_COLOURS, c.seed, var(k, "col"))
        if k == 0:              # pedestrian bar gate in a short wall
            gx0, gx1 = x + 1.45, x + 2.55
            c.rect(gx0, 0, gx1, 2.0, color=(0.6, 0.6, 0.58), height=-0.5)
            P.foliage(c, gx0, 0.6, gx1, 2.0, sk, 0.5, color=(0.22, 0.36, 0.16), height=-0.45)
            P.frame(c, gx0, 0.02, gx1, 1.9, 0.05, col, 0.04)
            P.railing(c, gx0, gx1, 0.02, 1.9, 0.11, 0.02, 0.05, color=col, height=0.05)
            c.rect(gx1 + 0.1, 1.1, gx1 + 0.24, 1.32, color=(0.25, 0.25, 0.26), height=0.05)        # intercom
            c.rect(gx0 - 0.25, 1.9, gx1 + 0.25, 2.2, color=P.scale(P.WALL, 0.97), height=0.06)     # lintel
        elif k == 1:            # sliding solid vehicle gate
            P.reveal(c, x + 0.2, 0, x + w - 0.2, 2.0, 0.06, 0.04)
            _sliding_gate(c, x + 0.25, x + w - 0.25, 1.95, col, sk)
        else:                   # swing bar gates for a car, garden behind
            gx0, gx1 = x + 0.25, x + w - 0.25
            c.rect(gx0, 0, gx1, 2.0, color=(0.6, 0.6, 0.58), height=-0.5)
            P.foliage(c, gx0, 0.4, gx1, 2.0, sk, 0.45, color=(0.22, 0.36, 0.16), height=-0.45)
            for lx0, lx1 in ((gx0, (gx0 + gx1) / 2 - 0.02), ((gx0 + gx1) / 2 + 0.02, gx1)):
                P.frame(c, lx0, 0.04, lx1, 1.9, 0.05, col, 0.04)
                P.railing(c, lx0, lx1, 0.04, 1.9, 0.11, 0.022, 0.05, color=col, height=0.05, style="plain")
        K.pier(c, x, 2.05, w=0.42, seed=sk)
    c.rect(0, 0, c.w_m, 0.2, mul=lambda X, Z: 0.82 + 0.18 * np.clip(Z / 0.2, 0, 1))
