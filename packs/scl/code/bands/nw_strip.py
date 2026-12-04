"""Strip commercial and light industry of the ring avenues (bne_urbiq_scl_strip): Vicuna Mackenna, Americo Vespucio.
15 m bands of three 5 m bays. A car showroom (full-height glass, a car or two inside, a tall blank fascia in a
corporate colour), a strip of shops (steel frames, roller shutters, a blank sign band each), a tilt-up concrete
light-industry unit (panel joints every 5 m, a dock door or an office window per bay, a painted band), offices over
shops, and two blank flank walls. Signs carry no text; brands are never drawn."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import GRILLE, grime, rain
from urbiq.textures.bands import low_kit as K
from urbiq.textures.canvas import Canvas, sd_box

CAR = ((0.80, 0.80, 0.80), (0.65, 0.10, 0.10), (0.10, 0.15, 0.40), (0.12, 0.12, 0.13), (0.55, 0.57, 0.60))
FASCIA = ((0.78, 0.14, 0.12), (0.12, 0.30, 0.66), (0.93, 0.93, 0.90), (0.20, 0.20, 0.22), (0.95, 0.77, 0.12), (0.10, 0.50, 0.30))


def _car(c, x0, x1, z0, col, s):
    """A car side-on seen through glass: body, cabin, two wheels (dark silhouette shapes only)."""
    w = x1 - x0
    c.rect(x0, z0 + 0.25, x1, z0 + 0.85, color=col, height=-0.5, rough=0.3)
    c.rect(x0 + w * 0.25, z0 + 0.85, x0 + w * 0.75, z0 + 1.3, color=P.mix(col, (0.1, 0.12, 0.15), 0.5), height=-0.5, rough=0.3)
    for fx in (0.22, 0.78):
        cx = x0 + w * fx
        c.shape(lambda X, Z, cx=cx: np.hypot(X - cx, Z - (z0 + 0.3)) - 0.3, cx - 0.32, z0, cx + 0.32, z0 + 0.62,
                color=(0.05, 0.05, 0.05), height=-0.45)


@band
def sc_showroom(c: Canvas, b, var):
    """Dealership: aluminium-framed glass from the floor to 3.7 m, a lit white interior with a car in some bays, a
    tall blank fascia in one corporate colour over it, a low kerb wall."""
    s0 = _seed(c, "sr")
    P.plaster(c, s0, mottle=0.03, streak=0.05, relief=0.002, grime_bottom=0.1)
    fas = P.pick(FASCIA, 0, var(0, "fas"))
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "srk", k)
        x0, x1 = x + 0.1, x + w - 0.1
        c.rect(x0, 0.3, x1, 3.7, color=(0.80, 0.80, 0.78), height=-0.2, rough=0.1)      # the lit white showroom
        c.rect(x0, 0.3, x1, 1.0, color=(0.62, 0.62, 0.60), height=-0.2, rough=0.2)      # the floor reflection
        if var(k, "car") < 0.7:
            _car(c, x0 + 0.5, x1 - 0.5, 0.3, P.pick(CAR, 0, var(k, "cc")), s)
        c.rect(x0, 0.3, x1, 3.7, color=(0.45, 0.55, 0.62), opacity=0.35, rough=0.08)   # reflected sky
        c.rect(x0, 0.3, x0 + 0.5, 3.7, mul=1.15, opacity=0.8)
        P.frame(c, x0, 0.3, x1, 3.7, 0.06, P.ALU, -0.1)
        c.rect((x0 + x1) / 2 - 0.03, 0.3, (x0 + x1) / 2 + 0.03, 3.7, color=P.ALU, height=-0.1)
        c.rect(x0, 2.2, x1, 2.25, color=P.ALU, height=-0.1)
    c.rect(0, 0, c.w_m, 0.3, color=P.scale(P.WALL, 0.85), height=0.1)
    c.rect(0, 3.8, c.w_m, 4.9, color=lambda X, Z: np.asarray(fas, np.float32) * (0.92 + 0.12 * (Z - 3.8) / 1.1)[..., None] + 0 * X[..., None], height=0.12, rough=0.4)
    c.rect(0, 3.8, c.w_m, 3.85, mul=0.6)
    c.rect(0, 3.7, c.w_m, 3.8, color=(0.40, 0.40, 0.42), height=0.1)
    P.shade_band(c, 0, c.w_m, 3.7, 0.3, 0.4)
    grime(c, 0, 0, c.w_m, 0.6, 0.15, s0 + 1, 0.5)


@band
def sc_retail(c: Canvas, b, var):
    """A strip of shops: each 5 m bay is one shop, a steel-framed window with its door, a roller shutter or a reja
    over it, a blank sign band in its own colour, now and then an awning; tags and cables below the roofline."""
    s0 = _seed(c, "rt")
    K.wall(c, s0, mottle=0.05, streak=0.06, grime=0.15)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "rtk", k)
        x0, x1 = x + 0.25, x + w - 0.25
        behind = P.shop_interior(c, x0, 0.25, x1, 3.1, s, 0.5)
        P.shopfront(c, x0, 0.25, x1, 3.1, s, frame_col=P.pick((P.ALU, GRILLE, P.ALU_BRONZE), 0, var(k, "fc")), door=True, mullions=1, lit=0.55)
        m = var(k, "prot")
        if m < 0.35:
            P.roller_shutter(c, x0, 0.25, x1, 3.1, down=0.3 + 0.7 * var(k, "dn"), seed=s, box=0.28, behind=behind)
        elif m < 0.6:
            K.lattice(c, x0, 0.25, x1, 3.1)
        P.sign(c, x0 - 0.1, 3.3, x1 + 0.1, 4.3, P.pick(P.SIGNS, 0, var(k, "sg")), s, height=0.1)
        if var(k, "aw") < 0.25:
            P.awning(c, x0, x1, 3.2, 0.9, P.pick(P.FABRIC, 0, var(k, "ac")), s)
        if var(k, "ac") < 0.2:
            P.ac_unit(c, x0 + 0.3, 4.4, s + 3, w=0.6, h=0.42)
    c.rect(0, 4.7, c.w_m, 5.0, color=P.scale(P.WALL, 0.95), height=0.08)
    K.cables(c, s0 + 1, n=2, zlo=3.6, zhi=4.6, sag=0.15)
    K.graffiti(c, 0, c.w_m, 0.3, 1.3, s0 + 2, n=3, scale_m=0.7)
    rain(c, 0, c.w_m, 4.7, 1.5, 0.10, s0 + 3)


@band
def sc_tiltup(c: Canvas, b, var):
    """Tilt-up concrete light industry: grey panels 5 m wide with a recessed joint, a dock door or an office
    window and a steel personnel door per bay, a painted company band (blank) near the top, a block plinth."""
    s0 = _seed(c, "tu")
    P.plaster(c, s0, base=(0.78, 0.78, 0.76), mottle=0.05, streak=0.09, relief=0.003)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "tuk", k)
        c.rect(x - 0.02, 0.0, x + 0.02, c.h_m, mul=0.5, height=-0.04)
        if var(k, "dock") < 0.6:
            c.rect(x + 0.7, 0.0, x + 4.3, 3.8, mul=0.8, height=-0.15)
            P.roller_shutter(c, x + 0.8, 0.0, x + 4.2, 3.6, down=0.5 + 0.5 * var(k, "dn"), seed=s, box=0.35)
            c.rect(x + 0.6, 0.0, x + 0.7, 3.8, color=(0.85, 0.75, 0.15), height=0.05)       # bollard-yellow edge
        else:
            K.small_window(c, x + 0.8, 1.6, x + 3.0, 2.8, s, "plain", frame=P.ALU)
            K.steel_door(c, x + 3.5, 0.0, x + 4.5, 2.2, P.pick(K.GATE_COLOURS, 0, var(k, "pd")), s, style="panel")
        P.light_fitting(c, x + 4.7, 2.6, s)
    band_col = P.pick(FASCIA, 0, var(0, "bc"))
    c.rect(0, 4.2, c.w_m, 4.8, color=band_col, height=0.02, opacity=0.9)
    P.block_plinth(c, 0, 0, c.w_m, 0.5, s0 + 1, bw=0.5, color=(0.72, 0.71, 0.68))
    K.coping(c, 4.85, h=0.15, proj=0.06)
    rain(c, 0, c.w_m, 4.85, 3.0, 0.16, s0 + 2)
    grime(c, 0, 0, c.w_m, 1.0, 0.2, s0 + 3, 0.6)
    K.graffiti(c, 0, c.w_m, 0.5, 2.0, s0 + 4, n=2, scale_m=0.9)


def _upper(c: Canvas, b, var, st):
    s0 = _seed(c, "su", st["lit"])
    K.wall(c, s0, mottle=0.04, streak=0.06, grime=0.0)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "suk", k)
        P.window(c, x + 0.5, 1.0, x + 4.5, 2.7, s, depth=0.14, nx=3, frame_col=P.ALU, interior="blind" if var(k, "bl") < st["bl"] else "curtain")
        if var(k, "ac") < st["ac"]:
            P.ac_unit(c, x + 1.0, 0.25, s + 2, w=0.6, h=0.42)
        if var(k, "bb") < st["bb"]:         # a blank hoarding on the wall: a painted advertising panel
            P.sign(c, x + 0.3, 2.9, x + 4.7, 3.8, P.pick(FASCIA, 0, var(k, "bc")), s, height=0.06)
    rain(c, 0, c.w_m, c.h_m, 1.2, 0.1, s0 + 1)


@band
def sc_upper_a(c: Canvas, b, var):
    _upper(c, b, var, dict(lit=0, bl=0.3, ac=0.15, bb=0.1))


@band
def sc_upper_b(c: Canvas, b, var):
    _upper(c, b, var, dict(lit=1, bl=0.7, ac=0.35, bb=0.5))


@band
def sc_side_panel(c: Canvas, b, var):
    """Flank wall in profiled sandwich panel: vertical ribs, a few louvres, a door; rust at the foot."""
    s0 = _seed(c, "sp")
    P.plaster(c, s0, relief=0.0)
    K.ribbed(c, 0, 0, c.w_m, c.h_m, P.pick(((0.86, 0.86, 0.84), (0.66, 0.68, 0.70), (0.80, 0.81, 0.80)), 0, var(0, "pc")), s0 + 1,
             pitch=0.25, rib=0.05, rust=0.2)
    for k, x, w in bays(c, b.bays):
        c.rect(x - 0.015, 0, x + 0.015, c.h_m, mul=0.6)
        if var(k, "lv") < 0.5:
            P.louvred(c, x + 1.5, 3.2, x + 2.3, 4.2, (0.60, 0.61, 0.62), _seed(c, "spk", k))
    P.block_plinth(c, 0, 0, c.w_m, 0.6, s0 + 2, bw=0.5, color=(0.72, 0.71, 0.68))
    rain(c, 0, c.w_m, c.h_m, 2.0, 0.14, s0 + 3)


@band
def sc_side_block(c: Canvas, b, var):
    """Flank wall in painted concrete block: courses, a high window strip, a pilaster per bay, scuffs."""
    s0 = _seed(c, "sb")
    P.plaster(c, s0, mottle=0.06, streak=0.09, relief=0.003)
    P.block_plinth(c, 0, 0, c.w_m, c.h_m, s0 + 1, bw=0.5, color=(0.82, 0.81, 0.78))
    for k, x, w in bays(c, b.bays):
        c.rect(x - 0.15, 0, x + 0.15, c.h_m, color=P.scale(P.WALL, 0.9), height=0.08)
        if var(k, "win") < 0.5:
            K.small_window(c, x + 1.5, 3.2, x + 3.5, 4.0, _seed(c, "sbk", k), "plain")
    rain(c, 0, c.w_m, c.h_m, 2.0, 0.14, s0 + 3)
    grime(c, 0, 0, c.w_m, 1.2, 0.18, s0 + 4, 0.5)
