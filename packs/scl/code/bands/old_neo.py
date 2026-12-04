"""neoclassic families (bne_urbiq_scl_old_c): more of the stone palace of the banking district (a banking-hall ground
floor, two more upper variants of neo_upper) and the plainer 1920s stucco block of offices or flats over shops
(Nueva York, Huerfanos, Estado, the Alameda): photos and measurements in MAIN/out/tex_old/observations.md.

The 1920s block: render scored in horizontal bands on every floor, single French windows about 1.2 x 2.3 m every
3 m behind iron guard rails, a few small balconies on consoles, wooden persianas and AC units; a ground floor of
shops between piers clad in dark granite or travertine with sign panels in a stone band above the glazing; a top
floor of shorter windows under a heavy bracketed cornice, sooty underneath."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import neoclassic as N
from urbiq.textures.bands import old_kit as K
from urbiq.textures.bands import rowhouse as R
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F, sd_arch, sd_circle

SHOPS_FASCIA = (3.20, 3.95)       # neo_shops: the sign band over the shop glazing, metres from the band's bottom


# --- the palace ----------------------------------------------------------------------------------------------------
@band
def neo_bank(c: Canvas, b, var):
    """Banking-hall ground floor: a granite plinth with basement vents, deeply rusticated piers, tall round-headed
    windows behind iron grilles, a bronze-and-glass door in some bays, the entablature on consoles."""
    P.plaster(c, _seed(c, "wall"), mottle=0.045, streak=0.05, grime_bottom=0.10)
    pier, zo = 1.45, 3.85
    z = 1.05 + 0.48
    while z < zo - 0.1:                                       # deep V-jointed rustication (k_neo 5)
        c.rect(0, z - 0.04, c.w_m, z + 0.04, mul=lambda X, Z, z=z: 0.5 + 0.38 * np.clip((Z - (z - 0.04)) / 0.08,
                                                                                         0, 1), height=-0.06)
        c.rect(0, z + 0.04, c.w_m, z + 0.055, mul=1.07)
        z += 0.48
    for k, x, w in bays(c, b.bays):                            # the vertical joints of the blocks, staggered
        for j, zz in enumerate(np.arange(1.05, zo, 0.48)):
            for jx in ((x,) if j % 2 else (x - 0.36, x + 0.36)):
                c.rect(jx - 0.02, zz, jx + 0.02, min(zz + 0.48, zo), mul=0.62, height=-0.05)
    P.stone_panels(c, 0, 0, c.w_m, 1.02, K.GRANITE, _seed(c, "plinth"), pw=1.0, ph=0.51, polished=True,
                   height=0.08, speck=0.18)
    c.rect(0, 1.02, c.w_m, 1.06, mul=1.1, height=0.085)
    K.dirt(c, 0, 0, c.w_m, 2.6, 0.18, _seed(c, "dirt"), size=0.5, fade_up=2.6)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        x0, x1 = x + pier / 2, x + w - pier / 2
        s = _seed(c, "nb", k)
        K.patches(c, x - pier / 2 + 0.05, x + pier / 2 - 0.05, 1.1, 2.5, _seed(c, "patch", k))
        r = (x1 - x0) / 2
        zs = zo - r
        if var(k, "door") < 0.3:                               # the bank's door: bronze and glass, a fanlight
            c.shape(lambda X, Z: sd_arch(X, Z, x0, x1, 0, zs), x0, 0, x1, zo, mul=0.75, height=-0.45)
            c.rect(x0 + 0.1, 0, x1 - 0.1, zs, color=(0.24, 0.20, 0.15), height=-0.42, rough=0.4)
            P.glass(c, x0 + 0.35, 0.15, x1 - 0.35, zs - 0.15, s, depth=-0.44, interior="dark", refl=0.8)
            c.rect(cx - 0.04, 0.15, cx + 0.04, zs - 0.15, color=(0.30, 0.25, 0.17), height=-0.40)
            P.fanlight(c, x0 + 0.1, x1 - 0.1, zs, s, arched=True, frame_col=(0.30, 0.25, 0.17), depth=0.44)
            for st in range(2):
                c.rect(x0 - 0.1, st * 0.13, x1 + 0.1, (st + 1) * 0.13, color=P.scale(K.GRANITE, 1.3 - 0.1 * st),
                       height=0.1 - st * 0.03)
        else:                                                  # a hall window over the plinth, grilled
            c.shape(lambda X, Z: sd_arch(X, Z, x0, x1, 1.06, zs), x0, 1.06, x1, zo, mul=0.78, height=-0.40)
            c.shape(lambda X, Z: sd_arch(X, Z, x0 + 0.12, x1 - 0.12, 1.12, zs), x0, 1.06, x1, zo,
                    color=P._glass_color(c, x0, 1.1, x1, zo, s), height=-0.42, rough=0.08)
            fc = P.pick((P.STEEL_DARK, (0.30, 0.25, 0.17), K.SASH_WHITE), c.seed, var(k, "fc"))
            for i in range(1, 3):
                mx = x0 + 0.12 + (x1 - x0 - 0.24) * i / 3
                c.rect(mx - 0.03, 1.12, mx + 0.03, zs, color=fc, height=-0.36)
            c.rect(x0 + 0.12, zs - 0.6, x1 - 0.12, zs - 0.54, color=fc, height=-0.36)
            if var(k, "blind") < 0.4:
                c.rect(x0 + 0.12, zs - 0.54 - 0.9 * var(k, "bl"), x1 - 0.12, zs - 0.54, color=(0.72, 0.70, 0.64),
                       height=-0.38)
            P.grille(c, x0 + 0.08, 1.12, x1 - 0.08, zs - 0.05, "plain", 0.13, 0.022, height=-0.12)
            P.railing(c, x0 + 0.08, x1 - 0.08, 1.12, 1.95, 0.13, 0.02, 0.04, height=-0.1, style="scroll")
            N_v = 11
            P.voussoirs(c, cx, zs, r, r + 0.42, n=N_v, groove=0.04, depth=0.05)
            P.keystone(c, cx, zs + r + 0.42, 0.34, 0.5, 0.10)
        P.shade_band(c, x0, x1, zs + r, 0.6, 0.3)
    P.moulding(c, zo, [(0.05, 0.0, 0.05, 0.7, 0.9), (0.10, 0.05, 0.05, 1.0, 1.0)])
    c.rect(0, zo + 0.15, c.w_m, 4.25, mul=0.96, height=0.04)
    for k, x, w in bays(c, b.bays):
        N._console(c, x, 3.55, 4.25, w=0.32, proj=0.28)
    P.moulding(c, 4.25, [(0.05, 0.10, 0.22, 0.55, 0.8), (0.12, 0.30, 0.30, 0.96, 0.98),
                         (0.04, 0.30, 0.24, 1.06, 1.02)])
    P.streaks(c, 0, c.w_m, 4.25, 1.0, 0.12, _seed(c, "est"))


def palace_upper(c: Canvas, b, var, variant: str):
    """neo_upper's layout (paired windows between pilaster strips) with other incidentals: (b) a balcony across
    most pairs, louvred shutters closed in some windows; (c) no hoods, blinds down, more AC units."""
    P.plaster(c, _seed(c, "wall"), mottle=0.045, streak=0.07)
    P.string_course(c, 0.0, 0.12, 0.04)
    ww, gap, z0, z1 = 1.10, 0.75, 0.30, 2.85
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "nu" + variant, k)
        balcony = variant == "b" and var(k, "balcony") < 0.7
        N._neo_pair(c, cx, z0, z1, ww, gap, s, var, k, guard=not balcony)
        hx0, hx1 = cx - gap / 2 - ww - 0.22, cx + gap / 2 + ww + 0.22
        if variant == "b":
            for j, wx in enumerate((cx - gap / 2 - ww / 2, cx + gap / 2 + ww / 2)):
                P.hood(c, wx - ww / 2 - 0.2, wx + ww / 2 + 0.2, z1 + 0.12, 0.16, 0.11)
                if var(k, "shut", j) < 0.3:
                    K.closed_leaves(c, wx - ww / 2 + 0.05, z0 + 0.03, wx + ww / 2 - 0.04, z1 - 0.06, s + j,
                                    P.pick((P.WOOD_DARK, (0.42, 0.40, 0.36), P.WOOD_GREEN), c.seed, var(k, "sc")),
                                    depth=0.26, louvre=True)
        else:
            c.rect(hx0 + 0.1, z1 + 0.12, hx1 - 0.1, z1 + 0.22, color=P.scale(P.WALL, 0.97), height=0.03)
            for j, wx in enumerate((cx - gap / 2 - ww / 2, cx + gap / 2 + ww / 2)):
                if var(k, "blind", j) < 0.55:
                    R.persiana(c, wx - ww / 2 + 0.07, z0 + 0.02, wx + ww / 2 - 0.04, z1 - 0.05, s + j,
                               0.3 + 0.65 * var(k, "bd", j), color=(0.66, 0.60, 0.50))
        if balcony:
            for bx in (hx0 + 0.1, cx - 0.06, hx1 - 0.22):
                N._console(c, bx + 0.06, -0.02, 0.18, w=0.12, proj=0.30)
            P.moulding(c, 0.16, [(0.04, 0.34, 0.38, 0.7, 0.85), (0.09, 0.38, 0.38, 0.98, 0.98),
                                 (0.03, 0.38, 0.36, 1.05, 1.0)], hx0, hx1)
            P.railing(c, hx0 + 0.04, hx1 - 0.04, 0.32, 1.22, 0.11, 0.016, 0.035, height=0.36, style="bulge")
            P.streaks(c, hx0 + 0.05, hx1 - 0.05, 0.16, 0.5, 0.16, s)
        if var(k, "ac") > (0.45 if variant == "c" else 0.85):
            P.ac_unit(c, cx - 0.32, 0.55 + 1.2 * var(k, "acz"), s, w=0.64, h=0.48)
    for k, x, w in bays(c, b.bays):
        P.pilaster(c, x, 0.12, c.h_m, 0.62, 0.07, capital=0, base_h=0)
    N._soot(c, 0, 0, c.w_m, c.h_m, 0.10, _seed(c, "soot"), size=1.2)


@band
def neo_upper_b(c: Canvas, b, var):
    palace_upper(c, b, var, "b")


@band
def neo_upper_c(c: Canvas, b, var):
    palace_upper(c, b, var, "c")


# --- the 1920s stucco block ----------------------------------------------------------------------------------------
GRANITE_DARK = (0.24, 0.22, 0.22)
TRAVERTINE = (0.80, 0.75, 0.64)


@band
def neo_shops(c: Canvas, b, var):
    """Shops between stone-clad piers (dark granite or travertine for the whole sheet), a stone sign band, the
    building's entrance in some bays."""
    P.plaster(c, _seed(c, "wall"), mottle=0.04, streak=0.05)
    stone = GRANITE_DARK if noise.h01(c.seed, "stone") < 0.55 else TRAVERTINE
    pier = 0.70
    za, zb = SHOPS_FASCIA
    P.stone_panels(c, 0, 0, c.w_m, 4.10, stone, _seed(c, "clad"), pw=0.75, ph=0.60, polished=True, height=0.05,
                   speck=0.10)
    for k, x, w in bays(c, b.bays):
        x0, x1 = x + pier / 2, x + w - pier / 2
        s = _seed(c, "nsh", k)
        P.reveal(c, x0, 0, x1, zb, 0.20, 0.05)
        kind = var(k, "kind")
        if kind < 0.18:                                        # the building's door: bronze, glass, iron
            c.rect(x0, 0, x1, za, color=(0.10, 0.09, 0.08), height=-0.35)
            dx0, dx1 = (x0 + x1) / 2 - 0.85, (x0 + x1) / 2 + 0.85
            c.rect(dx0, 0, dx1, za - 0.1, color=(0.28, 0.23, 0.16), height=-0.30, rough=0.4)
            for j in range(2):
                lx0 = dx0 + j * 0.85
                P.glass(c, lx0 + 0.12, 0.25, lx0 + 0.73, za - 0.25, s + j, depth=-0.32, interior="dark",
                        light=0.6)
                P.grille(c, lx0 + 0.12, 0.25, lx0 + 0.73, za - 0.25, "diamond", 0.14, 0.02, height=-0.28)
            P.glass(c, x0 + 0.1, za, x1 - 0.06, zb - 0.06, s + 5, depth=-0.33, interior="dark")
            P.grille(c, x0 + 0.1, za, x1 - 0.06, zb - 0.06, "sun", 0.12, 0.02, height=-0.3)
            c.rect(x0 - 0.05, 0, x1 + 0.05, 0.14, color=P.scale(stone, 1.1), height=0.04)
            continue
        if kind < 0.62:
            P.shopfront(c, x0 + 0.05, 0.0, x1 - 0.03, za - 0.12, s,
                        frame_col=P.pick((P.ALU_BRONZE, P.STEEL_DARK, P.ALU), c.seed, var(k, "fr")), door=True,
                        mullions=1)
        else:
            P.roller_shutter(c, x0 + 0.05, 0.0, x1 - 0.03, za - 0.12, down=1.0 if var(k, "dn") < 0.6 else 0.6,
                             color=P.pick(K.SHUTTER_COLS, c.seed, var(k, "rc")), seed=s, box=0.0,
                             behind=P.shop_interior(c, x0, 0, x1, za, s, 0.45))
        c.rect(x0, za - 0.12, x1, za, color=P.STEEL_DARK, height=-0.1)
        if var(k, "sg") < 0.8:
            K.fascia(c, x0 + 0.05, x1 - 0.03, za + 0.06, zb - 0.06, var, k, s + 9)
        else:
            P.glass(c, x0 + 0.05, za, x1 - 0.03, zb - 0.04, s + 7, depth=-0.18, interior="dark")
    c.rect(0, 4.10, c.w_m, 4.16, mul=0.7, height=0.06)
    P.string_course(c, 4.16, 0.18, 0.06)
    for k, x, w in bays(c, b.bays):
        K.patches(c, x - pier / 2 + 0.03, x + pier / 2 - 0.03, 0.3, 2.4, _seed(c, "pp", k), n=2,
                  tone=(0.85, 1.1))
    K.dirt(c, 0, 0, c.w_m, 1.5, 0.12, _seed(c, "sdirt"), size=0.4, fade_up=1.5)


F_SILL, F_HEAD, F_W = 0.50, 2.80, 1.20


def flat_wall(c: Canvas, top=None):
    P.plaster(c, _seed(c, "fwall"), mottle=0.04, streak=0.07, relief=0.0015)
    top = c.h_m if top is None else top
    z = 0.5
    while z < top - 0.1:                                       # render scored in bands (k_neo 7, 16)
        c.rect(0, z - 0.012, c.w_m, z + 0.012, mul=0.84, height=-0.012)
        c.rect(0, z + 0.012, c.w_m, z + 0.02, mul=1.03)
        z += 0.5
    c.rect(0, 0.0, c.w_m, 0.10, color=P.scale(P.WALL, 0.97), height=0.04)


def flat_window(c: Canvas, x, w, var, k, variant):
    cx = x + w / 2
    x0, x1 = cx - F_W / 2, cx + F_W / 2
    s = _seed(c, "nf" + variant, k)
    P.frame(c, x0 - 0.16, F_SILL, x1 + 0.16, F_HEAD + 0.16, 0.16, P.scale(P.WALL, 1.0), 0.04, sides="lrt")
    fc = P.pick((K.SASH_WHITE, P.WOOD_DARK, K.SASH_WHITE, (0.33, 0.27, 0.20)), c.seed, var(k, "fc"))
    K.casement(c, x0, F_SILL, x1, F_HEAD, s, fc, depth=0.26, panes_z=1, transom=0.5,
               interior=P.pick(("curtain", "net", "blind_half", "dark", "curtain2", "blind"), c.seed, var(k, "in")))
    if variant == "b" and var(k, "pers") < 0.65:
        R.persiana(c, x0 + 0.07, F_SILL + 0.02, x1 - 0.04, F_HEAD - 0.05, s, 0.2 + 0.75 * var(k, "pd"),
                   color=P.pick(((0.62, 0.48, 0.32), (0.70, 0.66, 0.58), (0.50, 0.40, 0.30)), c.seed, var(k, "pc")))
    balcony = variant == "c" and var(k, "balc") < 0.5
    if balcony:                                                # a small balcony on two consoles
        bx0, bx1 = x0 - 0.30, x1 + 0.30
        for bx in (bx0 + 0.12, bx1 - 0.12):
            c.rect(bx - 0.08, -0.05, bx + 0.08, 0.30, color=P.scale(P.WALL, 0.96), height=0.34)
            c.rect(bx + 0.05, -0.05, bx + 0.08, 0.30, mul=0.75)
        P.moulding(c, 0.30, [(0.04, 0.40, 0.45, 0.65, 0.85), (0.10, 0.45, 0.45, 0.98, 0.98)], bx0, bx1)
        P.railing(c, bx0 + 0.04, bx1 - 0.04, 0.44, 1.35, 0.11, 0.016, 0.035, height=0.44)
        P.streaks(c, bx0, bx1, 0.30, 0.6, 0.2, s)
        if var(k, "plant") < 0.4:
            P.foliage(c, bx0 + 0.1, 0.44, bx0 + 0.6, 1.1, s + 3, density=0.85, height=0.4)
    else:
        P.railing(c, x0 + 0.06, x1 - 0.04, F_SILL + 0.02, F_SILL + 0.95, 0.11, 0.015, 0.03, height=0.03)
        P.sill_ledge(c, x0 - 0.2, x1 + 0.2, F_SILL, proj=0.06, seed=s, stain=0.18)
    if var(k, "ac") > (0.5 if variant == "b" else 0.8):
        P.ac_unit(c, x1 + 0.28, 0.5 + 1.4 * var(k, "acz"), s, w=0.62, h=0.46)
    if variant == "a" and var(k, "hood") < 0.5:
        P.hood(c, x0 - 0.24, x1 + 0.24, F_HEAD + 0.18, 0.14, 0.10)


def flat_upper(c: Canvas, b, var, variant):
    flat_wall(c)
    for k, x, w in bays(c, b.bays):
        flat_window(c, x, w, var, k, variant)
    N._soot(c, 0, 0, c.w_m, c.h_m, 0.10, _seed(c, "fsoot"), size=1.2)


@band
def neo_flat_a(c: Canvas, b, var):
    flat_upper(c, b, var, "a")


@band
def neo_flat_b(c: Canvas, b, var):
    flat_upper(c, b, var, "b")


@band
def neo_flat_c(c: Canvas, b, var):
    flat_upper(c, b, var, "c")


@band
def neo_flat_top(c: Canvas, b, var):
    """Top floor of the 1920s block: shorter windows, a frieze, a heavy cornice on brackets, soot under it."""
    flat_wall(c, top=2.3)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "nft", k)
        x0, x1 = cx - 0.58, cx + 0.58
        P.frame(c, x0 - 0.14, 0.55, x1 + 0.14, 2.20, 0.14, P.scale(P.WALL, 1.0), 0.04, sides="lrt")
        K.casement(c, x0, 0.55, x1, 2.05, s, P.pick((K.SASH_WHITE, P.WOOD_DARK), c.seed, var(k, "fc")), depth=0.24,
                   panes_z=1, transom=0.0)
        if var(k, "pers") < 0.4:
            R.persiana(c, x0 + 0.07, 0.57, x1 - 0.04, 2.0, s, 0.3 + 0.6 * var(k, "pd"))
        P.sill_ledge(c, x0 - 0.18, x1 + 0.18, 0.55, proj=0.06, seed=s, stain=0.18)
    z = P.moulding(c, 2.35, [(0.05, 0.0, 0.06, 0.75, 0.9), (0.04, 0.06, 0.06, 1.02, 1.02)])
    c.rect(0, z, c.w_m, 2.78, mul=0.95, height=0.05)
    for k, x, w in bays(c, b.bays):
        for j in range(5):
            mx = x + (j + 0.5) * w / 5
            c.rect(mx - 0.08, 2.62, mx + 0.08, 2.95, color=P.scale(P.WALL, 0.96), height=0.40)
            c.rect(mx + 0.05, 2.62, mx + 0.08, 2.95, mul=0.72)
            c.rect(mx - 0.08, 2.62, mx + 0.08, 2.65, mul=0.6)
    z = P.moulding(c, 2.95, [(0.06, 0.40, 0.46, 0.55, 0.8), (0.16, 0.48, 0.48, 0.97, 0.99),
                             (0.04, 0.48, 0.44, 1.06, 1.02)])
    c.rect(0, z, c.w_m, c.h_m, mul=0.97, height=0.02)                         # the parapet's foot
    N._soot(c, 0, 1.9, c.w_m, 3.0, 0.40, _seed(c, "ftsoot"), size=0.5, fade_down=1.2)
    P.streaks(c, 0, c.w_m, 2.35, 1.4, 0.16, _seed(c, "ftst"))
