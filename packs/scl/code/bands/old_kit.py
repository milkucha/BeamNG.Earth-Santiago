"""Shared drawing helpers of the old-town bands (bne_urbiq_scl_old_a .. _d): weathering, cables, fascias, eared
surrounds, sill panels. No bands are registered here.

Everything that has relief (height) must be placed per bay through var(k, ...) or at fixed positions, so that the
layout repeats bay by bay (packs/scl/tests/textures/test_old.py); random-looking details without relief (dirt, painted-over
patches, peeling paint, cables) may use the canvas position freely."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.canvas import Canvas, F, sd_box, sd_circle

ADOBE = (0.62, 0.50, 0.38)          # earth showing where the render has fallen off
BRICK_OLD = (0.58, 0.30, 0.22)
GRANITE = (0.40, 0.37, 0.36)
GRANITE_PINK = (0.50, 0.42, 0.40)
SHUTTER_BROWN = (0.36, 0.30, 0.25)
SHUTTER_COLS = (P.GALV, SHUTTER_BROWN, P.GALV, (0.50, 0.50, 0.48), (0.30, 0.40, 0.55), (0.55, 0.22, 0.18))
WOODS = (P.WOOD_DARK, P.WOOD_MID, P.WOOD_RED, P.WOOD_GREEN, (0.20, 0.28, 0.42))
SASH_WHITE = (0.90, 0.89, 0.86)


def dirt(c: Canvas, x0, z0, x1, z1, strength, seed, size=0.6, fade_up=None, fade_down=None):
    """Blotchy darkening (city soot, splash): stronger towards z0 (fade_up) or z1 (fade_down) when given."""
    def m(X, Z):
        n = noise.fbm_at(X, Z, size, size * 0.8, seed, 3, c.w_m)
        t = np.ones_like(Z)
        if fade_up:
            t = np.clip(1 - (Z - z0) / fade_up, 0, 1) ** 1.3
        if fade_down:
            t = np.clip(1 - (z1 - Z) / fade_down, 0, 1) ** 1.3
        return 1 - F(strength) * t * np.clip(0.55 + 0.8 * n, 0, 1.3)
    c.rect(x0, z0, x1, z1, mul=m)


def patches(c: Canvas, x0, x1, z0, z1, seed, n=3, tone=(0.88, 1.04), keep=0.35):
    """Rectangles painted over (graffiti covered in a not-quite-matching paint) between z0 and z1."""
    for i in range(n):
        if noise.h01(seed, i, "on") < keep:
            continue
        pw = 0.3 + 1.1 * noise.h01(seed, i, "w")
        px = x0 + max(x1 - x0 - pw, 0) * noise.h01(seed, i, "x")
        ph = 0.3 + 0.9 * noise.h01(seed, i, "h")
        pz = z0 + max(z1 - z0 - ph, 0) * noise.h01(seed, i, "z")
        k = tone[0] + (tone[1] - tone[0]) * noise.h01(seed, i, "k")
        c.rect(max(px, x0), pz, min(px + pw, x1), pz + ph, mul=k)


def peeling(c: Canvas, x0, z0, x1, z1, seed, amount=0.25, under=ADOBE, size=0.35):
    """Render fallen off in blotches, showing adobe or brick (in its own colour) with a darker rim."""
    col = np.asarray(under, F)

    reg = c.region(x0, z0, x1, z1)
    if reg is None:
        return
    n = noise.fbm_at(reg.X, reg.Z, size, size * 0.7, seed, 4, c.w_m)
    gate = noise.fbm_at(reg.X, reg.Z, size * 5, size * 3, seed + 7, 2, c.w_m)       # peeling comes in clusters
    n = n + 0.6 * gate
    thr = 1.0 - 2.2 * amount
    a = np.clip((n - thr) * 14, 0, 1) * reg.cov
    rim = np.clip((n - thr + 0.07) * 14, 0, 1) * reg.cov - a
    c.apply(reg, rim.astype(F), mul=0.78)

    def colf(X, Z):
        g = noise.at(X, Z, 0.03, 0.03, seed + 3, c.w_m)
        return col * (0.85 + 0.3 * g)[..., None]
    c.apply(reg, a.astype(F), color=colf, rough=0.95)


def cable(c: Canvas, z, sag, seed, n=None, color=(0.08, 0.08, 0.08), t=0.012):
    """Electric / phone cables strung along the facade: n sagging spans across the band (it tiles)."""
    n = n or max(1, int(round(c.w_m / 6)))
    span = c.w_m / n

    def sd(X, Z):
        u = (X % span) / span
        zc = z - sag * 4 * u * (1 - u)
        return np.abs(Z - zc) - t / 2
    c.shape(sd, 0, z - sag - 0.02, c.w_m, z + 0.02, color=color, rough=0.5)
    for i in range(n):                    # the clamps where it touches the wall
        c.rect(i * span - 0.02, z - 0.03, i * span + 0.02, z + 0.02, color=color)


def fascia(c: Canvas, x0, x1, z0, z1, var, k, seed, painted=False, colors=P.SIGNS):
    """A blank shop sign in the fascia zone z0..z1 (no text): a boxed panel, or painted on the wall."""
    col = P.pick(colors, c.seed, var(k, "sign"))
    if painted:                             # painted straight onto the render, edges a little uneven
        c.rect(x0, z0, x1, z1, color=lambda X, Z: np.asarray(col, F) * (0.9 + 0.12 * noise.at(
            X, Z, 0.4, 0.2, seed, c.w_m))[..., None], rough=0.85)
        c.rect(x0, z0, x1, z0 + 0.05, mul=0.85)
    else:
        P.sign(c, x0, z0, x1, z1, col, seed, height=0.06)


def eared_surround(c: Canvas, x0, z0, x1, z1, t=0.13, proj=0.05, ear=0.10, key=True):
    """An architrave with ears (crossettes) and a keystone: the 1900s Santiago window."""
    P.surround(c, x0, z0, x1, z1, t, proj, ear=ear)
    if key:
        cx = (x0 + x1) / 2
        P.keystone(c, cx, z1 + t + 0.06, 0.24, 0.34, proj + 0.05)


def baluster_panel(c: Canvas, x0, x1, z0, z1, n=None, proj=0.05):
    """A sunk panel of short balusters under a window (balaustrada ciega): plinth, rail and the balusters."""
    w = x1 - x0
    n = n or max(3, int(round(w / 0.16)))
    c.rect(x0, z0, x1, z1, mul=0.72, height=-0.04)
    p = w / n
    for i in range(n):
        bx = x0 + (i + 0.5) * p
        hw = p * 0.28
        c.shape(lambda X, Z, bx=bx: np.minimum(
            sd_box(X, Z, bx, (z0 + z1) / 2, hw * (0.55 + 0.45 * np.clip(np.abs(Z - (z0 + z1) / 2) /
                                                                       ((z1 - z0) / 2), 0, 1)), (z1 - z0) / 2),
            sd_circle(X, Z, bx, (z0 + z1) / 2 - (z1 - z0) * 0.12, hw * 1.05)),
            bx - p / 2, z0, bx + p / 2, z1, color=P.scale(P.WALL, 0.98), height=proj * 0.6)
        c.rect(bx + hw * 0.4, z0, bx + hw, z1, mul=0.85)
    c.rect(x0 - 0.04, z1, x1 + 0.04, z1 + 0.06, color=P.scale(P.WALL, 1.0), height=proj)
    c.rect(x0 - 0.04, z0 - 0.05, x1 + 0.04, z0, color=P.scale(P.WALL, 0.97), height=proj)


def casement(c: Canvas, x0, z0, x1, z1, seed, frame_col, depth=0.30, panes_z=3, transom=0.45, interior="auto",
             leaves=2):
    """A tall timber casement (two leaves of small panes, a transom light): glass, frame, bars."""
    P.reveal(c, x0, z0, x1, z1, depth, 0.07)
    gx0, gx1, gz0, gz1 = x0 + 0.07, x1 - 0.04, z0 + 0.03, z1 - 0.05
    P.glass(c, gx0, gz0, gx1, gz1, seed, depth=-depth - 0.02, interior=interior)
    P.frame(c, gx0, gz0, gx1, gz1, 0.06, frame_col, -depth + 0.04)
    if leaves == 2:
        xm = (gx0 + gx1) / 2
        c.rect(xm - 0.035, gz0, xm + 0.035, gz1, color=frame_col, height=-depth + 0.04)
    zt = gz1 - transom
    if transom > 0:
        c.rect(gx0, zt - 0.035, gx1, zt + 0.035, color=frame_col, height=-depth + 0.04)
    if panes_z > 1:
        for j in range(1, panes_z):
            zz = gz0 + (zt - gz0) * j / panes_z
            c.rect(gx0, zz - 0.018, gx1, zz + 0.018, color=frame_col, height=-depth + 0.04)


def closed_leaves(c: Canvas, x0, z0, x1, z1, seed, wood, depth=0.30, louvre=False):
    """Interior or exterior shutters closed across the opening: two panelled or louvred leaves."""
    if louvre:
        P.reveal(c, x0, z0, x1, z1, depth, 0.07)
        xm = (x0 + x1) / 2
        P.louvred(c, x0 + 0.07, z0 + 0.03, xm, z1 - 0.05, wood, seed, height=-depth + 0.04)
        P.louvred(c, xm, z0 + 0.03, x1 - 0.04, z1 - 0.05, wood, seed + 1, height=-depth + 0.04)
    else:
        P.panelled_door(c, x0, z0, x1, z1, seed, wood, leaves=2, rows=(0.22, 0.5, 0.28), depth=depth, stile=0.09)


def tin_sheet(c: Canvas, x0, z0, x1, z1, seed, color=(0.55, 0.55, 0.53)):
    """An opening boarded up with a sheet of metal (empty houses), a little rusty."""
    P.corrugated(c, x0, z0, x1, z1, 0.09, color, seed, depth=0.012, rust=0.35)
    c.rect(x0, z0, x1, z1, mul=0.92, height=-0.02, hmode="add")


def plinth_vents(c: Canvas, cx, z, w=0.40, h=0.18):
    """A small barred vent into the basement in a stone plinth."""
    c.rect(cx - w / 2, z, cx + w / 2, z + h, color=(0.07, 0.07, 0.07), height=-0.12)
    for i in range(1, 5):
        bx = cx - w / 2 + w * i / 5
        c.rect(bx - 0.012, z, bx + 0.012, z + h, color=P.IRON, height=-0.04)
