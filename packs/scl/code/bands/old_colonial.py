"""More colonial_row ground floors (bne_urbiq_scl_old_a): the adobe house with a gate or a corner shop, and the later
'casa de fachada continua' (1890-1930) with pilasters, eared window surrounds, sill balusters and a parapet.

Measured from the photos (MAIN/out/tex_old/observations.md): one storey 4.5-5 m; openings every 3 m; windows
about 1.15-1.25 x 2.3-2.5 m with the sill near 1 m; zaguan doors 1.6-1.8 x 3.2 m; a garage gate 2.4-2.8 m wide
cut into many fronts; a corner almacen with a roller shutter and a painted sign above it."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import colonial as C
from urbiq.textures.bands import old_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F, sd_arch

# fascia zones (metres from the band's bottom), reported for the sign agent
ALMACEN_FASCIA = (2.95, 3.70)
CONT_FASCIA = (2.85, 3.55)


def gate(c: Canvas, x, w, var, k, gw=2.60, gh=3.05):
    """A garage gate (porton) cut into the front: ribbed steel sheet or vertical boards, a lintel over it."""
    cx = x + w / 2
    x0, x1 = cx - gw / 2, cx + gw / 2
    s = _seed(c, "gate", k)
    c.rect(x0 - 0.12, 0, x1 + 0.12, C.ZOC + 0.04, color=P.scale(P.WALL, 0.94), height=0.02)
    P.frame(c, x0 - 0.12, 0, x1 + 0.12, gh + 0.18, 0.12, P.scale(P.WALL, 0.98), 0.03, sides="lrt")
    P.reveal(c, x0, 0, x1, gh, 0.20, 0.06)
    kind = var(k, "gk")
    if kind < 0.45:
        col = P.pick(((0.25, 0.27, 0.30), (0.55, 0.15, 0.12), (0.18, 0.30, 0.22), (0.62, 0.62, 0.60),
                      (0.20, 0.30, 0.48)), c.seed, var(k, "gc"))
        P.metal_gate(c, x0 + 0.06, 0.02, x1 - 0.03, gh - 0.05, col, s, rib=0.14, height=-0.16)
        c.rect((x0 + x1) / 2 - 0.006, 0.02, (x0 + x1) / 2 + 0.006, gh - 0.05, mul=0.4)
    elif kind < 0.80:
        wood = P.pick(K.WOODS, c.seed, var(k, "gw"))
        c.rect(x0 + 0.06, 0.02, x1 - 0.03, gh - 0.05, color=P.wood(c, wood, s), height=-0.16, rough=0.7)
        n = int((x1 - x0) / 0.14)
        for i in range(1, n):
            bx = x0 + 0.06 + (x1 - x0 - 0.09) * i / n
            c.rect(bx - 0.006, 0.02, bx + 0.006, gh - 0.05, mul=0.55, height=-0.17)
        for zz in (0.5, gh - 0.6):
            c.rect(x0 + 0.06, zz, x1 - 0.03, zz + 0.12, color=P.wood(c, P.scale(wood, 0.92), s + 1), height=-0.14)
        c.rect((x0 + x1) / 2 - 0.008, 0.02, (x0 + x1) / 2 + 0.008, gh - 0.05, mul=0.35)
    else:
        P.roller_shutter(c, x0 + 0.06, 0.02, x1 - 0.03, gh - 0.05, down=1.0,
                         color=P.pick(K.SHUTTER_COLS, c.seed, var(k, "rc")), seed=s, box=0.0)
    K.dirt(c, x0, 0, x1, 1.0, 0.18, s + 3, size=0.4, fade_up=1.0)


def almacen(c: Canvas, x, w, var, k, sw=2.40, sh=2.75):
    """The corner store: a wide opening with a roller shutter (or glass and a grille), a painted sign over it."""
    cx = x + w / 2
    x0, x1 = cx - sw / 2, cx + sw / 2
    s = _seed(c, "alm", k)
    c.rect(x0 - 0.1, 0, x1 + 0.1, C.ZOC + 0.04, color=P.scale(P.WALL, 0.93), height=0.02)
    P.reveal(c, x0, 0, x1, sh, 0.30, 0.07)
    if var(k, "open") < 0.6:
        P.roller_shutter(c, x0 + 0.07, 0.02, x1 - 0.04, sh - 0.02, down=1.0 if var(k, "dn") < 0.6 else 0.7,
                         color=P.pick(K.SHUTTER_COLS, c.seed, var(k, "rc")), seed=s, box=0.0,
                         behind=P.shop_interior(c, x0, 0, x1, sh, s, 0.5))
    else:
        P.shopfront(c, x0 + 0.07, 0.02, x1 - 0.04, sh - 0.02, s, frame_col=P.STEEL_DARK, door=True, mullions=1)
        P.grille(c, x0 + 0.05, 0.9, x1 - 0.02, sh - 0.05, "plain", 0.12, 0.018, height=-0.1)
    za, zb = ALMACEN_FASCIA
    K.fascia(c, x0 - 0.15, x1 + 0.15, za, zb, var, k, s + 9, painted=var(k, "paint") < 0.6)


@band(period=4)
def col_gate(c: Canvas, b, var):
    C.wall(c)
    C.wear(c, 1.2)
    for k, x, w in bays(c, b.bays):
        if k % 4 == 0:
            gate(c, x, w, var, k)
        elif k % 4 == 2:
            C.door(c, x, w, var, k)
        else:
            C.window(c, x, w, var, k)
    C.weather(c, 1.1)


@band(period=4)
def col_almacen(c: Canvas, b, var):
    C.wall(c)
    C.wear(c, 1.2)
    for k, x, w in bays(c, b.bays):
        if k % 4 == 0:
            almacen(c, x, w, var, k)
        elif k % 4 == 2:
            C.door(c, x, w, var, k)
        else:
            C.window(c, x, w, var, k)
    C.weather(c, 1.2)


# --- casa de fachada continua --------------------------------------------------------------------------------------
ENT = 3.62          # the entablature's bottom


def cont_wall(c: Canvas, b):
    """Render with a rusticated plinth, pilasters on the bay lines, an entablature (architrave, frieze, cornice)
    and the start of the parapet with a panel over each bay."""
    s = _seed(c, "cwall")
    P.plaster(c, s, mottle=0.05, streak=0.06, grime_bottom=0.08, relief=0.002)
    P.flat(c, 0, 0, c.w_m, 0.60, P.scale(P.WALL, 0.70), _seed(c, "plinth"), var=0.06, height=0.04)
    P.rustication(c, 0, 0, c.w_m, 0.60, course=0.30, groove=0.03, depth=0.02)
    c.rect(0, 0.60, c.w_m, 0.65, mul=1.07, height=0.05)
    for k, x, w in bays(c, b.bays):
        P.pilaster(c, x, 0.65, ENT, 0.40, 0.06, capital=0.26, base_h=0.18)
    z = P.moulding(c, ENT, [(0.04, 0.0, 0.05, 0.7, 0.9), (0.06, 0.05, 0.05, 1.0, 1.0)])
    c.rect(0, z, c.w_m, 3.92, mul=0.97, height=0.03)                                  # frieze
    for k, x, w in bays(c, b.bays):              # a small console over each pilaster
        c.rect(x - 0.12, z, x + 0.12, 3.92, color=P.scale(P.WALL, 0.98), height=0.16)
        c.rect(x + 0.08, z, x + 0.12, 3.92, mul=0.8)
    z = P.moulding(c, 3.92, [(0.04, 0.10, 0.18, 0.6, 0.8), (0.10, 0.22, 0.24, 0.97, 0.98),
                             (0.03, 0.24, 0.20, 1.06, 1.0)])
    P.streaks(c, 0, c.w_m, 3.92, 1.1, 0.12, s + 7)
    for k, x, w in bays(c, b.bays):              # parapet panels
        P.panel(c, x + 0.35, z + 0.08, x + w - 0.35, c.h_m + 0.2,
                lambda X, Z: np.asarray(P.WALL, F) * 0.95, raised=False, bevel=0.025, h=0.0)
        c.rect(x - 0.2, z, x + 0.2, c.h_m, color=P.scale(P.WALL, 0.99), height=0.06)
    K.dirt(c, 0, 3.3, c.w_m, c.h_m, 0.18, s + 9, size=0.5, fade_down=1.0)


def cont_wear(c: Canvas, amount=1.0):
    for k, x, w in bays(c, 4):
        K.patches(c, x + 0.25, x + w - 0.25, 0.7, 2.6, _seed(c, "cpatch", k), n=3)
    K.peeling(c, 0, 0.6, c.w_m, 2.4, _seed(c, "cpeel"), amount=0.12 * amount, under=K.BRICK_OLD, size=0.5)


def cont_weather(c: Canvas, amount=1.0):
    K.dirt(c, 0, 0, c.w_m, 2.0, 0.11 * amount, _seed(c, "cdirt"), size=0.5, fade_up=2.2)
    K.cable(c, 3.52, 0.08, _seed(c, "ccable"))


def cont_window(c: Canvas, x, w, var, k, ww=1.15, sill=1.22, head=3.15):
    cx = x + w / 2
    x0, x1 = cx - ww / 2, cx + ww / 2
    s = _seed(c, "cnw", k)
    K.eared_surround(c, x0, sill, x1, head, t=0.13, proj=0.05, ear=0.09, key=var(k, "key") < 0.7)
    K.baluster_panel(c, x0 - 0.05, x1 + 0.05, 0.72, sill - 0.08, proj=0.05)
    state = var(k, "st")
    wood = P.pick(K.WOODS, c.seed, var(k, "wood"))
    if state < 0.25:
        K.closed_leaves(c, x0, sill, x1, head, s, wood, depth=0.30, louvre=True)
    else:
        fc = P.pick((K.SASH_WHITE, wood, K.SASH_WHITE), c.seed, var(k, "fc"))
        K.casement(c, x0, sill, x1, head, s, fc, depth=0.30, panes_z=1, transom=0.5)
    if var(k, "gr") < 0.55:
        P.grille(c, x0 + 0.02, sill + 0.02, x1 - 0.02, head - 0.02, "plain", 0.12, 0.018, height=0.04, seed=s)
    P.sill_ledge(c, x0 - 0.18, x1 + 0.18, sill, proj=0.07, seed=s, stain=0.16)


def cont_door(c: Canvas, x, w, var, k, dw=1.45, head=3.20):
    cx = x + w / 2
    x0, x1 = cx - dw / 2, cx + dw / 2
    s = _seed(c, "cnd", k)
    wood = P.pick(K.WOODS, c.seed, var(k, "door"))
    c.rect(x0 - 0.18, 0, x1 + 0.18, 0.65, color=P.scale(P.WALL, 0.92), height=0.04)
    K.eared_surround(c, x0, 0.12, x1, head, t=0.15, proj=0.06, ear=0.10, key=True)
    zt = head - 0.50
    P.panelled_door(c, x0, 0.12, x1, zt, s, wood, leaves=2, rows=(0.25, 0.45, 0.30), depth=0.32, stile=0.11,
                    glazed_top=var(k, "gl") < 0.5)
    P.reveal(c, x0, zt, x1, head, 0.32, 0.07)
    c.rect(x0 + 0.07, zt, x1 - 0.04, zt + 0.08, color=wood, height=-0.26)
    P.glass(c, x0 + 0.1, zt + 0.1, x1 - 0.07, head - 0.06, s, depth=-0.34, interior="dark")
    P.grille(c, x0 + 0.07, zt + 0.08, x1 - 0.04, head - 0.04, "sun", 0.1, 0.016, height=-0.22, seed=s)
    for st in range(2):                          # two steps up to it
        c.rect(x0 - 0.12 + st * 0.04, st * 0.06, x1 + 0.12 - st * 0.04, 0.06 + st * 0.06, color=P.STONE_LIGHT,
               height=0.05 - st * 0.01)


def cont_shop(c: Canvas, x, w, var, k, sw=2.30, sh=2.75):
    cx = x + w / 2
    x0, x1 = cx - sw / 2, cx + sw / 2
    s = _seed(c, "cns", k)
    c.rect(x0 - 0.05, 0, x1 + 0.05, 0.65, mul=0.92)
    P.reveal(c, x0, 0, x1, sh, 0.28, 0.07)
    kind = var(k, "kind")
    if kind < 0.55:
        P.roller_shutter(c, x0 + 0.07, 0.02, x1 - 0.04, sh - 0.02, down=1.0 if var(k, "dn") < 0.7 else 0.6,
                         color=P.pick(K.SHUTTER_COLS, c.seed, var(k, "rc")), seed=s, box=0.0,
                         behind=P.shop_interior(c, x0, 0, x1, sh, s, 0.5))
    else:
        P.shopfront(c, x0 + 0.07, 0.02, x1 - 0.04, sh - 0.02, s,
                    frame_col=P.pick((P.STEEL_DARK, P.ALU_BRONZE, P.ALU), c.seed, var(k, "fr")), door=True,
                    mullions=1)
    za, zb = CONT_FASCIA
    K.fascia(c, x0 - 0.05, x1 + 0.05, za, zb, var, k, s + 9, painted=var(k, "paint") < 0.4)


@band
def col_cont_win(c: Canvas, b, var):
    cont_wall(c, b)
    cont_wear(c)
    for k, x, w in bays(c, b.bays):
        cont_window(c, x, w, var, k)
    cont_weather(c)


@band(period=2)
def col_cont_door(c: Canvas, b, var):
    cont_wall(c, b)
    cont_wear(c)
    for k, x, w in bays(c, b.bays):
        if k % 2:
            cont_door(c, x, w, var, k)
        else:
            cont_window(c, x, w, var, k)
    cont_weather(c)


@band(period=4)
def col_cont_shop(c: Canvas, b, var):
    cont_wall(c, b)
    cont_wear(c)
    for k, x, w in bays(c, b.bays):
        m = k % 4
        if m in (0, 1):
            cont_shop(c, x, w, var, k)
        elif m == 2:
            cont_door(c, x, w, var, k)
        else:
            cont_window(c, x, w, var, k)
    cont_weather(c, 1.2)
