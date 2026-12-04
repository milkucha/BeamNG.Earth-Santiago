"""Bands of sheet bne_urbiq_scl_lm_ml_a (task malls): the shared kit of Santiago's shopping malls, drawn from what the
city's big malls have in common: long blank volumes of precast or composite panels, glazed entrance atria with
sliding doors under a canopy, anchor-store blocks with a blank sign board, open car-park decks, a living green wall
(Plaza Egana) and brown brick (Apumanque). Walls are near-white (the part's band_color tints them); glass, steel,
cars and plants keep their own colours. Every random choice is a hash of the canvas seed."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import old_kit as K
from urbiq.textures.bands import super as S
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas, F

PANEL = (0.92, 0.915, 0.90)
FIRE = (0.72, 0.10, 0.09)
PORTAL = (0.17, 0.18, 0.19)
CAR_COLS = ((0.85, 0.85, 0.84), (0.12, 0.12, 0.13), (0.55, 0.56, 0.58), (0.62, 0.10, 0.09), (0.15, 0.24, 0.45),
            (0.80, 0.80, 0.78), (0.35, 0.36, 0.37))


def _panels(c: Canvas, s, z0, z1, pw, ph, tone=0.03):
    """Composite cladding: a grid of pw x ph panels with fine dark joints, each panel a hair lighter or darker."""
    nx = round(c.w_m / pw)
    nz = max(1, round((z1 - z0) / ph))
    for i in range(nx):
        for j in range(nz):
            t = 1.0 + tone * (noise.h01(s, "pn", i % 3, j % 2) - 0.5)
            c.rect(i * pw, z0 + j * ph, (i + 1) * pw, z0 + (j + 1) * ph, mul=t)
    for i in range(nx + 1):
        c.rect(i * pw - 0.012, z0, i * pw + 0.012, z1, mul=0.78, height=-0.01)
    for j in range(nz + 1):
        z = z0 + j * (z1 - z0) / nz
        c.rect(0, z - 0.012, c.w_m, z + 0.012, mul=0.80, height=-0.01)


def _coping(c: Canvas, z, h=0.35):
    c.rect(0, z, c.w_m, z + h, color=P.scale(P.ALU, 1.08), height=0.06, rough=0.4)
    c.rect(0, z - 0.04, c.w_m, z, mul=0.6)


# ---------------------------------------------------------------------------------------------------- walls

@band
def ml_wall_lo(c: Canvas, b, var):
    """The blank ground storey: precast panels (3 m joints), a plinth; per bay a steel service door with its lamp, a
    vent louvre high up, a red fire cabinet; a dark reveal under the next storey; dirt and streaks."""
    s = _seed(c, "wl")
    S.wall(c, s, joint=3.0, base=PANEL, plinth=0.6)
    w = c.w_m / b.bays
    for k in range(b.bays):
        x0 = k * w
        S.door(c, x0 + 4.5, 1.6, 2.4, P.scale(P.GALV, 0.9), s + k, lamp=var(k, "lamp") < 0.6)
        P.louvred(c, x0 + 8.0, 3.6, x0 + 9.6, 4.5, P.scale(P.GALV, 0.85), s + 10 + k, height=0.04)
        c.rect(x0 + 10.6, 1.0, x0 + 11.3, 1.9, color=FIRE, height=0.08, rough=0.45)
        c.rect(x0 + 10.6, 1.0, x0 + 11.3, 1.04, mul=0.6)
        c.rect(x0 + 10.7, 1.45, x0 + 11.2, 1.8, color=(0.75, 0.80, 0.82), height=0.06, rough=0.1)
    c.rect(0, 5.55, c.w_m, 5.75, color=P.scale(P.STEEL_DARK, 1.3), height=-0.05)
    S.weather(c, s + 3, 5.5, 1.0)
    K.patches(c, 0.5, c.w_m - 0.5, 0.6, 2.6, s + 5, n=3, keep=0.5)


@band
def ml_wall_hi(c: Canvas, b, var):
    """The blank upper volume: 4 x 2 m composite panels, a recessed reveal 1.2 m up, a metal coping, rain streaks."""
    s = _seed(c, "wh")
    P.plaster(c, s, base=PANEL, mottle=0.03, streak=0.04, grime_bottom=0.0, relief=0.001)
    _panels(c, s, 0.0, c.h_m - 0.35, 4.0, 1.9)
    c.rect(0, 1.15, c.w_m, 1.4, color=P.scale(P.STEEL_DARK, 1.5), height=-0.06)
    _coping(c, c.h_m - 0.35)
    P.streaks(c, 0, c.w_m, c.h_m - 0.4, 3.5, 0.10, s + 1)
    K.dirt(c, 0, 0, c.w_m, 1.2, 0.06, s + 2, size=1.0, fade_up=1.2)


# ---------------------------------------------------------------------------------------------------- atrium

@band
def ml_mall_atrium(c: Canvas, b, var):
    """A glazed entrance atrium: solid piers either side, a curtain wall over two lit mall levels (slab edges at 5
    and 10 m, escalator glow), sliding doors in a dark steel portal, a solid fascia panel on top for the name."""
    s = _seed(c, "at")
    w, h = c.w_m, c.h_m
    c.rect(0, 0, w, h, color=PANEL, height=0.0, rough=0.6)
    _panels(c, s, 0.0, h, 2.0, 2.0, tone=0.02)
    gx0, gx1, gz1 = 1.2, w - 1.2, h - 3.2
    S.glazing(c, gx0, 0.25, gx1, gz1, s + 1, mull_w=2.15, mull_h=2.5, lit=0.75)
    for z in (5.0, 10.0):                                       # the slab edges behind the glass
        c.rect(gx0, z - 0.35, gx1, z + 0.05, mul=0.45, height=-0.12)
        c.rect(gx0, z + 0.05, gx1, z + 0.12, color=(0.95, 0.93, 0.85), opacity=0.5)
    reg = c.region(gx0 + 2.0, 0.6, gx1 - 2.0, 9.5)              # a warm glow of the lit levels
    if reg is not None:
        g = np.exp(-((reg.Z - 5.5) / 3.0) ** 2) * 0.12
        c.apply(reg, g.astype(F) * reg.cov, color=(1.0, 0.92, 0.70))
    cx = w / 2
    c.rect(cx - 4.4, 0, cx + 4.4, 4.6, color=PORTAL, height=0.25, rough=0.5)        # the steel portal
    c.rect(cx + 4.4, 0, cx + 4.55, 4.6, mul=0.6)
    S.sliding_doors(c, cx, 7.2, 3.2, s + 2)
    c.rect(cx - 4.4, 3.6, cx + 4.4, 4.6, color=PORTAL, height=0.25, rough=0.5)
    for x in (cx - 3.5, cx - 1.2, cx + 1.2, cx + 3.5):                               # lamps in the portal soffit
        c.rect(x - 0.25, 3.55, x + 0.25, 3.62, color=(1.0, 0.96, 0.82))
    c.rect(0, gz1, w, gz1 + 0.12, mul=0.55, height=-0.04)
    c.rect(0, gz1 + 0.12, w, h - 0.3, color=P.scale(PANEL, 0.98), height=0.05, rough=0.5)   # the fascia panel
    _coping(c, h - 0.3, 0.3)
    for x in (0.0, w - 1.2):
        c.rect(x, 0, x + 1.2, gz1, color=P.scale(PANEL, 0.96), height=0.1, rough=0.6)
        c.rect(x + 1.15, 0, x + 1.2, gz1, mul=0.7)
    P.streaks(c, 0, w, h - 0.3, 2.5, 0.06, s + 3)
    K.dirt(c, 0, 0, w, 1.0, 0.08, s + 4, size=0.6, fade_up=1.0)


@band
def ml_mall_shops(c: Canvas, b, var):
    """Street-level shopfronts: per bay a lit shop window in an aluminium frame (a door in alternate bays' layout
    kept identical), a blank coloured sign board, plain wall above."""
    s = _seed(c, "sh")
    P.plaster(c, s, base=PANEL, mottle=0.04, streak=0.05, grime_bottom=0.10, relief=0.001)
    w = c.w_m / b.bays
    for k in range(b.bays):
        x0, x1 = k * w + 0.35, (k + 1) * w - 0.35
        P.shopfront(c, x0, 0.3, x1, 3.7, s + k, frame_col=P.ALU, door=True, mullions=2, lit=0.75)
        col = P.SIGNS[int(var(k, "sign") * len(P.SIGNS)) % len(P.SIGNS)]
        c.rect(x0, 4.0, x1, 4.9, color=col, height=0.12, rough=0.45)
        c.rect(x0, 4.0, x1, 4.05, mul=0.6)
        c.rect(k * w, 0, k * w + 0.35, 6.0, color=P.scale(PANEL, 0.95), height=0.08)
    c.rect(0, 0, c.w_m, 0.3, color=P.scale(P.PLINTH, 1.05), height=0.02, rough=0.85)
    P.shade_band(c, 0, c.w_m, 4.0, 0.6, 0.3)
    _coping(c, 5.7, 0.3)
    K.dirt(c, 0, 0, c.w_m, 1.6, 0.10, s + 2, size=0.5, fade_up=1.6)


# ---------------------------------------------------------------------------------------------------- parking

@band
def ml_parking(c: Canvas, b, var):
    """An open car-park deck: a concrete spandrel with a painted top rail, the dark deck with car roofs over the
    spandrel and ceiling lamps, a column at each bay, the slab edge over it."""
    s = _seed(c, "pk")
    w = c.w_m / b.bays
    c.rect(0, 0, c.w_m, c.h_m, color=P.CONCRETE, height=0.0, rough=0.9)
    c.rect(0, 1.1, c.w_m, 2.6, color=(0.20, 0.20, 0.20), height=-1.2, rough=0.9)        # the open deck
    c.rect(0, 2.0, c.w_m, 2.6, color=(0.10, 0.10, 0.10), opacity=0.7)                  # the ceiling in shade
    for k in range(b.bays):
        x0 = k * w
        for i in range(3):                                                              # car roofs, end on
            cx = x0 + 1.6 + i * 2.5
            if var(k, "car", i) < 0.25:
                continue
            col = CAR_COLS[int(var(k, "col", i) * len(CAR_COLS)) % len(CAR_COLS)]
            top = 1.55 + 0.1 * var(k, "h", i)
            c.shape(lambda X, Z, cx=cx, top=top: np.maximum(np.abs(X - cx) - 0.85, Z - top) + 0.0,
                    cx - 0.9, 1.1, cx + 0.9, top, color=col, rough=0.3)
            c.rect(cx - 0.65, top - 0.38, cx + 0.65, top - 0.08, color=(0.10, 0.11, 0.12), rough=0.1)   # rear glass
        for x in (x0 + 2.0, x0 + 6.0):                                                  # ceiling lamps
            c.rect(x - 0.5, 2.48, x + 0.5, 2.55, color=(0.95, 0.95, 0.88))
        c.rect(x0, 0, x0 + 0.45, c.h_m, color=P.scale(P.CONCRETE, 1.04), height=0.08, rough=0.9)   # the column
        c.rect(x0 + 0.42, 1.1, x0 + 0.48, 2.6, mul=0.5)
    c.rect(0, 0, c.w_m, 1.1, color=P.scale(P.CONCRETE, 1.06), height=0.1, rough=0.9)          # the spandrel
    c.rect(0, 1.0, c.w_m, 1.1, color=(0.92, 0.80, 0.25), height=0.12, rough=0.5)              # its painted rail
    c.rect(0, 2.6, c.w_m, c.h_m, color=P.scale(P.CONCRETE, 1.02), height=0.08, rough=0.9)     # the slab edge
    c.rect(0, 2.6, c.w_m, 2.66, mul=0.6)
    P.streaks(c, 0, c.w_m, 1.0, 0.9, 0.12, s + 1)
    P.streaks(c, 0, c.w_m, c.h_m, 0.4, 0.10, s + 2)


# ---------------------------------------------------------------------------------------------------- anchor

@band
def ml_anchor(c: Canvas, b, var):
    """An anchor store's block: ribbed metal cladding laid horizontally, a framed blank sign board (the store's own
    name is not drawn), a glazed door under a flat canopy, a coping."""
    s = _seed(c, "an")
    w, h = c.w_m, c.h_m
    P.plaster(c, s, base=PANEL, mottle=0.03, streak=0.04, grime_bottom=0.08, relief=0.001)
    for j in range(int(h / 0.3)):
        z = j * 0.3
        c.rect(0, z - 0.01, w, z + 0.01, mul=0.84, height=-0.008)
    c.rect(0, 0, w, 0.6, color=P.scale(P.PLINTH, 1.05), height=0.02, rough=0.85)
    cx = w / 2
    c.rect(cx - 6.5, 5.4, cx + 6.5, 7.7, color=P.scale(PANEL, 1.04), height=0.18, rough=0.45)   # the board
    P.frame(c, cx - 6.5, 5.4, cx + 6.5, 7.7, 0.12, P.scale(P.ALU, 0.9), 0.2)
    P.shade_band(c, cx - 6.5, cx + 6.5, 5.4, 0.8, 0.25)
    S.glazing(c, cx - 3.5, 0.3, cx + 3.5, 3.4, s + 1, mull_w=1.75, mull_h=1.6, lit=0.7)
    S.sliding_doors(c, cx, 3.0, 2.6, s + 2)
    S.canopy(c, cx - 4.2, cx + 4.2, 3.5, 0.35, P.scale(P.ALU, 0.8), 0.3)
    _coping(c, h - 0.35)
    S.weather(c, s + 3, h - 0.4, 0.9)


# ---------------------------------------------------------------------------------------------------- Egana, Apumanque

@band
def ml_green_wall(c: Canvas, b, var):
    """A living green wall: 2 x 2 m planted modules in a dark steel grid, mixed greens with drier yellow patches,
    drip lines along every module row, a concrete planter at the foot."""
    s = _seed(c, "gw")
    w, h = c.w_m, c.h_m
    c.rect(0, 0, w, h, color=P.STEEL_DARK, height=0.0, rough=0.8)
    reg = c.region(0, 0.8, w, h)
    if reg is not None:
        n1 = noise.at(reg.X, reg.Z, 0.25, 0.22, s + 1, w / b.bays)
        n2 = noise.at(reg.X, reg.Z, 1.5, 1.4, s + 2, w / b.bays)
        g = np.stack([0.10 + 0.14 * n1 + 0.22 * (n2 > 0.72) * n2,
                      0.25 + 0.22 * n1 + 0.10 * (n2 > 0.72),
                      0.07 + 0.08 * n1], -1).astype(F)
        c.apply(reg, reg.cov, color=g, height=0.15 + 0.1 * n1, rough=0.95)
    for i in range(round(w / 2.0)):                     # mullions off the band's edges, so it tiles
        c.rect(i * 2.0 + 0.96, 0.8, i * 2.0 + 1.04, h, color=P.STEEL_DARK, height=0.02)
    for j in range(int((h - 0.8) / 2.0) + 1):
        z = 0.8 + j * 2.0
        c.rect(0, z - 0.04, w, z + 0.04, color=P.STEEL_DARK, height=0.02)
        c.rect(0, z + 0.1, w, z + 0.13, color=(0.08, 0.08, 0.08), height=0.2)
    c.rect(0, 0, w, 0.8, color=P.CONCRETE, height=0.25, rough=0.9)
    c.rect(0, 0.76, w, 0.8, mul=0.7)
    K.dirt(c, 0, 0, w, 0.8, 0.12, s + 3, size=0.4, fade_up=0.8)


@band
def ml_brick(c: Canvas, b, var):
    """Apumanque's brown brick: brick courses, a concrete band at 4 m, a dark recessed window strip with mullions
    under a concrete coping."""
    s = _seed(c, "br")
    w, h = c.w_m, c.h_m
    P.brickwork(c, 0, 0, w, h, s)
    c.rect(0, 0, w, h, mul=(0.62 / 0.935, 0.42 / 0.925, 0.32 / 0.905))
    c.rect(0, 3.8, w, 4.25, color=P.CONCRETE, height=0.08, rough=0.85)
    c.rect(0, 3.8, w, 3.84, mul=0.6)
    c.rect(0, 5.6, w, 6.9, color=P.GLASS_IN, height=-0.2, rough=0.1)
    c.rect(0, 5.6, w, 6.9, color=P.SKY_LOW, opacity=0.35, rough=0.1)
    for i in range(round(w / 1.5) + 1):
        c.rect(i * 1.5 - 0.04, 5.6, i * 1.5 + 0.04, 6.9, color=P.ALU_BRONZE, height=-0.1)
    c.rect(0, 6.9, w, h, color=P.CONCRETE, height=0.08, rough=0.85)
    c.rect(0, 6.86, w, 6.9, mul=0.6)
    P.streaks(c, 0, w, 5.6, 1.6, 0.10, s + 1)
    K.dirt(c, 0, 0, w, 1.4, 0.10, s + 2, size=0.5, fade_up=1.4)
