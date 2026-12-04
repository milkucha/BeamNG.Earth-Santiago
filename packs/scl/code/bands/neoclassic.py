"""Neoclassical / Beaux-Arts blocks of the Centro (bne_urbiq_scl_facade_old)."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F, sd_arch, sd_circle


# --- neoclassical Centro blocks (tuned to street photos, see out/ab/observations.md) ------------------------------
# What the photos show, and these bands draw: a stone-look render (grey or sandstone, the tint), weathered and sooty;
# a tall ground floor of banded-rusticated piers between big rectangular openings (shops, roller shutters, a
# building door), a sign panel at the head of each opening, a dark granite plinth and dirt / painted-over patches up
# to 2.5 m, a projecting entablature on console blocks; upper floors of paired tall windows between pilaster strips
# with iron guard rails, few balconies, split AC units; a heavy cornice blackened underneath.
GRANITE = (0.40, 0.37, 0.36)
SHUTTER_BROWN = (0.36, 0.30, 0.25)


def _soot(c: Canvas, x0, z0, x1, z1, strength, seed, size=0.6, fade_up=None, fade_down=None):
    """Blotchy darkening (city soot, dirt): stronger towards z0 (fade_up) or z1 (fade_down) when given."""
    def m(X, Z):
        n = noise.fbm_at(X, Z, size, size * 0.8, seed, 3, c.w_m)
        t = np.ones_like(Z)
        if fade_up:
            t = np.clip(1 - (Z - z0) / fade_up, 0, 1) ** 1.3
        if fade_down:
            t = np.clip(1 - (z1 - Z) / fade_down, 0, 1) ** 1.3
        return 1 - F(strength) * t * np.clip(0.55 + 0.8 * n, 0, 1.3)
    c.rect(x0, z0, x1, z1, mul=m)


def _patches(c: Canvas, x0, x1, z1, seed, n=3, tone=(0.90, 1.03)):
    """Rectangles painted over (graffiti covered in a not-quite-matching paint), on the lower wall."""
    for i in range(n):
        if noise.h01(seed, i, "on") < 0.35:
            continue
        pw = 0.3 + 0.9 * noise.h01(seed, i, "w")
        px = x0 + (x1 - x0 - pw) * noise.h01(seed, i, "x")
        ph = 0.3 + 0.8 * noise.h01(seed, i, "h")
        pz = 0.7 + (z1 - 0.7 - ph) * noise.h01(seed, i, "z")
        k = tone[0] + (tone[1] - tone[0]) * noise.h01(seed, i, "k")
        c.rect(max(px, x0), pz, min(px + pw, x1), pz + ph, mul=k)


def _console(c: Canvas, cx, z0, z1, w=0.26, proj=0.22):
    """A console block (modillion) under a cornice: lit face, shaded right side and underside, a scroll."""
    c.rect(cx - w / 2, z0, cx + w / 2, z1, color=P.scale(P.WALL, 0.98), height=proj, rough=0.85)
    c.rect(cx + w / 2 - 0.04, z0, cx + w / 2, z1, mul=0.78)
    c.rect(cx - w / 2, z0, cx + w / 2, z0 + 0.03, mul=0.7)
    r = w * 0.3
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, cx, z0 + r + 0.05, r)) - 0.012, cx - r - 0.02, z0 + 0.02,
            cx + r + 0.02, z0 + 2 * r + 0.08, mul=0.72)


@band
def neo_ground(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.045, streak=0.05, grime_bottom=0.10)
    pier = 1.30                              # wide rusticated piers, openings ~2.7 m (photos: c25, c30, b71)
    zo = 3.75                                # head of the openings; the entablature above
    # deep banded rustication: V joints whose lower face is in shadow and upper lip catches the light (c25, b71)
    z = 0.72 + 0.46
    while z < zo - 0.1:
        c.rect(0, z - 0.035, c.w_m, z + 0.035, mul=lambda X, Z, z=z: 0.55 + 0.35 * np.clip((Z - (z - 0.035)) / 0.07,
                                                                                         0, 1), height=-0.05)
        c.rect(0, z + 0.035, c.w_m, z + 0.05, mul=1.06)
        c.rect(0, z - 0.06, c.w_m, z - 0.035, mul=0.92)
        z += 0.46
    # a dark granite plinth, rough-cut (b55, c21)
    P.stone_panels(c, 0, 0, c.w_m, 0.72, GRANITE, _seed(c, "plinth"), pw=0.9, ph=0.72, polished=False,
                   height=0.06, speck=0.16)
    c.rect(0, 0.72, c.w_m, 0.75, mul=1.08, height=0.065)
    # street dirt and painted-over graffiti up to ~2.5 m (a14, b3, c18)
    _soot(c, 0, 0, c.w_m, 2.6, 0.22, _seed(c, "dirt"), size=0.5, fade_up=2.6)
    for k, x, w in bays(c, b.bays):
        _patches(c, x - pier / 2 + 0.05, x + pier / 2 - 0.05, 2.5, _seed(c, "patch", k))
    for k, x, w in bays(c, b.bays):
        x0, x1 = x + pier / 2, x + w - pier / 2
        s = _seed(c, "ng", k)
        # the opening: a plain stucco reveal, deep
        P.reveal(c, x0, 0, x1, zo, 0.40, jamb=0.10)
        zt = 2.95                            # transom: shop / door below, sign or mezzanine light above
        kind = var(k, "kind")
        if kind < 0.42:                      # a shop, glazed, its door at one side
            P.shopfront(c, x0 + 0.10, 0.0, x1 - 0.06, zt, s, frame_col=P.pick((P.STEEL_DARK, P.ALU_BRONZE, P.ALU),
                        c.seed, var(k, "fr")), door=True, mullions=1, lit=0.5)
        elif kind < 0.80:                    # roller shutter, mostly down (most photos, any hour)
            down = 1.0 if var(k, "dn") > 0.4 else 0.55 + 0.3 * var(k, "dn2")
            col = P.pick((P.GALV, SHUTTER_BROWN, P.GALV, (0.50, 0.50, 0.48)), c.seed, var(k, "rc"))
            P.roller_shutter(c, x0 + 0.10, 0.0, x1 - 0.06, zt, down=down, color=col, seed=s, box=0.0,
                             behind=P.shop_interior(c, x0, 0, x1, zt, s, 0.42))
        else:                                # the building's door: tall panelled timber, iron grille over
            wood = P.pick((P.WOOD_DARK, P.WOOD_MID, P.WOOD_RED), c.seed, var(k, "wood"))
            dx0, dx1 = (x0 + x1) / 2 - 0.85, (x0 + x1) / 2 + 0.85
            P.flat(c, x0 + 0.10, 0, x1 - 0.06, zt, P.STONE_DARK, s, var=0.05, height=-0.30)
            P.panelled_door(c, dx0, 0.12, dx1, zt, s, wood, 2, (0.25, 0.45, 0.30), 0.36, 0.13)
            c.rect(dx0 - 0.1, 0, dx1 + 0.1, 0.12, color=P.STONE_LIGHT, height=0.04)          # step
        # over the transom: the shop's sign panel (most) or a mezzanine light with an iron grille
        c.rect(x0 + 0.10, zt - 0.08, x1 - 0.06, zt, color=P.STEEL_DARK, height=-0.25)
        if kind < 0.80 and var(k, "sg") < 0.75:
            P.glass(c, x0 + 0.10, zt, x1 - 0.06, zo - 0.08, s + 7, depth=-0.32, interior="dark", refl=0.7)
            sx0 = x0 + 0.10 + 0.25 * var(k, "sx")
            P.sign(c, sx0, zt + 0.10, x1 - 0.06 - 0.25 * var(k, "sx2"), zt + 0.10 + 0.45 + 0.2 * var(k, "sh"),
                   P.pick(P.SIGNS, c.seed, var(k, "sc")), s, height=-0.05)
        else:
            P.glass(c, x0 + 0.10, zt, x1 - 0.06, zo - 0.08, s + 7, depth=-0.32, interior="dark", refl=0.8)
            P.grille(c, x0 + 0.10, zt, x1 - 0.06, zo - 0.08, "plain", 0.11, 0.018, height=-0.1)
        P.shade_band(c, x0, x1, zo, 0.5, 0.35)
    # the entablature: architrave, frieze, a cornice carried on console blocks over the piers (c25, c30)
    P.moulding(c, zo, [(0.05, 0.0, 0.05, 0.7, 0.9), (0.10, 0.05, 0.05, 1.0, 1.0), (0.03, 0.05, 0.08, 0.8, 1.04)])
    c.rect(0, zo + 0.18, c.w_m, 4.18, mul=0.96, height=0.04)
    for k, x, w in bays(c, b.bays):
        _console(c, x, 3.30, 4.18, w=0.30, proj=0.26)
    z = P.moulding(c, 4.18, [(0.05, 0.10, 0.22, 0.55, 0.8), (0.12, 0.30, 0.30, 0.96, 0.98),
                             (0.04, 0.30, 0.24, 1.06, 1.02)])
    P.streaks(c, 0, c.w_m, 4.18, 0.9, 0.12, _seed(c, "est"))
    c.rect(0, z, c.w_m, c.h_m, mul=0.98)


def _neo_pair(c: Canvas, cx, z0, z1, ww, gap, s, var, k, guard=True):
    """Two tall windows side by side (cx their centre): surround, reveal, timber or painted frames with a
    transom, blinds behind; the lower part a French window behind an iron guard rail."""
    frame_col = P.pick(((0.88, 0.87, 0.84), P.WOOD_DARK, (0.88, 0.87, 0.84), (0.33, 0.27, 0.20)), c.seed,
                       var(k, "frame"))
    for j, wx in enumerate((cx - gap / 2 - ww / 2, cx + gap / 2 + ww / 2)):
        x0, x1 = wx - ww / 2, wx + ww / 2
        sj = s + 31 * j
        P.surround(c, x0, z0, x1, z1, 0.12, 0.04)
        P.reveal(c, x0, z0, x1, z1, 0.28, 0.07)
        gx0, gx1, gz0, gz1 = x0 + 0.07, x1 - 0.04, z0 + 0.02, z1 - 0.05
        P.glass(c, gx0, gz0, gx1, gz1, sj, depth=-0.30, interior=P.pick(
            ("blind_half", "curtain", "blind", "net", "dark", "blind_half"), c.seed, var(k, "in", j)))
        P.frame(c, gx0, gz0, gx1, gz1, 0.06, frame_col, -0.25)
        xm = (gx0 + gx1) / 2
        c.rect(xm - 0.035, gz0, xm + 0.035, gz1, color=frame_col, height=-0.25)
        zt = gz1 - 0.48
        c.rect(gx0, zt - 0.035, gx1, zt + 0.035, color=frame_col, height=-0.25)
        if guard:
            P.railing(c, x0 + 0.02, x1 - 0.02, z0 + 0.02, z0 + 0.95, 0.10, 0.014, 0.03, height=-0.08)
        P.sill_ledge(c, x0 - 0.16, x1 + 0.16, z0, proj=0.07, seed=sj, stain=0.20)


@band
def neo_upper(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.045, streak=0.07)
    P.string_course(c, 0.0, 0.12, 0.04)
    ww, gap, z0, z1 = 1.10, 0.75, 0.30, 2.85          # paired windows, about 1 : 2.3 (b52, c34, c20)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "nu", k)
        balcony = var(k, "balcony") > 0.68           # a shallow balcony across the pair in some bays only
        _neo_pair(c, cx, z0, z1, ww, gap, s, var, k, guard=not balcony)
        hx0, hx1 = cx - gap / 2 - ww - 0.22, cx + gap / 2 + ww + 0.22
        if var(k, "hood") < 0.5:                 # a flat cornice over each window ...
            for wx in (cx - gap / 2 - ww / 2, cx + gap / 2 + ww / 2):
                P.hood(c, wx - ww / 2 - 0.2, wx + ww / 2 + 0.2, z1 + 0.12, 0.16, 0.11)
        else:                                    # ... or a panel joining the pair's heads
            c.rect(hx0 + 0.1, z1 + 0.12, hx1 - 0.1, z1 + 0.42, color=P.scale(P.WALL, 0.97), height=0.04)
            P.frame(c, hx0 + 0.1, z1 + 0.12, hx1 - 0.1, z1 + 0.42, 0.03, P.scale(P.WALL, 0.85), 0.03)
        if balcony:
            bx0, bx1 = hx0, hx1
            for bx in (bx0 + 0.1, cx - 0.06, bx1 - 0.22):
                _console(c, bx + 0.06, -0.02, 0.18, w=0.12, proj=0.30)
            P.moulding(c, 0.16, [(0.04, 0.34, 0.38, 0.7, 0.85), (0.09, 0.38, 0.38, 0.98, 0.98),
                                 (0.03, 0.38, 0.36, 1.05, 1.0)], bx0, bx1)
            P.railing(c, bx0 + 0.04, bx1 - 0.04, 0.32, 1.22, 0.11, 0.016, 0.035, height=0.36, style="bulge")
            P.streaks(c, bx0 + 0.05, bx1 - 0.05, 0.16, 0.5, 0.16, s)
        if var(k, "ac") > 0.80:                  # a split AC unit hung on the pier between the pair (b52, b69)
            P.ac_unit(c, cx - 0.32, 0.55 + 1.2 * var(k, "acz"), s, w=0.64, h=0.48)
    for k, x, w in bays(c, b.bays):              # pilaster strips running up the facade (c34)
        P.pilaster(c, x, 0.12, c.h_m, 0.62, 0.07, capital=0, base_h=0)
    _soot(c, 0, 0, c.w_m, c.h_m, 0.08, _seed(c, "soot"), size=1.2)


@band
def neo_top(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.045, streak=0.08, grime_top=0.10)
    P.string_course(c, 0.0, 0.12, 0.04)
    ww, gap, z0, z1 = 1.05, 0.75, 0.55, 2.35
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "nt", k)
        _neo_pair(c, cx, z0, z1, ww, gap, s, var, k, guard=False)
        for wx in (cx - gap / 2 - ww / 2, cx + gap / 2 + ww / 2):     # a sunk panel under each sill
            P.panel(c, wx - ww / 2 + 0.05, 0.16, wx + ww / 2 - 0.05, z0 - 0.14,
                    lambda X, Z: np.asarray(P.WALL, np.float32) * 0.96, raised=False, bevel=0.025, h=0.0)
        if var(k, "ac") > 0.75:
            P.ac_unit(c, cx - 0.30, 0.9, s, w=0.6, h=0.45)
    # frieze, then a heavy cornice on modillions with dentils; soot under it and streaks down from it (c17, c20)
    P.moulding(c, 2.72, [(0.04, 0.0, 0.06, 0.75, 0.9), (0.03, 0.06, 0.06, 1.02, 1.02)])
    c.rect(0, 2.79, c.w_m, 3.12, mul=0.95, height=0.06)
    z = P.moulding(c, 3.12, [(0.05, 0.06, 0.10, 0.7, 0.85), (0.04, 0.10, 0.12, 0.95, 1.05)])
    P.dentils(c, 0, c.w_m, z, 0.09, 0.06, 0.045, proj=0.22, back=0.15)
    z += 0.09
    pitch = 0.5
    c.rect(0, z, c.w_m, z + 0.16, mul=0.62, height=0.2)                     # the soffit between modillions
    for i in range(int(round(c.w_m / pitch))):
        mx = (i + 0.5) * pitch
        c.rect(mx - 0.07, z, mx + 0.07, z + 0.16, color=P.scale(P.WALL, 0.95), height=0.42)
        c.rect(mx + 0.04, z, mx + 0.07, z + 0.16, mul=0.75)
    z += 0.16
    z = P.moulding(c, z, [(0.05, 0.42, 0.48, 0.55, 0.8), (0.15, 0.50, 0.50, 0.97, 0.99),
                          (0.03, 0.50, 0.50, 0.85, 0.85), (0.06, 0.50, 0.54, 1.0, 1.08),
                          (0.04, 0.54, 0.54, 1.04, 1.04)])
    _soot(c, 0, 1.9, c.w_m, 3.45, 0.38, _seed(c, "csoot"), size=0.5, fade_down=1.4)
    P.streaks(c, 0, c.w_m, 2.72, 1.4, 0.16, _seed(c, "cst"))
    for k, x, w in bays(c, b.bays):
        P.pilaster(c, x, 0.12, 2.72, 0.62, 0.07, capital=0.30, base_h=0)
    _soot(c, 0, 0, c.w_m, c.h_m, 0.08, _seed(c, "soot"), size=1.2)
