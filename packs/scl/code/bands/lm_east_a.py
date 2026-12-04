"""Bands of the Costanera Center podium and the Escuela Militar (bne_urbiq_scl_lm_east_a), from the references in
data/reference/landmarks/{costanera_mall,escuela_militar} (observations: MAIN/out/lm_east/observations_*.md).

The podium: light grey aluminium / stone cladding in 1.5 m panels, a shop and entrance glazing level under a dark
canopy, recessed dark glass ribbons higher up. The Escuela Militar (1943-58, Juan Martinez): sand-coloured concrete
with an exposed-aggregate plinth, steel windows with red-brown frames in a grid of small panes, the colossal
square piers of the Hall de Honor's front with tall glazed screens between them, an attic frieze over it with a row
of small square windows, terracotta coping. Walls near-white: the landmark's tint gives the sand colour."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas

PANEL = (0.93, 0.93, 0.92)          # the podium's cladding (tinted light grey by the landmark)
JOINT = (0.30, 0.31, 0.32)
DARK_GLASS = (0.16, 0.19, 0.22)
EM_FRAME = (0.36, 0.17, 0.13)      # the Escuela's steel window frames: red-brown
COPING = (0.70, 0.42, 0.33)        # terracotta coping (times the sand tint)


def _panels(c: Canvas, x0, z0, x1, z1, seed, pw=1.5, ph=1.5):
    def f(X, Z):
        i = np.floor(X / pw).astype(np.int64) % 4096
        j = np.floor(Z / ph).astype(np.int64) % 4096
        tone = 0.95 + 0.06 * noise.hash01(i, j, seed)
        n = noise.fbm_at(X, Z, 1.5, 2.5, seed + 1, 3, c.w_m)
        return np.asarray(PANEL, np.float32) * (tone * (1 + 0.025 * n))[..., None]
    c.rect(x0, z0, x1, z1, color=f, height=0.0, rough=0.45)
    x = (int(x0 // pw) + 1) * pw
    while x < x1 - 1e-6:
        c.rect(x - 0.012, z0, x + 0.012, z1, color=JOINT, height=-0.02)
        x += pw
    z = (int(z0 // ph) + 1) * ph
    while z < z1 - 1e-6:
        c.rect(x0, z - 0.012, x1, z + 0.012, color=JOINT, height=-0.02)
        z += ph


def _ribbon(c: Canvas, x0, z0, x1, z1, seed, unit=1.5):
    """Recessed dark glass with silver mullions."""
    c.rect(x0, z0, x1, z1, color=lambda X, Z: np.asarray(DARK_GLASS, np.float32) *
           (1.0 + 0.9 * ((Z - z0) / (z1 - z0)) ** 1.5 + 0.08 * noise.fbm_at(X, Z, 2.0, 1.0, seed, 2, c.w_m))[..., None],
           height=-0.2, rough=0.08)
    x = x0
    while x <= x1 + 1e-6:
        c.rect(x - 0.03, z0, x + 0.03, z1, color=P.ALU, height=-0.15, rough=0.35)
        x += unit
    P.shade_band(c, x0, x1, z1, 0.5, 0.45)


@band
def mall_ground(c: Canvas, b, var):
    _panels(c, 0, 0, c.w_m, c.h_m, _seed(c, "p"))
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "mg", k)
        x0, x1 = x + 0.75, x + w - 0.75
        # shop / entrance glazing under the canopy (the street level is glazed all round in the references)
        P.shopfront(c, x0, 0.0, x1, 4.6, s, frame_col=P.STEEL_DARK, door=var(k, "door") > 0.4, mullions=3,
                    lit=0.6)
        c.rect(x0, 4.6, x1, 5.3, color=(0.22, 0.23, 0.24), height=0.3, rough=0.5)        # the canopy fascia
        P.shade_band(c, x0, x1, 4.6, 1.2, 0.4)
        if var(k, "sign") > 0.45:        # a blank sign panel over it
            col = P.pick(P.SIGNS, c.seed, var(k, "sc"))
            c.rect(x0 + 0.8, 6.0, x1 - 0.8, 7.6, color=col, height=0.05, rough=0.4)
    c.rect(0, 0, c.w_m, 0.25, color=(0.45, 0.45, 0.44), height=0.02)


@band
def mall_upper(c: Canvas, b, var):
    _panels(c, 0, 0, c.w_m, c.h_m, _seed(c, "p"))
    for k, x, w in bays(c, b.bays):
        _ribbon(c, x, 3.0, x + w, 5.1, _seed(c, "r", k))
    P.streaks(c, 0, c.w_m, 3.0, 1.2, 0.05, _seed(c, "st"))


@band
def mall_blank(c: Canvas, b, var):
    _panels(c, 0, 0, c.w_m, c.h_m, _seed(c, "p"))
    for k, x, w in bays(c, b.bays):
        if var(k, "vent") > 0.6:          # a louvred plant-room vent
            P.louvred(c, x + 0.75, 2.0, x + 2.25, 5.0, (0.55, 0.56, 0.57), _seed(c, "v", k), slat=0.08)
    P.streaks(c, 0, c.w_m, c.h_m, 2.0, 0.05, _seed(c, "st"))


def _em_wall(c: Canvas, plinth=0.0):
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.05, relief=0.004, grime_bottom=0.06)
    c.full(mul=lambda X, Z: 1.0 + 0.05 * (noise.at(X, Z, 0.012, 0.012, c.seed + 7, c.w_m) - 0.5))   # the aggregate
    if plinth > 0:
        c.rect(0, 0, c.w_m, plinth, color=lambda X, Z: np.asarray((0.62, 0.61, 0.58), np.float32) *
               (0.85 + 0.3 * noise.at(X, Z, 0.02, 0.02, c.seed + 9, c.w_m))[..., None], height=0.04, rough=0.95)
        c.rect(0, plinth - 0.06, c.w_m, plinth, mul=1.08, height=0.06)


def _em_window(c: Canvas, x0, z0, x1, z1, seed, nx=2, nz=2):
    P.window(c, x0, z0, x1, z1, seed, depth=0.22, jamb=0.07, ft=0.06, frame_col=EM_FRAME, nx=nx, nz=nz,
             bar_t=0.04, interior=P.pick(("dark", "blind", "dark", "net"), seed, "i"), sill_proj=0.06)


@band
def em_ground(c: Canvas, b, var):
    _em_wall(c, plinth=0.8)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        _em_window(c, cx - 0.85, 1.4, cx + 0.85, 3.1, _seed(c, "eg", k))
    P.string_course(c, 4.25, 0.18, 0.05)


@band
def em_upper(c: Canvas, b, var):
    _em_wall(c)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        _em_window(c, cx - 0.8, 1.0, cx + 0.8, 2.6, _seed(c, "eu", k))


@band
def em_colonnade(c: Canvas, b, var):
    """The Hall de Honor's front: a colossal square pier at each bay edge, between them a recessed glazed screen of
    three storeys (red-brown steel frames, small panes, solid spandrels at the floors), doors at the foot."""
    _em_wall(c)
    w_all = c.w_m
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "ec", k)
        x0, x1 = x + 0.85, x + w - 0.85
        c.rect(x0, 0.0, x1, c.h_m - 0.6, mul=0.55, height=-1.2)            # the deep shade behind the piers
        floors = (0.0, 4.6, 9.0, c.h_m - 0.8)
        for i in range(3):
            z0, z1 = floors[i] + 0.55, floors[i + 1] - 0.15
            if i == 0 and var(k, "door") > 0.55:
                P.panelled_door(c, x0 + 1.2, 0.0, x1 - 1.2, 3.4, s, color=(0.30, 0.20, 0.13), leaves=2)
                z0 = 3.6
            P.glass(c, x0 + 0.15, z0, x1 - 0.15, z1, s + i, depth=-1.3, interior="dark", refl=0.8)
            P.bars(c, x0 + 0.15, z0, x1 - 0.15, z1, nx=4, nz=int((z1 - z0) // 0.55), t=0.045, color=EM_FRAME,
                   height=-1.25)
            P.frame(c, x0 + 0.1, z0 - 0.05, x1 - 0.1, z1 + 0.05, 0.08, EM_FRAME, -1.24)
            c.rect(x0, floors[i + 1] - 0.15, x1, floors[i + 1] + 0.55, mul=0.8, height=-1.2)   # spandrel
        P.shade_band(c, x0, x1, c.h_m - 0.6, 2.5, 0.35)
    for k, x, w in bays(c, b.bays):                                         # the piers, proud and lit on one side
        c.rect(x - 0.85, 0, x + 0.85, c.h_m, mul=1.02, height=0.2)
        c.rect(x - 0.85, 0, x - 0.7, c.h_m, mul=1.12)
        c.rect(x + 0.62, 0, x + 0.85, c.h_m, mul=0.72)
    P.streaks(c, 0, w_all, c.h_m, 3.0, 0.06, _seed(c, "st"))


@band
def em_attic(c: Canvas, b, var):
    """The attic over the piers: a plain frieze with a shadow line under a slim cornice, a row of small square
    windows above it, the terracotta coping."""
    _em_wall(c)
    w_all = c.w_m
    P.moulding(c, 0.0, [(0.12, 0.0, 0.08, 0.75, 0.9), (0.18, 0.08, 0.08, 1.04, 1.04)])
    for k, x, w in bays(c, b.bays):           # (a relief band where the inscription runs: no letters)
        c.rect(x + 0.4, 1.35, x + w - 0.4, 1.95, mul=0.94, height=-0.01)
    P.moulding(c, 3.0, [(0.06, 0.0, 0.1, 0.8, 0.9), (0.14, 0.1, 0.1, 1.05, 1.05)])
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        _em_window(c, cx - 0.45, 3.6, cx + 0.45, 4.5, _seed(c, "ea", k), nx=1, nz=1)
    c.rect(0, c.h_m - 0.45, w_all, c.h_m, color=COPING, height=0.1, rough=0.8)
    P.shade_band(c, 0, w_all, c.h_m - 0.45, 0.5, 0.3)
    P.streaks(c, 0, w_all, c.h_m - 0.45, 1.5, 0.08, _seed(c, "st"))


@band
def em_top(c: Canvas, b, var):
    """A wing's top storey: windows, then a short parapet with the terracotta coping."""
    _em_wall(c)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        _em_window(c, cx - 0.8, 1.0, cx + 0.8, 2.6, _seed(c, "et", k))
    c.rect(0, c.h_m - 0.35, c.w_m, c.h_m, color=COPING, height=0.08, rough=0.8)
    P.streaks(c, 0, c.w_m, c.h_m - 0.35, 1.0, 0.07, _seed(c, "st"))
