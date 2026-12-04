"""Iglesia de San Francisco (Alameda): its own bands, drawn in their real colours (sheet bne_urbiq_scl_lm_mid_a).

From the references (data/reference/landmarks/san_francisco, out/lm_mid/observations_san_francisco.md): a deep oxide
red render on thick walls, a thin grey stone plinth, graffiti painted over up to ~2.5 m, a white moulded cornice
under the eaves; few high round-arched windows; the side portal (Puerta de San Antonio) in white stone with
pilasters; the west front of bare fieldstone with an ashlar portal; the 1857 tower: a red shaft to a white
dentilled cornice, then cream timber-and-plaster stages peeling to grey: the belfry (paired pilasters, an arched
louvred opening, balustrade and urns), the clock stage (dial in a square panel)."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.bands import lm_mid_util as U
from urbiq.textures.canvas import Canvas, sd_box, sd_circle

WHITE_STONE = (0.86, 0.84, 0.78)
DOOR = (0.28, 0.17, 0.10)
CORNICE_H = 0.8


def _cornice(c: Canvas, ztop, h=CORNICE_H, color=WHITE_STONE):
    """The white moulded cornice under the eaves, its top at ztop."""
    z0 = ztop - h
    z = P.moulding(c, z0, [(0.10, 0.02, 0.06, 0.75, 0.9), (0.22, 0.06, 0.06, 0.97, 0.97),
                           (0.08, 0.06, 0.16, 0.7, 1.0), (0.30, 0.16, 0.18, 0.98, 1.0),
                           (0.10, 0.18, 0.10, 1.05, 1.0)], base=color)
    U.recolor(c, 0, z0, c.w_m, ztop, (1.0, 1.0, 1.0), base=(1.0, 1.0, 1.0))
    P.shade_band(c, 0, c.w_m, z0, 0.5, 0.25)
    return z


def _red_wall(c: Canvas, seed, z_top):
    U.wall(c, U.SF_RED, seed, mottle=0.06, streak=0.06, grime_bottom=0.18)
    # the grey stone plinth and the street's dirt
    P.flat(c, 0, 0, c.w_m, 0.38, (0.52, 0.50, 0.47), seed + 1, var=0.06, height=0.03)
    U.patches(c, 0.0, c.w_m, 2.7, U.SF_RED_LOW, seed + 2, n=int(c.w_m / 2.2))
    U.tags(c, 0.0, c.w_m, 2.3, seed + 3, n=int(c.w_m / 2.5))
    _cornice(c, z_top)
    P.streaks(c, 0.0, c.w_m, z_top - CORNICE_H, 2.5, 0.10, seed + 4)


@band(period=2)
def sf_nave(c: Canvas, b, var):
    """Bay 0: the long red wall with one high round-arched window; bay 1: the side portal in white stone."""
    h = c.h_m
    _red_wall(c, _seed(c, "wall"), h)
    bw = c.w_m / 2
    # bay 0: the window, deep in the thick wall, an iron grille
    cx = bw / 2
    x0, x1, zs = cx - 0.8, cx + 0.8, 7.4
    sd = U.arch_sdf(x0, x1, 6.0, zs)
    c.shape(sd, x0 - 0.1, 6.0, x1 + 0.1, zs + 0.9, mul=0.55, height=-0.6)
    U.glass_in(c, U.arch_sdf(x0 + 0.18, x1 - 0.1, 6.05, zs), x0, 6.0, x1, zs + 0.8, _seed(c, "glass"), 0.6, dark=0.7)
    for i in range(1, 6):
        xb = x0 + (x1 - x0) * i / 6
        c.rect(xb - 0.015, 6.05, xb + 0.015, zs + 0.7, color=P.IRON, height=-0.45)
    c.rect(x0 - 0.12, 6.0 - 0.10, x1 + 0.12, 6.0, color=P.scale(U.SF_RED, 1.1), height=0.04)
    P.streaks(c, x0, x1, 5.9, 2.0, 0.12, _seed(c, "sill"))
    # bay 1: the portal: two pairs of pilasters, an arched doorway, an entablature and a crest
    pc = bw * 1.5
    pw = 5.2
    px0, px1 = pc - pw / 2, pc + pw / 2
    U.ashlar(c, px0, 0.38, px1, 7.6, WHITE_STONE, _seed(c, "portal"), bw=0.65, bh=0.38, tone=0.04)
    dx0, dx1, dzs = pc - 1.25, pc + 1.25, 4.3
    sdd = U.arch_sdf(dx0, dx1, 0.38, dzs)
    c.shape(sdd, dx0 - 0.3, 0.3, dx1 + 0.3, dzs + 1.6, color=P.scale(WHITE_STONE, 0.97), height=0.06)
    c.shape(U.arch_sdf(dx0 - 0.28, dx1 + 0.28, 0.38, dzs), dx0 - 0.3, 0.3, dx1 + 0.3, dzs + 1.6,
            mul=lambda X, Z: np.where(Z > dzs, 1.04, 1.0))
    c.shape(sdd, dx0, 0.38, dx1, dzs + 1.3, mul=0.55, height=-0.5)
    colf = P.wood(c, DOOR, _seed(c, "door"))
    c.shape(U.arch_sdf(dx0 + 0.12, dx1 - 0.12, 0.38, dzs), dx0, 0.38, dx1, dzs + 1.3, color=colf, height=-0.45)
    for i in range(2):
        lx0 = dx0 + 0.12 + i * (dx1 - dx0 - 0.24) / 2
        for j, (za, zb) in enumerate(((0.6, 2.0), (2.2, 3.9))):
            P.panel(c, lx0 + 0.15, za, lx0 + (dx1 - dx0 - 0.24) / 2 - 0.15, zb, colf, h=-0.42)
    c.rect(pc - 0.01, 0.38, pc + 0.01, dzs, mul=0.4)
    for sx in (-1, 1):
        for k in (0, 1):
            x = pc + sx * (1.75 + k * 0.75)
            P.pilaster(c, x, 0.38, 6.3, w=0.48, proj=0.12, capital=0.4, base_h=0.4)
    P.keystone(c, pc, dzs + 1.37, w=0.4, h=0.55)
    z = P.moulding(c, 6.3, [(0.25, 0.14, 0.14, 0.95, 0.95), (0.35, 0.14, 0.14, 1.0, 1.0),
                            (0.10, 0.14, 0.24, 0.7, 1.0), (0.20, 0.24, 0.24, 1.02, 1.02)],
                   px0 - 0.15, px1 + 0.15)
    # the crest: a segmental pediment with a niche
    P.pediment(c, pc - 1.9, pc + 1.9, z, 0.9, kind="seg", proj=0.14)
    c.shape(U.arch_sdf(pc - 0.35, pc + 0.35, z + 0.05, z + 0.4), pc - 0.4, z, pc + 0.4, z + 0.8, mul=0.6,
            height=-0.1)
    U.recolor(c, px0 - 0.2, 0.38, px1 + 0.2, z + 1.0, WHITE_STONE)
    P.streaks(c, px0, px1, 6.25, 3.0, 0.12, _seed(c, "pstreak"))
    U.tags(c, px0 - 0.5, px1 + 0.5, 2.0, _seed(c, "ptags"), n=3)


@band
def sf_west(c: Canvas, b, var):
    """The west front south of the tower: bare fieldstone, an ashlar portal with a window and a pediment."""
    w, h = c.w_m, c.h_m
    P.plaster(c, 1)
    U.rubble(c, 0, 0, w, h, _seed(c, "rubble"))
    pc = w / 2
    px0, px1 = pc - 2.3, pc + 2.3
    U.ashlar(c, px0, 0, px1, 9.0, STONE := U.STONE_SF, _seed(c, "ashlar"), bw=0.7, bh=0.42, tone=0.05)
    # door with a flat lintel, pilasters
    dx0, dx1, dz1 = pc - 1.15, pc + 1.15, 4.1
    P.window(c, dx0, 0.25, dx1, dz1, _seed(c, "door"), depth=0.5, frame_col=DOOR, nx=1, nz=2, interior="dark",
             sill=False)
    colf = P.wood(c, DOOR, _seed(c, "doorw"))
    c.rect(dx0 + 0.08, 0.25, dx1 - 0.08, dz1 - 0.08, color=colf, height=-0.45)
    for i in range(2):
        for j in range(3):
            xa = dx0 + 0.18 + i * (dx1 - dx0 - 0.36) / 2
            za = 0.45 + j * 1.2
            P.panel(c, xa + 0.06, za, xa + (dx1 - dx0 - 0.36) / 2 - 0.06, za + 1.05, colf, h=-0.42)
    for sx in (-1, 1):
        P.pilaster(c, pc + sx * 1.6, 0.0, 5.2, w=0.5, proj=0.12, capital=0.35, base_h=0.4)
    z = P.moulding(c, 5.2, [(0.2, 0.12, 0.12, 0.95, 0.95), (0.3, 0.12, 0.12, 1.0, 1.0),
                            (0.1, 0.12, 0.22, 0.7, 1.0), (0.15, 0.22, 0.22, 1.02, 1.02)], px0, px1)
    # the window and its pediment
    P.surround(c, pc - 0.45, z + 0.6, pc + 0.45, z + 2.0, t=0.18)
    P.window(c, pc - 0.45, z + 0.6, pc + 0.45, z + 2.0, _seed(c, "win"), depth=0.4, frame_col=DOOR, nx=1, nz=2,
             interior="dark")
    for sx in (-1, 1):
        P.pilaster(c, pc + sx * 1.1, z, z + 2.6, w=0.3, proj=0.08, capital=0.2, base_h=0.15)
    z2 = P.hood(c, pc - 1.5, pc + 1.5, z + 2.6, h=0.25)
    P.pediment(c, pc - 1.7, pc + 1.7, z2, 1.0, kind="tri")
    U.recolor(c, px0 - 0.3, 0, px1 + 0.3, h, STONE)
    P.streaks(c, px0, px1, z, 3.0, 0.1, _seed(c, "streak"))


@band
def sf_shaft(c: Canvas, b, var):
    """The tower's red shaft, its stone plinth and the white cornice with a frieze of rosettes on top."""
    w, h = c.w_m, c.h_m
    U.wall(c, U.SF_RED, _seed(c, "wall"), mottle=0.06, streak=0.07, grime_bottom=0.15)
    P.flat(c, 0, 0, w, 0.6, (0.55, 0.53, 0.50), _seed(c, "plinth"), var=0.06, height=0.04)
    U.patches(c, 0.0, w, 2.6, U.SF_RED_LOW, _seed(c, "patch"), n=4)
    U.tags(c, 0.0, w, 2.2, _seed(c, "tags"), n=3)
    zc = h - 1.25
    # frieze of rosettes between fillets, then the dentilled corona
    c.rect(0, zc, w, h, color=WHITE_STONE, height=0.18, rough=0.8)
    P.moulding(c, zc, [(0.08, 0.10, 0.18, 0.7, 0.95)], base=WHITE_STONE)
    n = 12
    for i in range(n):
        x = (i + 0.5) * w / n
        c.shape(lambda X, Z, x=x: sd_circle(X, Z, x, zc + 0.36, 0.16), x - 0.2, zc + 0.15, x + 0.2, zc + 0.6,
                mul=0.8, height=0.22)
        c.shape(lambda X, Z, x=x: sd_circle(X, Z, x, zc + 0.36, 0.08), x - 0.2, zc + 0.15, x + 0.2, zc + 0.6,
                mul=1.15, height=0.24)
    P.dentils(c, 0, w, zc + 0.62, h=0.14, w=0.09, gap=0.07, proj=0.28, back=0.22)
    P.moulding(c, zc + 0.76, [(0.12, 0.28, 0.36, 0.75, 1.0), (0.25, 0.36, 0.36, 1.0, 1.0),
                              (0.12, 0.36, 0.30, 1.05, 0.95)], base=WHITE_STONE)
    P.shade_band(c, 0, w, zc, 0.8, 0.35)
    P.streaks(c, 0, w, zc - 0.02, 3.5, 0.12, _seed(c, "streak"))


def _peel(c: Canvas, x0, z0, x1, z1, seed, amount=0.35):
    """Paint peeling off the cream stages to a grey-brown undercoat."""
    def m(X, Z):
        n = noise.fbm_at(X, Z, 0.25, 0.6, seed, 4, c.w_m)
        t = np.clip((n - 0.25) * 2.0, 0, 1) * F_(amount)
        return 1 - t * 0.22
    c.rect(x0, z0, x1, z1, mul=m)


def F_(x):
    return np.float32(x)


def _corner_pilasters(c: Canvas, z0, z1, pw=0.55, gap=0.25, cap=0.6):
    w = c.w_m
    for base in (0.0, w):
        for sx in (-1, 1):
            x = base + pw / 2 if sx > 0 else base - pw / 2      # (the corner pair abut on the band's edge)
            x2 = x + sx * (pw + gap)
            for xx, pr in ((x, 0.14), (x2, 0.10)):
                P.pilaster(c, xx, z0, z1, w=pw, proj=pr, capital=cap, base_h=0.35)
                U.recolor(c, xx - pw / 2 - 0.045, z0, xx + pw / 2 + 0.045, z1, P.scale(U.SF_CREAM, 1.06))


@band
def sf_belfry(c: Canvas, b, var):
    """The belfry stage (cream): pedestal, paired corner pilasters, an arched opening with louvres and a small
    balustrade, entablature, a balustraded parapet with urns at the corners."""
    w, h = c.w_m, c.h_m
    U.wall(c, U.SF_CREAM, _seed(c, "wall"), mottle=0.05, streak=0.08, grime_bottom=0.0)
    # pedestal with recessed panels
    P.moulding(c, 0.0, [(0.25, 0.20, 0.20, 0.85, 0.95), (0.85, 0.12, 0.12, 0.98, 0.98),
                        (0.12, 0.12, 0.22, 0.8, 1.02)], base=U.SF_CREAM)
    for x0 in (1.6, w / 2 + 0.6):
        c.rect(x0, 0.35, x0 + w / 2 - 2.2, 1.05, mul=0.86, height=0.08)
    zb, zt = 1.22, 8.6
    _corner_pilasters(c, zb, zt)
    # the opening
    cx = w / 2
    ox0, ox1, zs = cx - 1.05, cx + 1.05, 6.4
    c.shape(U.arch_sdf(ox0 - 0.25, ox1 + 0.25, zb + 0.6, zs), ox0 - 0.3, zb, ox1 + 0.3, zs + 1.4,
            color=P.scale(U.SF_CREAM, 1.03), height=0.06)
    c.shape(U.arch_sdf(ox0, ox1, zb + 0.6, zs), ox0, zb, ox1, zs + 1.2, color=(0.16, 0.14, 0.13), height=-0.7)
    # louvres in the arch, a small balustrade at the sill
    z = zb + 2.2
    while z < zs + 0.9:
        c.shape(lambda X, Z, z=z: np.maximum(U.arch_sdf(ox0 + 0.1, ox1 - 0.1, zb + 0.6, zs)(X, Z),
                                             np.abs(Z - z) - 0.05), ox0, z - 0.1, ox1, z + 0.1,
                color=(0.42, 0.40, 0.37), height=-0.55)
        z += 0.22
    U.balustrade(c, ox0, ox1, zb + 0.6, zb + 1.7, P.scale(U.SF_CREAM, 0.97), pitch=0.26)
    P.keystone(c, cx, zs + 1.25, w=0.35, h=0.5)
    # impost blocks
    for x in (ox0 - 0.25, ox1 + 0.25):
        c.rect(x - 0.15, zs - 0.15, x + 0.15, zs + 0.05, color=P.scale(U.SF_CREAM, 1.02), height=0.08)
    # entablature: architrave, frieze, dentils, cornice
    z = P.moulding(c, zt, [(0.25, 0.14, 0.16, 0.9, 1.0), (0.45, 0.10, 0.10, 0.97, 0.97)], base=U.SF_CREAM)
    P.dentils(c, 0, w, z, h=0.12, w=0.08, gap=0.06, proj=0.24, back=0.18)
    z = P.moulding(c, z + 0.12, [(0.10, 0.24, 0.34, 0.75, 1.0), (0.22, 0.34, 0.34, 1.0, 1.0),
                                 (0.08, 0.34, 0.28, 1.05, 0.95)], base=U.SF_CREAM)
    # the parapet: balustrade between pedestals, urns on the corner pedestals
    U.balustrade(c, 0.9, w - 0.9, z, z + 1.0, P.scale(U.SF_CREAM, 0.98), pitch=0.3)
    for x in (0.0, w):
        c.rect(x - 0.6, z, x + 0.6, z + 1.0, color=U.SF_CREAM, height=0.15)
        U.urn(c, x, z + 1.0, min(h - z - 1.05, 0.9), P.scale(U.SF_CREAM, 0.95), w=0.6)
    _peel(c, 0, 0, w, h, _seed(c, "peel"), 0.5)
    P.shade_band(c, 0, w, zt, 0.6, 0.3)


@band
def sf_clock(c: Canvas, b, var):
    """The clock stage: corner pilasters, a moulded square panel with the dial, a cornice; above it the bell roof
    starts (drawn as geometry)."""
    w, h = c.w_m, c.h_m
    U.wall(c, U.SF_CREAM, _seed(c, "wall"), mottle=0.05, streak=0.08, grime_bottom=0.0)
    P.moulding(c, 0.0, [(0.3, 0.16, 0.16, 0.85, 0.95), (0.25, 0.1, 0.1, 0.98, 1.0)], base=U.SF_CREAM)
    for x in (0.0, w):
        P.pilaster(c, x, 0.55, h - 1.0, w=0.9, proj=0.14, capital=0.45, base_h=0.3)
        U.recolor(c, x - 0.6, 0.55, x + 0.6, h - 1.0, P.scale(U.SF_CREAM, 1.06))
    cx, cz, r = w / 2, 3.25, 1.25
    # the octagonal moulded frame round the dial
    c.rect(cx - r - 0.35, cz - r - 0.35, cx + r + 0.35, cz + r + 0.35, color=P.scale(U.SF_CREAM, 1.02),
           height=0.08)
    oct8 = [(cx + (r + 0.25) * math.cos(math.pi / 8 + k * math.pi / 4) / math.cos(math.pi / 8),
             cz + (r + 0.25) * math.sin(math.pi / 8 + k * math.pi / 4) / math.cos(math.pi / 8)) for k in range(8)]
    U.poly(c, oct8, color=(0.30, 0.28, 0.25), height=0.1)
    U.clock(c, cx, cz, r, _seed(c, "clock"), hands=(10.15, 2.0))
    # small vertical panels beside the frame
    for sx in (-1, 1):
        c.rect(cx + sx * (r + 0.6) - 0.15, 1.0, cx + sx * (r + 0.6) + 0.15, h - 1.3, mul=0.88, height=0.04)
    z = P.moulding(c, h - 1.0, [(0.2, 0.12, 0.14, 0.9, 1.0), (0.3, 0.10, 0.10, 0.97, 0.97),
                                (0.12, 0.14, 0.32, 0.75, 1.0), (0.25, 0.32, 0.32, 1.0, 1.0),
                                (0.13, 0.32, 0.26, 1.05, 0.95)], base=U.SF_CREAM)
    _peel(c, 0, 0, w, h, _seed(c, "peel"), 0.3)


@band
def sf_lantern(c: Canvas, b, var):
    """One side of an octagonal lantern: a tall arched window of small panes in white frames between posts."""
    w, h = c.w_m, c.h_m
    U.wall(c, (0.82, 0.80, 0.74), _seed(c, "wall"), mottle=0.04, streak=0.06, grime_bottom=0.0)
    x0, x1, z0, zs = 0.25, w - 0.25, 0.35, h - 0.3 - (w - 0.5) / 2
    sd = U.arch_sdf(x0, x1, z0, zs)
    c.shape(sd, x0, z0, x1, h, color=(0.85, 0.85, 0.82), height=-0.05)
    U.glass_in(c, U.arch_sdf(x0 + 0.06, x1 - 0.06, z0 + 0.06, zs), x0, z0, x1, h, _seed(c, "glass"), 0.08)
    for i in range(1, 3):
        xb = x0 + (x1 - x0) * i / 3
        c.rect(xb - 0.025, z0, xb + 0.025, zs + (w - 0.5) / 2, color=(0.88, 0.88, 0.85), height=-0.03)
    z = z0 + 0.5
    while z < zs + (w - 0.5) / 2:
        c.shape(lambda X, Z, z=z: np.maximum(sd(X, Z), np.abs(Z - z) - 0.02), x0, z - 0.05, x1, z + 0.05,
                color=(0.88, 0.88, 0.85), height=-0.03)
        z += 0.5
    for x in (0.0, w):
        c.rect(x - 0.12, 0, x + 0.12, h, color=(0.80, 0.78, 0.72), height=0.05)
    P.moulding(c, 0.0, [(0.3, 0.06, 0.06, 0.85, 0.95)], base=(0.80, 0.78, 0.72))


@band
def sf_convent(c: Canvas, b, var):
    """The convent's whitewashed two-storey wings: small deep windows with dark timber frames and iron bars."""
    w, h = c.w_m, c.h_m
    U.wall(c, (0.90, 0.89, 0.85), _seed(c, "wall"), mottle=0.05, streak=0.07, grime_bottom=0.2)
    c.rect(0, 0, w, 0.7, color=(0.40, 0.38, 0.36), rough=0.8)        # the dark painted base (zocalo)
    for k in range(int(round(w / 4.0))):
        cx = (k + 0.5) * w / round(w / 4.0)
        P.window(c, cx - 0.6, 1.3, cx + 0.6, 2.9, _seed(c, "w0", k), depth=0.45, frame_col=(0.25, 0.16, 0.10),
                 nx=1, nz=2)
        P.grille(c, cx - 0.55, 1.35, cx + 0.55, 2.85, style="plain", seed=_seed(c, "g", k))
        P.window(c, cx - 0.55, 4.6, cx + 0.55, 6.0, _seed(c, "w1", k), depth=0.45, frame_col=(0.25, 0.16, 0.10),
                 nx=1, nz=2)
    U.patches(c, 0, w, 2.4, (0.86, 0.85, 0.80), _seed(c, "patch"), n=3)
    P.shade_band(c, 0, w, h, 0.9, 0.4)          # under the deep eaves
