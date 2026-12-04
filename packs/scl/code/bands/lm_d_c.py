"""Bands of sheet bne_urbiq_scl_lm_d_c (task landmarks_d), in their own colours (tint white): the Escuela de Artes y Oficios
(USACH), the Estadio Nacional, the Monumental's stands, the Templo Votivo de Maipu, the Santander Arena, the Colegio
Pedro de Valdivia. References (look only): MAIN/data/landmark_refs/d<nn>_<key>/."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands import lm_mid_util as U
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas, F

EAO_CREAM = (0.90, 0.85, 0.70)          # painted brick
EAO_RED = (0.62, 0.17, 0.13)            # plinth and gallery ceilings
EAO_WOOD = (0.55, 0.36, 0.20)
NAC_WHITE = (0.93, 0.93, 0.91)
NAC_MAROON = (0.42, 0.16, 0.14)
MON_CONC = (0.72, 0.71, 0.68)
VO_CREAM = (0.88, 0.85, 0.76)           # the Templo Votivo's concrete
AR_WHITE = (0.90, 0.90, 0.89)
CP_WHITE = (0.94, 0.93, 0.91)
CP_RED = (0.66, 0.30, 0.22)


@band
def ld_eao_gallery(c: Canvas, b, var):
    """The Escuela de Artes y Oficios: two storeys of cream-painted brick over a red plinth, seen through timber
    galleries: wooden posts and beams, iron railings on the upper gallery, red-painted ceilings, round-arched doors
    below and tall wooden windows above."""
    w, h = c.w_m, c.h_m
    B.base(c, EAO_CREAM, _seed(c, "w"), grime=0.12)
    for z in np.arange(0.9, h, 0.0875 * 3):         # (painted brick: the courses show through the paint)
        c.rect(0, z, w, z + 0.012, mul=0.93, height=-0.002)
    c.rect(0, 0, w, 0.9, color=EAO_RED, height=0.02)
    c.rect(0, 4.6, w, 5.4, color=EAO_RED, height=0.0)
    for k in range(2):
        cx = k * w / 2 + w / 4
        B.arch_window(c, cx - 0.65, cx + 0.65, 0.2, 2.8, _seed(c, "d", k), (0.80, 0.72, 0.56), fill="door", t=0.12,
                      key=False)
        P.window(c, cx - 0.6, 5.8, cx + 0.6, 8.4, _seed(c, "u", k), frame_col=EAO_WOOD, nx=1, nz=2)
    c.rect(0, 4.3, w, 4.6, color=EAO_WOOD, height=0.5)
    c.rect(0, h - 0.6, w, h, color=EAO_RED, height=0.6)
    c.rect(0, h - 0.8, w, h - 0.6, color=EAO_WOOD, height=0.6)
    for k in range(4):
        x = k * w / 4 + 0.2
        c.rect(x - 0.1, 0, x + 0.1, h - 0.6, color=P.wood(c, EAO_WOOD, _seed(c, "p", k)), height=0.8)
        c.rect(x + 0.04, 0, x + 0.1, h - 0.6, mul=0.7)
    P.railing(c, 0, w, 5.4, 6.4, pitch=0.12, color=P.IRON, height=0.7)
    P.shade_band(c, 0, w, 4.3, 1.0, 0.3)
    P.shade_band(c, 0, w, h - 0.8, 1.2, 0.35)


@band
def ld_nac_wall(c: Canvas, b, var):
    """The Estadio Nacional's outer wall: white render, a band of maroon-framed windows high up, square entrance
    openings with gates below, the edges of the ramp slabs as white bands."""
    w, h = c.w_m, c.h_m
    B.base(c, NAC_WHITE, _seed(c, "w"), grime=0.2)
    for k in range(2):
        x0 = k * w / 2
        c.rect(x0 + 0.6, 0.0, x0 + 3.4, 3.8, color=(0.12, 0.12, 0.12), height=-0.8)
        P.metal_gate(c, x0 + 0.7, 0.0, x0 + 3.3, 3.4, (0.80, 0.80, 0.80), _seed(c, "g", k), style="ribs")
        for i in range(3):
            xa = x0 + 0.5 + i * 1.8
            c.rect(xa - 0.1, 8.6, xa + 1.5, 11.0, color=NAC_MAROON, height=0.02)
            P.glass(c, xa + 0.05, 8.75, xa + 1.35, 10.85, _seed(c, "w", k, i), depth=-0.1, interior="dark")
    for z in (6.2, 12.6):
        c.rect(0, z, w, z + 0.5, color=P.scale(NAC_WHITE, 1.03), height=0.15)
    P.streaks(c, 0, w, 12.6, 4.0, 0.12, _seed(c, "st"))
    P.streaks(c, 0, w, h, 3.0, 0.10, _seed(c, "st2"))


@band
def ld_monu_back(c: Canvas, b, var):
    """The Monumental's outer walls and the stands' backs: grey board-marked concrete, a gate or stair opening per
    bay, painted white and black panels (the club's colours) near the ground."""
    w, h = c.w_m, c.h_m
    P.concrete(c, 0, 0, w, h, _seed(c, "c"), color=MON_CONC, board=0.3, ties=None)
    for k in range(2):
        x0 = k * w / 2
        c.rect(x0 + 0.5, 0, x0 + 2.0, 2.6, color=(0.92, 0.92, 0.90), height=0.01)
        c.rect(x0 + 2.0, 0, x0 + 3.5, 2.6, color=(0.10, 0.10, 0.10), height=0.01)
        c.rect(x0 + 3.0, 0, x0 + 4.6, 3.4, color=(0.10, 0.10, 0.10), height=-0.6)
        P.metal_gate(c, x0 + 3.1, 0, x0 + 4.5, 3.2, (0.55, 0.56, 0.58), _seed(c, "gt", k))
    P.streaks(c, 0, w, h, 4.0, 0.15, _seed(c, "st"))
    U.tags(c, 0, w, 2.5, _seed(c, "tg"), n=4)


@band
def ld_votivo_tower(c: Canvas, b, var):
    """The Templo Votivo's tower front (52 m): cream concrete, a huge round-arched window of vertical glass strips
    in a deep reveal, the porch's projecting slab with a row of brackets over the dark doors."""
    w, h = c.w_m, c.h_m
    B.base(c, VO_CREAM, _seed(c, "w"), grime=0.08, streak=0.08)
    cx = w / 2
    so = U.arch_sdf(cx - 7.6, cx + 7.6, 11.0, 39.0)
    c.shape(so, cx - 7.6, 11.0, cx + 7.6, 46.6, mul=0.86, height=-0.6)
    sd = U.arch_sdf(cx - 6.0, cx + 6.0, 13.0, 39.0)
    reg = c.region(cx - 6.0, 13.0, cx + 6.0, 45.0)
    if reg is not None:
        a = np.clip(0.5 - sd(reg.X, reg.Z) * F(c.s), 0, 1)
        n = noise.at(reg.X, reg.Z, 0.25, 0.6, _seed(c, "sg"), w)
        strips = (np.abs(((reg.X - cx) / 0.8) % 1.0 - 0.5) > 0.40)
        cols = np.stack([0.25 + 0.12 * n, 0.30 + 0.10 * n, 0.36 + 0.06 * n], -1).astype(F)
        c.apply(reg, a, color=cols, height=-1.0, rough=0.15)
        c.apply(reg, a * strips.astype(F), color=(0.80, 0.78, 0.72), height=-0.8)
        rows = (np.abs((reg.Z / 1.6) % 1.0 - 0.5) > 0.47)
        c.apply(reg, a * rows.astype(F), color=(0.80, 0.78, 0.72), height=-0.8)
    c.rect(cx - 8.5, 9.2, cx + 8.5, 11.0, color=P.scale(VO_CREAM, 1.04), height=0.8)       # the porch slab
    for i in range(9):
        x = cx - 8.0 + i * 2.0
        c.rect(x - 0.25, 7.8, x + 0.25, 9.2, color=VO_CREAM, height=0.6)
    c.rect(cx - 7.0, 0.0, cx + 7.0, 7.6, color=(0.12, 0.11, 0.10), height=-1.2)
    for i in range(3):
        x = cx - 5.0 + i * 5.0
        c.rect(x - 1.6, 0.0, x + 1.6, 6.0, color=(0.25, 0.20, 0.17), height=-1.1)
    for x in (0.0, w - 1.0):
        c.rect(x, 0, x + 1.0, h, color=P.scale(VO_CREAM, 1.03), height=0.1)
    P.streaks(c, 0, w, 46.6, 10.0, 0.08, _seed(c, "st"))


@band
def ld_votivo_upper(c: Canvas, b, var):
    """The tower's upper stage: tall vertical slots between cream piers over a row of small square windows (the
    mirador)."""
    w, h = c.w_m, c.h_m
    B.base(c, VO_CREAM, _seed(c, "w"), grime=0.05)
    for i in range(7):
        x = 1.3 + i * (w - 2.6) / 6
        c.rect(x - 0.35, 3.0, x + 0.35, h - 1.2, color=(0.14, 0.14, 0.15), height=-0.5)
    for i in range(10):
        x = 0.7 + i * (w - 1.4) / 9
        c.rect(x - 0.3, 0.6, x + 0.3, 1.8, color=(0.20, 0.22, 0.25), height=-0.3)
    c.rect(0, 2.2, w, 2.6, color=P.scale(VO_CREAM, 1.04), height=0.15)


@band
def ld_votivo_wall(c: Canvas, b, var):
    """The temple's walls: cream concrete in stepped tiers, each tier with a row of square windows, vertical ribs
    between the bays."""
    w, h = c.w_m, c.h_m
    B.base(c, VO_CREAM, _seed(c, "w"), grime=0.10, streak=0.08)
    for t in range(4):
        z = 1.5 + t * 4.2
        c.rect(0, z - 0.4, w, z - 0.1, color=P.scale(VO_CREAM, 1.05), height=0.25)
        for k in range(3):
            cx = k * w / 3 + w / 6
            for sx in (-0.75, 0.75):
                c.rect(cx + sx - 0.45, z + 0.6, cx + sx + 0.45, z + 2.4, color=(0.18, 0.19, 0.21), height=-0.25)
    for k in range(3):
        c.rect(k * w / 3, 0, k * w / 3 + 0.35, h, color=P.scale(VO_CREAM, 1.03), height=0.2)
    P.streaks(c, 0, w, h, 4.0, 0.10, _seed(c, "st"))


@band
def ld_arena_wall(c: Canvas, b, var):
    """The Santander Arena's drum: white concrete fins every 2 m over dark glazed halls, an entrance per bay, a
    metal band at the top where the dome starts."""
    w, h = c.w_m, c.h_m
    c.full(color=(0.10, 0.11, 0.12), height=-0.6, rough=0.4)
    P.glass(c, 0, 0.4, w, h - 1.2, _seed(c, "g"), depth=-0.6, interior="dark", refl=1.1)
    for i in range(6):
        x = i * w / 6
        c.rect(x, 0, x + 0.45, h - 1.0, color=AR_WHITE, height=0.4)
        c.rect(x + 0.32, 0, x + 0.45, h - 1.0, mul=0.72)
    for k in range(2):
        x0 = k * w / 2 + 2.3
        c.rect(x0, 0, x0 + 1.6, 2.6, color=(0.05, 0.05, 0.06), height=-0.7)
    c.rect(0, h - 1.2, w, h, color=(0.70, 0.71, 0.72), height=0.2, rough=0.35)
    c.rect(0, 4.0, w, 4.4, color=AR_WHITE, height=0.3)


@band
def ld_cpdv_wall(c: Canvas, b, var):
    """The Colegio Pedro de Valdivia: two storeys of white render with brick-red strips at the floor lines, a
    classroom window per bay in aluminium on each storey, a grey plinth."""
    w, h = c.w_m, c.h_m
    B.base(c, CP_WHITE, _seed(c, "w"), grime=0.12)
    c.rect(0, 0, w, 0.5, color=(0.55, 0.55, 0.53), height=0.02)
    for z in (3.6, h - 0.5):
        c.rect(0, z, w, z + 0.5, color=CP_RED, height=0.05)
    for k in range(3):
        cx = k * w / 3 + w / 6
        for z in (1.0, 4.9):
            P.window(c, cx - 1.1, z, cx + 1.1, z + 1.8, _seed(c, "w", k, z), nx=2, depth=0.1, interior="blind")
    P.streaks(c, 0, w, h, 2.0, 0.08, _seed(c, "st"))
