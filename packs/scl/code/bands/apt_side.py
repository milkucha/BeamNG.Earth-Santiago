"""Side walls of apartment towers (sheet bne_urbiq_scl_apt_a): mostly blind render with the building's services showing,
as the photos show them (hr 44, 49, 61, 74; taj 3-5): the stair core's narrow vertical glazing, a column of small
bathroom windows, a kitchen window with its gas flue, a downpipe, cables and damp."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import rain
from urbiq.textures.canvas import Canvas

SIDE_STYLES = {
    "a": dict(open=0.1, ac=0.25, cables=0.0, damp=0.3),
    "b": dict(open=0.4, ac=0.55, cables=1.0, damp=0.6),
}


def side_floor(c: Canvas, b, var, style):
    st = SIDE_STYLES[style]
    s0 = _seed(c, "sd")
    P.plaster(c, s0, mottle=0.05, streak=0.08, relief=0.002)
    c.rect(0, 0.0, c.w_m, 0.20, mul=0.97, height=0.015)                     # the slab line
    c.rect(0, 0.20, c.w_m, 0.212, mul=0.85)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "sw", k)
        if k % 4 == 0:                           # the stair core: a narrow strip of glazing (landing level)
            gx0, gx1 = x + 1.15, x + 1.85
            P.window(c, gx0, 0.35, gx1, 2.55, s, depth=0.12, jamb=0.04, ft=0.04, frame_col=(0.88, 0.88, 0.86),
                     nx=0, nz=3, interior="dark", sill=False)
            c.rect(gx0, 1.42, gx1, 1.50, color=P.STEEL_DARK, opacity=0.6, height=-0.1)    # the handrail inside
        elif k % 4 == 1:                         # blind; a downpipe and the building's cables
            P.downpipe(c, x + 2.6, 0.0, c.h_m, 0.10)
            if var(k, "cab") < st["cables"]:
                for j, cx in enumerate((x + 0.6, x + 0.66, x + 0.73)):
                    c.rect(cx - 0.008, 0.0, cx + 0.008, c.h_m, color=(0.12, 0.12, 0.12), height=0.05)
                c.rect(x + 0.5, 1.2, x + 0.85, 1.5, color=(0.62, 0.63, 0.62), height=0.1)       # a junction box
        elif k % 4 == 2:                         # bathrooms: a small window, a vent grille
            P.slider(c, x + 1.1, 1.65, x + 1.75, 2.25, s, P.ALU, panes=2, depth=0.1, interior="net", sill=True,
                     open_pane=0 if var(k, "op") < st["open"] else None)
            c.rect(x + 2.2, 2.2, x + 2.45, 2.42, color=(0.78, 0.78, 0.76), height=0.03)
            for j in range(4):
                c.rect(x + 2.22, 2.23 + j * 0.05, x + 2.43, 2.245 + j * 0.05, mul=0.55)
        else:                                    # the kitchen: a window, the water heater's flue
            P.slider(c, x + 0.6, 1.2, x + 1.7, 2.25, s, P.ALU, panes=2, depth=0.1, sill=True,
                     open_pane=1 if var(k, "op") < st["open"] else None)
            c.rect(x + 2.2, 1.9, x + 2.28, c.h_m, color=(0.70, 0.70, 0.70), height=0.08)
            c.rect(x + 2.14, 2.5, x + 2.34, 2.56, color=(0.60, 0.60, 0.60), height=0.1)
            if var(k, "ac") < st["ac"]:
                P.ac_unit(c, x + 0.75, 0.40, s + 1, w=0.66, h=0.46)
        if var(k, "damp") < st["damp"]:          # a damp patch spreading from a leak
            cx, cz = x + 0.4 + 2.2 * var(k, "dx"), 0.4 + 1.5 * var(k, "dz")
            c.rect(cx - 0.7, cz - 1.0, cx + 0.7, cz + 1.0, mul=lambda X, Z, cx=cx, cz=cz: 1 - 0.07 * np.clip(
                1 - np.hypot((X - cx) / 0.7, (Z - cz) / 1.0), 0, 1) ** 0.7 * (0.6 + 0.8 * noise.at(
                    X, Z, 0.15, 0.15, 5, c.w_m)))
    rain(c, 0, c.w_m, c.h_m, 2.0, 0.12, s0 + 1)
    rain(c, 0, c.w_m, 0.2, 0.9, 0.10, s0 + 2)


@band(period=4)
def apt_side_a(c: Canvas, b, var):
    side_floor(c, b, var, "a")


@band(period=4)
def apt_side_b(c: Canvas, b, var):
    side_floor(c, b, var, "b")
