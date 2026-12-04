"""rowhouse_1900 families (bne_urbiq_scl_old_a, bne_urbiq_scl_old_b): the modest terrace's shop and garage ground floors and
its other upper floors, and the eclectic mansion (palacete) of Republica, Dieciocho and Concha y Toro.

The mansion (photos: MAIN/out/tex_old/observations.md, rowhouse_1900): ashlar-lined render or sandstone banding,
a granite plinth with basement vents, tall ground-floor windows with segmental heads over sunk baluster panels,
a door up two or three steps; upper floors of French windows with eared surrounds and a cartouche or scrolled
pediment, iron balconets or a balcony across two bays, pilaster strips; a bracketed cornice with a balustraded
parapet on top."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import old_kit as K
from urbiq.textures.bands import rowhouse as R
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F, sd_circle

SHOP_FASCIA = (2.85, 3.55)        # fascia zone of row_t_shop, metres from the band's bottom


# --- the modest terrace ------------------------------------------------------------------------------------------
def shop(c: Canvas, x, w, var, k, sw=2.45, sh=2.72):
    cx = x + w / 2
    x0, x1 = cx - sw / 2, cx + sw / 2
    s = _seed(c, "rts", k)
    c.rect(x0 - 0.05, 0, x1 + 0.05, 0.64, mul=0.9)
    P.reveal(c, x0, 0, x1, sh, 0.26, 0.06)
    kind = var(k, "kind")
    if kind < 0.6:          # roller shutter, mostly down (Bellavista, Dieciocho at any hour)
        P.roller_shutter(c, x0 + 0.06, 0.02, x1 - 0.04, sh - 0.02, down=1.0 if var(k, "dn") < 0.65 else 0.55,
                         color=P.pick(K.SHUTTER_COLS, c.seed, var(k, "rc")), seed=s, box=0.0,
                         behind=P.shop_interior(c, x0, 0, x1, sh, s, 0.5))
    else:
        P.shopfront(c, x0 + 0.06, 0.02, x1 - 0.04, sh - 0.02, s,
                    frame_col=P.pick((P.STEEL_DARK, P.ALU, P.ALU_BRONZE), c.seed, var(k, "fr")), door=True,
                    mullions=1)
    za, zb = SHOP_FASCIA
    K.fascia(c, x0 - 0.1, x1 + 0.1, za, zb, var, k, s + 9, painted=var(k, "paint") < 0.45)
    if var(k, "awn") > 0.82:
        P.awning(c, x0, x1, za - 0.02, 0.55, P.pick(P.FABRIC, c.seed, var(k, "awc")), s, proj=0.5)


def garage(c: Canvas, x, w, var, k, gw=2.55, gh=2.85):
    cx = x + w / 2
    x0, x1 = cx - gw / 2, cx + gw / 2
    s = _seed(c, "rtg", k)
    P.surround(c, x0, 0, x1, gh, 0.14, 0.04)
    P.reveal(c, x0, 0, x1, gh, 0.18, 0.06)
    if var(k, "gk") < 0.5:  # a panelled timber garage door (k_row 24)
        wood = P.pick((P.WOOD_MID, (0.55, 0.40, 0.22), P.WOOD_DARK, P.WOOD_GREEN), c.seed, var(k, "gw"))
        P.panelled_door(c, x0, 0.02, x1, gh, s, wood, leaves=2, rows=(0.35, 0.35, 0.30), depth=0.18, stile=0.14)
    else:
        col = P.pick(((0.62, 0.66, 0.70), (0.25, 0.27, 0.30), (0.55, 0.15, 0.12), (0.30, 0.40, 0.55)), c.seed,
                     var(k, "gc"))
        P.metal_gate(c, x0 + 0.06, 0.02, x1 - 0.04, gh - 0.04, col, s, rib=0.13, height=-0.12,
                     style="ribs" if var(k, "gs") < 0.6 else "grille")
    K.dirt(c, x0, 0, x1, 1.0, 0.2, s + 3, size=0.4, fade_up=1.0)


@band(period=4)
def row_t_shop(c: Canvas, b, var):
    R.wall(c, grime=0.12)
    R.plinth(c)
    R.ground_wear(c, 1.3)
    P.string_course(c, 3.78, 0.22, 0.07)
    for k, x, w in bays(c, b.bays):
        m = k % 4
        if m in (0, 1, 3):
            shop(c, x, w, var, k)
        else:
            R.ground_door(c, x, w, var, k, dw=1.1)
    R.ground_weather(c, 1.3)


@band(period=4)
def row_t_garage(c: Canvas, b, var):
    R.ground_wall(c)
    R.ground_wear(c, 1.1)
    for k, x, w in bays(c, b.bays):
        m = k % 4
        if m == 0:
            garage(c, x, w, var, k)
        elif m == 2:
            R.ground_door(c, x, w, var, k)
        else:
            R.ground_window(c, x, w, var, k)
    R.ground_weather(c, 1.1)


@band
def row_t_upper_b(c: Canvas, b, var):
    """The terrace upper floor with exterior louvred shutters or persianas, guard rails, AC units."""
    R.wall(c)
    R.upper_wear(c)
    P.string_course(c, 0.0, 0.20, 0.06)
    for k, x, w in bays(c, b.bays):
        R.upper_window(c, x, w, var, k, "shutters")
    R.upper_weather(c)


@band
def row_t_upper_c(c: Canvas, b, var):
    """The terrace upper floor with a balcony on consoles in some bays (glazed in by its owner now and then) and
    plain sills in the others."""
    R.wall(c)
    R.upper_wear(c)
    P.string_course(c, 0.0, 0.20, 0.06)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "rtc", k)
        balcony = var(k, "balc") < 0.5
        R.upper_window(c, x, w, var, k, "plain" if balcony else "balconet")
        if balcony:
            bx0, bx1 = cx - 1.05, cx + 1.05
            for bx in (bx0 + 0.15, bx1 - 0.15):
                c.rect(bx - 0.07, -0.05, bx + 0.07, 0.22, color=P.scale(P.WALL, 0.96), height=0.3)
                c.rect(bx + 0.04, -0.05, bx + 0.07, 0.22, mul=0.75)
            P.moulding(c, 0.22, [(0.04, 0.34, 0.40, 0.65, 0.85), (0.08, 0.40, 0.40, 0.98, 0.98)], bx0, bx1)
            if var(k, "glazed") < 0.35:          # glazed in: aluminium frames over the railing
                P.flat(c, bx0 + 0.03, 0.34, bx1 - 0.03, 1.05, P.scale(P.WALL, 0.92), s, height=0.40)
                P.glass(c, bx0 + 0.05, 1.05, bx1 - 0.05, 2.75, s + 1, depth=0.35, interior="curtain", refl=1.2)
                for i in range(5):
                    mx = bx0 + 0.05 + (bx1 - bx0 - 0.1) * i / 4
                    c.rect(mx - 0.025, 1.05, mx + 0.025, 2.75, color=P.ALU, height=0.40)
                c.rect(bx0 + 0.03, 2.72, bx1 - 0.03, 2.80, color=P.ALU, height=0.40)
            else:
                P.railing(c, bx0 + 0.04, bx1 - 0.04, 0.34, 1.25, 0.11, 0.016, 0.035, height=0.38, style="scroll")
                if var(k, "plant") < 0.5:
                    P.foliage(c, bx0 + 0.1, 0.34, bx0 + 0.55, 1.0, s + 2, density=0.8, height=0.3)
            P.streaks(c, bx0 + 0.05, bx1 - 0.05, 0.22, 0.5, 0.18, s)
    R.upper_weather(c)


# --- the mansion (palacete) --------------------------------------------------------------------------------------
M_SILL, M_HEAD, M_W = 0.40, 2.80, 1.15


def ashlar(c: Canvas, z0, z1, nb, course=0.42, groove=0.018, depth=0.012):
    """Render lined out as ashlar: horizontal joints and staggered vertical ones (relief only at the joints)."""
    z = z0 + course
    row = 0
    while z < z1 - 0.05:
        c.rect(0, z - groove / 2, c.w_m, z + groove / 2, mul=0.82, height=-depth, hmode="add")
        z += course
    bl = c.w_m / nb                      # nb blocks across the sheet: a whole number per bay
    z = z0
    while z < z1 - 0.05:
        off = (row % 2) * bl / 2
        for i in range(nb):
            jx = i * bl + off
            c.rect(jx - groove / 2, z, jx + groove / 2, min(z + course, z1), mul=0.86, height=-depth, hmode="add")
        z += course
        row += 1


def cartouche(c: Canvas, cx, z, w=0.55, h=0.30, proj=0.07):
    """A scrolled cartouche / small broken pediment over a window head."""
    c.shape(lambda X, Z: np.maximum(sd_circle(X, Z, cx, z, w / 2), z - Z), cx - w / 2, z, cx + w / 2, z + w / 2,
            color=P.scale(P.WALL, 0.99), height=proj)
    for sx in (-1, 1):
        c.shape(lambda X, Z, sx=sx: np.abs(sd_circle(X, Z, cx + sx * w * 0.32, z + h * 0.35, h * 0.28)) - 0.02,
                cx - w, z, cx + w, z + h, mul=0.75)
    c.rect(cx - 0.07, z, cx + 0.07, z + h * 0.9, color=P.scale(P.WALL, 1.02), height=proj + 0.03)


def mansion_ground_wall(c: Canvas):
    s = _seed(c, "mwall")
    P.plaster(c, s, mottle=0.04, streak=0.05, grime_bottom=0.10, relief=0.0015)
    ashlar(c, 0.75, 3.70, 8)
    P.stone_panels(c, 0, 0, c.w_m, 0.72, K.GRANITE_PINK, _seed(c, "mpl"), pw=1.0, ph=0.72, polished=False,
                   height=0.06, speck=0.14)
    c.rect(0, 0.72, c.w_m, 0.76, mul=1.08, height=0.065)
    z = P.moulding(c, 3.70, [(0.05, 0.0, 0.06, 0.7, 0.9), (0.14, 0.06, 0.08, 0.98, 0.98),
                             (0.04, 0.08, 0.05, 1.06, 1.0)])
    P.streaks(c, 0, c.w_m, 3.70, 1.0, 0.10, s + 3)


@band
def row_m_ground(c: Canvas, b, var):
    mansion_ground_wall(c)
    for k, x, w in bays(c, b.bays):
        K.patches(c, x + 0.1, x + w - 0.1, 0.8, 2.4, _seed(c, "mpatch", k), n=2)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "rmg", k)
        K.plinth_vents(c, cx, 0.22)
        if var(k, "door") < 0.25:                # the house door, up three steps, glazed and barred
            dw, dz1 = 1.40, 3.05
            x0, x1 = cx - dw / 2, cx + dw / 2
            K.eared_surround(c, x0, 0.36, x1, dz1, t=0.16, proj=0.06, ear=0.10, key=True)
            wood = P.pick((P.WOOD_DARK, P.WOOD_MID, P.WOOD_RED), c.seed, var(k, "wood"))
            P.panelled_door(c, x0, 0.36, x1, dz1 - 0.5, s, wood, leaves=2, rows=(0.25, 0.45, 0.30), depth=0.3,
                            stile=0.11, glazed_top=True)
            P.reveal(c, x0, dz1 - 0.5, x1, dz1, 0.3, 0.06)
            P.glass(c, x0 + 0.08, dz1 - 0.44, x1 - 0.06, dz1 - 0.05, s, depth=-0.32, interior="dark")
            P.grille(c, x0 + 0.06, dz1 - 0.46, x1 - 0.04, dz1 - 0.03, "sun", 0.1, 0.016, height=-0.2, seed=s)
            for st in range(3):
                c.rect(x0 - 0.2 + st * 0.05, st * 0.12, x1 + 0.2 - st * 0.05, (st + 1) * 0.12,
                       color=P.scale(P.STONE_LIGHT, 1 - 0.04 * st), height=0.08 - st * 0.02)
        else:                                    # a tall window with a segmental head over a baluster panel
            ww, z0, z1 = 1.15, 1.25, 3.05
            x0, x1 = cx - ww / 2, cx + ww / 2
            K.eared_surround(c, x0, z0, x1, z1, t=0.14, proj=0.05, ear=0.0, key=True)
            K.baluster_panel(c, x0 - 0.04, x1 + 0.04, 0.82, z0 - 0.08)
            frame_col = P.pick((K.SASH_WHITE, P.WOOD_DARK, K.SASH_WHITE), c.seed, var(k, "fc"))
            if var(k, "closed") < 0.2:
                K.closed_leaves(c, x0, z0, x1, z1, s, P.pick(K.WOODS, c.seed, var(k, "wood")), depth=0.30)
            else:
                K.casement(c, x0, z0, x1, z1, s, frame_col, depth=0.30, panes_z=1, transom=0.45)
            if var(k, "gr") < 0.7:
                P.grille(c, x0 + 0.02, z0 + 0.02, x1 - 0.02, z1 - 0.02, "colonial", 0.12, 0.018, height=0.04,
                         seed=s)
            P.sill_ledge(c, x0 - 0.16, x1 + 0.16, z0, proj=0.07, seed=s, stain=0.14)
    K.dirt(c, 0, 0, c.w_m, 2.3, 0.12, _seed(c, "mdirt"), size=0.45, fade_up=2.3)
    K.cable(c, 3.55, 0.08, _seed(c, "mcable"))


def mansion_upper(c: Canvas, b, var, variant: str):
    """Upper floor of the mansion: pilaster strips, French windows with eared surrounds and a cartouche, iron
    balconets (a), a balcony across with shutters closed in some bays (b), blinds and AC units (c)."""
    s0 = _seed(c, "mup")
    P.plaster(c, s0, mottle=0.04, streak=0.06, relief=0.0015)
    P.string_course(c, 0.0, 0.16, 0.05)
    for k, x, w in bays(c, b.bays):
        P.pilaster(c, x, 0.16, c.h_m, 0.36, 0.05, capital=0.0, base_h=0.0)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "mu", k)
        x0, x1 = cx - M_W / 2, cx + M_W / 2
        K.eared_surround(c, x0, M_SILL, x1, M_HEAD, t=0.14, proj=0.05, ear=0.10, key=False)
        zt = P.hood(c, x0 - 0.26, x1 + 0.26, M_HEAD + 0.16, 0.16, 0.12)
        ped = var(k, "cart")
        if ped < 0.4:                            # a segmental pediment over the hood
            P.pediment(c, x0 - 0.26, x1 + 0.26, zt, 0.30, "seg", 0.12, 0.09)
        elif ped < 0.7:                          # or a cartouche
            cartouche(c, cx, zt, w=0.62, h=0.34)
        frame_col = P.pick((K.SASH_WHITE, P.WOOD_DARK, K.SASH_WHITE, P.WOOD_MID), c.seed, var(k, "fc"))
        closed = variant == "b" and var(k, "closed") < 0.45
        if closed:
            K.closed_leaves(c, x0, M_SILL, x1, M_HEAD, s, P.pick(K.WOODS, c.seed, var(k, "wood")), depth=0.28,
                            louvre=True)
        else:
            K.casement(c, x0, M_SILL, x1, M_HEAD, s, frame_col, depth=0.28, panes_z=1, transom=0.45,
                       interior=P.pick(("curtain", "net", "blind_half", "dark", "curtain2"), c.seed, var(k, "in")))
            if variant == "c" and var(k, "pers") < 0.5:
                R.persiana(c, x0 + 0.07, M_SILL, x1 - 0.04, M_HEAD - 0.05, s, 0.25 + 0.6 * var(k, "pd"))
        if variant == "b" and var(k, "balc") < 0.6:   # a balcony on consoles across the bay
            bx0, bx1 = x + 0.35, x + w - 0.35
            for bx in (bx0 + 0.15, cx, bx1 - 0.15):
                c.rect(bx - 0.07, -0.08, bx + 0.07, 0.24, color=P.scale(P.WALL, 0.96), height=0.32)
                c.rect(bx + 0.04, -0.08, bx + 0.07, 0.24, mul=0.75)
            P.moulding(c, 0.24, [(0.04, 0.36, 0.42, 0.65, 0.85), (0.08, 0.42, 0.42, 0.98, 0.98)], bx0, bx1)
            P.railing(c, bx0 + 0.04, bx1 - 0.04, 0.36, 1.26, 0.11, 0.016, 0.035, height=0.40, style="scroll")
            P.streaks(c, bx0 + 0.05, bx1 - 0.05, 0.24, 0.6, 0.2, s)
        else:
            bx0, bx1 = x0 - 0.14, x1 + 0.14
            c.rect(bx0, 0.24, bx1, 0.34, color=P.scale(P.WALL, 0.97), height=0.22)
            c.rect(bx0, 0.24, bx1, 0.27, mul=0.75)
            P.railing(c, bx0 + 0.02, bx1 - 0.02, 0.34, 1.20, 0.10, 0.015, 0.03, height=0.25, style="bulge")
            P.streaks(c, bx0, bx1, 0.24, 0.3, 0.12, s)
        if variant == "c" and var(k, "ac") > 0.55:
            P.ac_unit(c, x + 0.04, 0.55 + 1.0 * var(k, "acz"), s, w=0.56, h=0.42)
    K.dirt(c, 0, 0, c.w_m, c.h_m, 0.07, _seed(c, "mudirt"), size=1.0)
    K.dirt(c, 0, c.h_m - 0.6, c.w_m, c.h_m, 0.10, _seed(c, "mutop"), size=0.5, fade_down=0.6)


@band
def row_m_upper_a(c: Canvas, b, var):
    mansion_upper(c, b, var, "a")


@band
def row_m_upper_b(c: Canvas, b, var):
    mansion_upper(c, b, var, "b")


@band
def row_m_upper_c(c: Canvas, b, var):
    mansion_upper(c, b, var, "c")


@band
def row_m_top(c: Canvas, b, var):
    """The mansion's top floor: shorter windows, a frieze, a cornice on brackets and a balustraded parapet."""
    s0 = _seed(c, "mtop")
    P.plaster(c, s0, mottle=0.04, streak=0.07, relief=0.0015, grime_top=0.08)
    P.string_course(c, 0.0, 0.16, 0.05)
    for k, x, w in bays(c, b.bays):
        P.pilaster(c, x, 0.16, 2.30, 0.36, 0.05, capital=0.2, base_h=0.0)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "mt", k)
        x0, x1 = cx - 0.55, cx + 0.55
        K.eared_surround(c, x0, 0.45, x1, 1.95, t=0.12, proj=0.05, ear=0.08, key=True)
        K.casement(c, x0, 0.45, x1, 1.95, s, P.pick((K.SASH_WHITE, P.WOOD_DARK), c.seed, var(k, "fc")),
                   depth=0.26, panes_z=1, transom=0.0)
        P.sill_ledge(c, x0 - 0.14, x1 + 0.14, 0.45, proj=0.06, seed=s, stain=0.16)
    z = P.moulding(c, 2.30, [(0.04, 0.0, 0.05, 0.75, 0.9), (0.04, 0.05, 0.05, 1.02, 1.02)])
    c.rect(0, z, c.w_m, 2.62, mul=0.96, height=0.04)                         # frieze
    for k, x, w in bays(c, b.bays):              # brackets (modillions) under the cornice
        for j in range(4):
            mx = x + (j + 0.5) * w / 4
            c.rect(mx - 0.07, 2.50, mx + 0.07, 2.74, color=P.scale(P.WALL, 0.97), height=0.28)
            c.rect(mx + 0.04, 2.50, mx + 0.07, 2.74, mul=0.75)
    z = P.moulding(c, 2.74, [(0.05, 0.28, 0.32, 0.55, 0.8), (0.12, 0.34, 0.34, 0.97, 0.98),
                             (0.04, 0.34, 0.30, 1.06, 1.02)])
    # balustraded parapet: plinth, balusters, coping; solid dies over the bay lines
    c.rect(0, z, c.w_m, z + 0.12, color=P.scale(P.WALL, 0.97), height=0.04)
    K.baluster_panel(c, 0, c.w_m, z + 0.12, c.h_m - 0.10, n=b.bays * 19, proj=0.06)
    for k, x, w in bays(c, b.bays):
        c.rect(x - 0.22, z, x + 0.22, c.h_m, color=P.scale(P.WALL, 0.99), height=0.08)
        c.rect(x + 0.16, z, x + 0.22, c.h_m, mul=0.8)
    K.dirt(c, 0, 1.6, c.w_m, 2.8, 0.28, _seed(c, "mtsoot"), size=0.5, fade_down=1.0)
    P.streaks(c, 0, c.w_m, 2.30, 1.2, 0.14, s0 + 5)
