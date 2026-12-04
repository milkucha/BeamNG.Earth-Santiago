"""Biblioteca Nacional and Casa Central of the Universidad Católica: their own bands in their real colours (sheets
bne_urbiq_scl_lm_mid_c and _d). References: data/reference/landmarks/{biblioteca,uc_casa_central}."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.bands import lm_mid_util as U
from urbiq.textures.canvas import Canvas, sd_circle

GRANITE = (0.46, 0.45, 0.44)
IRON = (0.08, 0.08, 0.09)


def _stone_wall(c: Canvas, color, seed, bh=0.5, bw=1.2):
    P.plaster(c, seed)
    U.ashlar(c, 0, 0, c.w_m, c.h_m, color, seed + 1, bw=bw, bh=bh, joint=0.008, depth=0.006, tone=0.035)
    c.full(mul=lambda X, Z: 1 - 0.10 * np.clip(noise.fbm_at(X, Z, 0.25, 1.8, seed + 2, 3, c.w_m), 0, 1))


def _col(c: Canvas, cx, z0, z1, w, color, capital=0.9, fluted=True, base_h=0.5, proj=0.35):
    """A giant engaged Corinthian column drawn flat: shaft with flutes and its shading, base, a leafy capital."""
    P.pilaster(c, cx, z0, z1, w=w, proj=proj, capital=0.0, base_h=base_h, fluted=fluted)
    c.rect(cx - w / 2, z0, cx - w / 2 + w * 0.18, z1, mul=1.06)
    c.rect(cx + w / 2 - w * 0.25, z0, cx + w / 2, z1, mul=0.80)
    # the capital: a bell of acanthus (lumpy noise), volutes at its corners, an abacus
    zc = z1 - capital
    c.rect(cx - w * 0.62, zc, cx + w * 0.62, z1 - 0.12, color=P.scale(color, 1.02), height=proj + 0.1,
           rough=0.8)
    c.rect(cx - w * 0.62, zc, cx + w * 0.62, z1 - 0.12,
           mul=lambda X, Z: 0.82 + 0.3 * noise.at(X, Z, 0.08, 0.1, 5, c.w_m))
    for sx in (-1, 1):
        c.shape(lambda X, Z, sx=sx: sd_circle(X, Z, cx + sx * w * 0.5, z1 - 0.3, 0.13), cx - w, zc, cx + w, z1,
                mul=0.7, height=proj + 0.12)
    c.rect(cx - w * 0.7, z1 - 0.12, cx + w * 0.7, z1, color=P.scale(color, 1.03), height=proj + 0.14)
    U.recolor(c, cx - w * 0.75, z0, cx + w * 0.75, zc, color)


def _entablature(c: Canvas, z0, color, frieze=0.8, dentil=True):
    z = P.moulding(c, z0, [(0.12, 0.10, 0.14, 0.85, 0.98), (0.30, 0.14, 0.14, 0.97, 0.97),
                           (0.10, 0.14, 0.20, 0.8, 1.02), (frieze, 0.10, 0.10, 0.99, 0.99)], base=color)
    if dentil:
        P.dentils(c, 0, c.w_m, z, h=0.14, w=0.09, gap=0.07, proj=0.32, back=0.24)
        z += 0.14
    z = P.moulding(c, z, [(0.14, 0.32, 0.46, 0.7, 1.0), (0.32, 0.46, 0.46, 1.0, 1.0),
                          (0.12, 0.46, 0.40, 1.05, 0.95)], base=color)
    P.shade_band(c, 0, c.w_m, z0, 0.9, 0.3)
    return z


def _cartouche(c: Canvas, cx, z, w, h, color):
    c.shape(lambda X, Z: (np.abs(X - cx) / (w / 2)) ** 2 + (np.abs(Z - z - h / 2) / (h / 2)) ** 2 - 1.0,
            cx - w, z, cx + w, z + h, color=P.scale(color, 1.03), height=0.12)
    c.shape(lambda X, Z: (np.abs(X - cx) / (w / 3)) ** 2 + (np.abs(Z - z - h / 2) / (h / 3)) ** 2 - 1.0,
            cx - w, z, cx + w, z + h, mul=0.85, height=0.08)


def _iron_window(c: Canvas, x0, z0, x1, z1, seed, arched=False):
    """A tall window: deep stone reveal, dark glass in iron-framed small panes."""
    if arched:
        zs = z1 - (x1 - x0) / 2
        sd = U.arch_sdf(x0, x1, z0, zs)
        c.shape(sd, x0, z0, x1, z1, mul=0.6, height=-0.45)
        U.glass_in(c, U.arch_sdf(x0 + 0.1, x1 - 0.06, z0 + 0.05, zs), x0, z0, x1, z1, seed, 0.4, dark=0.85)
        n = 3
        for i in range(1, n):
            x = x0 + (x1 - x0) * i / n
            c.shape(lambda X, Z, x=x: np.maximum(sd(X, Z), np.abs(X - x) - 0.03), x - 0.05, z0, x + 0.05, z1,
                    color=IRON, height=-0.35)
        z = z0 + 1.0
        while z < z1:
            c.shape(lambda X, Z, z=z: np.maximum(sd(X, Z), np.abs(Z - z) - 0.03), x0, z - 0.05, x1, z + 0.05,
                    color=IRON, height=-0.35)
            z += 1.0
    else:
        P.window(c, x0, z0, x1, z1, seed, depth=0.45, frame_col=IRON, nx=2, nz=2, interior="dark", sill=False)
        c.rect(x0 + 0.08, z0 + 0.08, x1 - 0.08, z1 - 0.08, mul=0.55)      # (deep in the thick wall, in shade)


# --- Biblioteca Nacional --------------------------------------------------------------------------------------
@band
def bn_wing(c: Canvas, b, var):
    """One bay of the wings on the Alameda: granite plinth, a rectangular window, the arched piano-nobile window
    over a cartouche, a giant engaged Corinthian column at each bay line (drawn half at each edge), the
    entablature and the attic balustrade."""
    w, h = c.w_m, c.h_m
    col = U.BN_STONE
    _stone_wall(c, col, _seed(c, "wall"))
    P.flat(c, 0, 0, w, 1.6, GRANITE, _seed(c, "plinth"), var=0.08, height=0.08)
    P.moulding(c, 1.6, [(0.15, 0.08, 0.12, 0.85, 1.0), (0.1, 0.12, 0.06, 1.02, 0.95)], base=col)
    cx = w / 2
    _iron_window(c, cx - 0.85, 2.3, cx + 0.85, 5.6, _seed(c, "w0"))
    P.surround(c, cx - 0.85, 2.3, cx + 0.85, 5.6, t=0.2)
    P.moulding(c, 6.4, [(0.2, 0.05, 0.12, 0.85, 1.0), (0.25, 0.12, 0.12, 1.0, 1.0)], base=col)
    _iron_window(c, cx - 0.95, 8.4, cx + 0.95, 12.6, _seed(c, "w1"), arched=True)
    _cartouche(c, cx, 7.0, 1.4, 1.1, col)
    c.shape(U.arch_sdf(cx - 1.15, cx + 1.15, 8.3, 11.65), cx - 1.2, 8.2, cx + 1.2, 12.9,
            mul=lambda X, Z: np.where(np.abs(X - cx) > 0.95, 1.05, 1.0))
    U.recolor(c, cx - 1.3, 2.0, cx + 1.3, 13.0, col)
    for x in (0.0, w):
        _col(c, x, 1.8, 15.6, 1.05, col)
    zt = _entablature(c, 15.6, col, frieze=0.7)
    U.balustrade(c, 0.5, w - 0.5, zt + 0.05, h - 0.05, col, pitch=0.3)
    for x in (0.0, w):
        c.rect(x - 0.5, zt, x + 0.5, h, color=col, height=0.2)
    U.recolor(c, 0, 15.5, w, h, col)
    P.streaks(c, 0, w, 15.55, 4.0, 0.12, _seed(c, "streak"))


@band
def bn_center(c: Canvas, b, var):
    """The central pavilion: two plain piers with niches, two pairs of free columns (the geometry stands in front
    of their flat images), three doorways, windows above, the entablature and the attic of five relief panels."""
    w, h = c.w_m, c.h_m
    col = U.BN_STONE
    _stone_wall(c, col, _seed(c, "wall"), bh=0.55)
    P.flat(c, 0, 0, w, 1.6, GRANITE, _seed(c, "plinth"), var=0.08, height=0.08)
    pier = 3.2
    # doorways: the central rectangular gate, arched side doors
    cx = w / 2
    for dx, kind in ((0.0, "gate"), (-5.2, "arch"), (5.2, "arch")):
        x = cx + dx
        if kind == "gate":
            c.rect(x - 1.3, 1.6, x + 1.3, 6.4, mul=0.35, height=-0.6)
            c.rect(x - 1.2, 1.6, x + 1.2, 6.3, color=(0.10, 0.10, 0.10), height=-0.5)
            P.grille(c, x - 1.2, 1.6, x + 1.2, 6.3, style="colonial", seed=_seed(c, "gate"))
            _iron_window(c, x - 1.1, 8.6, x + 1.1, 11.6, _seed(c, "cw"))
        else:
            c.shape(U.arch_sdf(x - 1.0, x + 1.0, 1.6, 5.2), x - 1.0, 1.6, x + 1.0, 6.3, color=(0.10, 0.10, 0.10),
                    height=-0.5)
            P.grille(c, x - 0.9, 1.6, x + 0.9, 5.9, style="colonial", seed=_seed(c, "door", dx))
            c.shape(U.arch_sdf(x - 1.25, x + 1.25, 1.6, 5.2), x - 1.3, 1.6, x + 1.3, 6.5,
                    mul=lambda X, Z, x=x: np.where(np.abs(X - x) > 1.0, 1.05, 1.0))
            _iron_window(c, x - 0.8, 8.6, x + 0.8, 11.0, _seed(c, "sw", dx))
            P.surround(c, x - 0.8, 8.6, x + 0.8, 11.0, t=0.18)
            c.rect(x - 0.7, 11.6, x + 0.7, 12.6, color=P.scale(col, 1.02), height=0.08)        # relief panel
    # the columns' flat images (paired, between the doors)
    for x in (cx - 3.1, cx - 2.1, cx + 2.1, cx + 3.1):
        _col(c, x, 1.8, 15.6, 0.95, col)
    # the piers with niches
    for x0 in (0.0, w - pier):
        c.rect(x0, 1.6, x0 + pier, 15.6, color=P.scale(col, 1.01), height=0.25)
        nx = x0 + pier / 2
        c.shape(U.arch_sdf(nx - 0.5, nx + 0.5, 3.0, 5.8), nx - 0.6, 2.9, nx + 0.6, 6.4, mul=0.6, height=-0.1)
        P.window(c, nx - 0.35, 8.5, nx + 0.35, 11.0, _seed(c, "pw", x0), depth=0.3, frame_col=IRON, nx=0, nz=2,
                 interior="dark")
    zt = _entablature(c, 15.6, col, frieze=0.9)
    # the attic with five relief panels between pilaster strips
    for i in range(5):
        px = 1.6 + i * (w - 3.2) / 5
        pw = (w - 3.2) / 5
        c.rect(px + 0.35, zt + 0.6, px + pw - 0.35, h - 0.9, color=P.scale(col, 1.03), height=0.1)
        c.rect(px + 0.55, zt + 0.8, px + pw - 0.55, h - 1.1,
               mul=lambda X, Z: 0.85 + 0.25 * noise.at(X, Z, 0.25, 0.25, i + 3, c.w_m), height=0.14)
        c.rect(px - 0.12, zt, px + 0.12, h - 0.4, color=col, height=0.15)
    P.moulding(c, h - 0.45, [(0.15, 0.1, 0.2, 0.8, 1.0), (0.3, 0.2, 0.2, 1.0, 1.0)], base=col)
    U.recolor(c, 0, 1.6, w, h, col)
    P.streaks(c, 0, w, 15.55, 5.0, 0.14, _seed(c, "streak"))


@band
def bn_attic(c: Canvas, b, var):
    """The attic storey set back behind the wings' balustrade: stone, small windows between pilaster strips."""
    w, h = c.w_m, c.h_m
    col = U.BN_STONE
    _stone_wall(c, col, _seed(c, "wall"), bh=0.45)
    cx = w / 2
    P.window(c, cx - 0.7, 0.5, cx + 0.7, h - 0.8, _seed(c, "w"), depth=0.25, frame_col=IRON, nx=1, nz=1,
             interior="dark")
    U.recolor(c, cx - 0.9, 0.4, cx + 0.9, h - 0.6, col)
    for x in (0.0, w):
        c.rect(x - 0.3, 0, x + 0.3, h, color=col, height=0.1)
    P.moulding(c, h - 0.5, [(0.15, 0.05, 0.15, 0.8, 1.0), (0.35, 0.15, 0.15, 1.0, 1.0)], base=col)
    U.recolor(c, 0, h - 0.5, w, h, col)


@band
def bn_side(c: Canvas, b, var):
    """The side and back walls: plain stone, two tiers of tall windows, a simple cornice."""
    w, h = c.w_m, c.h_m
    col = P.scale(U.BN_STONE, 0.97)
    _stone_wall(c, col, _seed(c, "wall"))
    P.flat(c, 0, 0, w, 1.2, GRANITE, _seed(c, "plinth"), var=0.08, height=0.05)
    cx = w / 2
    for z0, z1 in ((2.2, 6.0), (8.0, 13.0)):
        _iron_window(c, cx - 0.8, z0, cx + 0.8, z1, _seed(c, "w", z0), arched=z0 > 5)
        P.surround(c, cx - 0.8, z0, cx + 0.8, z1, t=0.15)
    U.recolor(c, cx - 1.0, 2.0, cx + 1.0, 13.2, col)
    for x in (0.0, w):
        c.rect(x - 0.35, 1.2, x + 0.35, 15.6, color=col, height=0.12)
    zt = _entablature(c, 15.6, col, frieze=0.5, dentil=False)
    U.recolor(c, 0, 15.5, w, h, col)
    P.streaks(c, 0, w, 15.55, 4.0, 0.12, _seed(c, "streak"))


# --- Casa Central UC ------------------------------------------------------------------------------------------
@band(period=2)
def uc_ground(c: Canvas, b, var):
    """The ochre rusticated ground floor on a grey granite base: bay 0 an arched window with a round medallion
    beside it, bay 1 an arched doorway with an iron-and-timber door."""
    w, h = c.w_m, c.h_m
    col = U.UC_OCHRE
    U.wall(c, col, _seed(c, "wall"), mottle=0.05, streak=0.05, grime_bottom=0.15)
    P.rustication(c, 0, 0.9, w, h - 0.6, course=0.42)
    P.flat(c, 0, 0, w, 0.9, GRANITE, _seed(c, "plinth"), var=0.08, height=0.06)
    bw = w / 2
    for k in range(2):
        cx = (k + 0.5) * bw
        x0, x1, zs = cx - 1.0, cx + 1.0, 3.3
        c.shape(U.arch_sdf(x0 - 0.35, x1 + 0.35, 0.9, zs), x0 - 0.4, 0.9, x1 + 0.4, zs + 1.5,
                color=P.scale(U.UC_STONE, 1.02), height=0.08)
        if k == 0:
            _iron_window(c, x0 + 0.1, 1.3, x1 - 0.1, zs + 0.9, _seed(c, "win"), arched=True)
        else:
            sd = U.arch_sdf(x0, x1, 0.9, zs)
            c.shape(sd, x0, 0.9, x1, zs + 1.1, color=(0.12, 0.11, 0.10), height=-0.5)
            P.grille(c, x0 + 0.1, 0.9, x1 - 0.1, zs + 0.9, style="colonial", seed=_seed(c, "door"))
        P.keystone(c, cx, zs + 1.4, w=0.4, h=0.55)
        for sx in (-1, 1):            # the round medallions between the arches
            mx = cx + sx * bw / 2
            c.shape(lambda X, Z, mx=mx: sd_circle(X, Z, mx, 3.6, 0.42), mx - 0.5, 3.1, mx + 0.5, 4.1,
                    color=P.scale(U.UC_STONE, 1.03), height=0.1)
            c.shape(lambda X, Z, mx=mx: sd_circle(X, Z, mx, 3.6, 0.32), mx - 0.5, 3.1, mx + 0.5, 4.1,
                    color=(0.74, 0.55, 0.50), height=0.06)
    P.moulding(c, h - 0.6, [(0.2, 0.06, 0.16, 0.8, 1.0), (0.4, 0.16, 0.16, 1.0, 1.0)], base=U.UC_STONE)
    U.recolor(c, 0, h - 0.6, w, h, U.UC_STONE)
    U.patches(c, 0, w, 2.2, P.scale(col, 0.95), _seed(c, "patch"), n=3)


@band
def uc_upper(c: Canvas, b, var):
    """One bay of the giant order over it: paired columns on a balustraded sill, a tall arched window with a
    small pedimented window under it, the entablature with its inscription band (no letters) and the attic
    storey's wide window between pilasters."""
    w, h = c.w_m, c.h_m
    col = U.UC_STONE
    U.wall(c, col, _seed(c, "wall"), mottle=0.05, streak=0.06, grime_bottom=0.0)
    cx = w / 2
    U.balustrade(c, 0.7, w - 0.7, 0.0, 1.1, col, pitch=0.26)
    x0, x1 = cx - 1.05, cx + 1.05
    _iron_window(c, x0, 3.6, x1, 9.4, _seed(c, "w1"), arched=True)
    c.shape(U.arch_sdf(x0 - 0.25, x1 + 0.25, 3.5, 8.35), x0 - 0.3, 3.4, x1 + 0.3, 9.8,
            mul=lambda X, Z: np.where(np.abs(X - cx) > 1.05, 1.06, 1.0))
    P.window(c, cx - 0.45, 1.3, cx + 0.45, 2.9, _seed(c, "w0"), depth=0.35, frame_col=(0.20, 0.16, 0.12), nx=1,
             nz=1, interior="dark", sill=False)
    zz = P.hood(c, cx - 0.65, cx + 0.65, 2.95, h=0.18)
    P.pediment(c, cx - 0.7, cx + 0.7, zz, 0.45)
    for x in (0.0, w):
        for dx in (-0.62, 0.62):
            _col(c, x + dx, 1.1, 10.0, 0.62, col, capital=0.6, fluted=False, base_h=0.4, proj=0.3)
    zt = P.moulding(c, 10.0, [(0.15, 0.10, 0.16, 0.85, 1.0), (0.35, 0.12, 0.12, 0.97, 0.97)], base=col)
    c.rect(0, zt, w, zt + 0.6, color=P.scale(col, 0.98), height=0.1)          # the inscription band
    zt = P.moulding(c, zt + 0.6, [(0.14, 0.3, 0.42, 0.7, 1.0), (0.3, 0.42, 0.42, 1.0, 1.0),
                                  (0.1, 0.42, 0.36, 1.05, 0.95)], base=col)
    P.shade_band(c, 0, w, 10.0, 0.8, 0.3)
    # attic storey
    P.window(c, cx - 1.5, zt + 0.7, cx + 1.5, h - 0.9, _seed(c, "att"), depth=0.3, frame_col=(0.24, 0.18, 0.13),
             nx=3, nz=1, interior="auto")
    for x in (0.0, w):
        c.rect(x - 0.35, zt, x + 0.35, h - 0.5, color=col, height=0.12)
    P.moulding(c, h - 0.5, [(0.15, 0.1, 0.2, 0.8, 1.0), (0.35, 0.2, 0.2, 1.0, 1.0)], base=col)
    U.recolor(c, 0, 0, w, h, col)
    P.streaks(c, 0, w, 10.0, 3.0, 0.12, _seed(c, "streak"))


@band
def uc_center(c: Canvas, b, var):
    """The central stepped attic under the Sacred Heart: plain stone steps, a recessed relief panel."""
    w, h = c.w_m, c.h_m
    col = U.UC_STONE
    U.wall(c, col, _seed(c, "wall"), mottle=0.04, streak=0.07, grime_bottom=0.0)
    cx = w / 2
    c.rect(cx - 2.5, 0.6, cx + 2.5, h - 0.8, mul=0.9, height=-0.05)
    c.rect(cx - 2.2, 0.9, cx + 2.2, h - 1.1, mul=lambda X, Z: 0.85 + 0.2 * noise.at(X, Z, 0.3, 0.3, 4, c.w_m))
    P.moulding(c, h - 0.5, [(0.15, 0.1, 0.2, 0.8, 1.0), (0.35, 0.2, 0.2, 1.0, 1.0)], base=col)
    U.recolor(c, 0, h - 0.5, w, h, col)
    P.streaks(c, 0, w, h - 0.5, 2.5, 0.12, _seed(c, "streak"))


@band
def uc_side(c: Canvas, b, var):
    """The side and back walls: ochre ground floor, stone-grey upper floors with plain windows."""
    w, h = c.w_m, c.h_m
    U.wall(c, U.UC_STONE, _seed(c, "wall"), mottle=0.05, streak=0.07, grime_bottom=0.0)
    c.rect(0, 0, w, 5.6, color=U.UC_OCHRE, rough=0.9)
    P.rustication(c, 0, 0.9, w, 5.0, course=0.42)
    P.flat(c, 0, 0, w, 0.9, GRANITE, _seed(c, "plinth"), var=0.08, height=0.06)
    cx = w / 2
    for z0, z1 in ((1.6, 4.4), (6.6, 9.4), (11.2, 14.0), (16.4, 19.0)):
        P.window(c, cx - 0.8, z0, cx + 0.8, z1, _seed(c, "w", z0), depth=0.3, frame_col=(0.22, 0.17, 0.12),
                 nx=1, nz=1)
    for x in (0.0, w):
        c.rect(x - 0.3, 5.6, x + 0.3, h - 0.6, color=U.UC_STONE, height=0.1)
    P.moulding(c, h - 0.6, [(0.2, 0.06, 0.2, 0.8, 1.0), (0.4, 0.2, 0.2, 1.0, 1.0)], base=U.UC_STONE)
    U.recolor(c, 0, 5.6, w, h, U.UC_STONE)
    P.streaks(c, 0, w, h - 0.6, 3.0, 0.1, _seed(c, "streak"))
