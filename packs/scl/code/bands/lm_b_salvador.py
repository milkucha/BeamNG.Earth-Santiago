"""Basílica del Salvador (Huérfanos / Almirante Barroso, 1873-1932): its own bands (sheet bne_urbiq_scl_lm_b_c), in their
real colours.

From the references (MAIN data/landmark_refs/13_basilica_salvador: Commons photos 2008-2023, look only): a hall
church of exposed brick (three naves of one height, Burchard then Josué Smith Solar); the front a grey-beige cement
stone screen in a Perpendicular Gothic: a great pointed window of mullions and tracery over the pointed portal,
flanking square towers with tall grouped lancets, gablets and pinnacles, crenellated parapets; the flanks red-brown
brick, chapels in pointed arches below, tall lancets above between brick buttresses, the plinth whitewashed and
tagged; closed since the 2010 earthquake (shored, the glass broken)."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import sd_poly

STONE = (0.69, 0.65, 0.57)
STONE_DK = (0.56, 0.53, 0.47)
BRICK = (0.53, 0.32, 0.25)
WHITEWASH = (0.86, 0.86, 0.84)


def _brick_wall(c, seed, x0=0.0, x1=None, z0=0.0, z1=None):
    x1 = c.w_m if x1 is None else x1
    z1 = c.h_m if z1 is None else z1
    P.brickwork(c, x0, z0, x1, z1, seed, course=0.0875, length=0.30, color=BRICK, mortar=(0.55, 0.50, 0.46))


def _crenels(c, z, h, color, x0=0.0, x1=None, mw=0.7, gap=0.5):
    x1 = c.w_m if x1 is None else x1
    n = max(1, int((x1 - x0) / (mw + gap)))
    p = (x1 - x0) / n
    for i in range(n):
        xa = x0 + i * p + gap / 2
        c.rect(xa, z, xa + mw, z + h, color=color, height=0.1, rough=0.8)
        c.rect(xa + mw - 0.06, z, xa + mw, z + h, mul=0.8)
    c.rect(x0, z - 0.25, x1, z, color=color, height=0.12)


def _tracery_window(c, cx, half, z0, zs, seed, frame, lights=5):
    """A great pointed window: a moulded frame, mullions rising into the head, transoms, dark glass."""
    so = B.pointed_sdf(cx - half - 0.4, cx + half + 0.4, z0, zs, 1.0)
    c.shape(so, cx - half - 0.4, z0, cx + half + 0.4, so.top + 0.1, color=frame, height=0.08, rough=0.8)
    si = B.pointed_sdf(cx - half, cx + half, z0, zs, 1.0)
    B.opening(c, si, cx - half, z0, cx + half, si.top, seed, "stained", 0.45)
    for i in range(1, lights):
        x = cx - half + 2 * half * i / lights
        c.shape(lambda X, Z, x=x: np.maximum(si(X, Z), np.abs(X - x) - 0.07), x - 0.1, z0, x + 0.1, si.top,
                color=frame, height=-0.15)
    for z in np.arange(z0 + 2.2, zs, 2.2):
        c.shape(lambda X, Z, z=z: np.maximum(si(X, Z), np.abs(Z - z) - 0.06), cx - half, z - 0.1, cx + half,
                z + 0.1, color=frame, height=-0.15)
    for k in (-1, 1):                    # two sub-arches in the head
        sa = B.pointed_sdf(cx + (k - 1) * half / 2 + (0.1 if k > 0 else 0), cx + (k + 1) * half / 2 -
                           (0.1 if k < 0 else 0), zs - 0.3, zs + 0.2, 1.0)
        c.shape(lambda X, Z, sa=sa: np.maximum(np.abs(sa(X, Z)) - 0.07, si(X, Z)), cx - half, zs - 0.4,
                cx + half, si.top, color=frame, height=-0.15)


@band
def sv_front(c, b, var):
    """The front between the towers, 18 m wide and 28 m high: the pointed portal under a gablet, a gallery of
    niches, the great window, slender buttresses with pinnacles, the crenellated parapet."""
    w, h = c.w_m, c.h_m
    B.base(c, STONE, _seed(c, "wall"), grime=0.2, mottle=0.06, streak=0.10)
    P.flat(c, 0, 0, w, 1.2, WHITEWASH, _seed(c, "plinth"), var=0.05, height=0.03)
    cx = w / 2
    top = B.lancet(c, cx - 2.3, cx + 2.3, 0.3, 6.5, _seed(c, "door"), STONE_DK, fill="door", t=0.6)
    gab = [(cx - 3.4, 8.6), (cx + 3.4, 8.6), (cx, 11.4)]
    B.U.poly(c, gab, color=STONE_DK, height=0.15)
    for x in (cx - 5.5, cx - 3.8, cx + 3.8, cx + 5.5):
        B.niche(c, x - 0.5, x + 0.5, 5.0, 7.6, STONE)
    B.gothic_band(c, 11.8, STONE_DK, h=0.6)
    _tracery_window(c, cx, 4.4, 12.4, 19.0, _seed(c, "win"), STONE_DK)
    B.buttress(c, 0.0, 1.2, h - 1.8, 1.2, STONE_DK, steps=3)        # (one at each edge: it wraps)
    P.pediment(c, -0.6, 0.6, h - 1.8, 1.6, kind="tri", proj=0.3)
    for x in (cx - 6.8, cx + 6.8):
        B.buttress(c, x, 12.0, h - 2.0, 0.7, STONE_DK, steps=2)
    _crenels(c, h - 1.3, 1.0, STONE)
    B.soot(c, 0, w, h - 1.5, _seed(c, "soot"), 0.12, 4.0)
    B.soot(c, 0, w, 11.5, _seed(c, "soot2"), 0.10, 3.0)
    B.U.tags(c, 0.2, w - 0.2, 1.1, _seed(c, "tags"), n=6, zmin=0.2)


@band
def sv_tower(c, b, var):
    """A front tower's face, 7 m wide, 32 m: a side portal, corner buttresses, tiers of grouped tall lancets with
    gablets, a parapet of tracery and crenels."""
    w, h = c.w_m, c.h_m
    B.base(c, STONE, _seed(c, "wall"), grime=0.2, mottle=0.06, streak=0.10)
    P.flat(c, 0, 0, w, 1.2, WHITEWASH, _seed(c, "plinth"), var=0.05, height=0.03)
    cx = w / 2
    B.lancet(c, cx - 1.1, cx + 1.1, 0.3, 4.6, _seed(c, "door"), STONE_DK, fill="door", t=0.35)
    B.gothic_band(c, 8.5, STONE_DK, h=0.5)
    B.lancet(c, cx - 0.5, cx + 0.5, 10.0, 13.5, _seed(c, "w1"), STONE_DK, t=0.15)
    B.gothic_band(c, 16.5, STONE_DK, h=0.5)
    for k in range(3):
        x = cx + (k - 1) * 1.25
        B.lancet(c, x - 0.45, x + 0.45, 18.0, 26.0, _seed(c, "w2", k), STONE_DK, fill="louvre", t=0.12)
        gab = [(x - 0.6, 27.0), (x + 0.6, 27.0), (x, 28.3)]
        B.U.poly(c, gab, color=STONE_DK, height=0.12)
    for x in (0.4, w - 0.4):
        B.buttress(c, x, 1.2, h - 1.5, 0.8, STONE_DK, steps=4)
    _crenels(c, h - 1.2, 0.9, STONE, mw=0.6, gap=0.45)
    B.soot(c, 0, w, h - 1.4, _seed(c, "soot"), 0.12, 4.0)
    B.U.tags(c, 0.2, w - 0.2, 1.1, _seed(c, "tags"), n=3, zmin=0.2)


@band(period=2)
def sv_side(c, b, var):
    """The brick flanks, two 5 m bays, 24 m: a whitewashed plinth, a chapel's pointed arch per bay to 10 m, a tall
    lancet above (bay 1 shored and its glass broken), brick buttresses on the bay lines, a corbel table."""
    w, h = c.w_m, c.h_m
    _brick_wall(c, _seed(c, "brick"))
    P.flat(c, 0, 0, w, 1.4, WHITEWASH, _seed(c, "plinth"), var=0.06, height=0.03)
    bw = w / 2
    for k in range(2):
        cx = bw * (k + 0.5)
        so = B.pointed_sdf(cx - 1.8, cx + 1.8, 1.4, 6.8, 0.9)
        c.shape(so, cx - 1.8, 1.4, cx + 1.8, so.top, mul=0.8, height=-0.3)
        B.lancet(c, cx - 1.1, cx + 1.1, 2.0, 6.6, _seed(c, "low", k), P.scale(BRICK, 1.15), fill="dark", t=0.25)
        B.lancet(c, cx - 1.0, cx + 1.0, 12.5, 18.5, _seed(c, "up", k), P.scale(BRICK, 1.12),
                 fill="stained" if k == 0 else "dark", t=0.3)
    for k in range(3):
        B.buttress(c, k * bw, 1.4, h - 1.2, 1.0, P.scale(BRICK, 0.95), steps=3)
    B.gothic_band(c, h - 0.8, P.scale(BRICK, 1.1), h=0.7)
    B.soot(c, 0, w, h - 1.0, _seed(c, "soot"), 0.12, 5.0)
    B.U.tags(c, 0.0, w, 1.3, _seed(c, "tags"), n=6, zmin=0.2)
