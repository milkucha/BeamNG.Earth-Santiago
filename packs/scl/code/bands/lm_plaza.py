"""The buildings round Plaza de Armas that had no front of their own (bne_urbiq_scl_lm_plaza_a, _b): the Palacio
Arzobispal, the Parroquia del Sagrario, the Portal Fernandez Concha, the Edificio Comercial Edwards and the Portal
Bulnes (packs/scl/landmarks/palacio_arzobispal.yaml ... portal_bulnes_norte.yaml).

Walls and stone are drawn near-white so each landmark's tint (its YAML `colors`) gives the stone; the granite bases,
the cast iron, glass, timber and the Edwards' tile panels keep their own colours. Helpers are the Correo's and
Municipalidad's (lm_civic.py), which this reuses rather than redraws.

References (looked at only; MAIN/data/landmark_refs/50_plaza_de_armas/, Wikimedia Commons CC BY-SA, listed in its
sources.json): one photo of each front. What is drawn is the type of each storey (bay rhythm, openings, mouldings,
ironwork), not any photo's pixels. Unsure: the Bulnes' storeys and colour, the Edwards' exact tile pattern."""
import math

import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.bands.lm_civic import (GRANITE, IRON, TRIM, W, WOOD, _arch_win, _column, _entab, _pil, _plinth,
                                            _rect_win, _wall)
from urbiq.textures.bands.lm_mid_util import arch_sdf, balustrade, glass_in
from urbiq.textures.canvas import Canvas, sd_arch, sd_box, sd_circle, sd_poly, sd_segment

AMBER = (0.50, 0.30, 0.14)            # the Arzobispal's honey-coloured window frames
GREEN = P.WOOD_GREEN                  # the shutters of the Portal Fernandez Concha
CAST = (0.52, 0.52, 0.53)             # the Edwards' painted cast iron (the tint darkens it to the real grey)
TILE = ((0.90, 0.84, 0.58), (0.30, 0.42, 0.64))
DARK = (0.06, 0.06, 0.065)


def _arch_opening(c, cx, w, z0, zs, s, depth=0.5, frame=0.12):
    """A round-headed shop or arcade opening: a dark recess with shop glass at the back, an archivolt and keystone."""
    r = w / 2
    x0, x1 = cx - r, cx + r
    c.shape(lambda X, Z: sd_arch(X, Z, x0 - frame, x1 + frame, z0, zs), x0 - frame - 0.1, z0, x1 + frame + 0.1,
            zs + r + frame + 0.1, color=TRIM, height=0.05)
    c.shape(lambda X, Z: sd_arch(X, Z, x0, x1, z0, zs), x0, z0, x1, zs + r, color=DARK, height=-depth)
    glass_in(c, arch_sdf(x0 + 0.1, x1 - 0.1, z0 + 0.15, zs), x0, z0, x1, zs + r, s, depth=depth * 0.8, dark=0.8)
    c.rect(cx - 0.03, z0 + 0.15, cx + 0.03, zs + r - 0.1, color=P.ALU_BRONZE, height=-depth * 0.7)
    P.keystone(c, cx, zs + r + frame + 0.18, 0.32, 0.48, 0.1)


# ------------------------------------------------------------------------------------------------ Palacio Arzobispal

@band
def ar_ground(c: Canvas, b, var):
    """Palacio Arzobispal, ground storey (7 m, bays of 4.2 m): dark rusticated granite, a round-headed shop opening
    behind a cream archivolt in each bay, the cream balustraded gallery that carries the columns."""
    s = _seed(c, "arg")
    P.stone_panels(c, 0, 0, c.w_m, 6.0, (0.50, 0.50, 0.49), s, pw=1.4, ph=0.55, polished=False, height=0.05)
    P.rustication(c, 0, 0, c.w_m, 6.0, course=0.55, groove=0.06, depth=0.05)
    P.streaks(c, 0, c.w_m, 6.0, 2.0, 0.10, s + 1)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        _arch_opening(c, cx, 3.0, 0.35, 3.7, s + 5 * k)
    c.rect(0, 6.0, c.w_m, 6.14, color=TRIM, height=0.3)
    for k in range(b.bays):                        # (per bay, so the balusters repeat with the bay)
        balustrade(c, k * c.w_m / b.bays, (k + 1) * c.w_m / b.bays, 6.14, 7.0, TRIM, pitch=0.24, height=0.15)


@band
def ar_upper(c: Canvas, b, var):
    """Palacio Arzobispal, upper storey (9.6 m, bays of 4.2 m): a tall round-headed window in honey-coloured timber
    per bay between pairs of fluted columns with Corinthian capitals, an oculus over each window, the entablature."""
    s = _seed(c, "aru")
    _wall(c, s, grime=0.0)
    bw = c.w_m / b.bays
    for k in range(b.bays):
        cx = (k + 0.5) * bw
        _arch_win(c, cx, 1.3, 5.2, 2.0, s + 3 * k, grille=False, frame_t=0.14, keystone=False)
        c.shape(lambda X, Z, cx=cx: np.abs(sd_circle(X, Z, cx, 7.0, 0.3)) - 0.1, cx - 0.5, 6.5, cx + 0.5, 7.5,
                color=TRIM, height=0.1)
        c.shape(lambda X, Z, cx=cx: sd_circle(X, Z, cx, 7.0, 0.3), cx - 0.4, 6.6, cx + 0.4, 7.4, color=DARK,
                height=-0.3)
    for k in range(b.bays):                        # the columns stand in pairs on the bay lines
        for dx in (-0.62, 0.62):
            _column(c, k * bw + dx, 0.0, 7.6, 0.3, capital=0.7)
    _entab(c, 7.6, 1.5)


# ------------------------------------------------------------------------------------------------ Parroquia del Sagrario

@band
def sg_front(c: Canvas, b, var):
    """Parroquia del Sagrario, the front on the plaza (11.2 m, 32 m wide, one face): dark granite socle, coursed stone
    with four pilaster strips, an arched recess with an oculus over a window in each side bay, the central door
    in a columned frame under a lintel and a small oculus, the entablature and a balustrade."""
    s = _seed(c, "sgf")
    W_ = c.w_m
    _wall(c, s, grime=0.06, joints=0.62, rustic=False)
    _plinth(c, 1.5, s, (0.42, 0.42, 0.41))
    cxs = (W_ * 0.22, W_ * 0.78)
    for i, cx in enumerate(cxs):
        c.shape(lambda X, Z, cx=cx: np.abs(sd_arch(X, Z, cx - 2.7, cx + 2.7, 1.9, 6.4)) - 0.08, cx - 2.9, 1.8,
                cx + 2.9, 9.2, mul=0.8, height=-0.05)
        _rect_win(c, cx - 0.9, 2.0, cx + 0.9, 5.0, s + i, head="seg")
        c.shape(lambda X, Z, cx=cx: sd_circle(X, Z, cx, 7.0, 0.9), cx - 1.0, 6.0, cx + 1.0, 8.0, color=P.GLASS_IN,
                height=-0.3)
        c.shape(lambda X, Z, cx=cx: np.abs(sd_circle(X, Z, cx, 7.0, 1.0)) - 0.12, cx - 1.2, 5.8, cx + 1.2, 8.2,
                color=TRIM, height=0.1)
    cm = W_ / 2
    _door_frame(c, cm, s)
    for x in (W_ * 0.065, W_ * 0.375, W_ * 0.625, W_ * 0.935):
        _pil(c, x, 1.5, 9.0, 1.7, 0.5)
    _entab(c, 9.0, 1.0, dentil=False)
    c.rect(0, 10.0, W_, 10.12, color=TRIM, height=0.3)
    balustrade(c, 0, W_, 10.12, 11.2, TRIM, pitch=0.26, height=0.15)


def _door_frame(c, cx, s):
    """The Sagrario's door: an arched timber leaf between two columns, an entablature, a scrolled crest, an oculus."""
    c.shape(lambda X, Z: sd_arch(X, Z, cx - 1.2, cx + 1.2, 1.5, 3.2), cx - 1.2, 1.5, cx + 1.2, 4.4, color=DARK,
            height=-0.4)
    P.panelled_door(c, cx - 1.1, 1.5, cx + 1.1, 3.2, s, color=WOOD, leaves=2)
    c.shape(lambda X, Z: sd_arch(X, Z, cx - 1.1, cx + 1.1, 3.2, 3.2), cx - 1.1, 3.2, cx + 1.1, 4.3, color=WOOD,
            height=-0.3)
    for sg in (-1, 1):
        _column(c, cx + sg * 1.55, 1.5, 4.5, 0.2, capital=0.35, fluted=False)
    c.rect(cx - 2.0, 4.5, cx + 2.0, 5.1, color=TRIM, height=0.3)
    c.rect(cx - 2.2, 5.1, cx + 2.2, 5.3, color=TRIM, height=0.35)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, 6.8, 0.7), cx - 0.8, 6.0, cx + 0.8, 7.6, color=P.GLASS_IN, height=-0.3)
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, cx, 6.8, 0.78)) - 0.1, cx - 1.0, 5.8, cx + 1.0, 7.8, color=TRIM,
            height=0.1)
    c.rect(cx - 2.0, 5.5, cx + 2.0, 5.65, mul=0.9)


# ------------------------------------------------------------------------------------------------ Portal Fernandez Concha

@band
def fc_arcade(c: Canvas, b, var):
    """Portal Fernandez Concha, the arcade (5.2 m, bays of 3.3 m): grey granite piers, a round arch per bay over
    the shop fronts, keystones, the string course."""
    s = _seed(c, "fca")
    P.stone_panels(c, 0, 0, c.w_m, 4.9, (0.62, 0.61, 0.58), s, pw=1.1, ph=0.5, polished=False, height=0.05)
    P.rustication(c, 0, 0, c.w_m, 4.9, course=0.5, groove=0.05, depth=0.04)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        _arch_opening(c, cx, 2.3, 0.3, 2.9, s + 7 * k, depth=0.6, frame=0.14)
    P.streaks(c, 0, c.w_m, 4.9, 1.8, 0.10, s + 2)
    P.string_course(c, 4.9, 0.3, 0.1)


@band(period=2)
def fc_upper(c: Canvas, b, var):
    """Portal Fernandez Concha, an upper storey (3.3 m, bays of 3.3 m): a tall window with green shutters on a
    moulded surround; every second bay has an iron balconette; plain pilaster strips on the bay lines."""
    s = _seed(c, "fcu")
    _wall(c, s, grime=0.0, joints=0.0)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        P.surround(c, cx - 0.55, 0.55, cx + 0.55, 2.7, 0.14, 0.05)
        P.reveal(c, cx - 0.55, 0.55, cx + 0.55, 2.7, 0.25, 0.06)
        P.glass(c, cx - 0.5, 0.6, cx + 0.5, 2.65, s + k, depth=-0.3, interior="auto")
        P.frame(c, cx - 0.5, 0.6, cx + 0.5, 2.65, 0.05, WOOD, -0.2)
        c.rect(cx - 0.03, 0.6, cx + 0.03, 2.65, color=WOOD, height=-0.2)
        for sg in (-1, 1):                              # the shutters, folded back against the wall
            x0 = cx + sg * 0.55 if sg > 0 else cx - 1.0
            c.rect(x0, 0.6, x0 + 0.45, 2.65, color=GREEN, height=0.04)
            for z in np.arange(0.85, 2.6, 0.12):
                c.rect(x0 + 0.03, z, x0 + 0.42, z + 0.025, mul=0.7)
        if k % 2 == 0:
            P.railing(c, cx - 0.75, cx + 0.75, 0.45, 1.35, 0.11, 0.016, 0.035, color=IRON, height=0.25, style="bulge")
            c.rect(cx - 0.8, 0.38, cx + 0.8, 0.5, color=TRIM, height=0.3)
        _pil(c, x + 0.1, 0.0, 3.3, 0.35, 0.0)
    P.string_course(c, 0.0, 0.16, 0.06)


@band
def fc_top(c: Canvas, b, var):
    """Portal Fernandez Concha, the top storey and cornice (3.8 m, bays of 3.3 m): a smaller window per bay, scrolled
    brackets under a deep cornice, a balustrade along the roof edge."""
    s = _seed(c, "fct")
    _wall(c, s, grime=0.0)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        P.surround(c, cx - 0.5, 0.5, cx + 0.5, 1.9, 0.12, 0.04)
        P.window(c, cx - 0.5, 0.5, cx + 0.5, 1.9, s + k, depth=0.22, frame_col=WOOD, nx=1, nz=0)
    z = P.moulding(c, 2.2, [(0.12, 0.0, 0.16, 0.7, 0.9), (0.4, 0.16, 0.16, 0.98, 0.98), (0.12, 0.16, 0.34, 0.8, 1.0)])
    for k in range(int(round(c.w_m / 1.65))):                            # brackets, two to a bay
        bx = (k + 0.5) * 1.65
        c.rect(bx - 0.1, 2.3, bx + 0.1, 2.75, mul=0.85, height=0.3)
    c.rect(0, z, c.w_m, z + 0.1, color=TRIM, height=0.35)
    for k in range(b.bays):
        balustrade(c, k * c.w_m / b.bays, (k + 1) * c.w_m / b.bays, z + 0.1, 3.8, TRIM, pitch=0.24, height=0.15)


# ------------------------------------------------------------------------------------------------ Edificio Edwards

def _iron_col(c, x, z0, z1, w=0.2):
    c.rect(x - w / 2, z0, x + w / 2, z1, color=CAST, height=0.15, rough=0.5)
    c.rect(x - w / 2, z0, x - w / 2 + 0.03, z1, mul=1.12)
    c.rect(x + w / 2 - 0.04, z0, x + w / 2, z1, mul=0.8)
    c.rect(x - w * 0.85, z1 - 0.22, x + w * 0.85, z1, color=P.scale(CAST, 1.1), height=0.22, rough=0.5)
    c.rect(x - w * 0.85, z0, x + w * 0.85, z0 + 0.14, color=P.scale(CAST, 1.1), height=0.2, rough=0.5)


def _mosaic(c, x0, z0, x1, z1):
    """A narrow tile frieze: alternating yellow and blue lozenges on cream (own colours, no pattern copied)."""
    c.rect(x0, z0, x1, z1, color=TILE[0], height=0.03, rough=0.35)
    h = z1 - z0
    n = max(1, int(round((x1 - x0) / (h * 1.4))))
    p = (x1 - x0) / n
    for i in range(n):
        cx = x0 + (i + 0.5) * p
        c.shape(lambda X, Z, cx=cx: sd_poly(X, Z, [(cx - p * 0.36, z0 + h / 2), (cx, z0 + h * 0.9), (cx + p * 0.36, z0 + h / 2),
                                                   (cx, z0 + h * 0.1)]), cx - p / 2, z0, cx + p / 2, z1,
                color=TILE[1] if i % 2 == 0 else (0.82, 0.62, 0.20), height=0.04, rough=0.3)


@band
def ed_ground(c: Canvas, b, var):
    """Edificio Comercial Edwards, ground storey (4.4 m, bays of 3.2 m): a painted cast-iron frame, slender columns
    with cast capitals, big shop glazing under a transom of X-braced panes, a tile frieze at the top."""
    s = _seed(c, "edg")
    c.full(color=CAST, height=0.0, rough=0.5)
    P.plaster(c, s, base=CAST, mottle=0.03, streak=0.04, grime_bottom=0.15)
    bw = c.w_m / b.bays
    for k in range(b.bays):
        x = k * bw
        P.glass(c, x + 0.22, 0.55, x + bw - 0.22, 3.1, s + k, depth=-0.3, interior="auto", refl=0.8)
        P.frame(c, x + 0.22, 0.55, x + bw - 0.22, 3.1, 0.05, CAST, -0.2)
        c.rect(x + bw / 2 - 0.025, 0.55, x + bw / 2 + 0.025, 3.1, color=CAST, height=-0.2)
        x0, x1 = x + 0.22, x + bw - 0.22
        c.rect(x0, 3.2, x1, 3.85, color=P.GLASS_IN, height=-0.25, rough=0.1)
        for (a, b2) in (((x0, 3.2), (x1, 3.85)), ((x0, 3.85), (x1, 3.2))):                   # the X bracing
            c.shape(lambda X, Z, a=a, b2=b2: sd_segment(X, Z, a[0], a[1], b2[0], b2[1], 0.025), x0, 3.2, x1, 3.85,
                    color=CAST, height=-0.1, rough=0.5)
        c.rect(x0, 3.2, x1, 3.25, color=CAST, height=-0.1)
        c.rect(x0, 3.8, x1, 3.85, color=CAST, height=-0.1)
        c.rect(x + 0.2, 0.0, x + bw - 0.2, 0.55, color=P.scale(CAST, 0.85), height=0.05)
    for k in range(b.bays):
        _iron_col(c, k * bw, 0.0, 3.95)
    _mosaic(c, 0, 4.0, c.w_m, 4.35)
    c.rect(0, 4.35, c.w_m, 4.4, color=P.scale(CAST, 1.15), height=0.15)


@band
def ed_mid(c: Canvas, b, var):
    """Edificio Comercial Edwards, the principal storey (4.4 m, bays of 3.2 m): a tall round-headed iron window in
    each bay over an iron balconette, cast spandrel ornament between the arches, columns on the bay lines."""
    s = _seed(c, "edm")
    c.full(color=CAST, height=0.0, rough=0.5)
    P.plaster(c, s, base=CAST, mottle=0.03, streak=0.035, grime_bottom=0.0)
    bw = c.w_m / b.bays
    for k in range(b.bays):
        cx = (k + 0.5) * bw
        r = 1.0
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - r - 0.1, cx + r + 0.1, 0.7, 2.7), cx - r - 0.15, 0.7, cx + r + 0.15,
                3.9, color=P.scale(CAST, 1.12), height=0.05)
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - r, cx + r, 0.8, 2.7), cx - r, 0.8, cx + r, 3.7, color=P.GLASS_IN,
                height=-0.3, rough=0.1)
        glass_in(c, arch_sdf(cx - r + 0.05, cx + r - 0.05, 0.85, 2.7), cx - r, 0.8, cx + r, 3.7, s + k, depth=0.3)
        c.rect(cx - 0.025, 0.85, cx + 0.025, 3.6, color=CAST, height=-0.2)
        c.rect(cx - r + 0.05, 2.0, cx + r - 0.05, 2.04, color=CAST, height=-0.2)
        P.railing(c, cx - r - 0.05, cx + r + 0.05, 0.55, 1.4, 0.1, 0.014, 0.03, color=(0.12, 0.12, 0.13), height=0.25,
                  style="scroll")
        c.shape(lambda X, Z, cx=cx: sd_circle(X, Z, cx + 1.6 - 0.0, 3.5, 0.17), cx + 1.4, 3.3, cx + 1.8, 3.7,
                color=(0.84, 0.82, 0.78), height=0.12)
    for k in range(b.bays):
        _iron_col(c, k * bw, 0.0, 4.1, 0.16)
    c.rect(0, 0.0, c.w_m, 0.3, color=P.scale(CAST, 1.1), height=0.12)
    c.rect(0, 4.1, c.w_m, 4.4, color=P.scale(CAST, 1.1), height=0.15)


@band
def ed_top(c: Canvas, b, var):
    """Edificio Comercial Edwards, the top storey (3.8 m, bays of 3.2 m): a tall window with glazing bars on an iron
    balconette in each bay between cream tile panels with a blue and yellow border, a pedimented hood over it."""
    s = _seed(c, "edt")
    c.full(color=CAST, height=0.0, rough=0.5)
    P.plaster(c, s, base=CAST, mottle=0.03, streak=0.035, grime_bottom=0.0)
    bw = c.w_m / b.bays
    for k in range(b.bays):
        x = k * bw
        cx = x + bw / 2
        P.glass(c, cx - 0.6, 0.6, cx + 0.6, 2.9, s + k, depth=-0.3, interior="auto", refl=0.8)
        P.frame(c, cx - 0.6, 0.6, cx + 0.6, 2.9, 0.06, CAST, -0.2)
        P.bars(c, cx - 0.6, 0.6, cx + 0.6, 2.9, nx=1, nz=3, t=0.03, color=CAST, height=-0.2)
        P.railing(c, cx - 0.7, cx + 0.7, 0.4, 1.2, 0.1, 0.014, 0.03, color=(0.12, 0.12, 0.13), height=0.25)
        c.shape(lambda X, Z, cx=cx: sd_poly(X, Z, [(cx - 0.8, 2.95), (cx + 0.8, 2.95), (cx, 3.45)]), cx - 0.8, 2.9,
                cx + 0.8, 3.5, color=P.scale(CAST, 1.15), height=0.18)
        for sg in (-1, 1):
            px = cx + sg * (bw / 2 - 0.34)
            c.rect(px - 0.24, 0.6, px + 0.24, 3.0, color=TILE[1], height=0.03, rough=0.35)
            c.rect(px - 0.18, 0.66, px + 0.18, 2.94, color=TILE[0], height=0.05, rough=0.35)
    c.rect(0, 3.45, c.w_m, 3.8, color=P.scale(CAST, 1.15), height=0.2)
    _mosaic(c, 0, 3.2, c.w_m, 3.4)


# ------------------------------------------------------------------------------------------------ Portal Bulnes

@band
def bu_arcade(c: Canvas, b, var):
    """Portal Bulnes, the arcade storey (5.8 m, bays of 3.5 m): coursed pale stone, a round arch per bay on piers over
    the shop fronts, a keystone, the heavy string course under the first floor."""
    s = _seed(c, "bua")
    P.stone_panels(c, 0, 0, c.w_m, 5.4, (0.66, 0.65, 0.62), s, pw=1.2, ph=0.52, polished=False, height=0.05)
    P.rustication(c, 0, 0, c.w_m, 5.4, course=0.52, groove=0.05, depth=0.04)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        _arch_opening(c, cx, 2.5, 0.3, 3.3, s + 9 * k, depth=0.6, frame=0.15)
    P.streaks(c, 0, c.w_m, 5.4, 1.8, 0.10, s + 2)
    P.string_course(c, 5.4, 0.4, 0.12)


@band(period=2)
def bu_upper(c: Canvas, b, var):
    """Portal Bulnes, an upper storey (3.2 m, bays of 3.5 m): plain walling with a tall window in a plain surround
    per bay, an iron balconette in every second bay, flat pilaster strips on the bay lines."""
    s = _seed(c, "buu")
    _wall(c, s, grime=0.0)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        P.surround(c, cx - 0.7, 0.45, cx + 0.7, 2.7, 0.12, 0.04)
        P.window(c, cx - 0.7, 0.45, cx + 0.7, 2.7, s + k, depth=0.22, frame_col=WOOD, nx=1, nz=1)
        if k % 2 == 0:
            P.railing(c, cx - 0.8, cx + 0.8, 0.32, 1.2, 0.11, 0.016, 0.035, color=IRON, height=0.25)
        _pil(c, x + 0.05, 0.0, 3.2, 0.5, 0.0)
    P.string_course(c, 0.0, 0.14, 0.05)


@band
def bu_top(c: Canvas, b, var):
    """Portal Bulnes, the top storey and cornice (3.6 m, bays of 3.5 m): a smaller window per bay, a deep bracketed
    cornice and the parapet."""
    s = _seed(c, "but")
    _wall(c, s, grime=0.0)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        P.surround(c, cx - 0.6, 0.5, cx + 0.6, 1.9, 0.11, 0.04)
        P.window(c, cx - 0.6, 0.5, cx + 0.6, 1.9, s + k, depth=0.2, frame_col=WOOD, nx=1, nz=0)
    z = P.moulding(c, 2.2, [(0.14, 0.0, 0.2, 0.7, 0.9), (0.5, 0.2, 0.2, 0.97, 0.97), (0.14, 0.2, 0.45, 0.8, 1.0)])
    for k in range(int(round(c.w_m / 1.75))):
        bx = (k + 0.5) * 1.75
        c.rect(bx - 0.1, 2.3, bx + 0.1, 2.85, mul=0.85, height=0.35)
    c.rect(0, z, c.w_m, 3.6, color=TRIM, height=0.2)
    for x in np.arange(0.0, c.w_m, 3.5):                        # parapet piers
        c.rect(x - 0.18, z, x + 0.18, 3.6, mul=0.92, height=0.3)
