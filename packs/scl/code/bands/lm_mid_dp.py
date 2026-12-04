"""Iglesia de la Divina Providencia (Av. Providencia): its own bands, ochre render with white mouldings, columns
and pilasters, grey granite corner pilasters (sheet bne_urbiq_scl_lm_mid_c). References:
data/reference/landmarks/divina_providencia (the front elevation drawing, photos 2006-2026)."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.bands import lm_mid_util as U
from urbiq.textures.canvas import Canvas, sd_circle

OCHRE = (0.86, 0.60, 0.26)
WHITE = (0.93, 0.92, 0.88)
GRANITE = (0.62, 0.62, 0.60)


def _white(c, x0, z0, x1, z1):
    U.recolor(c, x0, z0, x1, z1, WHITE)


def _ochre_wall(c: Canvas, seed):
    U.wall(c, OCHRE, seed, mottle=0.05, streak=0.06, grime_bottom=0.12)


def _arch(c: Canvas, cx, w, z0, zs, open_=True, seed=0):
    """An arch: white archivolt, dark (open) or a window; returns its outer radius."""
    r = w / 2
    c.shape(U.arch_sdf(cx - r - 0.35, cx + r + 0.35, z0, zs), cx - r - 0.4, z0, cx + r + 0.4, zs + r + 0.5,
            color=WHITE, height=0.1)
    if open_:
        c.shape(U.arch_sdf(cx - r, cx + r, z0, zs), cx - r, z0, cx + r, zs + r, color=(0.16, 0.14, 0.12),
                height=-1.0)
        c.shape(U.arch_sdf(cx - r, cx + r, z0, zs), cx - r, z0, cx + r, zs + r,
                mul=lambda X, Z: 0.7 + 0.6 * np.clip((Z - z0) / (zs + r - z0), 0, 1))
    else:
        U.glass_in(c, U.arch_sdf(cx - r, cx + r, z0, zs), cx - r, z0, cx + r, zs + r, seed, 0.3, dark=0.8)
    return r + 0.35


def _column(c: Canvas, cx, z0, z1, w=0.75):
    P.pilaster(c, cx, z0, z1, w=w, proj=0.4, capital=0.5, base_h=0.45)
    c.rect(cx - w / 2, z0, cx - w / 2 + 0.12, z1, mul=1.05)
    c.rect(cx + w / 2 - 0.2, z0, cx + w / 2, z1, mul=0.78)
    _white(c, cx - w / 2 - 0.1, z0, cx + w / 2 + 0.1, z1)


@band
def dp_portico(c: Canvas, b, var):
    """The portico: three open round arches, paired white Tuscan columns between them, grey granite corner
    pilasters, an ochre base course, the entablature with round paterae, a white attic band above."""
    w, h = c.w_m, c.h_m
    _ochre_wall(c, _seed(c, "wall"))
    c.rect(0, 0, w, 0.9, color=P.scale(OCHRE, 0.95), height=0.05)          # the ochre base
    zs, aw = 5.6, 3.4
    for k, cx in enumerate((w * 0.2, w * 0.5, w * 0.8)):
        _arch(c, cx, aw if k != 1 else 3.8, 0.9, zs, open_=True)
        c.rect(cx - 1.9, 0.0, cx + 1.9, 0.9, color=(0.40, 0.38, 0.36), height=-0.3)   # steps / the gates
        P.railing(c, cx - 1.6, cx + 1.6, 0.9, 3.4, pitch=0.12, style="plain")
    for cx in (w * 0.35, w * 0.65):
        for dx in (-0.6, 0.6):
            _column(c, cx + dx, 0.9, 8.3)
    for x in (0.0, w):
        c.rect(x - 1.1, 0, x + 1.1, 8.3, color=GRANITE, height=0.2)
        c.rect(x - 1.1, 0, x + 1.1, 8.3, mul=lambda X, Z: 0.92 + 0.08 * ((Z * 2.5) % 1.0 < 0.9))
    z = P.moulding(c, 8.3, [(0.15, 0.2, 0.25, 0.85, 1.0), (0.35, 0.22, 0.22, 0.97, 0.97)], base=WHITE)
    c.rect(0, z, w, z + 0.75, color=WHITE, height=0.18)
    for i in range(12):
        x = (i + 0.5) * w / 12
        c.shape(lambda X, Z, x=x: sd_circle(X, Z, x, z + 0.37, 0.22), x - 0.3, z, x + 0.3, z + 0.75, mul=0.82,
                height=0.24)
    z = P.moulding(c, z + 0.75, [(0.12, 0.22, 0.4, 0.7, 1.0), (0.28, 0.4, 0.4, 1.0, 1.0)], base=WHITE)
    c.rect(0, z, w, h, color=WHITE, height=0.0)
    _white(c, 0, 8.3, w, h)
    P.streaks(c, 0, w, 8.3, 2.0, 0.08, _seed(c, "streak"))


@band(period=2)
def dp_arcade(c: Canvas, b, var):
    """The low side galleries on the street: round arches between white pilasters, ochre spandrels, a white
    cornice and parapet with small pinnacles; bay 1 glazed."""
    w, h = c.w_m, c.h_m
    _ochre_wall(c, _seed(c, "wall"))
    bw = w / 2
    for k in range(2):
        cx = (k + 0.5) * bw
        _arch(c, cx, 2.8, 0.6, 4.2, open_=(k == 0), seed=_seed(c, "g", k))
        if k == 1:
            for i in (1, 2):
                x = cx - 1.4 + 2.8 * i / 3
                c.rect(x - 0.03, 0.6, x + 0.03, 5.5, color=(0.9, 0.9, 0.88), height=-0.2)
    for x in (0.0, bw, w):
        P.pilaster(c, x, 0.3, h - 1.6, w=0.6, proj=0.15, capital=0.35, base_h=0.3)
        _white(c, x - 0.4, 0.3, x + 0.4, h - 1.6)
    z = P.moulding(c, h - 1.6, [(0.15, 0.1, 0.2, 0.85, 1.0), (0.3, 0.2, 0.2, 1.0, 1.0)], base=WHITE)
    c.rect(0, z, w, h, color=WHITE, height=0.05)
    for x in (0.0, bw):
        U.urn(c, x, h - 0.9, 0.85, WHITE, w=0.4)
    _white(c, 0, h - 1.6, w, h)


@band(period=2)
def dp_nave(c: Canvas, b, var):
    """The nave and transept walls: two storeys of round-arched windows between white pilaster strips, a white
    string course and cornice; bay 1 has a door below."""
    w, h = c.w_m, c.h_m
    _ochre_wall(c, _seed(c, "wall"))
    bw = w / 2
    for k in range(2):
        cx = (k + 0.5) * bw
        if k == 1:
            _arch(c, cx, 1.8, 0.0, 2.8, open_=True)
        else:
            _arch(c, cx, 1.6, 1.6, 3.6, open_=False, seed=_seed(c, "lo"))
        _arch(c, cx, 1.5, 8.6, 10.8, open_=False, seed=_seed(c, "up", k))
    for x in (0.0, bw, w):
        c.rect(x - 0.45, 0, x + 0.45, h - 0.8, color=WHITE, height=0.12)
    z = P.moulding(c, 6.6, [(0.12, 0.05, 0.15, 0.85, 1.0), (0.25, 0.15, 0.15, 1.0, 1.0)], base=WHITE)
    _white(c, 0, 6.6, w, z)
    z = P.moulding(c, h - 0.8, [(0.15, 0.08, 0.25, 0.8, 1.0), (0.45, 0.25, 0.25, 1.0, 1.0),
                                (0.2, 0.25, 0.18, 1.05, 0.95)], base=WHITE)
    _white(c, 0, h - 0.8, w, h)
    P.streaks(c, 0, w, h - 0.8, 3.0, 0.1, _seed(c, "streak"))


@band
def dp_tower(c: Canvas, b, var):
    """The tower's two upper stages, stacked: below (0-36 %) the stage of three small arched windows between
    white pilasters; above (38-100 %) the belfry: one tall arched louvred window, paired white Ionic pilasters at
    the corners, a cornice."""
    w, h = c.w_m, c.h_m
    _ochre_wall(c, _seed(c, "wall"))
    z1 = h * 0.36
    # lower stage
    for k, cx in enumerate((w * 0.3, w * 0.5, w * 0.7)):
        _arch(c, cx, 0.9, 0.9, z1 - 1.6, open_=(k == 1), seed=_seed(c, "s2", k))
    for x in (0.0, w * 0.4, w * 0.6, w):
        P.pilaster(c, x, 0.3, z1 - 0.5, w=0.5, proj=0.12, capital=0.3, base_h=0.25)
        _white(c, x - 0.35, 0.3, x + 0.35, z1 - 0.5)
    z = P.moulding(c, z1 - 0.5, [(0.15, 0.1, 0.2, 0.85, 1.0), (0.35, 0.2, 0.2, 1.0, 1.0)], base=WHITE)
    c.rect(0, z, w, h * 0.38, color=WHITE, height=0.1)
    _white(c, 0, z1 - 0.5, w, h * 0.38)
    # belfry
    zb = h * 0.38
    cx = w / 2
    r = _arch(c, cx, 1.9, zb + 1.2, h - 3.2, open_=True)
    z = zb + 2.2
    while z < h - 2.4:
        c.shape(lambda X, Z, z=z: np.maximum(U.arch_sdf(cx - 0.9, cx + 0.9, zb + 1.2, h - 3.2)(X, Z),
                                             np.abs(Z - z) - 0.04), cx - 1, z - 0.1, cx + 1, z + 0.1,
                color=(0.30, 0.22, 0.16), height=-0.8)
        z += 0.22
    P.railing(c, cx - 1.0, cx + 1.0, zb + 1.2, zb + 2.2, pitch=0.1, style="plain")
    for x in (0.0, w):
        for dx in (-0.45, 0.45):
            P.pilaster(c, x + dx, zb + 0.3, h - 1.0, w=0.55, proj=0.14, capital=0.45, base_h=0.3)
            _white(c, x + dx - 0.4, zb + 0.3, x + dx + 0.4, h - 1.0)
    z = P.moulding(c, h - 1.0, [(0.15, 0.1, 0.22, 0.85, 1.0), (0.4, 0.22, 0.22, 1.0, 1.0),
                                (0.2, 0.22, 0.4, 0.75, 1.0), (0.25, 0.4, 0.4, 1.0, 1.0)], base=WHITE)
    _white(c, 0, h - 1.0, w, h)
