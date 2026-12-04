"""social_block floors (sheet bne_urbiq_scl_apt_d): the painted walk-up block (social_block and its variants), the 1960s
block of exposed concrete slab bands and brick infill (Villa Portales, Villa Olimpica), and their ground floors."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import BRICK, BRICK_MORTAR, GRILLE, bars_grille, grime, rain
from urbiq.textures.canvas import Canvas

SOCIAL_STYLES = {
    #          window bars  enclosed loggia  dish  extra washing  gas box
    "a": dict(grille=0.0, enclosed=0.0, dish=0.0, wash=1.0, gas=0.25, ac=0.0),
    "b": dict(grille=0.45, enclosed=0.30, dish=0.15, wash=0.6, gas=0.35, ac=0.10),
    "c": dict(grille=0.25, enclosed=0.55, dish=0.30, wash=0.4, gas=0.20, ac=0.20),
}
PATCH = ((0.62, 0.64, 0.66), (0.70, 0.55, 0.40), (0.35, 0.45, 0.60), (0.80, 0.78, 0.72), (0.55, 0.30, 0.25))


def social_floor(c: Canvas, b, var, style="a"):
    """1960-90s walk-up block (Estacion Central, Lo Prado, Villa Portales): painted render, a small aluminium slider
    per flat, a tiny bathroom window, a loggia slot every second bay for the washing. Owners close their loggia with
    whatever they find (corrugated sheet, plastic, a second window), bar their windows, hang a dish."""
    st = SOCIAL_STYLES[style]
    P.plaster(c, _seed(c, "wall"), mottle=0.045, streak=0.06, relief=0.003)
    c.rect(0, 0, c.w_m, 0.025, mul=0.82, height=-0.005)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "sb", k)
        P.slider(c, x + 0.35, 1.0, x + 1.55, 2.0, s, open_pane=0 if var(k, "op") > 0.7 else None)
        if var(k, "grille") < st["grille"]:
            bars_grille(c, x + 0.30, 0.95, x + 1.60, 2.05, 0.12, P.pick((GRILLE, (0.85, 0.85, 0.83), (0.20, 0.30,
                        0.24)), 0, var(k, "gc")), 0.08)
        if k % 2:                                # the loggia
            lx0, lx1 = x + 1.95, x + 2.75
            if var(k, "enc") < st["enclosed"]:   # closed in by its owner
                kind = var(k, "ek")
                if kind < 0.4:
                    P.corrugated(c, lx0, 0.0, lx1, 2.2, 0.076, P.pick(PATCH, 0, var(k, "pc")), s, 0.015, True,
                                 0.5, rust=0.2)
                elif kind < 0.7:
                    c.rect(lx0, 0.0, lx1, 2.2, color=P.scale(P.WALL, 0.9), height=0.0)
                    P.slider(c, lx0 + 0.05, 1.0, lx1 - 0.05, 2.0, s + 3, panes=2, sill=False)
                else:                            # translucent plastic sheet, washing as shadows behind it
                    P.dark_room(c, lx0, 0.0, lx1, 2.2, s, depth=-0.9, tone=2.3)
                    P.clothes(c, lx0 + 0.02, lx1 - 0.02, 2.0, s + 5)
                    c.rect(lx0, 0.95, lx1, 2.2, color=(0.78, 0.80, 0.74), opacity=0.6, height=-0.02, rough=0.3)
            else:
                P.dark_room(c, lx0, 0.0, lx1, 2.2, s, depth=-0.9, tone=2.3)
                c.rect(lx0 + 0.15, 0.9, lx1 - 0.1, 2.05, color=(0.30, 0.29, 0.27), height=-0.9)
                sc = int(var(k, "clothes") * 1e6)
                P.clothes(c, lx0 + 0.02, lx1 - 0.02, 2.02, sc)
                if var(k, "wash") < st["wash"]:
                    P.clothes(c, lx0 + 0.02, lx1 - 0.02, 1.7, sc + 1, n=3)
            c.rect(lx0, 0.0, lx1, 0.95, color=P.scale(P.WALL, 0.96), height=0.0)
            P.railing(c, lx0, lx1, 0.95, 1.08, 0.2, 0.02, 0.04, height=0.02)
            c.rect(lx0, 2.08, lx1, 2.2, mul=0.6)
        else:
            P.slider(c, x + 2.05, 1.65, x + 2.5, 2.0, s + 1, panes=2, interior="net", sill=False)
        if var(k, "gas") < st["gas"]:            # a gas water-heater flue box
            c.rect(x + 1.7, 0.4, x + 1.95, 0.75, color=(0.80, 0.80, 0.78), height=0.12)
            c.rect(x + 1.80, 0.75, x + 1.85, 1.5, color=(0.6, 0.6, 0.6), height=0.1)
        if var(k, "dish") < st["dish"]:
            cx = x + 0.2 + 0.1 * var(k, "dx")
            c.shape(lambda X, Z, cx=cx: np.hypot((X - cx) / 0.24, (Z - 2.25) / 0.27) - 1, cx - 0.26, 1.95,
                    cx + 0.26, 2.55, color=(0.88, 0.88, 0.86), height=0.25)
        if var(k, "ac") < st["ac"]:
            P.ac_unit(c, x + 0.5, 0.35, s + 7, w=0.6, h=0.42)
    rain(c, 0, c.w_m, c.h_m, 1.0, 0.10, _seed(c, "rn"))


@band(period=2)
def apt_social_b(c: Canvas, b, var):
    social_floor(c, b, var, "b")


@band(period=2)
def apt_social_c(c: Canvas, b, var):
    social_floor(c, b, var, "c")


# --- Villa Portales / Villa Olimpica: concrete slab bands, brick infill, steel balconies ---------------------------
PORTALES_STYLES = {
    "a": dict(grille=0.20, wash=0.40, plants=0.30, closed=0.15),
    "b": dict(grille=0.45, wash=0.55, plants=0.15, closed=0.35),
}


def portales_floor(c: Canvas, b, var, style):
    """1960s block (Villa Portales, Villa Olimpica; br 23, 26): a concrete slab band at every floor (painted, so the
    tint colours it) over machine-made brick infill; a 1.5 m window per 3 m bay and, every second bay, a small
    balcony on the slab with a steel rail and a glazed door."""
    st = PORTALES_STYLES[style]
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.04)
    P.brickwork(c, 0, 0.30, c.w_m, c.h_m, _seed(c, "brick"), course=0.0875, length=0.30, joint=0.012,
                color=BRICK, mortar=BRICK_MORTAR)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "pt", k)
        if k % 2 == 0:
            x0, x1 = x + 0.75, x + 2.25
            P.window(c, x0, 1.05, x1, 2.25, s, depth=0.14, jamb=0.04, ft=0.045, frame_col=(0.88, 0.88, 0.86),
                     nx=1, sill=True)
            if var(k, "grille") < st["grille"]:
                bars_grille(c, x0 - 0.05, 1.0, x1 + 0.05, 2.3, 0.12, GRILLE, 0.1)
        else:
            x0, x1 = x + 0.55, x + 2.45
            c.rect(x0, 0.30, x1, 2.30, color=P.scale(P.WALL, 0.82), height=-0.2)     # the door's reveal
            P.slider(c, x0 + 0.5, 0.32, x1 - 0.5, 2.25, s, (0.88, 0.88, 0.86), panes=2, depth=0.2, sill=False)
            P.window(c, x0 + 0.02, 1.05, x0 + 0.45, 2.25, s + 1, depth=0.14, jamb=0.03, ft=0.04,
                     frame_col=(0.88, 0.88, 0.86), sill=False, interior="net")
            if var(k, "closed") < st["closed"]:  # the balcony walled in with a window
                c.rect(x0 - 0.1, 0.30, x1 + 0.1, 2.30, color=P.scale(P.WALL, 0.92), height=0.45)
                P.slider(c, x0 + 0.2, 1.1, x1 - 0.2, 2.2, s + 2, P.ALU, panes=3, depth=0.1, sill=False)
            else:
                if var(k, "wash") < st["wash"]:
                    P.clothes(c, x0 + 0.05, x1 - 0.05, 1.15, int(var(k, "cl") * 1e6), n=6)
                if var(k, "plants") < st["plants"]:
                    P.foliage(c, x0, 0.32, x0 + 0.7, 0.95, int(var(k, "pf") * 1e6), 0.85, height=0.3)
                P.railing(c, x0 - 0.1, x1 + 0.1, 0.30, 1.30, 0.12, 0.018, 0.04, color=P.scale(GRILLE, 1.3),
                          height=0.45)
            c.rect(x0 - 0.1, 0.24, x1 + 0.1, 0.32, color=P.scale(P.WALL, 0.95), height=0.48)   # the balcony slab
            P.shade_band(c, x0 - 0.1, x1 + 0.1, 0.24, 0.2, 0.5)
    # the slab band, painted
    P.moulding(c, 0.0, [(0.03, 0.04, 0.06, 0.6, 0.85), (0.27, 0.06, 0.06, 0.95, 0.97)])
    c.rect(0, 0.30, c.w_m, 0.315, mul=0.6)
    rain(c, 0, c.w_m, 0.30, 0.7, 0.14, _seed(c, "rn"))


@band(period=2)
def apt_portales_a(c: Canvas, b, var):
    portales_floor(c, b, var, "a")


@band(period=2)
def apt_portales_b(c: Canvas, b, var):
    portales_floor(c, b, var, "b")


# --- ground floors ----------------------------------------------------------------------------------------------
def _front_yard(c: Canvas, var, x0, x1, k, seed):
    """A ground flat's little front yard: a low wall and a steel fence 1.5 m high, a plant, things stored."""
    col = P.pick((GRILLE, (0.20, 0.32, 0.25), (0.85, 0.85, 0.83), (0.45, 0.20, 0.15)), 0, var(k, "fc"))
    c.rect(x0, 0.0, x1, 0.45, color=P.scale(P.WALL, 0.9), height=0.25)
    grime(c, x0, 0.0, x1, 0.45, 0.25, seed, 0.3)
    if var(k, "solid") > 0.6:                    # sheet panels against prying eyes
        P.corrugated(c, x0, 0.45, x1, 1.6, 0.076, P.pick(PATCH, 0, var(k, "sp")), seed, 0.015, True, 0.5, rust=0.2)
    else:
        P.railing(c, x0, x1, 0.45, 1.6, 0.11, 0.016, 0.035, color=col, height=0.3)
        if var(k, "pl") > 0.4:
            P.foliage(c, x0 + 0.2, 0.3, x0 + 1.2 + 0.6 * var(k, "pw"), 1.4 + 0.6 * var(k, "ph"),
                      int(var(k, "pf") * 1e6), 0.75, height=0.1)


@band(period=2)
def apt_social_ground(c: Canvas, b, var):
    """Ground flats of a walk-up block: every window barred, the stair's steel door in a recess every second bay,
    small fenced front yards; the bottom metre scuffed and patched."""
    P.plaster(c, _seed(c, "wall"), mottle=0.05, streak=0.06, relief=0.003, grime_bottom=0.15)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "sg", k)
        P.slider(c, x + 0.35, 1.0, x + 1.55, 2.0, s)
        bars_grille(c, x + 0.28, 0.95, x + 1.62, 2.08, 0.11, GRILLE, 0.1)
        if k % 2:                                # the stair door
            dx0, dx1 = x + 1.85, x + 2.85
            c.rect(dx0 - 0.1, 0.0, dx1 + 0.1, 2.35, mul=0.75, height=-0.3)
            P.metal_gate(c, dx0, 0.0, dx1, 2.15, P.pick((GRILLE, (0.30, 0.35, 0.40), (0.42, 0.18, 0.14)), 0,
                         var(k, "dc")), s, rib=0.1, height=-0.25, style="grille")
            c.rect(dx0 - 0.15, 2.25, dx1 + 0.15, 2.38, color=P.scale(P.WALL, 0.92), height=0.3)   # little canopy
            P.shade_band(c, dx0 - 0.15, dx1 + 0.15, 2.25, 0.3, 0.4)
        else:
            P.slider(c, x + 2.05, 1.65, x + 2.5, 2.0, s + 1, panes=2, interior="net", sill=False)
            bars_grille(c, x + 2.0, 1.6, x + 2.55, 2.05, 0.1, GRILLE, 0.1, rails=1)
            _front_yard(c, var, x + 0.1, x + 1.8, k, s + 2)
        if var(k, "patch") > 0.5:                # repainted in another shade over graffiti
            px = x + 0.2 + 1.5 * var(k, "ppx")
            c.rect(px, 0.1, px + 0.8 + 0.8 * var(k, "ppw"), 0.9 + 0.5 * var(k, "pph"),
                   mul=0.86 + 0.2 * var(k, "ppm"))
    rain(c, 0, c.w_m, c.h_m, 0.8, 0.10, _seed(c, "rn"))


@band(period=2)
def apt_social_shop(c: Canvas, b, var):
    """The same ground floor with flats turned into an almacen / botilleria: a steel grille or roller shutter in
    a widened opening, a blank sign panel 1.95-2.40 m over it, a barred serving hatch."""
    P.plaster(c, _seed(c, "wall"), mottle=0.05, streak=0.06, relief=0.003, grime_bottom=0.18)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "ss", k)
        if k % 2 == 0:                           # the shop
            x0, x1 = x + 0.25, x + 2.75
            behind = P.shop_interior(c, x0, 0.05, x1, 1.9, s, 0.5)
            P.shopfront(c, x0, 0.05, x1, 1.9, s, frame_col=GRILLE, door=True, mullions=1, lit=0.5)
            if var(k, "sh") > 0.5:
                P.roller_shutter(c, x0, 0.05, x1, 1.9, down=0.3 + 0.7 * var(k, "dn"), seed=s, box=0.22,
                                 behind=behind)
            else:
                bars_grille(c, x0, 0.05, x1, 1.9, 0.12, GRILLE, 0.05, rails=3)
            P.sign(c, x0 - 0.1, 1.95, x1 + 0.1, 2.40, P.pick(P.SIGNS, 0, var(k, "sg")), s, height=0.1)
        else:                                    # a flat, barred, and the stair door
            P.slider(c, x + 0.35, 1.0, x + 1.25, 2.0, s)
            bars_grille(c, x + 0.28, 0.95, x + 1.32, 2.08, 0.11, GRILLE, 0.1)
            dx0, dx1 = x + 1.75, x + 2.75
            c.rect(dx0 - 0.1, 0.0, dx1 + 0.1, 2.35, mul=0.75, height=-0.3)
            P.metal_gate(c, dx0, 0.0, dx1, 2.15, GRILLE, s, rib=0.1, height=-0.25, style="grille")
    grime(c, 0, 0, c.w_m, 1.0, 0.12, _seed(c, "gr"), 0.4)
    rain(c, 0, c.w_m, c.h_m, 0.8, 0.10, _seed(c, "rn"))
