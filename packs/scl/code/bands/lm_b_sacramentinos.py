"""Basílica de los Sacramentinos (Arturo Prat / Santa Isabel, 1912-31, after Paris's Sacré-Coeur): its own bands
(sheet bne_urbiq_scl_lm_b_e), in their real colours.

From the references (MAIN data/landmark_refs/14_sacramentinos: Commons photos 2009-2021, Mapillary, look only):
Romano-Byzantine, a khaki-beige cement stone weathered dark in its joints: the front up a flight of steps, three
round-arched portals (the middle one doubled) with colonnettes, an arcade of small arches, a great arch round the
rose window, a gable with a cross; two square towers with long paired slot windows, a clock oculus, open belfries
of colonnettes under ogival stone caps (geometry); the main dome on its arcaded drum at the crossing."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands._base import _seed, band

STONE = (0.66, 0.60, 0.47)
STONE_DK = (0.52, 0.47, 0.37)
STONE_LT = (0.74, 0.69, 0.56)


def _stone(c, seed):
    B.base(c, STONE, seed, grime=0.18, mottle=0.07, streak=0.12)
    B.U.ashlar(c, 0, 0, c.w_m, c.h_m, STONE, seed + 1, bw=1.0, bh=0.5, tone=0.05)


def _arch(c, cx, half, z0, zs, seed, fill="dark", t=0.35, cols=True):
    so = B.U.arch_sdf(cx - half - t, cx + half + t, z0, zs)
    c.shape(so, cx - half - t, z0, cx + half + t, zs + half + t, color=STONE_LT, height=0.1, rough=0.8)
    B.opening(c, B.U.arch_sdf(cx - half, cx + half, z0, zs), cx - half, z0, cx + half, zs + half, seed, fill, 0.45)
    if cols:
        for sx in (-1, 1):
            B.column(c, cx + sx * (half + 0.12), z0, zs, 0.22, STONE_LT, proj=0.18, capital=0.3, base_h=0.2)


@band
def sa_front(c, b, var):
    """The front between the towers, 20 m wide and 26 m to the gable's foot: three portals (the middle doubled),
    an arcade of small arches, the great arch round the rose window, a cornice."""
    w, h = c.w_m, c.h_m
    _stone(c, _seed(c, "wall"))
    cx = w / 2
    for k in range(5):                       # the steps' risers
        c.rect(0, k * 0.3, w, k * 0.3 + 0.3, color=P.scale(STONE_LT, 1.0 - 0.03 * k), height=0.02 * (5 - k))
    for sx in (-1, 1):
        _arch(c, cx + sx * 0.9, 0.75, 1.5, 4.5, _seed(c, "door", sx), fill="door", t=0.25)
        _arch(c, cx + sx * 6.5, 0.9, 1.5, 4.2, _seed(c, "side", sx), fill="door", t=0.3)
    so = B.U.arch_sdf(cx - 2.4, cx + 2.4, 1.5, 5.2)
    c.shape(lambda X, Z: np.abs(so(X, Z)) - 0.25, cx - 2.7, 1.5, cx + 2.7, 7.9, color=STONE_LT, height=0.12)
    B.string(c, 8.2, STONE_LT, h=0.4)
    n = 9
    for i in range(n):
        x = cx - 7.2 + 14.4 * (i + 0.5) / n
        _arch(c, x, 0.45, 9.0, 10.6, _seed(c, "arc", i), fill="glass" if i % 2 else "dark", t=0.12)
    B.string(c, 11.8, STONE_LT, h=0.4)
    _arch(c, cx, 5.2, 12.4, 18.4, _seed(c, "big"), fill="dark", t=0.6, cols=False)
    c.shape(B.U.arch_sdf(cx - 5.2, cx + 5.2, 12.4, 18.4), cx - 5.2, 12.4, cx + 5.2, 23.6, color=STONE,
            height=-0.3)
    B.rose(c, cx, 18.6, 2.6, _seed(c, "rose"), STONE_LT, spokes=12)
    for sx in (-1, 1):
        _arch(c, cx + sx * 3.4, 0.45, 13.0, 15.4, _seed(c, "lw", sx), fill="stained", t=0.1)
    zc = B.cornice(c, h - 1.0, STONE_LT, h=0.8)
    for x in (0.0,):                  # (a pier at each edge: it wraps)
        c.rect(x - 0.6, 0, x + 0.6, h - 1.0, color=STONE_DK, height=0.2)
    B.soot(c, 0, w, h - 1.0, _seed(c, "soot"), 0.15, 5.0)
    B.soot(c, 0, w, 11.8, _seed(c, "soot2"), 0.12, 3.0)


@band
def sa_tower(c, b, var):
    """A tower's shaft, 8.5 m wide and 34 m: corner piers, a small portal, long paired slot windows in two tiers,
    the clock in a round frame, a cornice."""
    w, h = c.w_m, c.h_m
    _stone(c, _seed(c, "wall"))
    cx = w / 2
    _arch(c, cx, 0.9, 1.5, 4.4, _seed(c, "door"), fill="door", t=0.3)
    B.string(c, 8.2, STONE_LT, h=0.4)
    for sx in (-1, 1):
        x = cx + sx * 0.75
        _arch(c, x, 0.32, 10.0, 18.0, _seed(c, "s1", sx), fill="dark", t=0.12, cols=False)
        _arch(c, x, 0.32, 20.0, 27.5, _seed(c, "s2", sx), fill="dark", t=0.12, cols=False)
    B.string(c, 19.2, STONE_LT, h=0.3)
    c.shape(lambda X, Z: B.sd_circle(X, Z, cx, 30.6, 1.3), cx - 1.4, 29.2, cx + 1.4, 32.0, color=STONE_LT,
            height=0.12)
    c.shape(lambda X, Z: B.sd_circle(X, Z, cx, 30.6, 1.0), cx - 1.1, 29.5, cx + 1.1, 31.7,
            color=(0.88, 0.86, 0.80), height=0.08)
    c.rect(cx - 0.03, 30.6, cx + 0.03, 31.4, color=P.IRON, height=0.1)
    c.rect(cx, 30.57, cx + 0.55, 30.63, color=P.IRON, height=0.1)
    for x in (0.0,):                  # (corner piers: they wrap)
        c.rect(x - 0.7, 0, x + 0.7, h - 1.0, color=STONE_DK, height=0.2)
    B.cornice(c, h - 1.0, STONE_LT, h=0.9)
    B.soot(c, 0, w, h - 1.0, _seed(c, "soot"), 0.15, 6.0)


@band
def sa_belfry(c, b, var):
    """A tower's open belfry, 7.5 m wide, 8 m: three tall arched openings on colonnettes, a balustrade below."""
    w, h = c.w_m, c.h_m
    _stone(c, _seed(c, "wall"))
    for k in range(3):
        cx = w * (k + 0.5) / 3
        _arch(c, cx, 0.75, 1.2, 5.6, _seed(c, "op", k), fill="dark", t=0.2)
    B.U.balustrade(c, 0.2, w - 0.2, 0.2, 1.2, STONE_LT, pitch=0.25)
    B.cornice(c, h - 1.0, STONE_LT, h=0.9)
    B.soot(c, 0, w, h - 1.0, _seed(c, "soot"), 0.12, 3.0)


@band(period=2)
def sa_side(c, b, var):
    """The nave, transepts and their gables, two 5 m bays, 20 m: piers, a round-arched window per bay with an
    oculus over it, a corbel table under the cornice."""
    w, h = c.w_m, c.h_m
    _stone(c, _seed(c, "wall"))
    bw = w / 2
    for k in range(2):
        cx = bw * (k + 0.5)
        _arch(c, cx, 1.0, 5.0, 10.5, _seed(c, "w", k), fill="stained", t=0.3)
        B.oculus(c, cx, 14.5, 0.8, _seed(c, "oc", k), STONE_LT)
    for k in range(3):
        c.rect(k * bw - 0.5, 0, k * bw + 0.5, h - 1.2, color=STONE_DK, height=0.2)
    B.string(c, 3.0, STONE_LT, h=0.35)
    B.cornice(c, h - 1.2, STONE_LT, h=1.0)
    B.soot(c, 0, w, h - 1.2, _seed(c, "soot"), 0.14, 5.0)
    B.U.tags(c, 0.0, w, 2.4, _seed(c, "tags"), n=4, zmin=0.3)


@band(period=2)
def sa_drum(c, b, var):
    """The dome's drum, two faces of its polygon (4.5 m each), 10 m: an arched window between colonnettes per face,
    a cornice."""
    w, h = c.w_m, c.h_m
    _stone(c, _seed(c, "wall"))
    bw = w / 2
    for k in range(2):
        cx = bw * (k + 0.5)
        _arch(c, cx, 0.9, 2.0, 6.2, _seed(c, "w", k), fill="dark", t=0.3)
    for k in range(3):
        B.column(c, k * bw, 0.8, h - 1.0, 0.45, STONE_LT, capital=0.4)
    B.string(c, 0.8, STONE_LT, h=0.3)
    B.cornice(c, h - 1.0, STONE_LT, h=0.9)
    B.soot(c, 0, w, h - 1.0, _seed(c, "soot"), 0.12, 3.0)
