"""The exposed-brick house of the 1960s-80s (bne_urbiq_scl_facade_brick70): the casa_50s plan (two 5 m bays alternating, a
porch side and a living-room or carport side, period 2) in handmade red-brown brick instead of stucco. Poured-concrete
lintels over every opening and a concrete beam at each floor line, steel-framed windows behind plain rejas, a clipped
hedge at the foot. Wall surfaces other than the brick (plinth, canopy, lintels) are concrete, in their own colour;
the family's palette is near white so the tint only warms or darkens the brick a little."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import grime, rain
from urbiq.textures.bands import low_kit as K
from urbiq.textures.canvas import Canvas

BRICK70 = (0.56, 0.31, 0.22)            # handmade red-brown, a little browner than the machine-made brick of the blocks
MORTAR70 = (0.68, 0.65, 0.60)
CONC = (0.70, 0.69, 0.66)
STEEL = (0.22, 0.23, 0.24)
GATES = (K.STEEL_GREEN, K.STEEL_BLACK, K.STEEL_BROWN, (0.50, 0.50, 0.48))
BEAM = 0.2                              # m of the concrete beam at the top of every floor


def _brick_wall(c: Canvas, s0: int, plinth: bool):
    P.plaster(c, s0, mottle=0.03, streak=0.04, relief=0.002)
    P.brickwork(c, 0, 0, c.w_m, c.h_m - BEAM, s0 + 1, course=0.0775, length=c.w_m / 34, joint=0.015, color=BRICK70,
                mortar=MORTAR70, height=0.0)
    c.rect(0, c.h_m - BEAM, c.w_m, c.h_m, color=lambda X, Z: np.asarray(CONC, np.float32)
           * (0.95 + 0.06 * np.sin(X * 9.0))[..., None], height=0.05, rough=0.9)        # the floor's concrete beam
    c.rect(0, c.h_m - BEAM - 0.03, c.w_m, c.h_m - BEAM, mul=0.7)                        # its drip shadow
    if plinth:
        c.rect(0, 0, c.w_m, 0.22, color=CONC, height=0.02, rough=0.9)


def _opening(c: Canvas, x0, z0, x1, z1, s, var, k, reja=True, nx=1):
    """A steel-framed window with its concrete lintel and sill and, mostly, a plain reja."""
    P.window(c, x0, z0, x1, z1, s, depth=0.13, nx=nx, frame_col=STEEL, sill=False)
    c.rect(x0 - 0.12, z1, x1 + 0.12, z1 + 0.14, color=CONC, height=0.05)             # lintel
    c.rect(x0 - 0.06, z0 - 0.07, x1 + 0.06, z0, color=CONC, height=0.07)              # sill
    P.streaks(c, x0, x1, z0 - 0.07, 0.5, 0.10, s)
    if reja and var(k, "rj") < 0.7:
        P.grille(c, x0 - 0.05, z0 - 0.05, x1 + 0.05, z1 + 0.05, "plain", 0.13, 0.016, color=P.IRON, height=0.07, seed=s)


def _ground(c: Canvas, b, var, carport: bool):
    s0 = _seed(c, "g", carport)
    _brick_wall(c, s0, True)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "gb", k)
        if k % 2 == 0:                      # the porch: a recessed door under a concrete canopy, a small window
            _opening(c, x + 0.5, 0.95, x + 1.75, 2.0, s, var, k, nx=1)
            c.rect(x + 2.2, 0.0, x + 3.5, 2.3, mul=0.7, height=-0.18)                  # the recess
            P.panelled_door(c, x + 2.4, 0.0, x + 3.3, 2.15, s, color=P.pick((P.WOOD_DARK, P.WOOD_MID, P.WOOD_GREEN), 0, var(k, "dc")), leaves=1)
            c.rect(x + 2.0, 2.28, x + 3.8, 2.44, color=CONC, height=0.28)                # the canopy slab
            P.shade_band(c, x + 2.0, x + 3.8, 2.28, 0.35, 0.45)
            P.light_fitting(c, x + 3.55, 1.7, s)
            c.rect(x + 2.1, 0.0, x + 3.7, 0.1, color=CONC, height=0.1)                   # the step
        elif carport:                       # a sheet-steel garage gate under a deep concrete lintel
            gx = x + 0.5
            P.metal_gate(c, gx, 0.0, gx + 3.4, 2.15, P.pick(GATES, 0, var(k, "gc")), s, rib=0.15, height=0.03)
            c.rect(gx - 0.12, 2.15, gx + 3.52, 2.38, color=CONC, height=0.06)
        else:                               # the living room: a wide window
            _opening(c, x + 0.7, 0.9, x + 3.9, 2.05, s, var, k, nx=3)
        if var(k, "hedge") < 0.65:
            P.foliage(c, x + 0.1 + 0.4 * var(k, "hx"), 0.0, x + 1.6 + 1.5 * var(k, "hw"), 0.5, int(var(k, "fs") * 1e6), 0.9,
                      color=K.HEDGE, height=0.15)
    grime(c, 0, 0, c.w_m, 0.9, 0.10, s0 + 4, 0.5)
    rain(c, 0, c.w_m, c.h_m - BEAM, 0.9, 0.08, s0 + 2)


@band(period=2)
def b70_ground_a(c: Canvas, b, var):
    _ground(c, b, var, False)


@band(period=2)
def b70_ground_b(c: Canvas, b, var):
    _ground(c, b, var, True)


def _up(c: Canvas, b, var, balcony: bool):
    s0 = _seed(c, "u", balcony)
    _brick_wall(c, s0, False)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "ub", k)
        if k % 2 == 0 or not balcony:       # two windows
            _opening(c, x + 0.6, 0.75, x + 2.0, 2.0, s, var, k)
            _opening(c, x + 2.7, 0.75, x + 4.1, 2.0, s + 1, var, k + 7)
        else:                               # a balcony over the carport: concrete slab, glazed door, iron rail
            P.dark_room(c, x + 0.4, 0.0, x + 4.0, 2.3, s, depth=-0.4, tone=1.8)
            P.slider(c, x + 0.9, 0.05, x + 3.5, 2.15, s, panes=2, depth=0.22, sill=False)
            c.rect(x + 0.3, 0.0, x + 4.1, 0.12, color=CONC, height=0.3)
            P.railing(c, x + 0.3, x + 4.1, 0.1, 1.0, 0.12, 0.016, 0.04, color=P.IRON, height=0.3, style="plain")
            c.rect(x + 0.3, 2.3, x + 4.1, 2.44, color=CONC, height=0.06)
    rain(c, 0, c.w_m, c.h_m - BEAM, 1.0, 0.09, s0 + 2)


@band(period=2)
def b70_up_a(c: Canvas, b, var):
    _up(c, b, var, False)


@band(period=2)
def b70_up_b(c: Canvas, b, var):
    _up(c, b, var, True)


@band(period=2)
def b70_side(c: Canvas, b, var):
    s0 = _seed(c, "s")
    _brick_wall(c, s0, False)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "sb", k)
        if k % 2 == 0:
            _opening(c, x + 1.8, 1.0, x + 3.0, 2.0, s, var, k, reja=False)
        else:                                # the chimney's soot streak and a gas meter
            c.rect(x + 1.0, 0.0, x + 1.5, c.h_m - BEAM, mul=0.88)
            K.gas_meter(c, x + 3.0, 0.9, s)
    rain(c, 0, c.w_m, c.h_m - BEAM, 1.5, 0.12, s0 + 2)
