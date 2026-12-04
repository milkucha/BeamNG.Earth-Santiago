"""Rejas: the see-through iron fronts of Santiago's houses (bne_urbiq_scl_rejas, pw_reja_*). Every band is 2.2 m x 12 m in
3 bays of 4 m, like the pw_* bands of bne_urbiq_scl_low_d, so a run mixes them with the gate bays at any bay.

The sheet is alpha-tested: the data map (the rough channel here) is the opacity, 0 between the bars. So every band
starts clear (roughness 0) and only what is painted is solid: bars, rails, plinth, pillars, hedge. The colour under
the clear parts is a dark garden green, so mip-maps do not bring a pale halo. Iron is painted at roughness 0.5 and
masonry at 0.9, both above the material's alphaRef (80 / 255 = 0.31). References: MAIN/data/reference/rejas/ (Providencia
and Ñuñoa side streets: black bars on a 0.4-0.6 m stone or brick plinth, brick piers, a hedge behind, sliding gates).
Decorative variation changes colour only, never relief, so any bay can start a run."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import low_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F, sd_poly

CLEAR = (0.17, 0.25, 0.14)
PAINTS = ((0.07, 0.07, 0.08), (0.08, 0.17, 0.11), (0.88, 0.88, 0.85), (0.12, 0.11, 0.10), (0.20, 0.22, 0.24))
MASONRY = ("render", "stone", "brick")
RENDER = ((0.90, 0.88, 0.82), (0.93, 0.93, 0.91), (0.85, 0.76, 0.58), (0.78, 0.70, 0.60))
STONE = (0.62, 0.60, 0.57)


def _clear(c: Canvas):
    c.rgb[:] = np.asarray(CLEAR, F)
    c.rough[:] = 0.0
    c.hgt[:] = 0.0


def _paint(var, k=0, key="paint"):
    return PAINTS[min(int(var(k, key) * len(PAINTS)), len(PAINTS) - 1)]


def _bars(c: Canvas, x0, x1, z0, z1, col, seed, pitch=0.117, bar=0.022, spear=True, rails=("top", "bottom")):
    """Vertical bars every `pitch` m (4 m / 34) from z0 to z1 between rails, spear tips, a little rust and dirt."""
    n = max(1, round((x1 - x0) / pitch))
    p = (x1 - x0) / n
    col = np.asarray(col, F)
    kw = dict(height=0.035, rough=0.5)
    for i in range(n + 1):
        x = x0 + i * p
        j = 0.82 + 0.3 * noise.h01(seed, i)
        c.rect(x - bar / 2, z0, x + bar / 2, z1, color=tuple(col * j), **kw)
        if spear:
            pts = [(x, z1 - 0.005), (x + 0.017, z1 + 0.025), (x, z1 + 0.075), (x - 0.017, z1 + 0.025)]
            c.shape(lambda X, Z, pts=pts: sd_poly(X, Z, pts), x - 0.02, z1 - 0.01, x + 0.02, z1 + 0.08,
                    color=tuple(col * j), **kw)
    if "top" in rails:
        c.rect(x0, z1 - 0.06, x1, z1 - 0.02, color=tuple(col), **kw)
    if "bottom" in rails:
        c.rect(x0, z0, x1, z0 + 0.04, color=tuple(col), **kw)
    if "mid" in rails:
        c.rect(x0, (z0 + z1) / 2, x1, (z0 + z1) / 2 + 0.03, color=tuple(col), **kw)
    # rust at the foot and a few stains: colour only
    c.rect(x0, z0, x1, z0 + 0.35, mul=lambda X, Z: np.stack([1 + 0.5 * np.clip(1 - (Z - z0) / 0.35, 0, 1) *
                                                             noise.at(X, Z, 0.2, 0.1, seed + 5, c.w_m)] * 3, -1) *
           np.asarray((1.0, 0.8, 0.6), F))


def _masonry(c: Canvas, x0, x1, h, kind, seed, var):
    """The plinth from the ground to h: a rendered one, stone slabs or brick; a cap, a dirty foot."""
    if kind == "brick":
        P.brickwork(c, x0, 0, x1, h, seed, color=P.pick(((0.58, 0.30, 0.21), (0.66, 0.38, 0.26), (0.52, 0.27, 0.20)),
                                                        c.seed, var(0, "brick")), height=0.02)
    elif kind == "stone":
        P.brickwork(c, x0, 0, x1, h, seed, course=0.21, length=0.62, joint=0.012,
                    color=tuple(np.asarray(STONE) * (0.9 + 0.2 * var(0, "stone"))), mortar=(0.5, 0.49, 0.46), height=0.02)
    else:
        base = np.asarray(P.pick(RENDER, c.seed, var(0, "render")), F)
        c.rect(x0, 0, x1, h, color=lambda X, Z: base * (1 + 0.07 * noise.fbm_at(X, Z, 0.5, 0.3, seed, 3, c.w_m))[..., None],
               height=0.03, rough=0.9)
    c.rect(x0, h, x1, h + 0.05, color=(0.74, 0.73, 0.70), height=0.06, rough=0.9)           # cap
    c.rect(x0, h - 0.01, x1, h, mul=0.65)
    c.rect(x0, 0, x1, 0.25, mul=lambda X, Z: 0.8 + 0.2 * np.clip(Z / 0.25, 0, 1))


def _pillar(c: Canvas, cx, z1, w, kind, seed, var, brick=None):
    K.pier(c, cx, z1, w=w, proj=0.07, brick=brick, seed=seed)


def _brick_col(c, var):
    return P.pick(((0.58, 0.30, 0.21), (0.66, 0.38, 0.26), (0.52, 0.27, 0.20)), c.seed, var(0, "brick"))


def _kind(var):
    return MASONRY[min(int(var(0, "kind") * len(MASONRY)), len(MASONRY) - 1)]


@band
def pw_reja_low(c: Canvas, b, var):
    """A plinth 0.4-0.6 m and bars to ~1.8 m, a pillar every bay."""
    s = _seed(c, "rjl")
    _clear(c)
    col, kind = _paint(var), _kind(var)
    h = 0.4 + 0.2 * var(0, "plinth")
    top = 1.62 + 0.2 * var(0, "top")
    for k, x, w in bays(c, b.bays):
        _bars(c, x + 0.2, x + w - 0.2, h, top, col, _seed(c, "rjlb", k), rails=("top", "bottom"))
    _masonry(c, 0, c.w_m, h, kind, s, var)
    for k, x, w in bays(c, b.bays):
        _pillar(c, x, top + 0.18, 0.36, kind, _seed(c, "rjlp", k), var, _brick_col(c, var) if kind == "brick" else None)


@band
def pw_reja_full(c: Canvas, b, var):
    """Bars from a low kerb to ~1.9 m between thin posts: the whole garden shows."""
    _clear(c)
    col = _paint(var)
    top = 1.8 + 0.15 * var(0, "top")
    c.rect(0, 0, c.w_m, 0.1, color=(0.62, 0.61, 0.58), height=0.05, rough=0.9)
    for k, x, w in bays(c, b.bays):
        _bars(c, x + 0.06, x + w - 0.06, 0.1, top, col, _seed(c, "rjfb", k), spear=var(0, "spear") < 0.7,
              rails=("top", "bottom", "mid") if var(0, "mid") < 0.5 else ("top", "bottom"))
        c.rect(x - 0.11, 0, x + 0.11, 0.5, color=(0.66, 0.65, 0.62), height=0.1, rough=0.9)      # a concrete stub
        c.rect(x - 0.045, 0, x + 0.045, top + 0.12, color=tuple(np.asarray(col) * 1.1), height=0.12, rough=0.5)
        c.rect(x - 0.06, top + 0.1, x + 0.06, top + 0.14, color=tuple(col), height=0.08, rough=0.5)
    c.rect(0, 0, c.w_m, 0.2, mul=lambda X, Z: 0.82 + 0.18 * np.clip(Z / 0.2, 0, 1))


@band
def pw_reja_mixed(c: Canvas, b, var):
    """Plinth 0.5-0.9 m, bars to ~1.9 m between masonry pillars; a clipped hedge behind some bays."""
    s = _seed(c, "rjm")
    _clear(c)
    col, kind = _paint(var), _kind(var)
    h = 0.5 + 0.4 * var(0, "plinth")
    top = 1.75 + 0.15 * var(0, "top")
    for k, x, w in bays(c, b.bays):
        if var(k, "hedge") < 0.5:
            P.foliage(c, x + 0.15, h - 0.05, x + w - 0.15, 1.95, _seed(c, "rjmh", k), 0.95, color=K.HEDGE, height=None)
        _bars(c, x + 0.2, x + w - 0.2, h, top, col, _seed(c, "rjmb", k), rails=("top", "bottom"))
    _masonry(c, 0, c.w_m, h, kind, s, var)
    bc = _brick_col(c, var) if kind == "brick" else None
    for k, x, w in bays(c, b.bays):
        _pillar(c, x, 2.0, 0.42, kind, _seed(c, "rjmp", k), var, bc)


@band
def pw_reja_top(c: Canvas, b, var):
    """A wall 1.0-1.3 m with bars over it to 2.1 m: the corner lot's fence."""
    s = _seed(c, "rjt")
    _clear(c)
    col, kind = _paint(var), _kind(var)
    h = 1.0 + 0.3 * var(0, "plinth")
    for k, x, w in bays(c, b.bays):
        _bars(c, x + 0.2, x + w - 0.2, h, 2.05, col, _seed(c, "rjtb", k), rails=("top", "bottom"))
    _masonry(c, 0, c.w_m, h, kind, s, var)
    bc = _brick_col(c, var) if kind == "brick" else None
    for k, x, w in bays(c, b.bays):
        _pillar(c, x, 2.1, 0.36, kind, _seed(c, "rjtp", k), var, bc)


@band(period=3)
def pw_reja_gates(c: Canvas, b, var):
    """Gate bays in iron: bay 0 a pedestrian gate between pillars, 1 a sliding bar gate for a car, 2 swing leaves."""
    _clear(c)
    kind = _kind(var)
    bc = _brick_col(c, var) if kind == "brick" else None
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "rjgb", k)
        col = _paint(var, k, "col")
        if k == 0:
            gx0, gx1 = x + 1.3, x + 2.7
            _bars(c, x + 0.4, gx0 - 0.1, 0.5, 1.7, col, sk + 1, rails=("top", "bottom"))
            _bars(c, gx1 + 0.1, x + w - 0.4, 0.5, 1.7, col, sk + 2, rails=("top", "bottom"))
            c.rect(x + 0.2, 0, gx0 - 0.1, 0.5, color=(0.8, 0.78, 0.72), height=0.03, rough=0.9)
            c.rect(gx1 + 0.1, 0, x + w - 0.2, 0.5, color=(0.8, 0.78, 0.72), height=0.03, rough=0.9)
            P.frame(c, gx0, 0.04, gx1, 1.85, 0.05, col, 0.04)
            _bars(c, gx0 + 0.05, gx1 - 0.05, 0.09, 1.8, col, sk + 3, rails=("mid",))
            c.rect(gx1 + 0.22, 1.1, gx1 + 0.34, 1.32, color=(0.25, 0.25, 0.26), height=0.05, rough=0.5)    # intercom
            _pillar(c, gx0 - 0.1, 2.05, 0.4, kind, sk + 4, var, bc)
            _pillar(c, gx1 + 0.1, 2.05, 0.4, kind, sk + 5, var, bc)
        elif k == 1:
            gx0, gx1 = x + 0.45, x + w - 0.45
            P.frame(c, gx0, 0.05, gx1, 1.85, 0.05, col, 0.04)
            _bars(c, gx0 + 0.05, gx1 - 0.05, 0.1, 1.8, col, sk + 1, rails=("mid",))
            c.rect(gx0 - 0.1, 0, gx1 + 0.5, 0.04, color=(0.3, 0.3, 0.3), height=0.02, rough=0.6)             # the track
            _pillar(c, x + 0.21, 2.05, 0.42, kind, sk + 2, var, bc)
            _pillar(c, x + w - 0.21, 2.05, 0.42, kind, sk + 3, var, bc)
        else:
            m = x + w / 2
            for lx0, lx1 in ((x + 0.45, m - 0.02), (m + 0.02, x + w - 0.45)):
                P.frame(c, lx0, 0.04, lx1, 1.85, 0.05, col, 0.04)
                _bars(c, lx0 + 0.05, lx1 - 0.05, 0.09, 1.8, col, sk + int(lx0 * 10), rails=("mid",))
            _pillar(c, x + 0.21, 2.05, 0.42, kind, sk + 2, var, bc)
            _pillar(c, x + w - 0.21, 2.05, 0.42, kind, sk + 3, var, bc)
    c.rect(0, 0, c.w_m, 0.2, mul=lambda X, Z: 0.82 + 0.18 * np.clip(Z / 0.2, 0, 1))
