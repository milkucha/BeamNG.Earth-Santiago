"""Bands of sheet bne_urbiq_scl_lm_d_a (task landmarks_d), in their own colours (tint white): the Cementerio General's
entrance and the hemicycles of Plaza La Paz, La Vega Central, the Hipodromo Chile stands, the funicular's Pio Nono
station. References (look only): MAIN/data/landmark_refs/d<nn>_<key>/."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands import lm_mid_util as U
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas, F

OCHRE = (0.86, 0.68, 0.38)              # the cemetery entrance's render
OCHRE_TRIM = (0.92, 0.84, 0.64)
BRICK = (0.58, 0.34, 0.24)              # the hemicycles' exposed brick
VEGA_GREEN = (0.13, 0.36, 0.20)
VEGA_POST = (0.80, 0.56, 0.22)
HIP_CONC = (0.80, 0.79, 0.76)
FUNI_YELLOW = (0.93, 0.80, 0.30)
FUNI_WHITE = (0.94, 0.93, 0.90)


def _iron_grille(c, sdf, x0, z0, x1, z1, pitch=0.16):
    reg = c.region(x0, z0, x1, z1)
    if reg is None:
        return
    a = np.clip(0.5 - sdf(reg.X, reg.Z) * F(c.s), 0, 1)
    bars = (np.abs(((reg.X - x0) / pitch) % 1.0 - 0.5) < 0.1) | (np.abs(((reg.Z - z0) / 1.2) % 1.0 - 0.5) < 0.02)
    c.apply(reg, a * bars.astype(F), color=P.IRON, height=-0.1)


# ---------------------------------------------------------------------------------------------------- Cementerio

@band
def ld_cem_pavilion(c: Canvas, b, var):
    """The entrance pavilion's face: ochre render, a tall round-arched gateway (dark passage, an iron grille), paired
    pilasters either side, a cornice and a plain attic in a paler trim."""
    w, h = c.w_m, c.h_m
    B.base(c, OCHRE, _seed(c, "w"), grime=0.18)
    cx = w / 2
    B.plinth(c, 0.6, P.scale(OCHRE, 0.8), _seed(c, "pl"))
    sd = U.arch_sdf(cx - 2.2, cx + 2.2, 0.0, 5.0)
    c.shape(U.arch_sdf(cx - 2.6, cx + 2.6, 0.0, 5.0), cx - 2.6, 0, cx + 2.6, 7.7, color=OCHRE_TRIM, height=0.06)
    c.shape(sd, cx - 2.2, 0, cx + 2.2, 7.2, color=(0.12, 0.11, 0.10), height=-0.8)
    _iron_grille(c, sd, cx - 2.2, 0, cx + 2.2, 7.2)
    P.keystone(c, cx, 7.6, w=0.45, h=0.6)
    for x in (1.0, 2.0, w - 2.0, w - 1.0, cx - 3.4, cx + 3.4):
        B.column(c, x, 0.6, 8.0, 0.55, OCHRE_TRIM, capital=0.45)
    for sx in (-1, 1):
        x = cx + sx * 4.8
        B.arch_window(c, x - 0.6, x + 0.6, 2.6, 4.4, _seed(c, "win", sx), OCHRE_TRIM, fill="louvre")
    B.cornice(c, 8.0, OCHRE_TRIM, h=0.8)
    c.rect(0, 8.8, w, h, color=OCHRE_TRIM, height=0.04)
    c.rect(0, h - 0.18, w, h, color=P.scale(OCHRE_TRIM, 1.03), height=0.08)
    P.streaks(c, 0.2, w - 0.2, 8.0, 2.0, 0.10, _seed(c, "st"))


@band
def ld_cem_wing(c: Canvas, b, var):
    """The low wings: ochre render, an open round arch on piers in each bay (a dark passage behind), cornice and
    parapet in trim."""
    w, h = c.w_m, c.h_m
    B.base(c, OCHRE, _seed(c, "w"), grime=0.2)
    for k in range(2):
        x0 = k * w / 2
        cx = x0 + w / 4
        sd = U.arch_sdf(cx - 1.25, cx + 1.25, 0.0, 3.0)
        c.shape(U.arch_sdf(cx - 1.5, cx + 1.5, 0.0, 3.0), cx - 1.5, 0, cx + 1.5, 4.6, color=OCHRE_TRIM, height=0.04)
        c.shape(sd, cx - 1.25, 0, cx + 1.25, 4.3, color=(0.14, 0.13, 0.12), height=-1.2)
        reg = c.region(cx - 1.25, 0, cx + 1.25, 4.3)
        if reg is not None:     # light at the far end of the passage
            a = np.clip(0.5 - sd(reg.X, reg.Z) * F(c.s), 0, 1) * np.clip(1 - reg.Z / 3.0, 0, 1) * 0.5
            c.apply(reg, a.astype(F), color=(0.45, 0.42, 0.36))
        c.rect(x0, 0, x0 + 0.5, 4.8, color=OCHRE_TRIM, height=0.08)
    B.cornice(c, 5.1, OCHRE_TRIM, h=0.6)
    c.rect(0, h - 0.15, w, h, color=OCHRE_TRIM, height=0.06)
    P.streaks(c, 0, w, 5.1, 1.5, 0.12, _seed(c, "st"))


@band
def ld_cem_arcade(c: Canvas, b, var):
    """The hemicycles of Plaza La Paz: exposed red-brown brick, a round arch per bay on square piers (flower stalls
    in the shade behind, buckets of colour at the foot), a brick band and a plain parapet."""
    w, h = c.w_m, c.h_m
    P.brickwork(c, 0, 0, w, h, _seed(c, "br"))
    U.recolor(c, 0, 0, w, h, BRICK)
    for k in range(2):
        x0 = k * w / 2
        cx = x0 + w / 4
        sd = U.arch_sdf(cx - 1.4, cx + 1.4, 0.0, 3.2)
        c.shape(sd, cx - 1.4, 0, cx + 1.4, 4.6, color=(0.12, 0.10, 0.09), height=-1.0)
        reg = c.region(cx - 1.3, 0.0, cx + 1.3, 1.0)
        if reg is not None:     # the flowers for sale
            n = noise.at(reg.X, reg.Z, 0.12, 0.10, _seed(c, "fl", k), c.w_m)
            col = np.stack([0.45 + 0.25 * n, 0.22 + 0.25 * (1 - n), 0.20 + 0.12 * n], -1).astype(F)
            c.apply(reg, (reg.cov * (n > 0.45)).astype(F), color=col, height=-0.7)
        c.shape(lambda X, Z, cx=cx: np.abs(U.arch_sdf(cx - 1.4, cx + 1.4, 0.0, 3.2)(X, Z)) - 0.06,
                cx - 1.6, 3.0, cx + 1.6, 4.8, mul=0.8, height=0.02)
    c.rect(0, 5.3, w, 5.7, mul=0.85, height=0.05)
    c.rect(0, h - 0.25, w, h, mul=0.9, height=0.06)
    P.streaks(c, 0, w, 5.3, 2.0, 0.10, _seed(c, "st"))


# ---------------------------------------------------------------------------------------------------- La Vega

@band
def ld_vega_front(c: Canvas, b, var):
    """La Vega's long fronts under the canopy: the corrugated sheet wall above (5-8 m), below it the market in
    shade: ochre steel posts, green railings and gates, stalls with crates of fruit and vegetables."""
    w, h = c.w_m, c.h_m
    P.corrugated(c, 0, 5.0, w, h, pitch=0.2, color=(0.70, 0.71, 0.70), seed=_seed(c, "cg"), rust=0.15)
    c.rect(0, 0, w, 5.0, color=(0.10, 0.10, 0.09), height=-1.5, rough=0.8)
    for k in range(2):
        x0 = k * w / 2
        bw = w / 2
        for i in range(3):          # stalls: crates and produce in the shade
            sx = x0 + 0.5 + i * (bw - 1.0) / 3
            reg = c.region(sx, 0.0, sx + (bw - 1.0) / 3 - 0.3, 1.6)
            if reg is not None:
                n = noise.at(reg.X, reg.Z, 0.18, 0.14, _seed(c, "crate", k, i), c.w_m)
                hue = var(k, "hue", i)
                base = np.asarray((0.65, 0.30, 0.10) if hue < 0.33 else (0.30, 0.45, 0.12) if hue < 0.66 else
                                  (0.70, 0.55, 0.15), F)
                col = base[None, None, :] * (0.6 + 0.6 * n)[..., None]
                c.apply(reg, reg.cov, color=col, height=-1.2)
            c.rect(sx, 1.6, sx + (bw - 1.0) / 3 - 0.3, 1.7, color=(0.45, 0.35, 0.22), height=-1.1)
        P.railing(c, x0 + 0.4, x0 + bw - 0.4, 0.0, 2.4, pitch=0.14, color=VEGA_GREEN, height=0.05)
        c.rect(x0, 0, x0 + 0.35, 5.0, color=VEGA_POST, height=0.2)
        c.rect(x0 + 0.25, 0, x0 + 0.35, 5.0, mul=0.7)
    c.rect(0, 4.8, w, 5.0, color=(0.30, 0.30, 0.29), height=0.1)
    P.streaks(c, 0, w, h, 2.0, 0.10, _seed(c, "st"))


@band
def ld_vega_side(c: Canvas, b, var):
    """La Vega's ends and back: galvanised corrugated sheet over a painted block plinth, a roller shutter per bay,
    faded paint and posters near the ground."""
    w, h = c.w_m, c.h_m
    P.corrugated(c, 0, 2.4, w, h, pitch=0.2, color=(0.68, 0.69, 0.68), seed=_seed(c, "cg"), rust=0.25)
    P.block_plinth(c, 0, 0, w, 2.4, _seed(c, "pl"), color=(0.62, 0.66, 0.58))
    for k in range(2):
        x0 = k * w / 2
        P.roller_shutter(c, x0 + 0.8, 0, x0 + 3.2, 3.2, down=0.9 if var(k, "open") < 0.6 else 0.3,
                         seed=_seed(c, "rs", k))
        if var(k, "poster") < 0.5:
            c.rect(x0 + 3.4, 1.0, x0 + 3.8, 1.6, color=(0.80, 0.75, 0.60), height=0.01)
    U.tags(c, 0, w, 2.3, _seed(c, "tg"), n=4)
    P.streaks(c, 0, w, h, 3.0, 0.14, _seed(c, "st"))


# ---------------------------------------------------------------------------------------------------- Hipodromo

@band
def ld_hip_stand(c: Canvas, b, var):
    """The Hipodromo Chile stand's track side: three storeys (bottom one over the terraces' back) of glazed boxes
    behind white slab edges with glass and steel railings, slim mullions."""
    w, h = c.w_m, c.h_m
    c.full(color=HIP_CONC, height=0.0, rough=0.8)
    fh = h / 3
    for j in range(3):
        z = j * fh
        c.rect(0, z + 0.9, w, z + fh - 0.1, color=(0.10, 0.11, 0.12), height=-1.0)
        P.glass(c, 0, z + 1.0, w, z + fh - 0.3, _seed(c, "g", j), depth=-1.0, interior="blind", refl=1.2)
        for k in range(2):
            x0 = k * w / 2
            P.bars(c, x0, z + 1.0, x0 + w / 2, z + fh - 0.3, nx=3, color=(0.75, 0.76, 0.77), height=-0.9)
            c.rect(x0, z, x0 + 0.3, z + fh, color=HIP_CONC, height=0.05)
        c.rect(0, z, w, z + 0.9, color=P.scale(HIP_CONC, 1.05), height=0.1)
        P.railing(c, 0, w, z + 0.9, z + 1.9, pitch=0.6, color=(0.80, 0.80, 0.80), height=0.15)
        P.streaks(c, 0, w, z, 1.0, 0.12, _seed(c, "st", j))


@band
def ld_hip_back(c: Canvas, b, var):
    """Its back and ends: grey-white concrete, a stair tower's slot of glass per bay, small windows per storey,
    rain streaks."""
    w, h = c.w_m, c.h_m
    P.concrete(c, 0, 0, w, h, _seed(c, "c"), color=HIP_CONC, board=0.3, ties=None)
    for k in range(2):
        x0 = k * w / 2
        c.rect(x0 + 0.6, 0.0, x0 + 1.6, h - 1.0, color=(0.12, 0.13, 0.14), height=-0.2)
        P.glass(c, x0 + 0.7, 0.2, x0 + 1.5, h - 1.2, _seed(c, "sg", k), depth=-0.25, interior="dark")
        for j in range(3):
            z = j * h / 3 + 2.0
            P.window(c, x0 + 2.4, z, x0 + 4.2, z + 1.3, _seed(c, "w", k, j), nx=1, sill=False)
    P.streaks(c, 0, w, h, 4.0, 0.16, _seed(c, "st"))


# ---------------------------------------------------------------------------------------------------- funicular

@band
def ld_funi_front(c: Canvas, b, var):
    """The Pio Nono station: yellow render with white trims, three storeys: a pointed-arch doorway, small arched
    windows in pairs, a balcony on the middle storey, a white string course under the battlements."""
    w, h = c.w_m, c.h_m
    B.base(c, FUNI_YELLOW, _seed(c, "w"), grime=0.15)
    B.plinth(c, 0.7, P.scale(FUNI_YELLOW, 0.8), _seed(c, "pl"))
    cx = w / 2
    sd = B.pointed_sdf(cx - 1.1, cx + 1.1, 0.0, 2.4, k=1.0)
    c.shape(B.pointed_sdf(cx - 1.4, cx + 1.4, 0.0, 2.4, k=1.0), cx - 1.4, 0, cx + 1.4, sd.top + 0.4,
            color=FUNI_WHITE, height=0.05)
    B.opening(c, sd, cx - 1.1, 0, cx + 1.1, sd.top, _seed(c, "door"), fill="door", color=(0.30, 0.20, 0.12))
    for z0 in (4.2, 7.4):
        for x in (1.6, 3.0, w - 3.0, w - 1.6):
            B.arch_window(c, x - 0.45, x + 0.45, z0, z0 + 1.2, _seed(c, "w", x, z0), FUNI_WHITE, t=0.12, key=False)
    B.arch_window(c, cx - 0.8, cx + 0.8, 4.2, 5.6, _seed(c, "bw"), FUNI_WHITE, fill="door", t=0.14)
    c.rect(cx - 1.6, 4.0, cx + 1.6, 4.2, color=FUNI_WHITE, height=0.25)
    P.railing(c, cx - 1.6, cx + 1.6, 4.2, 5.1, pitch=0.12, color=P.IRON, height=0.25)
    B.string(c, 3.6, FUNI_WHITE, h=0.2)
    B.string(c, h - 0.9, FUNI_WHITE, h=0.3)
    for x in (0.0, w):
        B.quoins(c, x, 0.7, h - 0.9, FUNI_WHITE, side=1 if x == 0.0 else -1, long=0.5, short=0.3, course=0.35)
    P.streaks(c, 0, w, h - 0.9, 2.0, 0.12, _seed(c, "st"))
