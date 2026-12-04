"""Liber and Jambo (bne_urbiq_scl_super): the user's invented supermarket types, drawn from what Santiago's boxes have in
common (Mapillary / Commons looks, see docs/progress/14-supermarkets): a precast or metal-panel box, a tall glazed
entrance with sliding doors under a canopy, a coloured fascia, a long blank side, loading docks at the back, an
express shop in the ground floor of an apartment block.

Brand-adjacent, no real logo (decision 021): Liber is Lider's blue with a yellow accent, Jambo Jumbo's green with
orange and yellow accents, each with a wordmark in our own stroke font (urbiq/signs/font.py) on the fascia of the
`*_front` bands. The `*_plain` bands are another chain's store: neutral grey and a pale fascia, no brand colour; that
chain's own parody-named board, in its own colours, is put on the fascia by urbiq/signs (urbiq/brands.py). The sides and
the loading dock are shared by both kinds of store, so their stripe is neutral with a thin accent line. The wall is
drawn near-white (the building's tint colours it); the fascia, glass and steel keep their own colours. Fronts and
sides are one repeat wide (bays: 1), so the entrance is never cut by the wall's starting bay."""
import numpy as np

from urbiq.signs import font
from urbiq.supermarkets import FASCIA
from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import old_kit as K
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas, F

BLUE, SUN = (0.11, 0.34, 0.72), (0.98, 0.82, 0.22)             # Liber: Lider's blue, a yellow accent
GREEN, ORANGE = (0.08, 0.46, 0.23), (0.94, 0.54, 0.12)          # Jambo: Jumbo's green, orange and yellow accents
CREAM, CHARCOAL = (0.95, 0.90, 0.78), (0.20, 0.21, 0.23)
GREY, PALE = (0.34, 0.36, 0.39), (0.88, 0.88, 0.86)             # another chain's store: neutral, a pale fascia
PRECAST = (0.90, 0.89, 0.87)
STEEL = (0.62, 0.64, 0.66)
YELLOW = (0.90, 0.72, 0.10)


def wordmark(c: Canvas, text, cx, zb, cap, color, style="sans", height=0.05):
    """text in the stroke font, capitals `cap` m high with its baseline at zb, centred on x = cx, standing proud."""
    a, base, k = font.render_line(text, cap * c.s, style)
    h, w = a.shape
    x0, ztop = cx - w / c.sx / 2, zb + base / c.sz
    reg = c.region(x0, ztop - h / c.sz, x0 + w / c.sx, ztop)
    if reg is None:
        return
    iz = np.clip(((ztop - reg.Z[:, 0]) * c.sz).astype(int), 0, h - 1)
    ix = np.clip(((reg.X[0] - x0) * c.sx).astype(int), 0, w - 1)
    c.apply(reg, a[np.ix_(iz, ix)] * reg.cov, color=color, height=height, rough=0.35)


def wall(c: Canvas, s, joint=3.0, base=PRECAST, plinth=0.9):
    """Painted precast panels: joints every `joint` m (the sheet width is a whole number of them), a darker plinth."""
    P.plaster(c, s, base=base, mottle=0.05, streak=0.05, grime_bottom=0.10, relief=0.0015)
    for i in range(round(c.w_m / joint)):
        c.rect(i * joint - 0.012, plinth, i * joint + 0.012, c.h_m, mul=0.80, height=-0.012)
    c.rect(0, 0, c.w_m, plinth, color=P.scale(P.PLINTH, 1.05), height=0.02, rough=0.85)
    c.rect(0, plinth, c.w_m, plinth + 0.03, mul=0.75)


def weather(c: Canvas, s, top, amount=1.0):
    K.dirt(c, 0, 0, c.w_m, 2.8, 0.16 * amount, s, size=0.9, fade_up=2.8)
    P.streaks(c, 0, c.w_m, top, 2.2, 0.10 * amount, s + 1)


def stripe(c: Canvas, z0, z1, color):
    c.rect(0, z0, c.w_m, z1, color=color, height=0.03, rough=0.5)
    c.rect(0, z1 - 0.03, c.w_m, z1, mul=1.18)


def glazing(c: Canvas, x0, z0, x1, z1, s, mull_w=1.5, mull_h=1.5, lit=0.5):
    """A glazed entrance wall: a lit shop floor behind sky-reflecting glass, aluminium mullions."""
    inter = P.shop_interior(c, x0, z0, x1, z1, s, lit)
    c.rect(x0, z0, x1, z1, color=inter, height=-0.14, rough=0.08)
    c.rect(x0, z0, x1, z1, color=lambda X, Z: np.asarray(P.SKY, F) * (0.45 + 0.7 * (Z - z0) / (z1 - z0))[..., None]
           + 0 * X[..., None], opacity=0.34, rough=0.06)
    ph = noise.h01(s, "refl")
    c.rect(x0, z0, x1, z1, mul=lambda X, Z: 1 + 0.30 * np.exp(-((((X - x0) / (x1 - x0)) - ph) + (Z - z0) / (z1 - z0) * 0.5 - 0.25) ** 2 / 0.01))
    for i in range(1, int((x1 - x0) / mull_w)):
        c.rect(x0 + i * mull_w - 0.03, z0, x0 + i * mull_w + 0.03, z1, color=P.ALU, height=-0.08)
    for j in range(1, int((z1 - z0) / mull_h) + 1):
        c.rect(x0, z0 + j * mull_h - 0.03, x1, z0 + j * mull_h + 0.03, color=P.ALU, height=-0.08)
    P.frame(c, x0, z0, x1, z1, 0.08, P.ALU, -0.05)


def sliding_doors(c: Canvas, cx, w, h, s):
    """Automatic sliding doors: two pairs of leaves, a transom with the sensor housing, a kick plate."""
    x0, x1 = cx - w / 2, cx + w / 2
    c.rect(x0, 0, x1, h, color=P.scale(P.GLASS_IN, 1.3), height=-0.2, rough=0.06)
    c.rect(x0, 0, x1, h, color=lambda X, Z: np.asarray(P.SKY_LOW, F) * (0.5 + 0.6 * Z / h)[..., None] + 0 * X[..., None],
           opacity=0.30, rough=0.06)
    for i in range(5):
        x = x0 + w * i / 4
        c.rect(x - 0.03, 0, x + 0.03, h, color=P.ALU, height=-0.1)
    c.rect(x0, 0, x1, 0.3, color=P.scale(P.ALU, 0.8), height=-0.1)
    c.rect(x0, h, x1, h + 0.28, color=P.scale(P.ALU, 0.75), height=-0.04)        # the header with the sensor
    c.rect(cx - 0.12, h + 0.08, cx + 0.12, h + 0.14, color=P.IRON, height=-0.05)
    c.rect(x0 - 0.5, 0, x1 + 0.5, 0.02, mul=0.7)
    c.rect(x0 - 0.6, -0.0, x0 - 0.1, 0.0, mul=1.0)


def canopy(c: Canvas, x0, x1, z, th, color, proj=0.35):
    """A flat steel canopy seen from the front: a deep fascia and the shadow it throws."""
    P.shade_band(c, x0, x1, z, 1.2, 0.50)
    c.rect(x0, z, x1, z + th, color=color, height=proj, rough=0.45)
    c.rect(x0, z + th - 0.04, x1, z + th, mul=1.22, height=proj + 0.01)
    c.rect(x0, z, x1, z + 0.05, mul=0.65)


def door(c: Canvas, cx, w, h, color, s, lamp=True):
    """A steel pedestrian / fire door: a leaf, a frame, a push bar, a lamp above."""
    x0, x1 = cx - w / 2, cx + w / 2
    P.metal_gate(c, x0, 0.0, x1, h, color, s, style="plain")
    P.frame(c, x0 - 0.06, 0.0, x1 + 0.06, h + 0.06, 0.06, P.scale(color, 0.7), 0.04, sides="lrt")
    c.rect(x0 + 0.15, 1.0, x1 - 0.15, 1.06, color=P.ALU, height=0.07)
    if lamp:
        c.shape(lambda X, Z: np.maximum(np.abs(X - cx) - 0.14, np.abs(Z - (h + 0.4)) - 0.07), cx - 0.2, h + 0.3, cx + 0.2,
                h + 0.5, color=P.IRON, height=0.12)
        P.shade_band(c, cx - 0.8, cx + 0.8, h + 0.3, 1.0, 0.0)


# ---------------------------------------------------------------------------------------------------- Jambo
def _jambo(c: Canvas, var, mark: bool):
    s = _seed(c, "jf")
    wall(c, s, joint=3.0)
    main, acc = (GREEN, ORANGE) if mark else (GREY, P.scale(GREY, 0.6))              # (a chain store: neutral)
    stripe(c, 7.65, 8.15, main)
    stripe(c, 8.15, 8.45, acc)
    c.rect(0, 8.45, c.w_m, 9.0, color=P.scale(PRECAST, 0.94), height=0.06)           # the parapet
    c.rect(0, 8.9, c.w_m, 9.0, mul=0.7)
    mid = c.w_m / 2
    ex0, ex1 = mid - 8.0, mid + 8.0                                                  # the entrance box, 16 m
    fz0, fz1 = FASCIA["jambo"]["z0"], FASCIA["jambo"]["z1"]
    c.rect(ex0 - 0.5, 0, ex1 + 0.5, 8.2, color=P.scale(P.scale(GREEN, 0.75) if mark else CHARCOAL, 1.15), height=0.30,
           rough=0.55)                                                               # it stands proud
    c.rect(ex1 + 0.5, 0, ex1 + 0.62, 8.2, mul=0.55)                                  # its shaded return
    glazing(c, ex0 + 0.4, 0.35, ex1 - 0.4, 5.6, s + 3, mull_w=1.6, mull_h=1.9, lit=0.55)
    sliding_doors(c, mid, 5.0, 2.7, s + 4)
    canopy(c, ex0 - 0.5, ex1 + 0.5, 5.6, 0.55, ORANGE if mark else P.scale(GREY, 1.1))
    c.rect(ex0 - 0.5, fz0, ex1 + 0.5, fz1, color=GREEN if mark else PALE, height=0.34, rough=0.45)      # the fascia
    c.rect(ex0 - 0.5, fz1 - 0.1, ex1 + 0.5, fz1, mul=0.8)
    if mark:
        c.rect(ex0 - 0.5, fz0, ex1 + 0.5, fz0 + 0.08, color=SUN, height=0.36)         # a yellow rule along its foot
        wordmark(c, "Jambo", mid, 6.45, 0.85, SUN, "sans", 0.40)
    else:
        c.rect(ex0 + 0.4, 6.25, ex1 - 0.4, 7.55, mul=0.97)                          # (blank board)
    for k in range(5):                                                              # the lights on the canopy
        c.rect(ex0 + 1.0 + k * 3.5 - 0.3, 5.5, ex0 + 1.0 + k * 3.5 + 0.3, 5.56, color=(1.0, 0.96, 0.8), height=0.0)
    door(c, 3.2, 1.1, 2.2, P.scale(CHARCOAL, 1.3), s + 5)
    door(c, c.w_m - 3.2, 1.1, 2.2, P.scale(CHARCOAL, 1.3), s + 6, lamp=var(0, "lamp") < 0.5)
    P.shade_band(c, ex0 - 0.5, ex1 + 0.5, 8.2, 0.5, 0.35)
    weather(c, s + 9, 8.9, 0.9)


@band
def jambo_front(c: Canvas, b, var):
    _jambo(c, var, True)


@band
def jambo_front_plain(c: Canvas, b, var):
    _jambo(c, var, False)


@band
def jambo_side(c: Canvas, b, var):
    s = _seed(c, "js")
    wall(c, s, joint=3.0)
    stripe(c, 7.65, 8.15, GREY)
    stripe(c, 8.15, 8.45, P.scale(GREY, 0.6))
    c.rect(0, 8.45, c.w_m, 9.0, color=P.scale(PRECAST, 0.94), height=0.06)
    c.rect(0, 8.9, c.w_m, 9.0, mul=0.7)
    door(c, 13.5, 1.1, 2.2, STEEL, s + 1)                                            # a fire door, a lamp, a meter box
    c.rect(27.2, 1.0, 28.1, 2.0, color=P.scale(STEEL, 1.1), height=0.12)
    c.rect(27.2, 1.0, 28.1, 1.04, mul=0.6)
    c.shape(lambda X, Z: np.maximum(np.abs(X - 36.0) - 0.2, np.abs(Z - 5.2) - 0.1), 35.7, 5.0, 36.3, 5.4, color=P.IRON, height=0.15)
    for x in (4.0, 17.0, 33.0, 41.0):                                               # a vent louvre high up
        P.louvred(c, x, 6.2, x + 1.2, 7.1, P.scale(STEEL, 0.9), s + int(x), height=0.04)
    weather(c, s + 9, 8.9, 1.1)
    K.patches(c, 1, 44, 1.0, 3.0, s + 3, n=4, keep=0.5)


@band
def jambo_dock(c: Canvas, b, var):
    s = _seed(c, "jd")
    wall(c, s, joint=3.0)
    stripe(c, 7.65, 8.15, GREY)
    stripe(c, 8.15, 8.45, P.scale(GREY, 0.6))
    c.rect(0, 8.45, c.w_m, 9.0, color=P.scale(PRECAST, 0.94), height=0.06)
    c.rect(0, 8.9, c.w_m, 9.0, mul=0.7)
    # the dock: a concrete apron edge 1.2 m up, a row of doors with rubber bumpers and shelters
    c.rect(0, 0, c.w_m, 1.25, color=P.scale(P.CONCRETE, 0.96), height=0.05, rough=0.9)
    c.rect(0, 1.2, c.w_m, 1.3, color=P.scale(P.CONCRETE, 0.8), height=0.1)
    for k, cx in enumerate((6.0, 12.0, 18.0, 27.0, 33.0, 39.0)):
        x0, x1 = cx - 1.5, cx + 1.5
        P.frame(c, x0 - 0.15, 1.25, x1 + 0.15, 4.6, 0.15, P.scale(CHARCOAL, 1.2), 0.1)
        up = var(k, "up") < 0.45
        if up:                                                                      # raised: a dark trailer mouth
            c.rect(x0, 1.25, x1, 4.4, color=(0.05, 0.05, 0.06), height=-0.6, rough=0.9)
            c.rect(x0, 1.25, x1, 1.45, color=P.scale(P.WOOD_MID, 0.9), height=-0.4)
        else:
            P.roller_shutter(c, x0, 1.25, x1, 4.4, down=1.0, color=P.scale(STEEL, 1.05), seed=s + k, slat=0.35)
        for bx in (x0 - 0.05, x1 - 0.2):
            c.rect(bx, 1.35, bx + 0.25, 2.2, color=P.IRON, height=0.18, rough=0.95)    # rubber bumpers
        c.rect(x0 - 0.3, 4.6, x1 + 0.3, 4.75, color=P.IRON, height=0.25)              # the shelter's header
        P.shade_band(c, x0 - 0.2, x1 + 0.2, 4.6, 0.6, 0.35)
        c.rect(cx - 0.15, 4.85, cx + 0.15, 5.05, color=(0.95, 0.9, 0.7), height=0.05)  # lamp
    for x in (3.0, 9.0, 15.0, 21.0, 24.0, 30.0, 36.0, 42.0):                        # yellow bollards on the apron
        c.rect(x - 0.1, 0, x + 0.1, 1.0, color=YELLOW, height=0.12, rough=0.5)
        c.rect(x - 0.1, 0.55, x + 0.1, 0.62, mul=0.35)
    for x in (0.0, 44.6):                                                           # steel stair at the corners
        c.rect(x, 0, x + 0.4, 1.9, color=P.scale(P.STEEL_DARK, 1.2), height=0.2)
    weather(c, s + 9, 8.9, 1.2)
    K.dirt(c, 0, 0, c.w_m, 2.2, 0.12, s + 3, size=0.5, fade_up=2.2)


# ---------------------------------------------------------------------------------------------------- Liber
def _liber(c: Canvas, var, mark: bool):
    s = _seed(c, "lf")
    P.plaster(c, s, base=(0.88, 0.89, 0.89), mottle=0.04, streak=0.05, grime_bottom=0.10, relief=0.001)
    for i in range(0, round(c.w_m * 2)):                                                           # light ribbed metal panels
        x = i * 0.5
        c.rect(x - 0.008, 0.8, x + 0.008, 5.4, mul=0.86, height=-0.008)
    c.rect(0, 0, c.w_m, 0.8, color=P.scale(P.PLINTH, 1.05), height=0.02, rough=0.85)
    stripe(c, 5.3, 5.62, BLUE if mark else GREY)                                     # (a chain store: neutral)
    c.rect(0, 5.62, c.w_m, 6.5, color=P.scale(PRECAST, 0.95), height=0.05)
    c.rect(0, 6.4, c.w_m, 6.5, mul=0.7)
    mid = c.w_m / 2
    ex0, ex1 = mid - 5.0, mid + 5.0
    fz0, fz1 = FASCIA["liber"]["z0"], FASCIA["liber"]["z1"]
    c.rect(ex0 - 0.3, 0, ex1 + 0.3, 5.3, color=P.scale(CREAM, 1.0), height=0.22, rough=0.55)
    c.rect(ex1 + 0.3, 0, ex1 + 0.4, 5.3, mul=0.6)
    glazing(c, ex0 + 0.3, 0.3, ex1 - 0.3, 3.6, s + 3, mull_w=1.7, mull_h=1.8, lit=0.55)
    sliding_doors(c, mid, 3.4, 2.5, s + 4)
    canopy(c, ex0 - 0.3, ex1 + 0.3, 3.6, 0.35, P.scale(BLUE if mark else GREY, 1.1), 0.28)
    c.rect(ex0 - 0.3, fz0, ex1 + 0.3, fz1, color=BLUE if mark else PALE, height=0.28, rough=0.45)   # the fascia
    c.rect(ex0 - 0.3, fz1 - 0.1, ex1 + 0.3, fz1, mul=0.8)
    if mark:
        c.rect(ex0 - 0.3, fz0, ex1 + 0.3, fz0 + 0.08, color=SUN, height=0.30)         # a yellow rule along its foot
        wordmark(c, "Liber", mid, 4.25, 0.72, SUN, "cond", 0.34)
    for x in (2.2, c.w_m - 2.2):                                                     # service doors
        door(c, x, 1.0, 2.1, P.scale(STEEL, 0.85), s + int(x))
    for i in range(6):                                                               # a row of trolleys, seen end on
        c.rect(ex1 + 1.2 + i * 0.4, 0.15, ex1 + 1.2 + i * 0.4 + 0.3, 1.0, color=P.scale(P.ALU, 0.85), height=0.08)
    weather(c, s + 9, 6.4, 0.9)


@band
def liber_front(c: Canvas, b, var):
    _liber(c, var, True)


@band
def liber_front_plain(c: Canvas, b, var):
    _liber(c, var, False)


@band
def liber_side(c: Canvas, b, var):
    s = _seed(c, "ls")
    P.plaster(c, s, base=(0.88, 0.89, 0.89), mottle=0.04, streak=0.05, grime_bottom=0.10, relief=0.001)
    for i in range(0, round(c.w_m * 2)):
        x = i * 0.5
        c.rect(x - 0.008, 0.8, x + 0.008, 5.4, mul=0.86, height=-0.008)
    c.rect(0, 0, c.w_m, 0.8, color=P.scale(P.PLINTH, 1.05), height=0.02, rough=0.85)
    stripe(c, 5.3, 5.62, GREY)
    c.rect(0, 5.62, c.w_m, 6.5, color=P.scale(PRECAST, 0.95), height=0.05)
    c.rect(0, 6.4, c.w_m, 6.5, mul=0.7)
    door(c, 5.0, 1.0, 2.1, P.scale(STEEL, 0.85), s + 1)
    door(c, 31.0, 1.0, 2.1, P.scale(STEEL, 0.85), s + 7, lamp=False)
    if var(0, "roller") < 0.5:
        P.roller_shutter(c, 12.5, 0.0, 15.5, 3.0, down=1.0, color=P.GALV, seed=s + 2)
        P.frame(c, 12.4, 0.0, 15.6, 3.1, 0.1, P.scale(STEEL, 0.7), 0.05, sides="lrt")
    else:
        c.rect(12.5, 0.9, 14.5, 2.1, color=P.scale(STEEL, 1.1), height=0.12)         # a plant cabinet
        c.rect(12.5, 0.9, 14.5, 0.95, mul=0.6)
    for x in (19.0, 22.0, 26.0):
        P.louvred(c, x, 3.6, x + 1.2, 4.5, P.scale(STEEL, 0.9), s + int(x), height=0.04)
    weather(c, s + 9, 6.4, 1.1)
    K.patches(c, 1, 35, 0.9, 2.6, s + 3, n=4, keep=0.5)


# ---------------------------------------------------------------------------------------------------- express
@band(period=3)
def super_express(c: Canvas, b, var):
    """The ground floor of a block taken by an express shop: shopfront glazing across the bays with a sliding door
    in the middle one, a blank slate fascia (the shop sign goes on it), a roller-shutter box over the glass."""
    s = _seed(c, "se")
    P.plaster(c, s, base=P.WALL, mottle=0.04, streak=0.05, grime_bottom=0.14, relief=0.001)
    c.rect(0, 0, c.w_m, 0.35, color=P.scale(P.PLINTH, 1.05), height=0.02, rough=0.85)
    w = c.w_m / b.bays
    fz0, fz1 = 0.4, 3.0
    for k in range(b.bays):
        x0, x1 = k * w + 0.12, (k + 1) * w - 0.12
        P.shopfront(c, x0, fz0, x1, fz1, s + k, frame_col=P.ALU, door=False, mullions=1, lit=0.6)
        if k == 1:
            sliding_doors(c, k * w + w / 2, 2.2, 2.3, s + 9)
            c.rect(x0, fz0, x1, fz0 + 0.0, mul=1.0)
        c.rect(x0, 3.0, x1, 3.18, color=P.scale(P.STEEL_DARK, 1.4), height=0.1)       # the shutter box over the glass
    c.rect(0, 3.2, c.w_m, 4.0, color=P.scale(GREY, 0.75), height=0.1, rough=0.45)      # the blank fascia
    c.rect(0, 3.95, c.w_m, 4.0, mul=1.25)
    c.rect(0, 3.2, c.w_m, 3.3, mul=0.7)
    c.rect(0, 3.55, c.w_m, 3.62, color=CREAM, height=0.12)                             # a cream rule on it
    K.dirt(c, 0, 0, c.w_m, 2.2, 0.12, s + 2, size=0.6, fade_up=2.2)
    P.streaks(c, 0, c.w_m, 4.2, 1.5, 0.08, s + 3)
