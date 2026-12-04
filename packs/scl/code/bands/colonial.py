"""Colonial / adobe one-storey row houses (bne_urbiq_scl_facade_old), tuned to street photos of Yungay, Brasil,
Bellavista and Dieciocho (MAIN/out/tex_old/observations.md, colonial_row).

What the photos show and these bands draw: a thick rendered adobe wall 4.5-5 m to the eave, tinted strongly
(cobalt, ochre, oxblood, green, turquoise, white); a darker painted zocalo 0.8-1.0 m; tall windows about
1.2 x 2.4 m deep in the wall behind an iron grille (vertical bars, a diamond lattice or the older scrolled crest),
some with shutters closed or boarded up with tin; a tall zaguan door (rectangular with a barred transom, or arched
with a fanlight); dirt, painted-over graffiti and render fallen off down to the adobe on the lower wall; cables
strung along under the eave."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import old_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F, sd_arch, sd_poly

ZOC = 0.85          # zocalo top
SILL = 1.00         # window sill
HEAD = 3.45         # window head
EAVE = 4.06         # the cornice under the eave starts here


def lattice_grille(c: Canvas, x0, z0, x1, z1, pitch=0.22, bar=0.018, height=0.07):
    """A diagonal (diamond) lattice grille in a flat frame, as on many Yungay windows."""
    kw = dict(color=P.IRON, height=height, rough=0.5)
    P.frame(c, x0, z0, x1, z1, bar * 1.6, P.IRON, height)

    def sd(X, Z):
        a = ((X - x0) + (Z - z0)) % pitch
        b = ((X - x0) - (Z - z0)) % pitch
        d = np.minimum(np.minimum(a, pitch - a), np.minimum(b, pitch - b)) * 0.7071
        return d - bar / 2
    c.shape(sd, x0, z0, x1, z1, **kw)


def wall(c: Canvas, seed_key="wall", zoc=ZOC, eave=EAVE, cornice=True):
    """The adobe wall: render, zocalo, the eave's cornice and shadow, dirt, patches, peeling, cables."""
    s = _seed(c, seed_key)
    P.plaster(c, s, mottle=0.06, streak=0.06, grime_bottom=0.10, relief=0.0025)
    zk = noise.h01(c.seed, "zoc kind")
    P.flat(c, 0, 0, c.w_m, zoc, P.scale(P.WALL, 0.62 if zk < 0.6 else 0.74), _seed(c, "zoc"), var=0.07,
           height=0.025, rough=0.85)
    c.rect(0, zoc, c.w_m, zoc + 0.035, mul=1.06, height=0.03)
    c.rect(0, 0, c.w_m, 0.25, mul=lambda X, Z: 0.80 + 0.20 * np.clip(Z / 0.25, 0, 1))      # splash
    if cornice:
        P.moulding(c, eave, [(0.05, 0.0, 0.03, 0.7, 0.9), (0.08, 0.03, 0.10, 0.75, 1.0),
                             (0.10, 0.10, 0.12, 0.98, 0.98), (0.05, 0.12, 0.14, 1.05, 1.0),
                             (0.04, 0.14, 0.14, 0.9, 0.9)])
        P.shade_band(c, 0, c.w_m, c.h_m, 0.45, 0.35)
        P.streaks(c, 0, c.w_m, eave, 1.2, 0.10, s + 5)


def wear(c: Canvas, amount=1.0):
    """On the wall before the openings go in: painted-over patches, render fallen off (low down, in clusters)."""
    for k, x, w in bays(c, 4):
        K.patches(c, x + 0.1, x + w - 0.1, 0.9, 2.6, _seed(c, "patch", k), n=3)
    K.peeling(c, 0, 0.5, c.w_m, 2.4, _seed(c, "peel"), amount=0.16 * amount, size=0.5)
    K.peeling(c, 0, 3.4, c.w_m, 4.0, _seed(c, "peel2"), amount=0.10 * amount, size=0.4)


def weather(c: Canvas, amount=1.0):
    """Over everything: lower-wall dirt and a cable under the eave."""
    K.dirt(c, 0, 0, c.w_m, 2.0, 0.12 * amount, _seed(c, "dirt"), size=0.35, fade_up=2.0)
    K.cable(c, 3.78, 0.10, _seed(c, "cable"))


def window(c: Canvas, x, w, var, k, sill=SILL, head=HEAD, ww=1.20, surround=True):
    """A tall window deep in the adobe wall behind its grille; shutters, glass or tin by hash."""
    cx = x + w / 2
    x0, x1 = cx - ww / 2, cx + ww / 2
    s = _seed(c, "cw", k)
    if surround:                # a flat plaster band round the opening
        P.frame(c, x0 - 0.14, sill - 0.06, x1 + 0.14, head + 0.14, 0.14, P.scale(P.WALL, 1.0), 0.02, sides="lrt")
    state = var(k, "state")
    wood = P.pick(K.WOODS, c.seed, var(k, "wood"))
    if state < 0.30:            # shutters closed
        K.closed_leaves(c, x0, sill, x1, head, s, wood, depth=0.42, louvre=var(k, "louv") > 0.5)
    elif state < 0.38:          # boarded up with a sheet of tin
        P.reveal(c, x0, sill, x1, head, 0.40, 0.08)
        K.tin_sheet(c, x0 + 0.08, sill + 0.03, x1 - 0.04, head - 0.05, s)
    else:                       # a casement of small panes, a leaf of the shutters folded back or half shut
        fc = P.pick((P.scale(P.WALL, 0.92), wood, K.SASH_WHITE), c.seed, var(k, "fc"))
        K.casement(c, x0, sill, x1, head, s, fc, depth=0.40, panes_z=3, transom=0.5)
        if state > 0.80:
            P.louvred(c, x0 + 0.08, sill + 0.04, (x0 + x1) / 2, head - 0.05, wood, s, height=-0.33)
    g = var(k, "grille")
    if g < 0.40:
        P.grille(c, x0 - 0.06, sill - 0.04, x1 + 0.06, head + 0.02, "plain", 0.11, 0.02, height=0.07, seed=s)
    elif g < 0.70:
        lattice_grille(c, x0 - 0.04, sill - 0.02, x1 + 0.04, head + 0.02)
    else:
        P.grille(c, x0 - 0.06, sill - 0.04, x1 + 0.06, head + 0.02, "colonial", 0.115, 0.02, height=0.07, seed=s)
    P.sill_ledge(c, x0 - 0.10, x1 + 0.10, sill, proj=0.05, seed=s, stain=0.14)


def door(c: Canvas, x, w, var, k, dw=1.70, head=3.30):
    """The zaguan: a tall double door, rectangular with a barred transom light, or arched with a fanlight."""
    cx = x + w / 2
    x0, x1 = cx - dw / 2, cx + dw / 2
    s = _seed(c, "cd", k)
    wood = P.pick(K.WOODS, c.seed, var(k, "door"))
    c.rect(x0 - 0.16, 0, x1 + 0.16, ZOC + 0.04, color=P.scale(P.WALL, 0.95), height=0.02)  # the zocalo stops here
    if var(k, "dk") < 0.6:      # rectangular, transom light with bars (most in Yungay / Brasil)
        zt = head - 0.55
        P.frame(c, x0 - 0.15, 0, x1 + 0.15, head + 0.15, 0.15, P.scale(P.WALL, 1.0), 0.03, sides="lrt")
        P.panelled_door(c, x0, 0.12, x1, zt, s, wood, leaves=2, rows=(0.28, 0.44, 0.28), depth=0.42, stile=0.12)
        P.reveal(c, x0, zt, x1, head, 0.42, 0.07)
        c.rect(x0 + 0.07, zt, x1 - 0.04, zt + 0.08, color=wood, height=-0.36)
        P.glass(c, x0 + 0.1, zt + 0.1, x1 - 0.07, head - 0.06, s, depth=-0.44, interior="dark")
        P.grille(c, x0 + 0.07, zt + 0.08, x1 - 0.04, head - 0.04, "sun", 0.1, 0.016, height=-0.30, seed=s)
    else:                       # arched, a fanlight over the leaves
        zs = head - dw / 2
        ztop = head
        c.shape(lambda X, Z: sd_arch(X, Z, x0 - 0.16, x1 + 0.16, 0, zs), x0 - 0.2, 0, x1 + 0.2, ztop + 0.2,
                color=P.scale(P.WALL, 1.0), height=0.03)
        c.shape(lambda X, Z: np.abs(sd_arch(X, Z, x0 - 0.16, x1 + 0.16, 0, zs)) - 0.012, x0 - 0.2, 0.05,
                x1 + 0.2, ztop + 0.2, mul=0.8)
        c.shape(lambda X, Z: sd_arch(X, Z, x0, x1, 0, zs), x0, 0, x1, ztop, mul=0.78, height=-0.42)
        P.panelled_door(c, x0, 0.12, x1, zs, s, wood, leaves=2, rows=(0.28, 0.44, 0.28), depth=0.42, stile=0.12)
        c.rect(x0, zs - 0.12, x1, zs, color=P.wood(c, P.scale(wood, 0.9), s), height=-0.36)
        P.fanlight(c, x0, x1, zs, s, arched=True, frame_col=wood, depth=0.42)
        P.keystone(c, cx, ztop + 0.16, 0.26, 0.36, 0.06)
    c.rect(x0 - 0.05, 0, x1 + 0.05, 0.12, color=P.STONE_LIGHT, height=0.04, rough=0.7)     # step
    if var(k, "lamp") > 0.6:
        P.light_fitting(c, x1 + 0.40, 2.6, s)


@band
def colonial_window(c: Canvas, b, var):
    wall(c)
    wear(c)
    for k, x, w in bays(c, b.bays):
        window(c, x, w, var, k)
    weather(c)


@band(period=2)
def colonial_door(c: Canvas, b, var):
    wall(c)
    wear(c)
    for k, x, w in bays(c, b.bays):
        if k % 2:
            door(c, x, w, var, k)
        else:
            window(c, x, w, var, k)
    weather(c)
