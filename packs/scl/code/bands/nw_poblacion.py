"""Poblacion houses (bne_urbiq_scl_poblacion): self-built one- and two-storey houses of Puente Alto, La Florida, Lo Prado,
Penalolen and Recoleta. Two 6 m bays per band. Ground floors: bare concrete block, exposed brick, painted render
with a corner-shop hatch, and the wooden 'mediagua' of the 1960s emergency housing; second floors added later in
block or sheet with rebar still sticking out of the roof slab. Everything is barred (rejas), cabled, patched."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import BRICK, BRICK_MORTAR, GRILLE, grime, rain
from urbiq.textures.bands import low_kit as K
from urbiq.textures.canvas import Canvas

BLOCK = (0.80, 0.79, 0.76)
REJA = ("plain", "diamond", "sun", "plain")
WOODS = ((0.72, 0.62, 0.45), (0.55, 0.30, 0.22), (0.30, 0.42, 0.48), (0.80, 0.78, 0.70))


def _door(c, x, s, var, k, w=0.95):
    K.steel_door(c, x, 0.0, x + w, 2.1, P.pick(K.DOOR_COLOURS, 0, var(k, "dc")), s, style="panel")
    if var(k, "lamp") > 0.5:
        P.light_fitting(c, x + w + 0.2, 1.9, s)


def _opening(c, x0, x1, s, var, k):
    """A window with its reja, or (a quarter of the time) the reja alone over a shuttered opening."""
    K.small_window(c, x0, 1.0, x1, 2.0, s, P.pick(REJA, 0, var(k, "rj")), reja_col=P.pick(K.GATE_COLOURS, 0, var(k, "rc")))


def _gate(c, x0, x1, s, var, k):
    col = P.pick(K.GATE_COLOURS, 0, var(k, "gc"))
    P.metal_gate(c, x0, 0.0, x1, 2.3, col, s, rib=0.14, height=0.04, style="ribs" if var(k, "gs") < 0.6 else "grille")


def _finish(c, var, s, tags=True):
    grime(c, 0, 0, c.w_m, 1.0, 0.16, s + 1, 0.5)
    rain(c, 0, c.w_m, c.h_m, 1.0, 0.12, s + 2)
    K.cables(c, s + 3, n=2, zlo=2.2, zhi=2.55, sag=0.12)
    if tags:
        K.graffiti(c, 0, c.w_m, 0.2, 1.3, s + 4, n=2, scale_m=0.6)


def _ground(c: Canvas, b, var, kind):
    s0 = _seed(c, "g", kind)
    if kind == "block":
        P.plaster(c, s0, base=BLOCK, mottle=0.06, streak=0.06, relief=0.002)
        P.block_plinth(c, 0, 0, c.w_m, c.h_m, s0, bw=0.40, bh=0.20, color=BLOCK)
        c.rect(0, 2.45, c.w_m, 2.6, color=P.scale(P.WALL, 0.9), height=0.04)       # a poured ring beam
    elif kind == "brick":
        P.plaster(c, s0, mottle=0.04)
        P.brickwork(c, 0, 0, c.w_m, 2.45, s0 + 1, course=0.0875, length=0.30, joint=0.013, color=BRICK, mortar=BRICK_MORTAR)
        c.rect(0, 2.45, c.w_m, 2.6, color=P.scale(P.WALL, 0.9), height=0.05)
    elif kind == "paint":
        K.wall(c, s0, mottle=0.06, streak=0.06, grime=0.12)
        K.dado(c, 0, c.w_m, 0.9, s0 + 1)
    else:   # wood: a mediagua of boards under a tin roof edge
        P.plaster(c, s0)
        K.siding(c, 0, 0, c.w_m, 2.45, P.pick(WOODS, 0, var(0, "wc")), s0 + 1, board=0.18, horizontal=False)
        c.rect(0, 2.45, c.w_m, 2.6, color=(0.60, 0.62, 0.63), height=0.06)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "pg", k)
        if k % 2 == 0:                      # door + window
            _door(c, x + 0.6, s, var, k)
            _opening(c, x + 2.1, x + 3.7, s + 1, var, k)
            if kind == "paint" and var(k, "shop") > 0.4:       # the corner shop hatch with a blank painted sign
                c.rect(x + 3.9, 0.9, x + 5.6, 2.1, mul=0.7, height=-0.15)
                K.lattice(c, x + 3.9, 0.9, x + 5.6, 2.1)
                P.sign(c, x + 3.8, 2.15, x + 5.7, 2.55, P.pick(P.SIGNS, 0, var(k, "sg")), s, height=0.06)
            else:
                _opening(c, x + 4.2, x + 5.4, s + 2, var, k)
        else:                               # a garage-width gate (the front room is a workshop or the car)
            _gate(c, x + 0.5, x + 4.0, s, var, k)
            _opening(c, x + 4.3, x + 5.5, s + 3, var, k)
            K.gas_meter(c, x + 5.7, 0.8, s + 4) if var(k, "gas") < 0.5 else None
        if var(k, "ac") < 0.12:
            K.ac_unit(c, x + 4.4, 2.0, s + 6)
    _finish(c, var, s0)


@band(period=2)
def pob_block(c: Canvas, b, var):
    _ground(c, b, var, "block")


@band(period=2)
def pob_brick(c: Canvas, b, var):
    _ground(c, b, var, "brick")


@band(period=2)
def pob_paint(c: Canvas, b, var):
    _ground(c, b, var, "paint")


@band(period=2)
def pob_wood(c: Canvas, b, var):
    _ground(c, b, var, "wood")


def _upper(c: Canvas, b, var, clad: bool):
    """A second floor added by the family: block (or sheet cladding), small windows, a reja, a roof of corrugated
    sheet with rebar still sticking out over the slab edge for the next storey."""
    s0 = _seed(c, "u", clad)
    P.plaster(c, s0, base=BLOCK if not clad else P.WALL, mottle=0.06, streak=0.07, relief=0.002)
    if clad:
        K.ribbed(c, 0, 0, c.w_m, 2.45, P.pick(((0.80, 0.81, 0.80), (0.60, 0.62, 0.64), (0.62, 0.40, 0.33)), 0, var(0, "cl")),
                 s0 + 1, pitch=0.25, rib=0.05, rust=0.2)
    else:
        P.block_plinth(c, 0, 0, c.w_m, 2.45, s0, bw=0.40, bh=0.20, color=BLOCK)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "pu", k)
        _opening(c, x + 0.9, x + 2.5, s, var, k)
        if var(k, "bal") < 0.4:             # a small balcony the family made with a railing
            P.railing(c, x + 3.2, x + 5.4, 0.0, 1.0, 0.11, 0.016, 0.035, color=P.pick(K.GATE_COLOURS, 0, var(k, "rl")), height=0.3)
            c.rect(x + 3.2, 1.0, x + 5.4, 2.15, color=(0.10, 0.10, 0.11), height=-0.4)
            P.clothes(c, x + 3.3, x + 5.3, 2.0, int(var(k, "fs") * 1e6))
        else:
            _opening(c, x + 3.6, x + 5.0, s + 1, var, k)
        for i in range(5):                  # rebar tips above the slab
            rx = x + 0.4 + 1.2 * i + 0.3 * var(k, "rb", i)
            c.rect(rx, 2.3, rx + 0.014, 2.6, color=(0.45, 0.22, 0.12), height=0.08)
    c.rect(0, 2.45, c.w_m, 2.6, color=P.scale(P.WALL, 0.92), height=0.05)
    rain(c, 0, c.w_m, c.h_m, 1.1, 0.14, s0 + 2)
    K.cables(c, s0 + 3, n=1, zlo=2.0, zhi=2.3, sag=0.1)
    K.flaking(c, 0, c.w_m, 0.0, 2.4, s0 + 4, 0.3)


@band
def pob_up_a(c: Canvas, b, var):
    _upper(c, b, var, False)


@band
def pob_up_b(c: Canvas, b, var):
    _upper(c, b, var, True)


@band
def pob_side(c: Canvas, b, var):
    """A flank wall: grey block, a high window or two, the ghost of a demolished neighbour's roof line, patches."""
    s0 = _seed(c, "side")
    P.plaster(c, s0, base=BLOCK, mottle=0.08, streak=0.09, relief=0.002)
    P.block_plinth(c, 0, 0, c.w_m, c.h_m, s0, bw=0.40, bh=0.20, color=BLOCK)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "ps", k)
        if var(k, "win") < 0.7:
            K.small_window(c, x + 2.0, 1.4, x + 3.2, 2.1, s, "plain")
        c.rect(x + 0.5 + 3 * var(k, "pa"), 0.2, x + 1.5 + 3 * var(k, "pa"), 1.6, mul=0.88)
    rain(c, 0, c.w_m, c.h_m, 1.5, 0.15, s0 + 2)
    K.graffiti(c, 0, c.w_m, 0.2, 1.5, s0 + 3, n=2, scale_m=0.9)
