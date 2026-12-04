"""Catedral Metropolitana de Santiago (bne_urbiq_scl_lm_west_d), in its own colours: Toesca's grey-beige stone front on
Plaza de Armas with three arched portals between paired pilasters, the long flanks, the nave's clerestory, the
towers' bell stages (Cremonesi, 1899) and the dome's drum.

References: MAIN/data/reference/landmarks/catedral/ (c01-c05; c02 and c05 the front, c03 from above)."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas, F, sd_arch

STONE = (0.80, 0.74, 0.63)
DARK = (0.10, 0.09, 0.085)
WOOD = (0.34, 0.22, 0.14)


def _stone(c, seed, grime=0.14, course=0.6):
    P.plaster(c, seed, base=STONE, mottle=0.05, streak=0.07, grime_bottom=grime)
    for z in np.arange(course, c.h_m, course):
        c.rect(0, z - 0.012, c.w_m, z + 0.012, mul=0.9)
    def m(X, Z):
        n = noise.fbm_at(X, Z, 0.8, 1.2, seed + 9, 3, c.w_m)
        return 1 - 0.07 * np.clip(0.5 + n, 0, 1.3)
    c.full(mul=m)


def _tone(c, x0, z0, x1, z1):
    c.rect(x0, z0, x1, z1, mul=np.asarray(STONE, F) * 1.05 / np.asarray(P.WALL, F))


def _pilaster(c, cx, z0, z1, w=0.9, capital=0.6):
    c.rect(cx - w / 2, z0, cx + w / 2, z1, color=P.scale(STONE, 1.03), height=0.15)
    c.rect(cx - w / 2, z0, cx - w / 2 + 0.04, z1, mul=1.06)
    c.rect(cx + w / 2 - 0.07, z0, cx + w / 2, z1, mul=0.78)
    P.moulding(c, z1 - capital, [(capital * 0.3, 0.15, 0.2, 0.75, 0.95), (capital * 0.7, 0.22, 0.25, 1.0, 1.05)],
               cx - w / 2 - 0.12, cx + w / 2 + 0.12, base=STONE)
    P.moulding(c, z0, [(0.3, 0.25, 0.22, 0.95, 0.9)], cx - w / 2 - 0.1, cx + w / 2 + 0.1, base=STONE)


def _portal(c, cx, w, zs, seed):
    r = w / 2
    c.shape(lambda X, Z: sd_arch(X, Z, cx - r - 0.5, cx + r + 0.5, 0.0, zs), cx - r - 0.6, 0, cx + r + 0.6,
            zs + r + 0.6, color=P.scale(STONE, 1.04), height=0.1)
    P.voussoirs(c, cx, zs, r, r + 0.5, 13)
    c.shape(lambda X, Z: sd_arch(X, Z, cx - r, cx + r, 0.0, zs), cx - r, 0, cx + r, zs + r, color=DARK, height=-0.6)
    wood = P.wood(c, WOOD, seed)
    c.rect(cx - r + 0.25, 0, cx + r - 0.25, zs - 0.2, color=wood, height=-0.5)
    for i in range(1, 5):
        c.rect(cx - r + 0.25, i * zs / 5, cx + r - 0.25, i * zs / 5 + 0.08, mul=0.7)
    c.rect(cx - 0.04, 0, cx + 0.04, zs - 0.2, mul=0.55)
    P.keystone(c, cx, zs + r + 0.6, 0.6, 0.9, 0.18)


def _niche(c, cx, z0, w, h):
    c.shape(lambda X, Z: sd_arch(X, Z, cx - w / 2, cx + w / 2, z0, z0 + h - w / 2), cx - w / 2, z0, cx + w / 2,
            z0 + h, mul=0.62, height=-0.3)


def _cornice(c, z, h=1.2):
    z = P.moulding(c, z, [(0.12, 0.05, 0.15, 0.7, 0.95), (h * 0.35, 0.15, 0.15, 1.0, 0.98)], base=STONE)
    P.dentils(c, 0, c.w_m, z, 0.12, 0.08, 0.06, proj=0.25, back=0.18)
    _tone(c, 0, z, c.w_m, z + 0.12)
    z = P.moulding(c, z + 0.12, [(0.1, 0.25, 0.45, 0.6, 0.9), (h * 0.3, 0.45, 0.45, 1.02, 0.98),
                                 (0.08, 0.45, 0.35, 1.05, 0.95)], base=STONE)
    return z


@band
def ca_front(c: Canvas, b, var):
    """The front on Plaza de Armas (22 m, bays 1, 35 m): three arched portals between paired pilasters, niches,
    the upper order with an arched window over the middle portal, the main cornice."""
    w = c.w_m
    xc = w / 2
    s = _seed(c, "front")
    _stone(c, s)
    c.rect(0, 0, w, 0.8, color=(0.48, 0.46, 0.43), height=0.06)
    xs = (xc - 10.4, xc, xc + 10.4)
    for i, cx in enumerate(xs):
        _portal(c, cx, 4.6 if i == 1 else 3.6, 6.2 if i == 1 else 5.4, s + i)
    for cx in (0.6, w - 0.6, xc - 4.2, xc - 5.4, xc + 4.2, xc + 5.4, xc - 15.8, xc + 15.8):
        _pilaster(c, cx, 0.8, 11.0, 1.0, 0.7)
    for cx in (xc - 7.4, xc + 7.4, xc - 13.4, xc + 13.4):
        _niche(c, cx, 3.0, 1.3, 4.0)
    z = _cornice(c, 11.0, 1.1)
    # the upper order: an arched window over the middle portal, niches over the side ones, a balustrade
    c.rect(0, z, w, z + 0.9, color=P.scale(STONE, 1.0), height=0.1)
    for i in range(int(w / 0.4)):
        bx = (i + 0.5) * 0.4
        c.rect(bx - 0.06, z + 0.15, bx + 0.06, z + 0.75, color=(0.22, 0.2, 0.18), height=-0.1)
    zu = z + 1.2
    r = 1.7
    c.shape(lambda X, Z: sd_arch(X, Z, xc - r - 0.35, xc + r + 0.35, zu, zu + 3.2), xc - r - 0.5, zu, xc + r + 0.5,
            zu + 3.2 + r + 0.5, color=P.scale(STONE, 1.05), height=0.1)
    c.shape(lambda X, Z: sd_arch(X, Z, xc - r, xc + r, zu, zu + 3.2), xc - r, zu, xc + r, zu + 3.2 + r, color=DARK,
            height=-0.4)
    P.glass(c, xc - r + 0.15, zu + 0.1, xc + r - 0.15, zu + 3.2, s + 5, depth=-0.4, interior="dark", refl=0.6)
    for cx in (xc - 10.4, xc + 10.4):
        _niche(c, cx, zu + 0.4, 1.6, 4.6)
        P.pediment(c, cx - 1.4, cx + 1.4, zu + 5.2, 0.6, proj=0.14)
        _tone(c, cx - 1.5, zu + 5.2, cx + 1.5, zu + 5.9)
    for cx in (0.6, w - 0.6, xc - 3.2, xc + 3.2, xc - 7.2, xc + 7.2, xc - 13.6, xc + 13.6):
        _pilaster(c, cx, zu, 20.6, 0.85, 0.6)
    _cornice(c, 20.6, 1.2)
    P.streaks(c, 0, w, 11.0, 2.0, 0.15, s + 1)
    P.streaks(c, 0, w, 20.6, 2.2, 0.15, s + 2)


@band
def ca_side(c: Canvas, b, var):
    """The flanks (13.75 m, bays 2 of 6 m): pilasters, a tall arched window high in each bay over a blind arch,
    the cornice."""
    s = _seed(c, "side")
    _stone(c, s)
    c.rect(0, 0, c.w_m, 0.8, color=(0.48, 0.46, 0.43), height=0.06)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        _niche(c, cx, 0.8, 2.6, 5.5)
        r = 0.9
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - r - 0.25, cx + r + 0.25, 7.0, 10.0), cx - r - 0.4, 7.0,
                cx + r + 0.4, 11.3, color=P.scale(STONE, 1.05), height=0.08)
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - r, cx + r, 7.0, 10.0), cx - r, 7.0, cx + r, 11.0, color=DARK,
                height=-0.3)
        P.glass(c, cx - r + 0.1, 7.1, cx + r - 0.1, 10.0, s + k, depth=-0.3, interior="dark", refl=0.5)
        P.bars(c, cx - r + 0.1, 7.1, cx + r - 0.1, 10.0, 1, 2, 0.05, (0.2, 0.2, 0.2), -0.25)
        _pilaster(c, x, 0.8, 12.2, 0.95, 0.6)
    _cornice(c, 12.2, 1.1)
    P.streaks(c, 0, c.w_m, 12.2, 2.5, 0.16, s + 3)


@band
def ca_clere(c: Canvas, b, var):
    """The nave's clerestory over the aisles (7 m, bays 2 of 6 m): lunette windows between pilaster strips, the
    cornice."""
    s = _seed(c, "clere")
    _stone(c, s, grime=0.0)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        r = 1.5
        c.shape(lambda X, Z, cx=cx: np.maximum(np.hypot(X - cx, Z - 2.0) - r, 2.0 - Z), cx - r, 2.0, cx + r,
                2.0 + r, color=DARK, height=-0.3)
        P.glass(c, cx - r + 0.1, 2.0, cx + r - 0.1, 2.0 + r - 0.1, s + k, depth=-0.3, interior="dark", refl=0.5)
        c.rect(cx - r - 0.2, 1.85, cx + r + 0.2, 2.0, color=P.scale(STONE, 1.04), height=0.1)
        _pilaster(c, x, 0.0, 5.8, 0.8, 0.4)
    _cornice(c, 5.8, 1.0)


@band
def ca_tower(c: Canvas, b, var):
    """A tower's bell stage face (9.5 m, bays 1, 9 m): a tall arched opening with louvres between paired
    columns at the corners, a round clock face over the arch, the entablature."""
    w = c.w_m
    xc = w / 2
    s = _seed(c, "tower")
    _stone(c, s, grime=0.0)
    r = 1.4
    c.shape(lambda X, Z: sd_arch(X, Z, xc - r - 0.3, xc + r + 0.3, 0.5, 5.0), xc - r - 0.4, 0.5, xc + r + 0.4,
            6.8, color=P.scale(STONE, 1.05), height=0.1)
    c.shape(lambda X, Z: sd_arch(X, Z, xc - r, xc + r, 0.5, 5.0), xc - r, 0.5, xc + r, 6.4, color=DARK, height=-0.6)
    for i in range(12):
        z = 0.8 + i * 0.36
        c.rect(xc - r + 0.1, z, xc + r - 0.1, z + 0.08, color=(0.25, 0.24, 0.22), height=-0.4)
    c.shape(lambda X, Z: np.hypot(X - xc, Z - 7.25) - 0.62, xc - 0.7, 6.55, xc + 0.7, 7.95, color=(0.92, 0.91, 0.86),
            height=0.12)
    c.shape(lambda X, Z: np.abs(np.hypot(X - xc, Z - 7.25) - 0.62) - 0.05, xc - 0.75, 6.5, xc + 0.75, 8.0,
            color=(0.12, 0.12, 0.12), height=0.13)
    for cx in (0.5, 1.25, w - 0.5, w - 1.25):
        _pilaster(c, cx, 0.0, 8.3, 0.6, 0.5)
    _cornice(c, 8.3, 0.9)
    P.streaks(c, 0, w, 8.3, 2.5, 0.15, s + 1)


@band
def ca_drum(c: Canvas, b, var):
    """The dome's drum (6.5 m, bays 4 round half its girth): an arched window between pilasters per face, the
    cornice."""
    s = _seed(c, "drum")
    _stone(c, s, grime=0.0)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        r = 0.8
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - r, cx + r, 1.2, 3.8), cx - r, 1.2, cx + r, 4.7, color=DARK,
                height=-0.3)
        P.glass(c, cx - r + 0.1, 1.3, cx + r - 0.1, 3.8, s + k, depth=-0.3, interior="dark", refl=0.6)
        _pilaster(c, x, 0.0, 5.4, 0.7, 0.4)
    _cornice(c, 5.4, 0.9)
