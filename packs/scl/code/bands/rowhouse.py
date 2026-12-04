"""Early 1900s continuous-facade houses (bne_urbiq_scl_facade_old): the modest terrace of Barrio Republica, Brasil,
Bellavista and Dieciocho, tuned to street photos (MAIN/out/tex_old/observations.md, rowhouse_1900).

The photos show two storeys of plain painted render (white, cream, ochre, oxblood, turquoise, green), a moulded
string course between them, windows about 1.1 x 2.4 m every 3 m with a plain or hooded surround, on the upper
floor French windows with a small iron balconet, timber doors with a barred transom, grilles on the ground floor
windows, painted-over graffiti and dirt up to 2.5 m, cables. The helpers here are shared with old_rowhouse.py."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import old_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F

UP_SILL, UP_HEAD, UP_W = 0.35, 2.85, 1.10       # the upper-floor window, shared by every terrace upper variant


def wall(c: Canvas, grime=0.0, mottle=0.04):
    P.plaster(c, _seed(c, "wall"), mottle=mottle, streak=0.05, grime_bottom=grime, relief=0.0015)


def ground_wear(c: Canvas, amount=1.0):
    """On the wall before the openings: painted-over patches and render fallen off, low down."""
    for k, x, w in bays(c, 4):
        K.patches(c, x + 0.15, x + w - 0.15, 0.7, 2.5, _seed(c, "gpatch", k), n=3)
    K.peeling(c, 0, 0.6, c.w_m, 2.3, _seed(c, "gpeel"), amount=0.08 * amount, under=K.BRICK_OLD, size=0.5)


def ground_weather(c: Canvas, amount=1.0):
    K.dirt(c, 0, 0, c.w_m, 2.2, 0.12 * amount, _seed(c, "gdirt"), size=0.4, fade_up=2.2)
    K.cable(c, 3.45, 0.10, _seed(c, "gcable"))


def upper_wear(c: Canvas):
    K.peeling(c, 0, 0.2, c.w_m, c.h_m, _seed(c, "upeel"), amount=0.05, under=K.BRICK_OLD, size=0.5)


def upper_weather(c: Canvas):
    K.dirt(c, 0, 0, c.w_m, c.h_m, 0.06, _seed(c, "udirt"), size=1.0)


def plinth(c: Canvas, h=0.60):
    P.flat(c, 0, 0, c.w_m, h, P.scale(P.WALL, 0.70), _seed(c, "plinth"), var=0.05, height=0.04)
    c.rect(0, h, c.w_m, h + 0.04, mul=1.07, height=0.05)


def sash(c: Canvas, x0, z0, x1, z1, s, frame_col, depth=0.24):
    """A sash or casement window of the period: two leaves, a transom, glass, its frame."""
    P.reveal(c, x0, z0, x1, z1, depth, 0.06)
    gx0, gx1, gz0, gz1 = x0 + 0.06, x1 - 0.04, z0, z1 - 0.04
    P.glass(c, gx0, gz0, gx1, gz1, s, depth=-depth)
    P.frame(c, gx0, gz0, gx1, gz1, 0.07, frame_col, -depth + 0.04)
    xm = (gx0 + gx1) / 2
    c.rect(xm - 0.03, gz0, xm + 0.03, gz1, color=frame_col, height=-depth + 0.04)
    zt = gz1 - 0.48
    c.rect(gx0, zt - 0.035, gx1, zt + 0.035, color=frame_col, height=-depth + 0.04)


def persiana(c: Canvas, x0, z0, x1, z1, s, down, color=(0.62, 0.48, 0.32)):
    """A wooden roll-down blind (persiana) on the outside, down to `down` of the opening."""
    zb = z1 - (z1 - z0) * down
    P.roller_shutter(c, x0, zb, x1, z1, down=1.0, color=color, seed=s, slat=0.045, box=0.0, depth=0.01)


def upper_window(c: Canvas, x, w, var, k, kind="balconet"):
    """The terrace's upper window (same place in every variant): surround and hood; then a balconet, a blind,
    shutters or a glazed-in front by `kind` and hash."""
    cx = x + w / 2
    x0, x1 = cx - UP_W / 2, cx + UP_W / 2
    z0, z1 = UP_SILL, UP_HEAD
    s = _seed(c, "r19", k)
    P.surround(c, x0, z0, x1, z1, 0.13, 0.04)
    zt = P.hood(c, x0 - 0.22, x1 + 0.22, z1 + 0.13, 0.16, 0.10)
    c.rect(cx - 0.18, zt, cx + 0.18, zt + 0.12, color=P.scale(P.WALL, 0.97), height=0.06)
    frame_col = P.pick((K.SASH_WHITE, P.WOOD_DARK, K.SASH_WHITE, P.WOOD_GREEN, P.WOOD_MID), c.seed, var(k, "frame"))
    state = var(k, "state")
    if kind == "shutters" and state < 0.55:     # exterior louvred shutters closed (Brasil, Republica)
        wood = P.pick(K.WOODS, c.seed, var(k, "wood"))
        K.closed_leaves(c, x0, z0, x1, z1, s, wood, depth=0.24, louvre=True)
    else:
        sash(c, x0, z0, x1, z1, s, frame_col)
        if kind == "shutters" or state > 0.78:  # a persiana part way down
            persiana(c, x0 + 0.06, z0, x1 - 0.04, z1 - 0.04, s, 0.3 + 0.6 * var(k, "pd"))
    if kind == "balconet":
        bx0, bx1 = x0 - 0.12, x1 + 0.12
        c.rect(bx0, 0.20, bx1, 0.30, color=P.scale(P.WALL, 0.97), height=0.22)
        c.rect(bx0, 0.20, bx1, 0.23, mul=0.75)
        P.railing(c, bx0 + 0.02, bx1 - 0.02, 0.30, 1.15, 0.10, 0.015, 0.03, height=0.25, style="bulge")
        P.streaks(c, bx0, bx1, 0.20, 0.25, 0.12, s)
    else:
        P.sill_ledge(c, x0 - 0.12, x1 + 0.12, z0, proj=0.06, seed=s, stain=0.16)
        if kind == "shutters":
            P.railing(c, x0 + 0.03, x1 - 0.03, z0 + 0.02, z0 + 0.85, 0.11, 0.014, 0.03, height=0.03)
    if var(k, "ac") > 0.82:
        P.ac_unit(c, x1 + 0.25, 0.9 + 0.8 * var(k, "acz"), s, w=0.62, h=0.46)


@band
def rowhouse_1900(c: Canvas, b, var):
    wall(c)
    upper_wear(c)
    P.string_course(c, 0.0, 0.20, 0.06)
    for k, x, w in bays(c, b.bays):
        upper_window(c, x, w, var, k, "balconet")
    upper_weather(c)


def ground_door(c: Canvas, x, w, var, k, dw=1.2, dz1=2.75):
    """A timber door with a barred transom light, a hood over it, a step."""
    cx = x + w / 2
    x0, x1 = cx - dw / 2, cx + dw / 2
    s = _seed(c, "rg", k)
    P.surround(c, x0, 0.12, x1, dz1 + 0.6, 0.14, 0.05)
    P.hood(c, x0 - 0.22, x1 + 0.22, dz1 + 0.74, 0.18, 0.12)
    wood = P.pick(K.WOODS, c.seed, var(k, "wood"))
    P.panelled_door(c, x0, 0.12, x1, dz1, s, wood, leaves=1 if var(k, "lv") < 0.5 else 2,
                    rows=(0.3, 0.4, 0.3), depth=0.25, stile=0.12, glazed_top=var(k, "gl") > 0.5)
    P.reveal(c, x0, dz1, x1, dz1 + 0.6, 0.25, 0.06)
    c.rect(x0 + 0.06, dz1, x1 - 0.04, dz1 + 0.08, color=wood, height=-0.2)
    P.glass(c, x0 + 0.1, dz1 + 0.1, x1 - 0.08, dz1 + 0.55, s, depth=-0.26, interior="dark")
    P.grille(c, x0 + 0.08, dz1 + 0.08, x1 - 0.06, dz1 + 0.57, "plain", 0.1, 0.014, height=-0.2)
    c.rect(x0 - 0.05, 0, x1 + 0.05, 0.12, color=P.STONE_LIGHT, height=0.04)


def ground_window(c: Canvas, x, w, var, k, ww=1.1, z0=0.95, z1=3.15):
    cx = x + w / 2
    x0, x1 = cx - ww / 2, cx + ww / 2
    s = _seed(c, "rgw", k)
    P.surround(c, x0, z0, x1, z1, 0.13, 0.04)
    P.hood(c, x0 - 0.2, x1 + 0.2, z1 + 0.13, 0.16, 0.10)
    if var(k, "closed") < 0.25:
        K.closed_leaves(c, x0, z0, x1, z1, s, P.pick(K.WOODS, c.seed, var(k, "wood")), depth=0.26)
    else:
        P.window(c, x0, z0, x1, z1, s, depth=0.26, jamb=0.06, ft=0.07, frame_col=K.SASH_WHITE, nx=1, nz=1,
                 bar_t=0.03, sill_proj=0.06)
    style = "colonial" if var(k, "gs") < 0.5 else "plain"
    P.grille(c, x0 + 0.02, z0 + 0.02, x1 - 0.02, z1 - 0.02, style, 0.12, 0.018, height=0.03, seed=s)


def ground_wall(c: Canvas):
    wall(c, grime=0.12)
    plinth(c)
    P.rustication(c, 0, 0.64, c.w_m, 3.8, course=0.45, groove=0.025, depth=0.02)
    P.string_course(c, 3.78, 0.22, 0.07)


@band(period=2)
def rowhouse_ground(c: Canvas, b, var):
    ground_wall(c)
    ground_wear(c)
    for k, x, w in bays(c, b.bays):
        if k % 2 == 0:
            ground_door(c, x, w, var, k)
        else:
            ground_window(c, x, w, var, k)
    ground_weather(c)
