"""Bands of the landmarks of task landmarks_c (sheets bne_urbiq_scl_lm_c_a, bne_urbiq_scl_lm_c_b), in their own colours (tint
white): the Terraza Neptuno on Cerro Santa Lucía, the Torres de Tajamar, Edificio Consorcio, CEPAL, the Claro Arena
(San Carlos de Apoquindo), the Club Hípico stands, Teatro Oriente. References (look only):
MAIN/data/landmark_refs/<nn>_<key>/refs.md."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.bands import lm_mid_util as U
from urbiq.textures.canvas import Canvas, F, sd_circle

NEP_CREAM = (0.86, 0.81, 0.66)          # the Neptuno pavilion's stucco: cream
NEP_YELLOW = (0.88, 0.70, 0.30)         # ... its ochre-yellow fields
TJ_CONC = (0.66, 0.64, 0.60)            # Tajamar: weathered grey-beige concrete
CO_WHITE = (0.90, 0.91, 0.91)           # Consorcio: white aluminium bands
CP_CONC = (0.68, 0.66, 0.62)            # CEPAL: board-marked concrete
HP_CREAM = (0.86, 0.82, 0.72)           # Club Hípico: cream render
TO_STONE = (0.80, 0.76, 0.67)           # Teatro Oriente: art deco stone render


def _arch(c, x0, x1, z0, zs, color=None, depth=0.35, mul=0.45):
    sd = U.arch_sdf(x0, x1, z0, zs)
    r = (x1 - x0) / 2
    c.shape(sd, x0, z0, x1, zs + r, mul=mul, height=-depth)
    if color is not None:
        U.recolor_shape(c, U.arch_sdf(x0 - 0.18, x1 + 0.18, z0, zs), x0 - 0.2, zs - 0.1, x1 + 0.2, zs + r + 0.2,
                        color)
    return sd


# ---------------------------------------------------------------------------------------------------- Neptuno

@band
def nep_pavilion(c: Canvas, b, var):
    """The Neptuno pavilion's upper front (two orders over the terrace): a big central arched niche (Neptune's group
    stands in front of it in the model), paired columns, arched side windows, balustraded cornice and a crest."""
    w, h = c.w_m, c.h_m
    U.wall(c, NEP_YELLOW, _seed(c, "w"), mottle=0.06, streak=0.06)
    cx = w / 2
    # cream frame: piers, entablatures
    for x0, x1 in ((0, 1.2), (w - 1.2, w), (cx - 3.4, cx - 2.2), (cx + 2.2, cx + 3.4)):
        c.rect(x0, 0, x1, h, color=NEP_CREAM, height=0.12, rough=0.85)
    for z0, z1 in ((0, 0.5), (7.2, 8.0), (h - 1.4, h - 0.6)):
        c.rect(0, z0, w, z1, color=NEP_CREAM, height=0.18, rough=0.85)
        c.rect(0, z0, w, z0 + 0.08, mul=0.7)
    # columns (paired, both sides of the niche and at the ends)
    for x in (0.55, 1.6, cx - 3.0, cx - 2.0, cx + 2.0, cx + 3.0, w - 1.6, w - 0.55):
        P.pilaster(c, x, 0.5, 7.2, w=0.42, proj=0.22, capital=0.45, base_h=0.35, fluted=True)
        U.recolor(c, x - 0.3, 0.5, x + 0.3, 7.2, NEP_CREAM)
    # the central niche (dark grotto behind the statue) and side arched windows
    _arch(c, cx - 1.7, cx + 1.7, 0.5, 4.6, NEP_CREAM, depth=0.8, mul=0.32)
    for sx in (-1, 1):
        x = cx + sx * 5.0
        _arch(c, x - 0.9, x + 0.9, 1.4, 4.6, NEP_CREAM, depth=0.4, mul=0.40)
        P.railing(c, x - 0.9, x + 0.9, 1.4, 2.3, color=(0.10, 0.10, 0.10))
    # upper order: small arched windows, balustrade attic
    for x in (2.6, cx - 1.0, cx + 1.0, w - 2.6):
        _arch(c, x - 0.45, x + 0.45, 8.6, 9.6, NEP_CREAM, depth=0.25, mul=0.5)
    U.balustrade(c, 0, w, h - 0.6, h, NEP_CREAM, pitch=0.3)
    # crest: a cartouche over the niche
    c.shape(lambda X, Z: sd_circle(X, Z, cx, 9.4, 1.1), cx - 1.2, 8.2, cx + 1.2, 10.6, color=NEP_CREAM, height=0.25)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, 9.4, 0.7), cx - 0.8, 8.6, cx + 0.8, 10.2, mul=0.85)
    for x in (0.6, w - 0.6, cx - 2.5, cx + 2.5):
        U.urn(c, x, h - 0.55, 0.55, NEP_CREAM)
    P.streaks(c, 0.2, w - 0.2, 7.2, 2.2, 0.10, _seed(c, "st"))


@band
def nep_side(c: Canvas, b, var):
    """The pavilion's sides and back: yellow field framed in cream, one arched window, the cornice."""
    w, h = c.w_m, c.h_m
    U.wall(c, NEP_YELLOW, _seed(c, "w"), mottle=0.06)
    c.rect(0, 0, 0.6, h, color=NEP_CREAM, height=0.1)
    c.rect(w - 0.6, 0, w, h, color=NEP_CREAM, height=0.1)
    for z0, z1 in ((0, 0.5), (7.2, 8.0), (h - 1.4, h - 0.6)):
        c.rect(0, z0, w, z1, color=NEP_CREAM, height=0.18)
    _arch(c, w / 2 - 0.8, w / 2 + 0.8, 1.6, 4.8, NEP_CREAM, depth=0.35, mul=0.42)
    U.balustrade(c, 0, w, h - 0.6, h, NEP_CREAM, pitch=0.3)


@band
def nep_grotto(c: Canvas, b, var):
    """The terrace's front wall under the balustrade: ochre-yellow render banded in cream, an arched grotto opening
    (dark, an iron grille) between rusticated cream piers; damp near the ground."""
    w, h = c.w_m, c.h_m
    U.wall(c, NEP_YELLOW, _seed(c, "w"), mottle=0.07, streak=0.06, grime_bottom=0.2)
    bw = w / 2
    for k in range(2):
        x0 = k * bw
        c.rect(x0, 0, x0 + 0.8, h, color=NEP_CREAM, height=0.14)
        P.rustication(c, x0, 0, x0 + 0.8, h, course=0.45)
        cx = x0 + bw / 2 + 0.4
        sd = _arch(c, cx - 1.2, cx + 1.2, 0.0, 2.6, NEP_CREAM, depth=0.6, mul=0.30)
        reg = c.region(cx - 1.2, 0, cx + 1.2, 3.8)
        if reg is not None:
            a = np.clip(0.5 - sd(reg.X, reg.Z) * F(c.s), 0, 1)
            bars = ((np.abs(((reg.X - cx) / 0.14) % 1.0 - 0.5) < 0.12) | (np.abs(reg.Z - 1.2) < 0.03))
            c.apply(reg, a * bars.astype(F), color=(0.08, 0.08, 0.08), height=-0.45)
    for z0, z1 in ((h - 0.55, h), (0.0, 0.35)):
        c.rect(0, z0, w, z1, color=NEP_CREAM, height=0.16)
    P.streaks(c, 0, w, h - 0.55, 1.6, 0.12, _seed(c, "st"))


@band
def nep_balus(c: Canvas, b, var):
    """A balustrade (the terrace's, the stairs'): cream balusters and rail on an ochre plinth, posts at the ends."""
    w, h = c.w_m, c.h_m
    c.full(color=(0.25, 0.25, 0.22), height=-0.2)
    c.rect(0, 0, w, 0.28, color=NEP_YELLOW, height=0.05)
    U.balustrade(c, 0, w, 0.28, h - 0.05, NEP_CREAM, pitch=0.26)
    c.rect(-0.16, 0, 0.16, h, color=NEP_CREAM, height=0.12)       # (a post on the seam: x wraps)
    c.rect(0, h - 0.12, w, h, color=NEP_CREAM, height=0.12)


# ---------------------------------------------------------------------------------------------------- Tajamar

def _tj_concrete(c, seed):
    U.wall(c, TJ_CONC, seed, mottle=0.08, streak=0.10)
    c.full(mul=lambda X, Z: 1 - 0.10 * np.clip(noise.fbm_at(X, Z, 0.5, 2.5, seed + 9, 3, c.w_m), 0, 1))


@band
def tj_front(c: Canvas, b, var):
    """Torres de Tajamar's long faces, two storeys: continuous concrete balcony parapets (a little paler, dirt
    streaks under them), the recessed flats behind in shadow, sliding windows, here and there a glazed-in balcony,
    a plant or an AC unit; slender cross-walls every bay."""
    w, h = c.w_m, c.h_m
    _tj_concrete(c, _seed(c, "w"))
    fh = h / 2
    for i, (k, x0, bw) in enumerate([(k, k * w / 2, w / 2) for k in range(2)]):
        for j in range(2):
            z = j * fh
            c.rect(x0 + 0.25, z + 1.0, x0 + bw - 0.05, z + fh, color=(0.18, 0.18, 0.18), height=-0.9)
            gl = var(k, "glazed", j) < 0.25
            P.slider(c, x0 + 0.5, z + 1.0, x0 + bw - 0.3, z + fh - 0.3, _seed(c, "win", k, j), panes=3,
                     depth=-0.9 if not gl else -0.1)
            c.rect(x0, z, x0 + bw, z + 1.05, color=P.scale(TJ_CONC, 1.06), height=0.05)
            c.rect(x0, z + 1.0, x0 + bw, z + 1.05, mul=1.1)
            P.streaks(c, x0 + 0.1, x0 + bw - 0.1, z, 0.9, 0.18, _seed(c, "st", k, j))
            if var(k, "plant", j) < 0.3:
                P.foliage(c, x0 + 0.6, z + 0.9, x0 + 1.6, z + 1.6, _seed(c, "pl", k, j))
            if var(k, "ac", j) < 0.25:
                P.ac_unit(c, x0 + bw - 1.2, z + 1.15, _seed(c, "ac", k, j))
        c.rect(x0, 0, x0 + 0.22, h, color=P.scale(TJ_CONC, 0.95), height=0.1)


@band
def tj_end(c: Canvas, b, var):
    """Their end walls: bare concrete with board marks and long rain streaks, a column of small windows."""
    w, h = c.w_m, c.h_m
    P.concrete(c, 0, 0, w, h, _seed(c, "c"), color=TJ_CONC, board=0.35, ties=None)
    c.full(mul=lambda X, Z: 1 - 0.12 * np.clip(noise.fbm_at(X, Z, 0.4, 3.0, 5, 3, w), 0, 1))
    for k in range(2):
        x = k * w / 2 + w / 4
        for j in range(2):
            P.window(c, x - 0.45, j * h / 2 + 1.1, x + 0.45, j * h / 2 + 2.2, _seed(c, "w", k, j), nx=0)


# ---------------------------------------------------------------------------------------------------- Consorcio

@band
def co_green(c: Canvas, b, var):
    """Edificio Consorcio's curved front, four storeys: three behind a steel mesh screen grown over with creepers
    (dense green, autumn reds and gaps where the steel and the glass show) on white floor edges, then a white
    storey with a band of square windows."""
    w, h = c.w_m, c.h_m
    fh = h / 4
    c.full(color=(0.16, 0.20, 0.22), height=-0.3, rough=0.2)          # the glass behind the screen
    seed = _seed(c, "g")
    leaf = np.asarray((0.26, 0.40, 0.17), F)
    red = np.asarray((0.45, 0.22, 0.12), F)

    bw = w / 2          # (the creepers repeat every bay, as the test of bands asks)

    def gcol(X, Z):
        n = noise.fbm_at(X, Z, 0.35, 0.5, seed, 4, bw)
        m = noise.fbm_at(X, Z, 1.5, 1.5, seed + 1, 3, bw)
        g = noise.at(X, Z, 0.05, 0.05, seed + 2, bw)
        t = np.clip(m * 1.2 + 0.2, 0, 1)[..., None] * 0.35
        return (leaf * (1 - t) + red * t) * (0.65 + 0.55 * np.clip(n + 0.5, 0, 1.2) + 0.2 * g)[..., None]

    def galpha(X, Z):
        n = noise.fbm_at(X, Z, 0.6, 0.9, seed + 3, 4, bw)
        return np.clip((n + 0.85) * 3.0, 0, 1)
    for j in range(3):
        z = j * fh
        c.rect(0, z, w, z + 0.45, color=CO_WHITE, height=0.05)
        reg = c.region(0, z + 0.45, w, z + fh)
        if reg is not None:
            # steel mesh first, creepers over it
            mesh = ((reg.X % (bw / 8)) < 0.04) | ((reg.Z % 0.6) < 0.04)
            c.apply(reg, reg.cov * mesh.astype(F), color=(0.55, 0.57, 0.58), height=0.1)
            c.apply(reg, (reg.cov * galpha(reg.X, reg.Z)).astype(F), color=gcol, height=0.25, rough=0.9)
    z = 3 * fh
    c.rect(0, z, w, h, color=CO_WHITE, height=0.05, rough=0.4)
    n = 6
    for i in range(n):
        x0 = i * w / n + 0.25
        P.window(c, x0, z + 0.9, x0 + w / n - 0.5, z + 2.6, _seed(c, "w", i % 3), depth=0.08, frame_col=(0.8, 0.8, 0.8),
                 nx=0, interior="blind", sill=False)


@band
def co_side(c: Canvas, b, var):
    """Its flat back and ends: white aluminium panels, strip windows in grey glass."""
    w, h = c.w_m, c.h_m
    c.full(color=CO_WHITE, height=0.0, rough=0.4)
    for k in range(2):
        x0 = k * w / 2
        c.rect(x0, 0, x0 + 0.02, h, mul=0.8)
        P.glass(c, x0 + 0.2, 1.0, x0 + w / 2 - 0.2, h - 0.6, _seed(c, "g", k), depth=-0.06, interior="blind",
                tint=(0.8, 0.88, 0.92))
        P.bars(c, x0 + 0.2, 1.0, x0 + w / 2 - 0.2, h - 0.6, nx=2, color=(0.82, 0.82, 0.82), height=0.02)


# ---------------------------------------------------------------------------------------------------- CEPAL

@band
def cp_ring(c: Canvas, b, var):
    """CEPAL's square ring (Duhart, 1966): an open, shaded ground floor on round concrete pilotis, then two storeys
    behind a deep concrete brise-soleil of vertical fins and horizontal ledges, a plain parapet band."""
    w, h = c.w_m, c.h_m
    P.concrete(c, 0, 0, w, h, _seed(c, "c"), color=CP_CONC, board=0.2, ties=None)
    c.rect(0, 0, w, 3.6, color=(0.12, 0.12, 0.12), height=-1.5, rough=0.6)        # the shaded open ground floor
    P.glass(c, 0, 0.3, w, 3.0, _seed(c, "gl"), depth=-1.6, interior="dark", refl=0.6)
    for k in range(2):
        x = k * w / 2 + w / 4
        c.rect(x - 0.3, 0, x + 0.3, 3.6, color=P.scale(CP_CONC, 1.05), height=0.2)
        c.rect(x + 0.1, 0, x + 0.3, 3.6, mul=0.7)
    z0 = 3.6
    c.rect(0, z0, w, z0 + 0.6, color=CP_CONC, height=0.3)
    for j in range(2):
        z = z0 + 0.6 + j * 3.4
        c.rect(0, z, w, z + 3.0, color=(0.15, 0.16, 0.17), height=-0.9)
        P.glass(c, 0, z + 0.2, w, z + 2.9, _seed(c, "g", j), depth=-0.9, interior="blind")
        c.rect(0, z + 2.9, w, z + 3.4, color=CP_CONC, height=0.4)
        c.rect(0, z + 2.9, w, z + 2.98, mul=0.55)
        for i in range(8):
            x = i * w / 8
            c.rect(x, z, x + 0.18, z + 2.9, color=P.scale(CP_CONC, 1.04), height=0.5)
            c.rect(x + 0.12, z, x + 0.18, z + 2.9, mul=0.7)
    P.streaks(c, 0, w, h - 1.0, 2.0, 0.14, _seed(c, "st"))


# ---------------------------------------------------------------------------------------------------- Claro Arena

@band
def ca_facade(c: Canvas, b, var):
    """The Claro Arena's outer skin (2025): a screen of white vertical slats over the dark stair halls, a dark
    plinth with openings at the concourse level."""
    w, h = c.w_m, c.h_m
    c.full(color=(0.10, 0.11, 0.13), height=-0.4, rough=0.5)
    for k in range(4):
        x0 = k * w / 4
        c.rect(x0 + 0.5, 0, x0 + w / 4 - 0.5, 3.2, color=(0.05, 0.05, 0.06), height=-0.8)
        if var(k, "gate") < 0.5:
            P.metal_gate(c, x0 + 0.6, 0, x0 + w / 4 - 0.6, 3.0, (0.20, 0.22, 0.25), _seed(c, "gt", k))
    n = 40
    for i in range(n):
        x = i * w / n
        c.rect(x, 3.6, x + 0.12, h, color=(0.92, 0.93, 0.94), height=0.3, rough=0.5)
        c.rect(x + 0.08, 3.6, x + 0.12, h, mul=0.75)
    c.rect(0, 3.2, w, 3.6, color=(0.85, 0.86, 0.87), height=0.2)


@band
def ca_fascia(c: Canvas, b, var):
    """The roof's edge: black metal fascia with a thin light line and gutters."""
    w, h = c.w_m, c.h_m
    c.full(color=(0.07, 0.07, 0.08), height=0.0, rough=0.4)
    c.rect(0, h * 0.30, w, h * 0.33, color=(0.55, 0.60, 0.70), height=0.02)
    for k in range(2):
        c.rect(k * w / 2, 0, k * w / 2 + 0.03, h, mul=0.6)


# ---------------------------------------------------------------------------------------------------- Club Hípico

@band
def hp_palace(c: Canvas, b, var):
    """The Club Hípico stands' walls (Josué Smith Solar, 1923): cream render, three tiers of arched loggias with
    balustrades, piers between them, a cornice."""
    w, h = c.w_m, c.h_m
    U.wall(c, HP_CREAM, _seed(c, "w"), mottle=0.05, streak=0.06, grime_bottom=0.15)
    for k in range(2):
        x0 = k * w / 2
        bw = w / 2
        c.rect(x0, 0, x0 + 0.7, h, color=P.scale(HP_CREAM, 1.03), height=0.15)
        for j, (z0, zs) in enumerate(((0.3, 3.4), (5.6, 8.2), (10.4, 12.8))):
            for q in range(2):
                xa = x0 + 0.9 + q * (bw - 1.0) / 2
                _arch(c, xa + 0.1, xa + (bw - 1.0) / 2 - 0.1, z0, zs, None, depth=0.6, mul=0.35)
            if j > 0:
                U.balustrade(c, x0 + 0.7, x0 + bw, z0, z0 + 1.0, HP_CREAM, pitch=0.28)
    for z in (5.0, 9.9, h - 1.2):
        c.rect(0, z, w, z + 0.5, color=P.scale(HP_CREAM, 1.04), height=0.2)
        c.rect(0, z, w, z + 0.08, mul=0.65)
    P.streaks(c, 0, w, h - 1.2, 2.5, 0.12, _seed(c, "st"))


@band
def hp_tower(c: Canvas, b, var):
    """A tower's upper stage: paired arched openings, pilasters at the corners, a heavy cornice."""
    w, h = c.w_m, c.h_m
    U.wall(c, HP_CREAM, _seed(c, "w"), mottle=0.05, streak=0.07)
    c.rect(0, 0, 0.6, h, color=P.scale(HP_CREAM, 1.04), height=0.15)
    c.rect(w - 0.6, 0, w, h, color=P.scale(HP_CREAM, 1.04), height=0.15)
    for x in (w / 2 - 1.1, w / 2 + 1.1):
        _arch(c, x - 0.8, x + 0.8, 2.0, 5.6, None, depth=0.5, mul=0.30)
    c.rect(0, h - 1.4, w, h - 0.6, color=P.scale(HP_CREAM, 1.05), height=0.35)
    c.rect(0, h - 1.4, w, h - 1.3, mul=0.6)
    U.balustrade(c, 0, w, h - 0.6, h, HP_CREAM, pitch=0.3)


@band
def hp_front(c: Canvas, b, var):
    """The stands' track side above the terraces: the boxes behind slim iron columns, railings, dark interior."""
    w, h = c.w_m, c.h_m
    c.full(color=(0.14, 0.13, 0.12), height=-1.0, rough=0.7)
    bw = w / 2
    for k in range(2):
        x0 = k * bw
        P.glass(c, x0 + 0.4, h / 2 + 1.4, x0 + bw - 0.2, h - 0.3, _seed(c, "g"), depth=-0.8, interior="dark",
                refl=0.5)
        for z in (0.0, h / 2):
            c.rect(x0, z, x0 + bw, z + 0.4, color=HP_CREAM, height=0.1)
            P.railing(c, x0, x0 + bw, z + 0.4, z + 1.4, color=(0.88, 0.88, 0.86), pitch=bw / 26)
        for x in (x0, x0 + bw / 2):
            c.rect(x, 0, x + 0.2, h, color=(0.85, 0.84, 0.80), height=0.1)


# ---------------------------------------------------------------------------------------------------- Teatro Oriente

@band
def to_front(c: Canvas, b, var):
    """Teatro Oriente's curved front (1935, art deco): stone render, a dark plinth of doors and showcases under the
    marquee, three storeys of tall windows with iron grilles between fluted strip pilasters, a stepped cornice."""
    w, h = c.w_m, c.h_m
    U.wall(c, TO_STONE, _seed(c, "w"), mottle=0.05, streak=0.06)
    c.rect(0, 0, w, 4.4, color=(0.18, 0.15, 0.12), height=-0.3)
    P.shopfront(c, 0.3, 0.0, w - 0.3, 3.8, _seed(c, "sf"), frame_col=(0.55, 0.42, 0.20), door=True, mullions=2,
                lit=0.7)
    c.rect(0, 4.4, w, 5.0, color=P.scale(TO_STONE, 1.03), height=0.1)
    for j, z0 in enumerate((5.6, 8.9, 12.0)):
        x0, x1 = w / 2 - 0.85, w / 2 + 0.85
        P.window(c, x0, z0, x1, z0 + 2.3, _seed(c, "w", j), frame_col=(0.12, 0.12, 0.12), nx=1, nz=2,
                 interior="dark")
        P.grille(c, x0 + 0.05, z0 + 0.05, x1 - 0.05, z0 + 2.25, seed=_seed(c, "gr", j))
    for x in (0.25, w - 0.25):
        P.pilaster(c, x, 5.0, h - 1.6, w=0.5, proj=0.12, capital=0.0, base_h=0.0, fluted=True)
        U.recolor(c, x - 0.3, 5.0, x + 0.3, h - 1.6, TO_STONE)
    c.rect(0, 11.4, w, 11.7, color=P.scale(TO_STONE, 1.03), height=0.12)
    for i, z in enumerate((h - 1.6, h - 1.3, h - 1.0)):        # the stepped cornice
        c.rect(0, z, w, z + 0.3, color=P.scale(TO_STONE, 1.0 + 0.02 * i), height=0.1 * (i + 1))
        c.rect(0, z, w, z + 0.05, mul=0.7)
    P.streaks(c, 0, w, h - 1.6, 3.0, 0.12, _seed(c, "st"))


@band
def to_side(c: Canvas, b, var):
    """Its side and back walls: the same render, plainer, a few small barred windows, grime low down."""
    w, h = c.w_m, c.h_m
    U.wall(c, TO_STONE, _seed(c, "w"), mottle=0.07, streak=0.08, grime_bottom=0.2)
    for k in range(2):
        x = k * w / 2 + w / 4
        if var(k, "win") < 0.6:
            P.window(c, x - 0.5, 9.0, x + 0.5, 10.4, _seed(c, "w", k), frame_col=(0.12, 0.12, 0.12))
        U.patches(c, k * w / 2, k * w / 2 + w / 2, 3.0, TO_STONE, _seed(c, "p", k), n=2)
    c.rect(0, h - 1.0, w, h - 0.6, color=P.scale(TO_STONE, 1.03), height=0.15)
