"""midrise_res floors (sheets bne_urbiq_scl_apt_a, _b): the 1970s ribbon floor's variants, the 1980s brick-clad floor with
recessed balconies, the 1990s rendered floor with bow windows. Variants of one family call one function with a
different style (packs/scl/code/bands/apt_common.py)."""

from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import BRICK, BRICK_MORTAR, rain, ribbon_floor
from urbiq.textures.canvas import Canvas


@band
def apt_ribbon_b(c: Canvas, b, var):
    ribbon_floor(c, b, var, "b")



# --- 1980s brick-clad block (Las Condes, Providencia: hr ids in observations.md) -------------------------------------
BRICK_STYLES = {
    "a": dict(closed=0.25, ac=0.30, plants=0.45, blind=0.25, clothes=0.15, rail=0.3),
    "b": dict(closed=0.55, ac=0.50, plants=0.25, blind=0.45, clothes=0.25, rail=0.2),
    "c": dict(closed=0.15, ac=0.20, plants=0.65, blind=0.15, clothes=0.40, rail=0.6),
}


def brick_floor(c: Canvas, b, var, style):
    """Machine-made red brick over the whole floor between exposed slab edges (painted, so the tint colours them);
    in one bay of two a window (aluminium slider, concrete sill), in the other a recessed balcony behind a brick
    parapet with a concrete coping, its back wall rendered with a sliding door."""
    st = BRICK_STYLES[style]
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.04)
    zs = 0.24                                    # slab edge top
    P.brickwork(c, 0, zs, c.w_m, c.h_m, _seed(c, "brick"), course=0.0875, length=0.30, joint=0.012,
                color=BRICK, mortar=BRICK_MORTAR)
    fc = P.pick((P.ALU, P.ALU_BRONZE, (0.90, 0.90, 0.88)), c.seed, "fc")
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "bk", k)
        if k % 2 == 0:                           # the window
            x0, x1 = x + 0.55, x + w - 0.55
            P.slider(c, x0, 1.0, x1, 2.30, s, fc, panes=2, depth=0.18, sill=False,
                     interior="blind_half" if var(k, "bl") < st["blind"] else "auto")
            c.rect(x0 - 0.06, 0.92, x1 + 0.06, 1.0, color=P.scale(P.CONCRETE, 1.05), height=0.06)     # sill
            P.streaks(c, x0, x1, 0.92, 0.6, 0.12, s)
            c.rect(x0 - 0.04, 2.30, x1 + 0.04, 2.40, color=P.scale(P.CONCRETE, 1.0), height=0.02)     # lintel
            if var(k, "ac") < st["ac"]:
                P.ac_unit(c, x1 - 0.75, 0.35, s, w=0.68, h=0.48)
        else:                                    # the recessed balcony
            x0, x1 = x + 0.25, x + w - 0.25
            c.rect(x0, zs, x1, c.h_m, color=P.scale(P.WALL, 0.80), height=-1.1)
            P.slider(c, x0 + 0.25, zs + 0.05, x1 - 0.25, 2.35, s, fc, panes=3, depth=1.15, sill=False,
                     interior="blind" if var(k, "bl") < st["blind"] else "auto")
            P.shade_band(c, x0, x1, c.h_m, 0.7, 0.45)
            c.rect(x0, zs, x0 + 0.06, c.h_m, mul=0.85)
            c.rect(x1 - 0.1, zs, x1, c.h_m, mul=0.6)
            if var(k, "closed") < st["closed"]:  # glazed in, flush with the parapet
                P.glass(c, x0 + 0.05, 1.05, x1 - 0.05, c.h_m - 0.05, s + 3, depth=-0.05, refl=1.2,
                        interior=P.pick(("curtain", "net", "blind_half", "dark"), c.seed, var(k, "gi")))
                P.frame(c, x0 + 0.05, 1.05, x1 - 0.05, c.h_m - 0.05, 0.045, fc, 0.0)
                P.bars(c, x0 + 0.05, 1.05, x1 - 0.05, c.h_m - 0.05, 2, 0, 0.04, fc, 0.0)
            elif var(k, "clothes") < st["clothes"]:
                P.clothes(c, x0 + 0.2, x1 - 0.2, 2.2, int(var(k, "cl") * 1e6))
            elif var(k, "plants") < st["plants"]:
                px = x0 + 0.1 + 1.4 * var(k, "px")
                P.foliage(c, px, 0.9, px + 0.6 + 0.4 * var(k, "pw"), 1.5 + 0.4 * var(k, "ph"),
                          int(var(k, "pf") * 1e6), 0.8, height=0.1)
            # the brick parapet and its coping
            P.brickwork(c, x0, zs, x1, 1.05, s + 7, course=0.0875, length=0.30, joint=0.012, color=BRICK,
                        mortar=BRICK_MORTAR, height=0.02)
            c.rect(x0 - 0.03, 1.0, x1 + 0.03, 1.10, color=P.scale(P.CONCRETE, 1.06), height=0.08)
            c.rect(x0 - 0.03, 0.99, x1 + 0.03, 1.0, mul=0.6)
            if var(k, "rail") < st["rail"]:
                P.railing(c, x0, x1, 1.10, 1.25, 0.9, 0.02, 0.025, color=P.STEEL_DARK, height=0.1)
            P.streaks(c, x0, x1, 1.0, 0.5, 0.15, s + 9)
    # the slab edge: painted concrete, its drip line, dirt washed down the brick under it
    P.moulding(c, 0.0, [(0.03, 0.06, 0.08, 0.6, 0.8), (zs - 0.03, 0.08, 0.08, 0.95, 0.97)])
    c.rect(0, zs, c.w_m, zs + 0.015, mul=0.6)
    rain(c, 0, c.w_m, c.h_m, 0.7, 0.10, _seed(c, "rn"))


@band(period=2)
def apt_brick_a(c: Canvas, b, var):
    brick_floor(c, b, var, "a")


@band(period=2)
def apt_brick_b(c: Canvas, b, var):
    brick_floor(c, b, var, "b")



# --- 1990s rendered block with bow windows ------------------------------------------------------------------------
BOW_STYLES = {
    "a": dict(ac=0.25, blind=0.3, plants=0.4, flag=0.0),
    "b": dict(ac=0.50, blind=0.6, plants=0.2, flag=0.0),
    "c": dict(ac=0.15, blind=0.2, plants=0.6, flag=0.25),
}


def bow_floor(c: Canvas, b, var, style):
    """1990s Providencia / Las Condes floor: smooth render (white, cream, salmon by tint), in each 4 m bay a
    three-sided bow window (facets in light and shade, bronze or white frames, a solid apron below) and a narrow
    French door onto a shallow balcony with a steel rail; a thin grey stripe on the slab line."""
    st = BOW_STYLES[style]
    P.plaster(c, _seed(c, "wall"), mottle=0.025, streak=0.035)
    fc = P.pick(((0.90, 0.90, 0.88), P.ALU_BRONZE, P.ALU, (0.26, 0.27, 0.28)), c.seed, "fc")
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "bw", k)
        bx0, bx1 = x + 0.35, x + 2.75             # the bow window
        fx = 0.42                                # facet width (in elevation)
        z0, z1 = 0.70, 2.42
        # the projecting box: apron, head, the facets' light and shade
        c.rect(bx0, 0.25, bx1, c.h_m - 0.02, color=P.scale(P.WALL, 0.99), height=0.45)
        inter = "blind_half" if var(k, "bl") < st["blind"] else "auto"
        P.glass(c, bx0 + fx, z0, bx1 - fx, z1, s, depth=0.40, interior=inter, refl=1.2)
        P.glass(c, bx0 + 0.05, z0, bx0 + fx, z1, s + 1, depth=0.30, interior="net", refl=1.5)
        P.glass(c, bx1 - fx, z0, bx1 - 0.05, z1, s + 2, depth=0.30, interior=inter, refl=0.8)
        c.rect(bx1 - fx, z0, bx1 - 0.05, z1, mul=0.72)                    # the facet turned from the light
        c.rect(bx0 + 0.05, z0, bx0 + fx, z1, mul=1.06)
        for xx in (bx0 + 0.05, bx0 + fx, bx1 - fx, bx1 - 0.05):
            c.rect(xx - 0.03, z0, xx + 0.03, z1, color=fc, height=0.46, rough=0.4)
        xm = (bx0 + bx1) / 2
        c.rect(xm - 0.025, z0, xm + 0.025, z1, color=fc, height=0.46)
        c.rect(bx0 + 0.05, z0, bx1 - 0.05, z0 + 0.05, color=fc, height=0.46)
        c.rect(bx0 + 0.05, z1 - 0.05, bx1 - 0.05, z1, color=fc, height=0.46)
        c.rect(bx0 + 0.05, z1 + 0.3, bx1 - 0.05, z1 + 0.33, mul=0.85)       # head joint
        c.rect(bx1 - 0.06, 0.25, bx1, c.h_m - 0.02, mul=0.7)               # the box's shaded side
        P.shade_band(c, bx0, bx1, 0.25, 0.25, 0.4)
        P.streaks(c, bx0 + 0.1, bx1 - 0.1, 0.25, 0.5, 0.12, s)
        # the French door and its shallow balcony
        dx0, dx1 = x + 3.0, x + w - 0.2
        P.slider(c, dx0, 0.25, dx1, 2.25, s + 3, fc, panes=2, depth=0.2, sill=False,
                 interior="curtain" if var(k, "cd") > 0.5 else "auto")
        P.railing(c, dx0 - 0.08, dx1 + 0.08, 0.25, 1.15, 0.11, 0.016, 0.035, color=P.STEEL_DARK, height=0.3)
        if var(k, "plants") < st["plants"]:
            P.foliage(c, dx0, 0.25, dx1, 0.75 + 0.4 * var(k, "ph"), int(var(k, "pf") * 1e6), 0.85, height=0.25)
        if var(k, "ac") < st["ac"]:
            P.ac_unit(c, bx0 + 0.3 + 1.2 * var(k, "ax"), 0.27, s + 4, w=0.6, h=0.4)
        if var(k, "flag") < st["flag"]:          # a sun blind (toldo) half down over the door
            P.awning(c, dx0 - 0.05, dx1 + 0.05, 2.35, 0.5 + 0.4 * var(k, "fd"), P.pick(P.FABRIC, c.seed,
                     var(k, "fcol")), s + 5, stripes=False, proj=0.3)
    c.rect(0, 0.0, c.w_m, 0.16, color=P.scale(P.WALL, 0.97), height=0.04)
    c.rect(0, 0.10, c.w_m, 0.16, color=(0.55, 0.55, 0.54), height=0.05)     # the grey slab-line stripe
    rain(c, 0, c.w_m, 0.10, 0.5, 0.08, _seed(c, "rn"))


@band
def apt_bow_a(c: Canvas, b, var):
    bow_floor(c, b, var, "a")


@band
def apt_bow_b(c: Canvas, b, var):
    bow_floor(c, b, var, "b")

