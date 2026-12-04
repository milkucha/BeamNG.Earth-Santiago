"""Estacion Central (bne_urbiq_scl_lm_west_a): the iron shed's lattice gable and clock, the cream pavilions on the
Alameda, the ochre side wings along the platforms. Drawn in their own colours (the landmark tints them white).

References (MAIN/data/reference/landmarks/estacion_central/, observations in MAIN/out/lm_west/observations_
estacion_central.md): the gable is an open pitched end, not a glazed fan: a deep raking lattice girder (chords,
X diagonals, rosettes, pendant drops) over a segmental arch girder, big X panels in the spandrels between them,
painted a grey sage green; the clock sits in an iron aedicule at the apex, flanked by two winged griffins."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas, F, sd_arch, sd_circle, sd_poly, sd_segment

# The shed's elevation (m), as packs/scl/landmarks/estacion_central.yaml draws it (packs/scl/code/landmarks/pieces_west.py's
# gable_profile is the same curve): half span, overhang beyond the eaves, eave and ridge heights; the gable is one
# deep raking girder whose lower chord curves like an arch: CROWN_D deep at the apex, EAVE_D at the eaves, dropping
# a further HAUNCH_DROP over the last HAUNCH_W m into the column heads (the springing). The band spans the whole
# elevation from the springing line up: x 0..2 (HW + E), z 0..RIDGE - SPRING.
HW, E, EAVE, RIDGE = 24.0, 0.6, 10.0, 19.5
CROWN_D, EAVE_D, HAUNCH_W, HAUNCH_DROP = 2.4, 3.0, 3.0, 1.4
SPRING = EAVE - EAVE_D - HAUNCH_DROP
TAN = (RIDGE - EAVE) / HW
IRON = (0.355, 0.455, 0.405)            # the sage green of the ironwork (c02, c06)
IRON_HI = (0.47, 0.57, 0.51)
DARK_IN = (0.075, 0.072, 0.068)          # the shed's dark underside seen through the lattice
CREAM = (0.93, 0.89, 0.76)               # the pavilions (c04)
CREAM_COL = (0.93, 0.84, 0.60)           # their columns, a warmer yellow
OCHRE = (0.90, 0.75, 0.45)               # the side wings (c03, c09)
WHITE = (0.94, 0.93, 0.88)


def gable_bottom(x, hw=HW, eave=EAVE, ridge=RIDGE, crown_d=CROWN_D, eave_d=EAVE_D, haunch_w=HAUNCH_W,
                 drop=HAUNCH_DROP):
    """The gable's lower edge (absolute z) at x m from its middle (|x| <= hw)."""
    ax = np.minimum(np.abs(x), hw)
    tan = (ridge - eave) / hw
    z = ridge - tan * ax - crown_d - (eave_d - crown_d) * (ax / hw) ** 2
    h = np.clip((ax - (hw - haunch_w)) / haunch_w, 0, 1)
    return z - drop * (1 - np.sqrt(np.maximum(1 - h * h, 0.0)))


def _arch_z(x):
    """The lower chord above the springing line at x (m from the middle); 0 beyond the columns."""
    return np.where(np.abs(x) <= HW, gable_bottom(x) - SPRING, 0.0)


def _top_z(x):
    return (RIDGE - SPRING) - TAN * np.abs(x)


def _bar(c, x0, z0, x1, z1, w, color=IRON, height=0.12):
    xa, xb = min(x0, x1) - w, max(x0, x1) + w
    za, zb = min(z0, z1) - w, max(z0, z1) + w
    c.shape(lambda X, Z: sd_segment(X, Z, x0, z0, x1, z1, w / 2), xa, za, xb, zb, color=color, height=height,
            rough=0.55)


def _iron_weather(c, seed):
    def m(X, Z):
        n = noise.fbm_at(X, Z, 0.7, 0.5, seed, 3, c.w_m)
        g = noise.at(X, Z, 0.01, 0.01, seed + 1, c.w_m) * 2 - 1
        return 1 + 0.06 * n + 0.03 * g
    c.full(mul=m)


def _between(lo, hi):
    return lambda X, Z: np.maximum(lo(X) - Z, Z - hi(X))


@band
def ec_gable(c: Canvas, b, var):
    """The shed's end (bays 1): the raking girder's cornice and top chord, a band of small X lattice with
    rosettes, a middle chord, deep X-braced panels between posts, the curved lower chord with pendant drops, the
    haunches into the column heads, end brackets beyond them."""
    xc = c.w_m / 2
    s = _seed(c, "gable")

    def dark(X, Z):
        n = noise.fbm_at(X, Z, 1.5, 0.8, s, 3, c.w_m)
        return np.asarray(DARK_IN, F) * (1 + 0.15 * n)[..., None]
    c.full(color=dark, height=-0.55, rough=0.9)
    top = lambda X: _top_z(X - xc)  # noqa: E731
    bot = lambda X: _arch_z(X - xc)  # noqa: E731
    t_top, t_mid0, t_mid1 = 0.34, 1.05, 1.25          # top chord, middle chord (m below the top line)
    # deep panels: posts every 2.4 m and an X in each, between the middle and the lower chord
    step = 2.4
    for sg in (-1, 1):
        for k in range(11):
            u0, u1 = k * step, min((k + 1) * step, HW)
            if u0 >= HW - 0.1:
                break
            lo0, lo1 = float(_arch_z(u0)) + 0.2, float(_arch_z(u1)) + 0.2
            hi0, hi1 = float(_top_z(u0)) - t_mid1, float(_top_z(u1)) - t_mid1
            x0, x1 = xc + sg * u0, xc + sg * u1
            _bar(c, x0, lo0, x0, hi0, 0.17)
            _bar(c, x0, lo0, x1, hi1, 0.11, height=0.08)
            _bar(c, x0, hi0, x1, lo1, 0.11, height=0.08)
            xm, zm = (x0 + x1) / 2, (lo0 + hi1 + hi0 + lo1) / 4
            c.shape(lambda X, Z, xm=xm, zm=zm: sd_circle(X, Z, xm, zm, 0.2), xm - 0.25, zm - 0.25, xm + 0.25,
                    zm + 0.25, color=IRON, height=0.14)
            c.shape(lambda X, Z, xm=xm, zm=zm: sd_circle(X, Z, xm, zm, 0.08), xm - 0.1, zm - 0.1, xm + 0.1,
                    zm + 0.1, color=IRON_HI, height=0.17)
    # the lower chord (the "arch") and its pendant drops
    span = (xc - HW, xc + HW)
    c.shape(_between(bot, lambda X: bot(X) + 0.26), span[0], 0, span[1], c.h_m, color=IRON, height=0.16, rough=0.55)
    c.shape(_between(bot, lambda X: bot(X) + 0.05), span[0], 0, span[1], c.h_m, mul=0.7)
    c.shape(_between(lambda X: bot(X) + 0.2, lambda X: bot(X) + 0.26), span[0], 0, span[1], c.h_m, mul=1.15)
    for i in range(int(2 * HW / 0.6)):
        xd = span[0] + (i + 0.5) * 0.6
        zd = float(_arch_z(xd - xc))
        pts = [(xd - 0.07, zd + 0.02), (xd + 0.07, zd + 0.02), (xd, zd - 0.28)]
        c.shape(lambda X, Z, pts=pts: sd_poly(X, Z, pts), xd - 0.1, zd - 0.3, xd + 0.1, zd + 0.04, color=IRON,
                height=0.1)
    # the middle chord, the small lattice above it, the top chord and its cornice
    c.shape(_between(lambda X: top(X) - t_mid1, lambda X: top(X) - t_mid0), 0, 0, c.w_m, c.h_m, color=IRON,
            height=0.18, rough=0.5)
    pitch = 1.0
    for sg in (-1, 1):
        u = 0.0
        while u < HW + E:
            ue = min(u + pitch, HW + E + 0.2)
            x0, x1 = xc + sg * u, xc + sg * ue
            z0t, z1t = float(_top_z(u)) - t_top, float(_top_z(ue)) - t_top
            z0b, z1b = float(_top_z(u)) - t_mid0, float(_top_z(ue)) - t_mid0
            _bar(c, x0, z0b, x1, z1t, 0.08, height=0.12)
            _bar(c, x0, z0t, x1, z1b, 0.08, height=0.12)
            xm, zm = (x0 + x1) / 2, (z0t + z1t + z0b + z1b) / 4
            c.shape(lambda X, Z, xm=xm, zm=zm: np.abs(sd_circle(X, Z, xm, zm, 0.13)) - 0.03, xm - 0.2, zm - 0.2,
                    xm + 0.2, zm + 0.2, color=IRON_HI, height=0.16)
            u += pitch
    c.shape(_between(lambda X: top(X) - t_top, lambda X: top(X) + 0.2), 0, 0, c.w_m, c.h_m, color=IRON, height=0.2,
            rough=0.5)
    c.shape(_between(lambda X: top(X) - 0.13, lambda X: top(X) - 0.07), 0, 0, c.w_m, c.h_m, mul=1.2)
    c.shape(_between(lambda X: top(X) - t_top, lambda X: top(X) - t_top + 0.06), 0, 0, c.w_m, c.h_m, mul=0.68)
    for i in range(int(c.w_m / 0.3)):                  # bolt heads along the top chord
        x = (i + 0.5) * 0.3
        zb = float(_top_z(x - xc)) - 0.22
        c.shape(lambda X, Z, x=x, zb=zb: sd_circle(X, Z, x, zb, 0.03), x - 0.05, zb - 0.05, x + 0.05, zb + 0.05,
                color=IRON_HI, height=0.22)
    # the end brackets beyond the columns and the columns' heads at the springing
    for sg in (-1, 1):
        xa, xb = (0.0, xc - HW) if sg < 0 else (xc + HW, c.w_m)
        c.shape(lambda X, Z: Z - top(X) + 0.3, xa, 0, xb, c.h_m, color=IRON, height=0.12, rough=0.55)
        xh = xc + sg * HW
        c.rect(xh - 0.55, 0, xh + 0.55, 0.45, color=IRON_HI, height=0.25)
        c.rect(xh - 0.45, 0.45, xh + 0.45, 0.6, color=IRON, height=0.2)
        cx, cz = xh - sg * 0.9, 1.6
        c.shape(lambda X, Z, cx=cx, cz=cz: np.abs(sd_circle(X, Z, cx, cz, 0.6)) - 0.06, cx - 0.75, cz - 0.75,
                cx + 0.75, cz + 0.75, color=IRON_HI, height=0.2)
    _iron_weather(c, s + 9)


@band
def ec_clock(c: Canvas, b, var):
    """The clock's iron aedicule at the apex (bays 1, 4.4 x 7 m): plinth, volutes, the dial, a shell, a hood."""
    w = c.w_m
    xc = w / 2
    s = _seed(c, "clock")
    c.full(color=IRON, height=0.0, rough=0.55)
    _iron_weather(c, s)
    # panelling of the case and the plinth's fluting (c06)
    for i in range(int(w / 0.18)):
        x = (i + 0.5) * 0.18
        c.rect(x - 0.03, 0.1, x + 0.03, 1.1, mul=0.82, height=-0.03)
    P.moulding(c, 1.1, [(0.06, 0.0, 0.08, 0.7, 0.95, ), (0.12, 0.08, 0.08, 1.12, 1.05)], base=IRON)
    c.rect(xc - 1.45, 1.3, xc - 1.35, 5.4, mul=1.15, height=0.06)
    c.rect(xc + 1.35, 1.3, xc + 1.45, 5.4, mul=0.75, height=0.06)
    # volutes at the shoulders
    for sg in (-1, 1):
        vx, vz = xc + sg * 1.75, 2.7
        c.shape(lambda X, Z, vx=vx, vz=vz: np.abs(sd_circle(X, Z, vx, vz, 0.42)) - 0.07, vx - 0.6, vz - 0.6,
                vx + 0.6, vz + 0.6, color=IRON_HI, height=0.15)
        c.shape(lambda X, Z, vx=vx, vz=vz: sd_circle(X, Z, vx, vz, 0.12), vx - 0.2, vz - 0.2, vx + 0.2, vz + 0.2,
                color=IRON_HI, height=0.18)
    # the dial: dark bezel, white face, twelve ticks, hands at ten past ten
    dz, r = 3.85, 0.95
    c.shape(lambda X, Z: sd_circle(X, Z, xc, dz, r + 0.14), xc - 1.2, dz - 1.2, xc + 1.2, dz + 1.2,
            color=(0.20, 0.24, 0.22), height=0.2)
    c.shape(lambda X, Z: sd_circle(X, Z, xc, dz, r), xc - 1.0, dz - 1.0, xc + 1.0, dz + 1.0,
            color=(0.93, 0.92, 0.87), height=0.16, rough=0.3)
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, xc, dz, r * 0.9)) - 0.012, xc - 1.0, dz - 1.0, xc + 1.0, dz + 1.0,
            color=(0.08, 0.08, 0.08))
    for k in range(12):
        a = 2 * math.pi * k / 12
        x0, z0 = xc + math.sin(a) * r * 0.72, dz + math.cos(a) * r * 0.72
        x1, z1 = xc + math.sin(a) * r * 0.86, dz + math.cos(a) * r * 0.86
        _bar(c, x0, z0, x1, z1, 0.055 if k % 3 else 0.09, color=(0.06, 0.06, 0.06), height=0.17)
    for a, L, t in ((math.radians(300), 0.48, 0.07), (math.radians(60), 0.72, 0.05)):
        _bar(c, xc, dz, xc + math.sin(a) * L, dz + math.cos(a) * L, t, color=(0.05, 0.05, 0.05), height=0.18)
    # a garland under the dial and a shell over it
    c.shape(lambda X, Z: np.maximum(np.abs(sd_circle(X, Z, xc, 2.75, 0.6)) - 0.08, Z - 2.75), xc - 0.8, 2.0,
            xc + 0.8, 2.8, color=(0.50, 0.50, 0.30), height=0.15)
    for k in range(7):
        a = math.pi * (k + 0.5) / 7
        _bar(c, xc, 5.15, xc + math.cos(a) * 0.55, 5.15 + math.sin(a) * 0.55, 0.08, color=IRON_HI, height=0.16)
    # the hood: a moulded curved cornice following the outline
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, xc, 3.9, 2.55)) - 0.09, 0, 5.0, w, c.h_m, color=IRON_HI,
            height=0.12)
    P.streaks(c, xc - 1.2, xc + 1.2, 2.9, 1.2, 0.12, s + 3)


# --- the pavilions on the Alameda --------------------------------------------------------------------------------
def _cream_wall(c, seed, base=CREAM, grime=0.10):
    P.plaster(c, seed, base=base, mottle=0.04, streak=0.06, grime_bottom=grime)


def _column(c, cx, z0, z1, w, base=CREAM_COL):
    """An engaged Tuscan column: lit left, shaded right, base and capital."""
    def colf(X, Z):
        t = (X - (cx - w / 2)) / w
        k = 0.80 + 0.32 * np.sin(np.clip(t, 0, 1) * math.pi) - 0.10 * t
        return np.asarray(base, F) * k[..., None]
    c.rect(cx - w / 2, z0, cx + w / 2, z1, color=colf, height=0.25, rough=0.85)
    P.moulding(c, z0, [(0.25, 0.32, 0.32, 0.95, 0.95), (0.12, 0.32, 0.28, 1.02, 0.85)], cx - w / 2 - 0.12,
               cx + w / 2 + 0.12, base=base)
    P.moulding(c, z1 - 0.45, [(0.12, 0.28, 0.3, 0.8, 0.95), (0.13, 0.3, 0.36, 0.7, 1.0),
                              (0.2, 0.38, 0.38, 1.0, 1.04)], cx - w / 2 - 0.15, cx + w / 2 + 0.15, base=base)


@band
def ec_pav_ground(c: Canvas, b, var):
    """A pavilion's ground storey (16 m, bays 1): paired columns either side of a wide glazed entrance, an arched
    window in each corner bay, the entablature."""
    w = c.w_m
    xc = w / 2
    s = _seed(c, "pg")
    _cream_wall(c, s)
    P.rustication(c, 0, 0.7, w, 5.3, course=0.42)
    c.rect(0, 0, w, 0.7, color=(0.62, 0.60, 0.55), height=0.05)
    # the entrance: 3.2 m wide, a glazed iron door and transom
    x0, x1 = xc - 1.6, xc + 1.6
    P.reveal(c, x0, 0, x1, 4.6, 0.4, 0.1)
    P.glass(c, x0 + 0.12, 0.05, x1 - 0.08, 4.5, s + 1, depth=-0.42, interior="dark", refl=0.7, light=0.4)
    P.bars(c, x0 + 0.12, 0.05, x1 - 0.08, 4.5, 3, 2, 0.05, (0.15, 0.20, 0.18), -0.3)
    c.rect(x0 + 0.12, 2.8, x1 - 0.08, 2.95, color=(0.15, 0.20, 0.18), height=-0.28)
    P.grille(c, x0 + 0.12, 2.95, x1 - 0.08, 4.5, "plain", 0.12, 0.02, color=(0.15, 0.20, 0.18), height=-0.25)
    # paired columns either side of it, and at the outer corners
    for cx in (xc - 2.25, xc - 3.35, xc + 2.25, xc + 3.35, 0.55, w - 0.55):
        _column(c, cx, 0.7, 5.2, 0.72)
    # corner bays: an arched window with a lunette (c04)
    for cx in (xc - 5.55, xc + 5.55):
        wx0, wx1 = cx - 1.05, cx + 1.05
        c.shape(lambda X, Z, a=wx0, b_=wx1: sd_arch(X, Z, a - 0.18, b_ + 0.18, 0.9, 3.4), wx0 - 0.3, 0.9,
                wx1 + 0.3, 4.8, color=P.scale(CREAM, 1.03), height=0.06)
        c.shape(lambda X, Z, a=wx0, b_=wx1: sd_arch(X, Z, a, b_, 1.0, 3.4), wx0, 1.0, wx1, 4.5, color=P.GLASS_IN,
                height=-0.3)
        P.glass(c, wx0 + 0.08, 1.05, wx1 - 0.08, 3.35, s + int(cx), depth=-0.32, interior="dark", refl=0.8)
        c.shape(lambda X, Z, a=wx0, b_=wx1: np.maximum(sd_arch(X, Z, a + 0.08, b_ - 0.08, 3.45, 3.45), 3.45 - Z),
                wx0, 3.4, wx1, 4.5, color=(0.20, 0.22, 0.24), height=-0.3)
        P.bars(c, wx0 + 0.08, 3.45, wx1 - 0.08, 4.4, 2, 0, 0.04, WHITE, -0.25)
        c.rect(wx0 - 0.05, 3.36, wx1 + 0.05, 3.48, color=WHITE, height=-0.2)
        P.keystone(c, cx, 4.75, 0.3, 0.45, 0.12)
        P.sill_ledge(c, wx0 - 0.1, wx1 + 0.1, 1.0, seed=s)
    # the entablature: architrave, a frieze of triglyph blocks, a cornice
    z = P.moulding(c, 5.2, [(0.12, 0.05, 0.1, 0.8, 0.95), (0.22, 0.1, 0.1, 1.0, 1.0)], base=CREAM)
    c.rect(0, z, w, 6.05, color=P.scale(CREAM, 0.97), height=0.1)
    for i in range(int(w / 0.8)):
        x = (i + 0.5) * 0.8
        c.rect(x - 0.12, z + 0.04, x + 0.12, 6.0, color=P.scale(CREAM, 1.02), height=0.16)
        c.rect(x + 0.08, z + 0.04, x + 0.12, 6.0, mul=0.8)
    P.moulding(c, 6.05, [(0.1, 0.16, 0.3, 0.6, 0.9), (0.25, 0.32, 0.32, 1.02, 1.0), (0.1, 0.32, 0.24, 1.05, 0.9)],
               base=CREAM)
    P.streaks(c, 0, w, 5.2, 1.4, 0.10, s + 5)


@band
def ec_pav_upper(c: Canvas, b, var):
    """A pavilion's upper storey (16 m, bays 1): a big lunette window in a deep arch at the middle, blind panels
    with small pediments between pilasters either side, a bracketed entablature."""
    w = c.w_m
    xc = w / 2
    s = _seed(c, "pu")
    _cream_wall(c, s, grime=0.0)
    c.rect(0, 0, w, 0.6, color=P.scale(CREAM, 0.95), height=0.08)
    P.moulding(c, 0.6, [(0.06, 0.08, 0.12, 0.8, 1.04)], base=CREAM)
    # pilasters at the corners and either side of the arch
    for cx in (0.55, 1.15, xc - 3.0, xc + 3.0, w - 1.15, w - 0.55):
        P.pilaster(c, cx, 0.66, 4.7, 0.55, 0.1, capital=0.4, base_h=0.25)
    # the central arch: archivolt, the recess, a lunette window with radiating bars
    r_o, zs = 2.45, 2.2
    c.shape(lambda X, Z: sd_arch(X, Z, xc - r_o, xc + r_o, 0.66, zs), xc - r_o, 0.66, xc + r_o, zs + r_o,
            color=P.scale(CREAM, 1.04), height=0.08)
    c.shape(lambda X, Z: sd_arch(X, Z, xc - r_o + 0.3, xc + r_o - 0.3, 0.66, zs), xc - r_o, 0.66, xc + r_o,
            zs + r_o, color=P.scale(CREAM, 0.80), height=-0.45)
    wr = 1.6
    c.shape(lambda X, Z: np.maximum(sd_circle(X, Z, xc, zs + 0.3, wr), zs + 0.3 - Z), xc - wr, zs + 0.3, xc + wr,
            zs + 0.3 + wr, color=P.GLASS_IN, height=-0.5)
    P.glass(c, xc - wr, zs + 0.3, xc + wr, zs + 0.3 + wr, s + 2, depth=-0.5, interior="dark", refl=0.9)
    for k in range(1, 4):
        a = math.pi * k / 4
        _bar(c, xc, zs + 0.3, xc + math.cos(a) * wr, zs + 0.3 + math.sin(a) * wr, 0.06, color=WHITE, height=-0.4)
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, xc, zs + 0.3, wr)) - 0.05, xc - wr - 0.1, zs + 0.25, xc + wr + 0.1,
            zs + 0.4 + wr, color=WHITE, height=-0.4)
    c.rect(xc - wr, zs + 0.24, xc + wr, zs + 0.36, color=WHITE, height=-0.4)
    c.rect(xc - r_o + 0.3, 0.66, xc + r_o - 0.3, zs + 0.24, color=P.scale(CREAM, 0.85), height=-0.45)
    P.keystone(c, xc, zs + r_o + 0.05, 0.4, 0.6, 0.14)
    # blind panels with small segmental pediments in the side bays (c04)
    for cx in (3.55, w - 3.55):
        P.panel(c, cx - 1.2, 1.2, cx + 1.2, 3.4, lambda X, Z: np.asarray(CREAM, F) * 0.97, raised=False, h=0.0)
        P.hood(c, cx - 1.35, cx + 1.35, 3.5, 0.16, 0.12)
        P.pediment(c, cx - 1.3, cx + 1.3, 3.66, 0.45, kind="seg", proj=0.12)
    # entablature with paired brackets (the frieze of consoles in c04)
    z = P.moulding(c, 4.7, [(0.1, 0.05, 0.12, 0.8, 0.95), (0.18, 0.12, 0.12, 1.0, 1.0)], base=CREAM)
    c.rect(0, z, w, 5.55, color=P.scale(CREAM, 0.97), height=0.1)
    for i in range(int(w / 0.9)):
        x = (i + 0.5) * 0.9
        c.rect(x - 0.1, z, x + 0.1, 5.55, color=P.scale(CREAM, 1.03), height=0.3)
        c.rect(x + 0.06, z, x + 0.1, 5.55, mul=0.75)
        c.rect(x - 0.1, z, x + 0.1, z + 0.05, mul=0.7)
    P.moulding(c, 5.55, [(0.1, 0.3, 0.45, 0.6, 0.9), (0.25, 0.45, 0.45, 1.02, 1.0), (0.1, 0.45, 0.35, 1.05, 0.9)],
               base=CREAM)
    P.streaks(c, 0, w, 4.7, 1.6, 0.12, s + 7)
    P.streaks(c, 0, w, 6.0, 0.4, 0.15, s + 8)


@band
def ec_pav_attic(c: Canvas, b, var):
    """The attic (16 m, bays 1, 2.4 m): a plain sign panel at the middle, pierced balustrades either side
    between piers (the lettering is left out)."""
    w = c.w_m
    xc = w / 2
    s = _seed(c, "pa")
    _cream_wall(c, s, grime=0.0)
    c.rect(0, 0, w, 0.25, color=P.scale(CREAM, 0.95), height=0.06)
    # the sign panel and its frame
    P.panel(c, xc - 3.4, 0.35, xc + 3.4, 2.0, lambda X, Z: np.asarray(CREAM, F) * 1.02, raised=True, h=0.05)
    P.frame(c, xc - 3.5, 0.3, xc + 3.5, 2.08, 0.08, P.scale(CREAM, 0.9), 0.08)
    # balustrades: dark gaps between short balusters (c04: a row of small openings)
    for x0, x1 in ((0.9, xc - 3.9), (xc + 3.9, w - 0.9)):
        c.rect(x0, 0.45, x1, 1.45, color=P.scale(CREAM, 0.98), height=0.0)
        n = int((x1 - x0) / 0.34)
        for i in range(n):
            x = x0 + (i + 0.5) * (x1 - x0) / n
            c.shape(lambda X, Z, x=x: sd_arch(X, Z, x - 0.09, x + 0.09, 0.7, 1.12), x - 0.12, 0.65, x + 0.12, 1.25,
                    color=(0.16, 0.15, 0.14), height=-0.2)
        c.rect(x0, 1.45, x1, 1.65, color=P.scale(CREAM, 1.02), height=0.1)
    for cx in (0.45, xc - 3.65, xc + 3.65, w - 0.45):
        c.rect(cx - 0.4, 0.25, cx + 0.4, 2.1, color=P.scale(CREAM, 1.0), height=0.12)
        c.rect(cx + 0.32, 0.25, cx + 0.4, 2.1, mul=0.8)
    P.moulding(c, 2.1, [(0.08, 0.1, 0.18, 0.65, 0.95), (0.18, 0.18, 0.18, 1.02, 1.0), (0.04, 0.18, 0.1, 1.05, 1.0)],
               base=CREAM)
    P.streaks(c, 0, w, 2.1, 0.9, 0.18, s + 3)


# --- the side wings along the platforms -------------------------------------------------------------------------
def _ochre(c, seed, grime=0.12):
    P.plaster(c, seed, base=OCHRE, mottle=0.05, streak=0.07, grime_bottom=grime)


@band
def ec_wing_ground(c: Canvas, b, var):
    """The wings' platform side, ground storey (6 m, bays 2 of 5 m): round arches on rusticated piers, white
    archivolts and keystones, glazed doors and fanlights (c03, c12)."""
    w = c.w_m
    s = _seed(c, "wg")
    _ochre(c, s)
    c.rect(0, 0, w, 0.55, color=(0.58, 0.56, 0.52), height=0.04)
    P.rustication(c, 0, 0.55, w, 3.4, course=0.45)
    for k, x, bw in ((k, k * w / b.bays, w / b.bays) for k in range(b.bays)):
        cx = x + bw / 2
        sk = s + 17 * k
        r = 1.6
        zs = 3.4
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - r - 0.28, cx + r + 0.28, 0.0, zs), cx - r - 0.4, 0,
                cx + r + 0.4, zs + r + 0.4, color=WHITE, height=0.06)
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - r, cx + r, 0.0, zs), cx - r, 0, cx + r, zs + r,
                color=P.GLASS_IN, height=-0.4)
        kind = var(k, "kind")
        if kind < 0.6:          # a glazed door with side lights
            P.glass(c, cx - r + 0.12, 0.05, cx + r - 0.12, zs - 0.1, sk, depth=-0.42, interior="dark", refl=0.6,
                    light=0.6 * var(k, "lit"))
            P.bars(c, cx - r + 0.12, 0.05, cx + r - 0.12, zs - 0.1, 3, 1, 0.06, (0.22, 0.17, 0.12), -0.35)
        else:                   # a shop
            P.shopfront(c, cx - r + 0.12, 0.0, cx + r - 0.12, zs - 0.1, sk, frame_col=P.STEEL_DARK, door=True,
                        mullions=1, lit=0.7)
        c.rect(cx - r, zs - 0.12, cx + r, zs + 0.02, color=(0.22, 0.17, 0.12), height=-0.35)
        c.shape(lambda X, Z, cx=cx: np.maximum(sd_arch(X, Z, cx - r + 0.1, cx + r - 0.1, zs, zs), zs + 0.02 - Z),
                cx - r, zs, cx + r, zs + r, color=(0.13, 0.14, 0.15), height=-0.38)
        for j in range(1, 6):
            a = math.pi * j / 6
            _bar(c, cx, zs, cx + math.cos(a) * (r - 0.1), zs + math.sin(a) * (r - 0.1), 0.04,
                 color=(0.22, 0.17, 0.12), height=-0.35)
        P.keystone(c, cx, zs + r + 0.3, 0.34, 0.5, 0.12)
    z = P.moulding(c, 5.55, [(0.08, 0.04, 0.1, 0.75, 0.95), (0.25, 0.1, 0.1, 1.0, 1.0), (0.07, 0.1, 0.04, 1.05, 1.0)],
                   base=WHITE)
    c.rect(0, z, w, c.h_m, color=OCHRE)
    P.streaks(c, 0, w, 5.55, 1.3, 0.10, s + 2)


@band
def ec_wing_upper(c: Canvas, b, var):
    """The wings' upper storey (5 m, bays 2 of 5 m): tall windows in white surrounds with hoods, a white cornice
    on brackets (c09)."""
    w = c.w_m
    s = _seed(c, "wu")
    _ochre(c, s, grime=0.0)
    for k in range(b.bays):
        cx = (k + 0.5) * w / b.bays
        sk = s + 31 * k
        x0, x1 = cx - 0.75, cx + 0.75
        P.surround(c, x0, 0.55, x1, 3.05, 0.16, 0.05)
        P.window(c, x0, 0.55, x1, 3.05, sk, depth=0.22, frame_col=(0.88, 0.87, 0.83), nx=1, nz=1,
                 interior=P.pick(("dark", "blind_half", "curtain", "net"), s, k, var(k, "in")))
        P.hood(c, x0 - 0.3, x1 + 0.3, 3.25, 0.2, 0.14)
    # frieze, brackets, cornice
    c.rect(0, 3.75, w, 4.1, color=P.scale(OCHRE, 1.0), height=0.04)
    z = 4.1
    for i in range(12):
        x = (i + 0.5) * w / 12
        c.rect(x - 0.11, z - 0.35, x + 0.11, z + 0.15, color=WHITE, height=0.3)
        c.rect(x + 0.07, z - 0.35, x + 0.11, z + 0.15, mul=0.78)
    z = P.moulding(c, z + 0.15, [(0.08, 0.3, 0.4, 0.62, 0.9), (0.3, 0.42, 0.42, 1.0, 0.98),
                                 (0.12, 0.42, 0.3, 1.05, 0.95)], base=WHITE)
    c.rect(0, z, w, c.h_m, color=WHITE, height=0.2)
    P.streaks(c, 0, w, 3.75, 1.8, 0.14, s + 3)
    P.moulding(c, 0.0, [(0.12, 0.08, 0.08, 1.0, 1.0)], base=WHITE)


@band
def ec_wing_outer(c: Canvas, b, var):
    """The wings' outer (street) side, ground storey (6 m, bays 2): barred windows over a grey plinth,
    rusticated, a few doors."""
    w = c.w_m
    s = _seed(c, "wo")
    _ochre(c, s, grime=0.18)
    c.rect(0, 0, w, 0.7, color=(0.56, 0.54, 0.50), height=0.04)
    P.rustication(c, 0, 0.7, w, 5.4, course=0.45)
    for k in range(b.bays):
        cx = (k + 0.5) * w / b.bays
        sk = s + 13 * k
        if var(k, "door") > 0.7:
            P.surround(c, cx - 1.0, 0.0, cx + 1.0, 4.2, 0.2, 0.05)
            P.panelled_door(c, cx - 1.0, 0.0, cx + 1.0, 4.2, sk, P.WOOD_DARK, 2)
        else:
            P.surround(c, cx - 0.8, 1.4, cx + 0.8, 4.2, 0.18, 0.05)
            P.window(c, cx - 0.8, 1.4, cx + 0.8, 4.2, sk, depth=0.25, frame_col=(0.88, 0.87, 0.83), nx=1, nz=1,
                     interior="dark")
            P.grille(c, cx - 0.75, 1.45, cx + 0.75, 4.15, "plain", 0.13, 0.02, height=0.03)
        P.keystone(c, cx, 4.65, 0.3, 0.45, 0.1)
    P.moulding(c, 5.55, [(0.08, 0.04, 0.1, 0.75, 0.95), (0.3, 0.1, 0.1, 1.0, 1.0), (0.07, 0.1, 0.04, 1.05, 1.0)],
               base=WHITE)
    P.streaks(c, 0, w, 5.55, 1.5, 0.12, s + 2)
    for k in range(b.bays):
        _graffiti_patch(c, (k + 0.3) * w / b.bays, s + k)


def _graffiti_patch(c, x, seed):
    """A painted-over patch near the ground (most street walls in the Centro)."""
    if noise.h01(seed, "g") < 0.4:
        return
    pw = 0.8 + 1.2 * noise.h01(seed, "w")
    c.rect(x, 0.75, x + pw, 0.75 + 0.6 + 0.8 * noise.h01(seed, "h"), mul=0.93 + 0.1 * noise.h01(seed, "k"))
