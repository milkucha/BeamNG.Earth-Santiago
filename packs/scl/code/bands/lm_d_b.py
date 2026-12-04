"""Bands of sheet bne_urbiq_scl_lm_d_b (task landmarks_d), in their own colours (tint white): La Chascona, the Museo
Nacional de Historia Natural, the Museo de la Memoria, the Basilica de Lourdes. References (look only):
MAIN/data/landmark_refs/d<nn>_<key>/."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands import lm_mid_util as U
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas, F, sd_box, sd_circle, sd_segment

CHAS_BLUE = (0.10, 0.30, 0.72)          # La Chascona's cobalt blue
CHAS_WHITE = (0.94, 0.94, 0.92)
BOULDERS = ((0.36, 0.36, 0.37), (0.30, 0.29, 0.28), (0.44, 0.43, 0.42), (0.27, 0.28, 0.31))   # grey river stones
MN_CREAM = (0.92, 0.90, 0.84)           # the museum's white-cream render
MN_TRIM = (0.96, 0.95, 0.91)
COPPER = (0.30, 0.45, 0.38)             # the Memoria's oxidised copper mesh
LO_CREAM = (0.90, 0.82, 0.62)           # Lourdes' cream render
LO_STONE = (0.78, 0.70, 0.56)
LO_BLUE = (0.62, 0.78, 0.86)            # its pale blue doors


# ---------------------------------------------------------------------------------------------------- Chascona

@band(period=2)
def ld_chas_house(c: Canvas, b, var):
    """La Chascona. Bay 0: the street house, cobalt-blue render over a base of grey river boulders, a white lattice
    door and a white grille window, a small square window above. Bay 1: the upper house, blue horizontal boards, a
    band of big windows in white frames, a white railing at the top like a ship's."""
    w, h = c.w_m, c.h_m
    bw = w / 2
    # bay 0
    U.wall(c, CHAS_BLUE, _seed(c, "w0"), mottle=0.05, streak=0.05)
    U.rubble(c, 0, 0, bw, 2.6, _seed(c, "rb"), colors=BOULDERS, mortar=(0.45, 0.44, 0.42))
    for x0, x1, z0, z1 in ((0.8, 1.8, 0.0, 2.3), (3.0, 4.2, 0.4, 2.2)):
        c.rect(x0, z0, x1, z1, color=CHAS_WHITE, height=-0.05)
        reg = c.region(x0 + 0.08, z0 + 0.08, x1 - 0.08, z1 - 0.08)
        if reg is not None:
            lat = (np.abs(((reg.X + reg.Z) / 0.22) % 1.0 - 0.5) < 0.12) | (np.abs(((reg.X - reg.Z) / 0.22) % 1.0
                                                                               - 0.5) < 0.12)
            c.apply(reg, reg.cov * (~lat).astype(F), color=(0.10, 0.10, 0.11), height=-0.15)
    P.window(c, 1.2, 3.7, 2.4, 5.0, _seed(c, "cw"), frame_col=CHAS_WHITE, nx=1)
    P.grille(c, 1.2, 3.7, 2.4, 5.0, style="diamond", color=CHAS_WHITE, seed=_seed(c, "gr"))
    P.window(c, 3.4, 3.9, 4.2, 4.8, _seed(c, "cw2"), frame_col=CHAS_WHITE, nx=0)
    c.rect(0, h - 0.35, bw, h, color=CHAS_WHITE, height=0.08)
    # bay 1
    x0 = bw
    reg = c.region(x0, 0, w, h)
    if reg is not None:
        boards = 0.88 + 0.12 * ((reg.Z / 0.18) % 1.0 > 0.12)
        c.apply(reg, reg.cov, color=np.asarray(CHAS_BLUE, F)[None, None, :] * boards[..., None] * 1.05)
    U.rubble(c, x0, 0, w, 1.2, _seed(c, "rb1"), colors=BOULDERS, mortar=(0.45, 0.44, 0.42))
    for i in range(2):
        xa = x0 + 0.4 + i * 2.3
        P.window(c, xa, 2.0, xa + 2.0, 4.6, _seed(c, "bw", i), frame_col=CHAS_WHITE, nx=2, depth=0.1,
                 interior="curtain")
    P.railing(c, x0, w, h - 1.3, h - 0.1, pitch=0.9, bar=0.05, rail=0.06, color=CHAS_WHITE, height=0.2, style="diag")
    c.rect(x0, h - 1.45, w, h - 1.3, color=CHAS_WHITE, height=0.1)


# ---------------------------------------------------------------------------------------------------- MNHN

@band
def ld_mnhn_wing(c: Canvas, b, var):
    """The museum's wings: white-cream render, rusticated ground floor with round-arched windows, upper windows
    with balconettes and moulded surrounds, pilasters between the bays, a cornice and a balustrade."""
    w, h = c.w_m, c.h_m
    B.base(c, MN_CREAM, _seed(c, "w"), grime=0.12)
    P.rustication(c, 0, 0, w, 5.6, course=0.5)
    B.plinth(c, 0.8, P.scale(MN_CREAM, 0.85), _seed(c, "pl"))
    for k in range(2):
        cx = k * w / 2 + w / 4
        B.arch_window(c, cx - 0.8, cx + 0.8, 1.4, 3.9, _seed(c, "g", k), MN_TRIM, t=0.18)
        P.window(c, cx - 0.75, 7.0, cx + 0.75, 9.8, _seed(c, "u", k), frame_col=(0.85, 0.85, 0.82), nx=1, nz=1)
        P.hood(c, cx - 1.0, cx + 1.0, 10.0)
        P.railing(c, cx - 0.85, cx + 0.85, 6.9, 7.8, pitch=0.12, style="bulge", height=0.2)
        B.column(c, k * w / 2, 5.8, 10.9, 0.55, MN_TRIM, capital=0.4)
    B.string(c, 5.6, MN_TRIM, h=0.3)
    B.cornice(c, 10.9, MN_TRIM, h=0.8)
    U.balustrade(c, 0, w, 11.9, h, MN_TRIM, pitch=0.3)
    P.streaks(c, 0, w, 10.9, 3.0, 0.10, _seed(c, "st"))


@band
def ld_mnhn_portico(c: Canvas, b, var):
    """Its portico: four giant fluted columns in antis between pilastered piers, a balcony between them on the upper
    storey, three doors behind, an entablature and a plain attic over it all."""
    w, h = c.w_m, c.h_m
    B.base(c, MN_CREAM, _seed(c, "w"), grime=0.10)
    B.plinth(c, 1.0, P.scale(MN_CREAM, 0.85), _seed(c, "pl"))
    c.rect(3.2, 1.0, w - 3.2, 14.0, color=(0.55, 0.54, 0.50), height=-1.4)          # the deep porch in shade
    for i, x in enumerate((w / 2 - 3.2, w / 2, w / 2 + 3.2)):
        B.opening(c, lambda X, Z, x=x: sd_box(X, Z, x, 2.6, 0.8, 1.6), x - 0.8, 1.0, x + 0.8, 4.2,
                  _seed(c, "d", i), fill="door", color=(0.40, 0.26, 0.14), depth=1.5)
        P.window(c, x - 0.7, 7.6, x + 0.7, 10.6, _seed(c, "pw", i), nx=1, depth=1.5, sill=False)
    P.railing(c, 3.2, w - 3.2, 6.6, 7.6, pitch=0.25, color=MN_TRIM, height=-1.0, style="plain")
    c.rect(3.2, 6.4, w - 3.2, 6.6, color=MN_TRIM, height=-0.9)
    for x in (w / 2 - 4.8, w / 2 - 1.6, w / 2 + 1.6, w / 2 + 4.8):
        B.column(c, x, 1.0, 13.0, 1.1, MN_TRIM, proj=0.5, capital=0.9, base_h=0.6, fluted=True)
    for x in (1.6, w - 1.6):
        P.rustication(c, x - 1.4, 1.0, x + 1.4, 13.0, course=0.6)
        B.arch_window(c, x - 0.6, x + 0.6, 7.6, 9.8, _seed(c, "sw", x), MN_TRIM, t=0.14)
        B.niche(c, x - 0.55, x + 0.55, 2.0, 4.0, MN_TRIM)
    c.rect(0, 13.0, w, 14.6, color=MN_TRIM, height=0.25)
    B.cornice(c, 14.6, MN_TRIM, h=1.0)
    c.rect(0, 15.6, w, h, color=MN_CREAM, height=0.1)
    c.rect(2.5, 16.6, w - 2.5, 18.6, mul=0.96, height=0.12)            # the attic's panel (its lettering left out)
    c.rect(0, h - 0.35, w, h, color=MN_TRIM, height=0.15)
    P.streaks(c, 0, w, 14.6, 3.0, 0.10, _seed(c, "st"))


# ---------------------------------------------------------------------------------------------------- Memoria

@band
def ld_mem_mesh(c: Canvas, b, var):
    """The Museo de la Memoria's box: panels of green oxidised-copper mesh behind glass (a grid of 1.2 x 1.6 m
    panes, darker where it is thicker), crossed by pale diagonal struts at random-looking angles."""
    w, h = c.w_m, c.h_m
    seed = _seed(c, "m")

    def col(X, Z):
        n = noise.fbm_at(X, Z, 1.2, 0.8, seed, 4, w)
        g = noise.at(X, Z, 0.03, 0.03, seed + 1, w)
        return np.asarray(COPPER, F)[None, None, :] * (0.85 + 0.25 * n + 0.10 * g)[..., None]
    c.full(color=col, height=-0.05, rough=0.3)
    reg = c.region(0, 0, w, h)
    if reg is not None:
        grid = (((reg.X % 1.2) < 0.03) | ((reg.Z % 1.6) < 0.03))
        c.apply(reg, reg.cov * grid.astype(F), color=(0.55, 0.62, 0.58), height=0.0)
    struts = ((0.0, 0.0, 9.0, h), (4.0, h, 13.0, 0.0), (11.0, 0.0, 19.0, h), (15.0, h, 26.0, 2.0), (18.0, 0.0, 26.0, 9.0),
              (0.0, 9.0, 6.0, h), (20.0, h, 26.0, 11.0), (7.0, 0.0, 2.0, 7.0))
    for x0, z0, x1, z1 in struts:
        c.shape(lambda X, Z, a=(x0, z0, x1, z1): sd_segment(X, Z, a[0], a[1], a[2], a[3], 0.12), min(x0, x1) - 0.2,
                min(z0, z1) - 0.2, max(x0, x1) + 0.2, max(z0, z1) + 0.2, color=(0.74, 0.80, 0.76), height=0.06)
    c.rect(0, h - 0.3, w, h, color=(0.62, 0.68, 0.64), height=0.05)


@band
def ld_mem_base(c: Canvas, b, var):
    """Its recessed glazed base: dark glass between concrete piers, a pale soffit band at the top."""
    w, h = c.w_m, c.h_m
    c.full(color=(0.70, 0.70, 0.68), height=0.0)
    for k in range(2):
        x0 = k * w / 2
        P.glass(c, x0 + 0.4, 0.1, x0 + w / 2 - 0.1, h - 0.6, _seed(c, "g", k), depth=-0.15, interior="dark")
        P.bars(c, x0 + 0.4, 0.1, x0 + w / 2 - 0.1, h - 0.6, nx=2, color=(0.20, 0.21, 0.22), height=-0.1)
    c.rect(0, h - 0.6, w, h, color=(0.80, 0.80, 0.78), height=0.05)


# ---------------------------------------------------------------------------------------------------- Lourdes

def _deco_strip(c, x0, x1, z0, z1, seed):
    """A vertical Art Deco ornament strip: a recessed panel of interlaced lozenges."""
    c.rect(x0, z0, x1, z1, color=P.scale(LO_CREAM, 0.85), height=-0.08)
    reg = c.region(x0 + 0.05, z0, x1 - 0.05, z1)
    if reg is not None:
        u = (reg.X - x0) / max(x1 - x0, 1e-3) - 0.5
        v = (reg.Z / max(x1 - x0, 0.2)) % 1.0 - 0.5
        m = np.abs(np.abs(u) + np.abs(v) - 0.32) < 0.07
        c.apply(reg, reg.cov * m.astype(F), color=LO_CREAM, height=-0.02)


@band
def ld_lourdes_front(c: Canvas, b, var):
    """The basilica's front block: cream render, a great round-arched window of stained glass in a stone frame over
    pale blue doors, ornamental strips up the piers, a cross over the arch, stone side blocks with blazons."""
    w, h = c.w_m, c.h_m
    B.base(c, LO_CREAM, _seed(c, "w"), grime=0.10)
    cx = w / 2
    sdo = U.arch_sdf(cx - 6.0, cx + 6.0, 0.0, 15.0)
    c.shape(sdo, cx - 6.0, 0, cx + 6.0, 21.0, color=(0.80, 0.62, 0.55), height=0.06)        # the pink stone frame
    sd = U.arch_sdf(cx - 5.0, cx + 5.0, 4.6, 15.0)
    B.opening(c, sd, cx - 5.0, 4.6, cx + 5.0, 20.0, _seed(c, "sg"), fill="stained", depth=0.5)
    reg = c.region(cx - 5.0, 4.6, cx + 5.0, 20.0)
    if reg is not None:         # the window's grid of glass blocks
        grid = ((reg.X - cx) % 0.6 < 0.06) | (reg.Z % 0.6 < 0.06)
        a = np.clip(0.5 - sd(reg.X, reg.Z) * F(c.s), 0, 1) * grid
        c.apply(reg, a.astype(F), color=(0.55, 0.52, 0.48), height=-0.4)
    c.rect(cx - 3.0, 0.0, cx + 3.0, 4.2, color=LO_BLUE, height=-0.3)
    reg = c.region(cx - 3.0, 0.0, cx + 3.0, 4.2)
    if reg is not None:
        pan = (np.abs(((reg.X - cx) / 0.75) % 1.0 - 0.5) > 0.42) | (np.abs((reg.Z / 0.7) % 1.0 - 0.5) > 0.42)
        c.apply(reg, reg.cov * pan.astype(F), mul=0.8)
    c.rect(cx - 3.3, 4.2, cx + 3.3, 4.6, color=(0.80, 0.62, 0.55), height=0.1)
    for x in (cx - 7.2, cx + 6.4):
        _deco_strip(c, x, x + 0.8, 6.0, 20.0, _seed(c, "ds", x))
    c.rect(cx - 0.25, 21.4, cx + 0.25, 24.6, color=(0.80, 0.62, 0.55), height=0.15)
    c.rect(cx - 1.2, 23.2, cx + 1.2, 23.7, color=(0.80, 0.62, 0.55), height=0.15)
    for x0, x1 in ((0.0, cx - 7.6), (cx + 7.6, w)):
        U.ashlar(c, x0, 0, x1, 12.0, LO_STONE, _seed(c, "as", x0), bw=0.8, bh=0.45)
        mx = (x0 + x1) / 2
        c.rect(mx - 0.7, 7.0, mx + 0.7, 8.8, color=(0.40, 0.55, 0.70), height=0.05)
        c.shape(lambda X, Z, mx=mx: sd_circle(X, Z, mx, 7.9, 0.5), mx - 0.6, 7.3, mx + 0.6, 8.5, color=(0.88, 0.80, 0.55),
                height=0.08)
    c.rect(0, h - 0.4, w, h, color=P.scale(LO_CREAM, 1.04), height=0.1)
    P.streaks(c, 0, w, h - 0.4, 6.0, 0.10, _seed(c, "st"))


@band
def ld_lourdes_wall(c: Canvas, b, var):
    """Its nave walls: cream render over a band of stone, tall round-headed windows in pairs of coloured glass, a
    stepped cornice."""
    w, h = c.w_m, c.h_m
    B.base(c, LO_CREAM, _seed(c, "w"), grime=0.12)
    U.ashlar(c, 0, 0, w, 3.0, LO_STONE, _seed(c, "as"), bw=0.8, bh=0.45)
    for k in range(2):
        cx = k * w / 2 + w / 4
        for sx in (-0.75, 0.75):
            B.arch_window(c, cx + sx - 0.5, cx + sx + 0.5, 5.0, 10.5, _seed(c, "g", k, sx), P.scale(LO_CREAM, 0.92),
                          fill="stained", t=0.12, key=False)
        c.rect(k * w / 2, 3.0, k * w / 2 + 0.6, h - 1.4, color=P.scale(LO_CREAM, 1.03), height=0.12)
    for i, z in enumerate((h - 1.4, h - 0.9, h - 0.45)):
        c.rect(0, z, w, h if i == 2 else z + 0.5, color=P.scale(LO_CREAM, 1.02 + 0.02 * i), height=0.08 * (i + 1))
    P.streaks(c, 0, w, h - 1.4, 4.0, 0.12, _seed(c, "st"))


@band
def ld_lourdes_tower(c: Canvas, b, var):
    """Its campanile's shaft (stacked up the tower): cream render, a narrow ornamental strip up the middle between
    two slit windows, a round opening near the top of each stage, corner piers."""
    w, h = c.w_m, c.h_m
    B.base(c, LO_CREAM, _seed(c, "w"), grime=0.05)
    cx = w / 2
    _deco_strip(c, cx - 0.35, cx + 0.35, 0.0, h, _seed(c, "ds"))
    for sx in (-1.4, 1.4):
        c.rect(cx + sx - 0.15, 1.0, cx + sx + 0.15, 6.5, color=(0.12, 0.11, 0.10), height=-0.3)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, 8.2, 0.55), cx - 0.7, 7.5, cx + 0.7, 8.9, color=(0.10, 0.10, 0.10),
            height=-0.3)
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, cx, 8.2, 0.65)) - 0.08, cx - 0.8, 7.4, cx + 0.8, 9.0,
            color=P.scale(LO_CREAM, 1.05), height=0.05)
    for x in (0.0, w - 0.45):
        c.rect(x, 0, x + 0.45, h, color=P.scale(LO_CREAM, 1.03), height=0.1)
