"""Social-housing walk-up blocks of the outer comunas (bne_urbiq_scl_bloque): the 1960s-90s 'bloques' of Puente Alto,
La Florida, Penalolen, Lo Prado and Macul. Three storeys of 3 m bays, a window bay and a loggia bay alternating
(period 2); the owners have added what they could afford: a welded steel cage over the loggia, a window or a
corrugated sheet closing it in, a dish, an AC unit, washing. Two looks: painted concrete render (the tint colours
it) and exposed machine-made brick between painted concrete beams (SERVIU blocks of the 1980s-90s). The gable
wall carries the stair's slit windows. Details change by var(k, ...) only; the relief layout is the same per bay."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import BRICK, BRICK_MORTAR, GRILLE, bars_grille, grime, rain
from urbiq.textures.bands import low_kit as K
from urbiq.textures.canvas import Canvas

CAGE = (P.IRON, (0.20, 0.30, 0.24), (0.55, 0.14, 0.12), (0.82, 0.82, 0.80), (0.14, 0.22, 0.40))
SHEET = ((0.62, 0.64, 0.66), (0.70, 0.55, 0.40), (0.35, 0.45, 0.60), (0.80, 0.78, 0.72), (0.55, 0.30, 0.25))

STYLES = {   # cage over loggia, closed loggia, window bars, dish, AC, washing
    "a": dict(cage=0.20, closed=0.15, grille=0.35, dish=0.15, ac=0.05, wash=0.7),
    "b": dict(cage=0.55, closed=0.20, grille=0.55, dish=0.30, ac=0.12, wash=0.4),
    "c": dict(cage=0.15, closed=0.60, grille=0.25, dish=0.20, ac=0.20, wash=0.3),
}


def _wall(c: Canvas, s, brick: bool):
    P.plaster(c, s, mottle=0.05, streak=0.07, relief=0.0, grime_bottom=0.0)
    if brick:       # brick infill between the painted slab edges
        P.brickwork(c, 0, 0.26, c.w_m, c.h_m - 0.24, s + 1, course=0.0875, length=0.30, joint=0.012,
                    color=BRICK, mortar=BRICK_MORTAR)
        c.rect(0, c.h_m - 0.24, c.w_m, c.h_m, mul=0.97, height=0.03)      # beam under the next slab
        c.rect(0, c.h_m - 0.25, c.w_m, c.h_m - 0.235, mul=0.55)
        c.rect(0, 0.26, c.w_m, 0.275, mul=0.55)
    else:
        c.rect(0, 0, c.w_m, 0.03, mul=0.8, height=-0.005)                # slab joint line


def _floor(c: Canvas, b, var, style, brick=False):
    st = STYLES[style]
    _wall(c, _seed(c, "wall"), brick)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "bl", k)
        if k % 2 == 0:                     # a flat's window and the small bathroom / kitchen window
            P.slider(c, x + 0.55, 0.95, x + 2.15, 2.05, s, open_pane=0 if var(k, "op") > 0.75 else None)
            P.slider(c, x + 2.35, 1.55, x + 2.8, 2.05, s + 1, panes=1, interior="net", sill=False)
            if var(k, "grille") < st["grille"]:
                bars_grille(c, x + 0.48, 0.90, x + 2.22, 2.12, 0.11, P.pick(CAGE, 0, var(k, "gc")), 0.09)
            if var(k, "ac") < st["ac"]:
                P.ac_unit(c, x + 0.3 + 1.4 * var(k, "acx"), 0.30, s + 7, w=0.62, h=0.45)
            if var(k, "dish") < st["dish"]:
                dx = x + 0.15 + 0.2 * var(k, "dx")
                c.shape(lambda X, Z, dx=dx: np.hypot((X - dx) / 0.22, (Z - 2.30) / 0.25) - 1, dx - 0.24, 2.03,
                        dx + 0.24, 2.56, color=(0.88, 0.88, 0.86), height=0.22)
        else:                              # the loggia: slab, solid parapet, door to the room behind
            lx0, lx1 = x + 0.35, x + 2.65
            P.dark_room(c, lx0, 0.0, lx1, 2.3, s, depth=-0.7, tone=2.2)
            P.slider(c, lx0 + 0.2, 0.05, lx1 - 0.2, 2.15, s + 2, panes=2, depth=0.35, sill=False)
            kind = var(k, "enc")
            if kind < st["closed"]:        # closed in by its owner with whatever was to hand
                m = var(k, "ek")
                if m < 0.4:
                    P.corrugated(c, lx0, 0.0, lx1, 2.3, 0.076, P.pick(SHEET, 0, var(k, "pc")), s, 0.015, True, 0.5,
                                 rust=0.25)
                elif m < 0.75:
                    c.rect(lx0, 0.0, lx1, 2.3, color=P.scale(P.WALL, 0.9), height=0.0)
                    P.slider(c, lx0 + 0.05, 0.95, lx1 - 0.05, 2.1, s + 3, panes=3, sill=False)
                else:                      # polycarbonate: translucent, the washing a shadow behind
                    P.clothes(c, lx0 + 0.05, lx1 - 0.05, 2.0, int(var(k, "fs") * 1e6))
                    c.rect(lx0, 0.0, lx1, 2.3, color=(0.78, 0.80, 0.74), opacity=0.62, height=-0.02, rough=0.3)
            else:
                if var(k, "wash") < st["wash"]:
                    P.clothes(c, lx0 + 0.05, lx1 - 0.05, 2.0, int(var(k, "fs") * 1e6))
                if var(k, "pl") > 0.6:
                    P.foliage(c, lx0 + 0.1, 0.9, lx0 + 0.8, 1.35, int(var(k, "fs") * 1e6), 0.85, height=0.2)
            c.rect(lx0, 0.0, lx1, 0.95, color=P.scale(P.WALL, 0.95), height=0.12)      # the solid parapet
            c.rect(lx0 - 0.04, 0.92, lx1 + 0.04, 1.0, color=P.scale(P.WALL, 1.0), height=0.2)
            if var(k, "cage") < st["cage"]:    # a welded cage over the whole loggia, higher than the parapet
                cc = P.pick(CAGE, 0, var(k, "cc"))
                bars_grille(c, lx0 - 0.06, 0.90, lx1 + 0.06, 2.35, 0.10, cc, 0.16, rails=4)
                P.frame(c, lx0 - 0.06, 0.90, lx1 + 0.06, 2.35, 0.04, cc, 0.18)
            P.shade_band(c, lx0, lx1, 2.3, 0.35, 0.5)
        if var(k, "tag") > 0.93:
            K.graffiti(c, x + 0.2, x + 2.8, 0.4, 1.0, s + 4, n=1, scale_m=0.6)
    rain(c, 0, c.w_m, c.h_m, 1.2, 0.12, _seed(c, "rn"))
    K.cables(c, _seed(c, "cb"), n=1, zlo=2.3, zhi=2.55, sag=0.1)


def _ground(c: Canvas, b, var, brick: bool):
    """Ground flats: barred windows, a fenced front yard each, the stair door in the odd bays (a small canopy over
    a steel door, a mailbox column), an almacen hatch now and then; scuffed and patched to 1 m."""
    _wall(c, _seed(c, "wall"), brick)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "bg", k)
        if k % 2 == 0:
            P.slider(c, x + 0.55, 0.95, x + 2.15, 2.05, s)
            bars_grille(c, x + 0.48, 0.90, x + 2.22, 2.12, 0.11, GRILLE, 0.1)
            P.slider(c, x + 2.35, 1.55, x + 2.8, 2.05, s + 1, panes=1, interior="net", sill=False)
            fc = P.pick(CAGE + ((0.45, 0.20, 0.15),), 0, var(k, "fc"))     # the little front yard's fence
            c.rect(x + 0.1, 0.0, x + 2.9, 0.40, color=P.scale(P.WALL, 0.9), height=0.2)
            if var(k, "solid") > 0.6:
                P.corrugated(c, x + 0.1, 0.4, x + 2.9, 1.5, 0.076, P.pick(SHEET, 0, var(k, "sp")), s, 0.015, True,
                             0.5, rust=0.2)
            else:
                P.railing(c, x + 0.1, x + 2.9, 0.4, 1.5, 0.10, 0.015, 0.035, color=fc, height=0.3)
                if var(k, "pl") > 0.4:
                    P.foliage(c, x + 0.3, 0.3, x + 1.4, 1.2 + 0.5 * var(k, "ph"), int(var(k, "fs") * 1e6), 0.8, height=0.1)
        else:
            dx0, dx1 = x + 0.9, x + 2.0
            c.rect(dx0 - 0.15, 0.0, dx1 + 0.15, 2.4, mul=0.72, height=-0.3)
            P.metal_gate(c, dx0, 0.0, dx1, 2.2, P.pick(CAGE, 0, var(k, "dc")), s, rib=0.1, height=-0.25,
                         style="grille")
            c.rect(dx0 - 0.25, 2.28, dx1 + 0.25, 2.42, color=P.scale(P.WALL, 0.92), height=0.35)
            P.shade_band(c, dx0 - 0.25, dx1 + 0.25, 2.28, 0.3, 0.45)
            c.rect(x + 2.2, 1.0, x + 2.6, 1.7, color=(0.45, 0.46, 0.47), height=0.06)     # mailboxes
            P.slider(c, x + 0.3, 1.7, x + 0.7, 2.05, s + 4, panes=1, interior="net", sill=False)
            if var(k, "shop") > 0.8:       # an almacen hatch with its blank sign
                P.sign(c, x + 2.2, 1.95, x + 2.9, 2.40, P.pick(P.SIGNS, 0, var(k, "sg")), s, height=0.08)
        if var(k, "patch") > 0.5:
            px = x + 0.2 + 1.5 * var(k, "ppx")
            c.rect(px, 0.1, px + 0.8 + 0.8 * var(k, "ppw"), 0.9 + 0.5 * var(k, "pph"), mul=0.86 + 0.2 * var(k, "ppm"))
    grime(c, 0, 0, c.w_m, 1.0, 0.18, _seed(c, "gr"), 0.4)
    K.graffiti(c, 0, c.w_m, 0.2, 1.1, _seed(c, "gf"), n=3, scale_m=0.7)
    rain(c, 0, c.w_m, c.h_m, 0.8, 0.10, _seed(c, "rn"))


@band(period=2)
def blq_g_paint(c: Canvas, b, var):
    _ground(c, b, var, False)


@band(period=2)
def blq_g_brick(c: Canvas, b, var):
    _ground(c, b, var, True)


@band(period=2)
def blq_a(c: Canvas, b, var):
    _floor(c, b, var, "a")


@band(period=2)
def blq_b(c: Canvas, b, var):
    _floor(c, b, var, "b")


@band(period=2)
def blq_c(c: Canvas, b, var):
    _floor(c, b, var, "c")


@band(period=2)
def blq_brick_a(c: Canvas, b, var):
    _floor(c, b, var, "a", True)


@band(period=2)
def blq_brick_b(c: Canvas, b, var):
    _floor(c, b, var, "b", True)


@band(period=2)
def blq_gable(c: Canvas, b, var):
    """The end wall: mostly blind painted concrete, the stair's half-landing slit windows (a tall one with a vent-block
    screen every second bay), a bathroom window, streaks and tags."""
    s0 = _seed(c, "wall")
    P.plaster(c, s0, mottle=0.06, streak=0.09, relief=0.0)
    c.rect(0, 0, c.w_m, 0.03, mul=0.8, height=-0.005)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "gb", k)
        if k % 2 == 0:
            sx = x + 1.0
            c.rect(sx, 0.35, sx + 0.55, 2.3, mul=0.78, height=-0.1)
            P.glass(c, sx + 0.06, 0.45, sx + 0.49, 2.2, s, depth=-0.18, interior="dark")
            for j in range(11):                 # vent-block screen: a lattice of square holes
                c.rect(sx, 0.35 + j * 0.18, sx + 0.55, 0.35 + j * 0.18 + 0.025, color=P.scale(P.WALL, 0.88), height=0.04)
            P.frame(c, sx, 0.35, sx + 0.55, 2.3, 0.04, P.scale(P.WALL, 0.93), 0.06)
        else:
            P.slider(c, x + 1.2, 1.5, x + 1.9, 2.05, s, panes=1, interior="net", sill=False)
            if var(k, "ac") < 0.12:
                P.ac_unit(c, x + 0.4, 0.5, s + 5, w=0.6, h=0.45)
    rain(c, 0, c.w_m, c.h_m, 1.4, 0.16, _seed(c, "rn"))
    grime(c, 0, 0, c.w_m, 1.2, 0.14, _seed(c, "gr"), 0.5)
    K.graffiti(c, 0, c.w_m, 0.2, 1.4, _seed(c, "gf"), n=2, scale_m=0.9)
