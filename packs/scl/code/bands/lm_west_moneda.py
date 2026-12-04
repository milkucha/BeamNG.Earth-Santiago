"""Palacio de La Moneda (bne_urbiq_scl_lm_west_b), in its own colours (a white lime render, near-white stone trim,
black iron, dark timber).

References (MAIN/data/reference/landmarks/moneda/, c01-c06): Toesca's two-storey front, 5 m bays between stepped
pilaster strips running each storey; the ground storey tall, with a grilled window low and a window with an iron
balconette over it (the mezzanine) under a small cornice; the upper storey one French window with a balconette per
bay under a cornice hood; a full entablature, then a balustrade on pedestals with urn finials. The central blocks
of the north (Plaza de la Constitucion) and south (Plaza de la Ciudadania) fronts project, with paired Tuscan
columns round an arched portal (north) or three arches (south), an attic and a low pediment."""
import math

import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas, F, sd_arch

WHITE = (0.925, 0.92, 0.895)
STONE = (0.80, 0.79, 0.76)
IRON = (0.07, 0.07, 0.075)
WOOD = (0.30, 0.20, 0.13)


def _render(c, seed, grime=0.08, base=WHITE):
    P.plaster(c, seed, base=base, mottle=0.03, streak=0.05, grime_bottom=grime)
    for z in np.arange(0.55, c.h_m, 0.55):            # faint ashlar lines in the render (c03)
        c.rect(0, z - 0.008, c.w_m, z + 0.008, mul=0.95)


def _strip(c, x, z0, z1, w=0.95):
    """A stepped pilaster strip: a broad flat strip and a narrower one on it, lit left, shaded right."""
    c.rect(x - w / 2, z0, x + w / 2, z1, color=P.scale(WHITE, 1.0), height=0.06)
    c.rect(x - w / 2, z0, x - w / 2 + 0.03, z1, mul=1.05)
    c.rect(x + w / 2 - 0.05, z0, x + w / 2, z1, mul=0.82)
    c.rect(x - w * 0.32, z0, x + w * 0.32, z1, color=P.scale(WHITE, 1.01), height=0.12)
    c.rect(x + w * 0.32 - 0.05, z0, x + w * 0.32, z1, mul=0.84)


def _grilled(c, x0, z0, x1, z1, seed, lit=0.0):
    P.surround(c, x0, z0, x1, z1, 0.14, 0.05)
    P.reveal(c, x0, z0, x1, z1, 0.35, 0.08)
    P.glass(c, x0 + 0.1, z0 + 0.05, x1 - 0.06, z1 - 0.05, seed, depth=-0.4, interior="dark", refl=0.5, light=lit)
    P.bars(c, x0 + 0.1, z0 + 0.05, x1 - 0.06, z1 - 0.05, 1, 2, 0.05, WOOD, -0.35)
    P.grille(c, x0 + 0.02, z0 + 0.02, x1 - 0.02, z1 - 0.02, "plain", 0.14, 0.022, color=IRON, height=0.04)
    P.sill_ledge(c, x0 - 0.2, x1 + 0.2, z0, proj=0.08, seed=seed, stain=0.12)


def _balconette(c, x0, z0, x1, z1, seed, var_in):
    """A French window with timber frames behind an iron balconette on a stone slab (c03, c05)."""
    P.surround(c, x0, z0, x1, z1, 0.16, 0.05, ear=0.1)
    P.reveal(c, x0, z0, x1, z1, 0.3, 0.08)
    P.glass(c, x0 + 0.1, z0 + 0.05, x1 - 0.06, z1 - 0.05, seed, depth=-0.32, interior=var_in)
    P.frame(c, x0 + 0.1, z0 + 0.05, x1 - 0.06, z1 - 0.05, 0.07, WOOD, -0.25)
    xm = (x0 + x1) / 2
    c.rect(xm - 0.035, z0 + 0.05, xm + 0.035, z1 - 0.05, color=WOOD, height=-0.25)
    c.rect(x0 + 0.1, z1 - 0.65, x1 - 0.06, z1 - 0.58, color=WOOD, height=-0.25)
    c.rect(x0 - 0.35, z0 - 0.14, x1 + 0.35, z0, color=STONE, height=0.3)
    P.streaks(c, x0 - 0.3, x1 + 0.3, z0 - 0.14, 0.8, 0.14, seed)
    P.railing(c, x0 - 0.3, x1 + 0.3, z0, z0 + 0.95, 0.11, 0.016, 0.035, color=IRON, height=0.3, style="bulge")


@band
def mo_ground(c: Canvas, b, var):
    """The ground storey (9.5 m, bays 2 of 5 m): plinth, a grilled window, a cornice ledge, the mezzanine window
    with its balconette, stepped pilaster strips, the string course."""
    s = _seed(c, "g")
    _render(c, s)
    c.rect(0, 0, c.w_m, 0.6, color=STONE, height=0.08)
    c.rect(0, 0.6, c.w_m, 0.66, mul=1.06, height=0.09)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        sk = s + 41 * k
        _grilled(c, cx - 0.78, 1.15, cx + 0.78, 3.65, sk, lit=0.5 * (var(k, "lit") > 0.7))
        P.hood(c, cx - 1.05, cx + 1.05, 4.15, 0.18, 0.14)
        _balconette(c, cx - 0.68, 4.75, cx + 0.68, 7.2, sk + 3, P.pick(("dark", "curtain", "blind_half", "net"),
                                                                       s, k, var(k, "in")))
        if var(k, "ac") > 0.75:                      # split AC units on the balconettes (c05)
            P.ac_unit(c, cx - 0.33, 4.85, sk, w=0.66, h=0.5)
        P.hood(c, cx - 0.95, cx + 0.95, 7.45, 0.16, 0.12)
        _strip(c, x, 0.66, 8.6)
    z = P.moulding(c, 8.6, [(0.08, 0.06, 0.14, 0.7, 0.95), (0.55, 0.14, 0.14, 1.0, 0.98),
                            (0.1, 0.14, 0.22, 0.85, 1.05), (0.07, 0.22, 0.16, 1.06, 1.0)], base=WHITE)
    c.rect(0, z, c.w_m, c.h_m, color=WHITE)
    P.streaks(c, 0, c.w_m, 8.6, 1.5, 0.08, s + 2)


@band
def mo_upper(c: Canvas, b, var):
    """The upper storey (6 m, bays 2): a French window with a balconette under a cornice hood per bay, pilaster
    strips with capitals, the main entablature (architrave, frieze, dentilled cornice)."""
    s = _seed(c, "u")
    _render(c, s, grime=0.0)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        sk = s + 37 * k
        _balconette(c, cx - 0.7, 0.55, cx + 0.7, 3.35, sk, P.pick(("dark", "curtain", "blind_half", "net", "blind"),
                                                                   s, k, var(k, "in")))
        if var(k, "ac") > 0.8:
            P.ac_unit(c, cx - 0.33, 0.65, sk, w=0.66, h=0.5)
        P.hood(c, cx - 1.0, cx + 1.0, 3.6, 0.2, 0.15)
        _strip(c, x, 0.0, 4.5)
        P.moulding(c, 4.2, [(0.08, 0.12, 0.2, 0.8, 1.02), (0.12, 0.2, 0.2, 1.0, 1.0)], x - 0.55, x + 0.55, base=WHITE)
    z = P.moulding(c, 4.5, [(0.1, 0.02, 0.06, 0.8, 0.95), (0.18, 0.06, 0.06, 1.0, 1.0)], base=WHITE)
    c.rect(0, z, c.w_m, 5.3, color=P.scale(WHITE, 0.985), height=0.06)
    z = P.moulding(c, 5.3, [(0.06, 0.06, 0.12, 0.7, 0.95)], base=WHITE)
    P.dentils(c, 0, c.w_m, z, 0.1, 0.07, 0.05, proj=0.2, back=0.14)
    z = P.moulding(c, z + 0.1, [(0.08, 0.2, 0.35, 0.6, 0.9), (0.24, 0.38, 0.38, 1.0, 0.98),
                                (0.08, 0.38, 0.3, 1.05, 0.95)], base=WHITE)
    c.rect(0, z, c.w_m, c.h_m, color=WHITE, height=0.3)
    P.streaks(c, 0, c.w_m, 5.3, 1.6, 0.12, s + 5)


@band
def mo_balustrade(c: Canvas, b, var):
    """The balustrade (1.6 m, bays 1 of 5 m): a pedestal at the bay's start, balusters between, base and rail."""
    w = c.w_m
    s = _seed(c, "b")
    P.plaster(c, s, base=WHITE, mottle=0.03, streak=0.04)
    c.rect(0, 0, w, 0.25, color=P.scale(WHITE, 0.97), height=0.05)
    n = 9
    x0, x1 = 0.55, w - 0.55
    c.rect(x0, 0.25, x1, 1.32, color=(0.16, 0.16, 0.16), height=-0.25)
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        def bal(X, Z, x=x):
            half = 0.055 + 0.075 * np.exp(-((Z - 0.62) / 0.2) ** 2) + 0.04 * (Z > 1.18) + 0.04 * (Z < 0.36)
            return np.abs(X - x) - half

        def shade(X, Z, x=x):
            return np.asarray(WHITE, F) * (1.05 - 0.35 * np.clip((X - x + 0.06) / 0.25, 0, 1))[..., None]
        c.shape(bal, x - 0.2, 0.25, x + 0.2, 1.32, color=shade, height=0.05)
    c.rect(0, 1.32, w, 1.6, color=P.scale(WHITE, 1.02), height=0.1)
    c.rect(0, 1.32, w, 1.36, mul=0.75)
    c.rect(w - 0.55, 0, w, c.h_m, color=WHITE, height=0.12)       # the pedestal (it wraps to x = 0)
    c.rect(0, 0, 0.55, c.h_m, color=WHITE, height=0.12)
    c.rect(0.5, 0, 0.55, c.h_m, mul=0.8)
    P.streaks(c, 0, w, 1.32, 0.9, 0.12, s + 1)


def _column(c, cx, z0, z1, w):
    def colf(X, Z):
        t = (X - (cx - w / 2)) / w
        k = 0.78 + 0.32 * np.sin(np.clip(t, 0, 1) * math.pi) - 0.1 * t
        return np.asarray(WHITE, F) * k[..., None]
    c.rect(cx - w / 2, z0, cx + w / 2, z1, color=colf, height=0.35)
    P.moulding(c, z0, [(0.25, 0.4, 0.4, 0.95, 0.95), (0.12, 0.4, 0.36, 1.02, 0.85)], cx - w / 2 - 0.15,
               cx + w / 2 + 0.15, base=WHITE)
    P.moulding(c, z1 - 0.5, [(0.12, 0.36, 0.38, 0.8, 0.95), (0.15, 0.38, 0.45, 0.7, 1.0), (0.23, 0.45, 0.45, 1.0, 1.04)],
               cx - w / 2 - 0.18, cx + w / 2 + 0.18, base=WHITE)


def _portal(c, kind):
    """A central block's two storeys (bays 1, 28 m): north: paired columns round one arched portal; south: three
    arches between column pairs."""
    w = c.w_m
    xc = w / 2
    s = _seed(c, kind)
    _render(c, s)
    c.rect(0, 0, w, 0.6, color=STONE, height=0.08)
    zg = 9.5                                       # the ground storey's top
    arches = [xc] if kind == "n" else [xc - 4.6, xc, xc + 4.6]
    cols = ([xc - 2.6, xc - 3.6, xc + 2.6, xc + 3.6] if kind == "n" else
            [xc - 2.3, xc + 2.3, xc - 6.9, xc + 6.9])
    for ax in arches:
        r = 1.75 if kind == "n" else 1.5
        zs = 4.6
        c.shape(lambda X, Z, ax=ax: sd_arch(X, Z, ax - r - 0.3, ax + r + 0.3, 0.6, zs), ax - r - 0.4, 0.6,
                ax + r + 0.4, zs + r + 0.4, color=P.scale(WHITE, 1.02), height=0.08)
        P.voussoirs(c, ax, zs, r, r + 0.3, 11)
        c.shape(lambda X, Z, ax=ax: sd_arch(X, Z, ax - r, ax + r, 0.0, zs), ax - r, 0, ax + r, zs + r,
                color=(0.15, 0.13, 0.12), height=-0.5)
        wood = P.wood(c, (0.36, 0.24, 0.15), s + int(ax))
        c.shape(lambda X, Z, ax=ax: sd_arch(X, Z, ax - r + 0.15, ax + r - 0.15, 0.0, zs), ax - r, 0, ax + r,
                zs + r - 0.15, color=wood, height=-0.45)
        for i in range(1, 4):
            c.rect(ax - r + 0.15, i * 1.4, ax + r - 0.15, i * 1.4 + 0.06, mul=0.7)
        c.rect(ax - 0.03, 0, ax + 0.03, zs + r - 0.2, mul=0.6)
        P.keystone(c, ax, zs + r + 0.4, 0.4, 0.6, 0.14)
    for cx in cols:
        _column(c, cx, 0.6, zg - 0.9, 0.85)
    # windows in the outer bays, as the wings' (grilled below, balconette above)
    outer = [x for x in (1.8, 6.0, w - 6.0, w - 1.8) if all(abs(x - a) > 3.0 for a in arches)]
    for i, cx in enumerate(outer):
        _grilled(c, cx - 0.75, 1.15, cx + 0.75, 3.65, s + i)
        _balconette(c, cx - 0.68, 4.75, cx + 0.68, 7.2, s + 7 + i, "dark")
    for x in (0.45, w - 0.45, 4.0, w - 4.0) if kind == "n" else (0.45, w - 0.45):
        _strip(c, x, 0.6, zg - 0.9, 0.9)
    z = P.moulding(c, zg - 0.9, [(0.1, 0.06, 0.14, 0.7, 0.95), (0.55, 0.14, 0.14, 1.0, 0.98),
                                 (0.12, 0.14, 0.24, 0.85, 1.05), (0.13, 0.24, 0.16, 1.06, 1.0)], base=WHITE)
    # the upper storey: the presidential balcony at the middle, windows either side, pilasters
    zu = zg
    _balconette(c, xc - 1.0, zu + 0.55, xc + 1.0, zu + 3.6, s + 21, "curtain")
    c.rect(xc - 2.6, zu + 0.41, xc + 2.6, zu + 0.55, color=STONE, height=0.4)
    P.railing(c, xc - 2.5, xc + 2.5, zu + 0.55, zu + 1.55, 0.11, 0.018, 0.04, color=IRON, height=0.45)
    P.pediment(c, xc - 1.4, xc + 1.4, zu + 3.95, 0.6, kind="seg" if kind == "n" else "tri", proj=0.14)
    P.hood(c, xc - 1.4, xc + 1.4, zu + 3.75, 0.2, 0.16)
    for cx in (xc - 6.0, xc + 6.0, 1.8, w - 1.8):
        _balconette(c, cx - 0.68, zu + 0.55, cx + 0.68, zu + 3.35, s + int(cx * 3), "dark")
        P.hood(c, cx - 1.0, cx + 1.0, zu + 3.6, 0.2, 0.15)
    for x in (xc - 3.1, xc - 3.9, xc + 3.1, xc + 3.9, 0.45, w - 0.45):
        P.pilaster(c, x, zu, zu + 4.5, 0.6, 0.12, capital=0.4, base_h=0.3)
    z = P.moulding(c, zu + 4.5, [(0.1, 0.02, 0.06, 0.8, 0.95), (0.18, 0.06, 0.06, 1.0, 1.0)], base=WHITE)
    c.rect(0, z, w, zu + 5.3, color=P.scale(WHITE, 0.985), height=0.06)
    z = P.moulding(c, zu + 5.3, [(0.06, 0.06, 0.12, 0.7, 0.95)], base=WHITE)
    P.dentils(c, 0, w, z, 0.1, 0.07, 0.05, proj=0.2, back=0.14)
    z = P.moulding(c, z + 0.1, [(0.08, 0.2, 0.35, 0.6, 0.9), (0.24, 0.38, 0.38, 1.0, 0.98),
                                (0.08, 0.38, 0.3, 1.05, 0.95)], base=WHITE)
    c.rect(0, z, w, c.h_m, color=WHITE, height=0.3)
    P.streaks(c, 0, w, zg - 0.9, 1.5, 0.1, s + 3)
    P.streaks(c, 0, w, zu + 5.3, 1.5, 0.12, s + 4)


@band
def mo_portal_n(c: Canvas, b, var):
    """The north (Plaza de la Constitucion) central block, both storeys (15.5 m, bays 1)."""
    _portal(c, "n")


@band
def mo_portal_s(c: Canvas, b, var):
    """The south (Plaza de la Ciudadania) central block, both storeys (15.5 m, bays 1)."""
    _portal(c, "s")


@band
def mo_attic(c: Canvas, b, var):
    """The central blocks' attic (4 m, bays 1, 28 m): three square windows, a plain cartouche, pilasters, a
    cornice."""
    w = c.w_m
    xc = w / 2
    s = _seed(c, "at")
    _render(c, s, grime=0.0)
    c.rect(0, 0, w, 0.3, color=P.scale(WHITE, 0.97), height=0.06)
    for cx in (xc - 5.0, xc + 5.0):
        P.window(c, cx - 0.65, 0.8, cx + 0.65, 2.4, s + int(cx), depth=0.25, frame_col=WOOD, nx=1, interior="dark")
        P.surround(c, cx - 0.65, 0.8, cx + 0.65, 2.4, 0.14, 0.05)
    c.shape(lambda X, Z: np.hypot((X - xc) / 1.6, (Z - 1.7) / 1.0) - 1.0, xc - 1.8, 0.6, xc + 1.8, 2.8,
            color=P.scale(WHITE, 1.02), height=0.15)
    c.shape(lambda X, Z: np.abs(np.hypot((X - xc) / 1.6, (Z - 1.7) / 1.0) - 1.0) - 0.06, xc - 1.8, 0.6, xc + 1.8,
            2.8, mul=0.8)
    for x in (0.0, xc - 2.6, xc + 2.6, xc - 7.5, xc + 7.5):
        P.pilaster(c, x, 0.3, 3.2, 0.6, 0.1, capital=0.3, base_h=0.2)
    P.moulding(c, 3.2, [(0.08, 0.05, 0.12, 0.7, 0.95), (0.4, 0.12, 0.12, 1.0, 0.98), (0.1, 0.12, 0.3, 0.8, 1.04),
                        (0.12, 0.3, 0.25, 1.05, 1.0)], base=WHITE)
    P.streaks(c, 0, w, 3.2, 1.2, 0.12, s + 1)

