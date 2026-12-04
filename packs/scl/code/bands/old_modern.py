"""modern_continuous families (bne_urbiq_scl_old_b, bne_urbiq_scl_old_d): the Barrio Civico's stone-and-stucco severity, more
upper variants for the 1950s ribbon-window block and the 1930-40s punched-window block, and a commercial ground
floor (photos and measurements: MAIN/out/tex_old/observations.md, modern_continuous).

Barrio Civico (1930-45, Alameda / Paseo Bulnes / Moneda): pale sand or cream render over a travertine ground floor
of wide openings between square piers (green or grey roller shutters, glazing), a close grid of identical vertical
windows about 1.15 x 1.75 m every 2.4 m, deep-set, no ornament, a thin cornice slab. The 1950s commercial block
(Ahumada, Huerfanos, Estado): granite-clad piers, wide shop glazing under a thin concrete marquee, big boxed
signs, ribbon windows above with AC units hung in them. The 1930-40s block (Santa Lucia, Merced): brown, grey or
salmon render, horizontal grooves, wooden persianas, small tubular-rail balconies."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import old_kit as K
from urbiq.textures.bands import rowhouse as R
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F

TRAVERTINE = (0.82, 0.77, 0.66)
CIV_FASCIA = (3.65, 4.35)       # civ_ground: clean travertine band over the openings
SHOP_B_FASCIA = (3.12, 4.02)    # mod_shop_b: boxed signs over the marquee


# --- ground floors -------------------------------------------------------------------------------------------------
@band
def civ_ground(c: Canvas, b, var):
    """Barrio Civico ground floor: travertine-clad piers and lintel band, wide openings with green or grey roller
    shutters, plate glass or a lobby door, a granite base course."""
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.04)
    P.stone_panels(c, 0, 0, c.w_m, c.h_m, TRAVERTINE, _seed(c, "trav"), pw=1.0, ph=0.75, polished=False,
                   height=0.04, speck=0.06)
    c.rect(0, 0, c.w_m, c.h_m, mul=lambda X, Z: 1 + 0.05 * noise.fbm_at(X, Z, 0.05, 0.8, 77, 2, c.w_m))  # veining
    P.stone_panels(c, 0, 0, c.w_m, 0.30, K.GRANITE, _seed(c, "base"), pw=1.0, ph=0.30, height=0.05, speck=0.14)
    pier = 1.10
    zo = 3.50
    for k, x, w in bays(c, b.bays):
        x0, x1 = x + pier / 2, x + w - pier / 2
        s = _seed(c, "cg", k)
        P.reveal(c, x0, 0, x1, zo, 0.35, 0.08)
        kind = var(k, "kind")
        if kind < 0.55:                       # roller shutter (green, as on Teatinos / Moneda, or grey)
            col = P.pick(((0.22, 0.36, 0.28), (0.22, 0.36, 0.28), P.GALV, (0.30, 0.32, 0.34)), c.seed, var(k, "rc"))
            P.roller_shutter(c, x0 + 0.08, 0.0, x1 - 0.05, zo - 0.04, down=1.0 if var(k, "dn") < 0.7 else 0.65,
                             color=col, seed=s, box=0.0, behind=P.shop_interior(c, x0, 0, x1, zo, s, 0.45))
        elif kind < 0.85:                     # plate glass, steel frames, an office or a bank behind
            P.shopfront(c, x0 + 0.08, 0.0, x1 - 0.05, zo - 0.04, s, frame_col=P.STEEL_DARK, door=var(k, "d") < 0.5,
                        mullions=2, lit=0.4)
        else:                                 # the building's lobby: a recessed glazed door under a steel transom
            P.dark_room(c, x0 + 0.08, 0, x1 - 0.05, zo - 0.04, s, depth=-0.6)
            dx0, dx1 = (x0 + x1) / 2 - 0.9, (x0 + x1) / 2 + 0.9
            P.glass(c, dx0, 0.1, dx1, 2.6, s, depth=-0.62, interior="dark", light=0.8)
            P.frame(c, dx0, 0.1, dx1, 2.6, 0.06, P.STEEL_DARK, -0.58)
            c.rect((dx0 + dx1) / 2 - 0.03, 0.1, (dx0 + dx1) / 2 + 0.03, 2.6, color=P.STEEL_DARK, height=-0.58)
            P.glass(c, x0 + 0.1, 2.75, x1 - 0.08, zo - 0.08, s + 1, depth=-0.4, interior="dark")
            P.bars(c, x0 + 0.1, 2.75, x1 - 0.08, zo - 0.08, 5, 0, 0.04, P.STEEL_DARK, -0.36)
        P.shade_band(c, x0, x1, zo, 0.5, 0.3)
    c.rect(0, 4.40, c.w_m, 4.44, mul=0.65, height=0.02)           # the joint with the render above
    K.dirt(c, 0, 0, c.w_m, 1.8, 0.14, _seed(c, "dirt"), size=0.4, fade_up=1.8)
    for k, x, w in bays(c, b.bays):
        K.patches(c, x - pier / 2 + 0.05, x + pier / 2 - 0.05, 0.4, 2.4, _seed(c, "pp", k), n=2,
                  tone=(0.82, 1.0))


@band
def mod_shop_b(c: Canvas, b, var):
    """1950s commercial ground floor: granite-clad piers, wide shop glazing or shutters under a thin concrete
    marquee, boxed signs over it, a mezzanine string course."""
    P.plaster(c, _seed(c, "wall"), mottle=0.025, streak=0.04, grime_bottom=0.06)
    pier = 0.55
    zm = 2.92
    stone = P.pick((P.STONE_DARK, (0.45, 0.40, 0.38), (0.62, 0.60, 0.56)), c.seed, "pier")
    for k, x, w in bays(c, b.bays):
        x0, x1 = x + pier / 2, x + w - pier / 2
        s = _seed(c, "msb", k)
        kind = var(k, "kind")
        if kind < 0.6:
            P.shopfront(c, x0, 0.0, x1, zm, s, frame_col=P.pick((P.ALU, P.STEEL_DARK, P.ALU_BRONZE), c.seed,
                                                                var(k, "fr")), door=True, mullions=2)
        else:
            P.roller_shutter(c, x0, 0.0, x1, zm, down=1.0 if var(k, "dn") < 0.6 else 0.5,
                             color=P.pick(K.SHUTTER_COLS, c.seed, var(k, "rc")), seed=s, box=0.0,
                             behind=P.shop_interior(c, x0, 0, x1, zm, s, 0.5))
        za, zb = SHOP_B_FASCIA
        sx0 = x + 0.30 + 0.5 * var(k, "sl")
        sx1 = x + w - 0.30 - 0.5 * var(k, "sr")
        P.sign(c, sx0, za + 0.05, sx1, zb - 0.05 - 0.25 * var(k, "sh"), P.pick(P.SIGNS, c.seed, var(k, "sign")), s,
               height=0.18)
        c.rect(sx0, za + 0.05, sx1, za + 0.10, mul=0.55)
    for k, x, w in bays(c, b.bays):
        P.stone_panels(c, x - pier / 2, 0, x + pier / 2, zm, stone, _seed(c, "pier", k), pw=pier, ph=0.6,
                       height=0.05)
    P.moulding(c, zm, [(0.04, 0.70, 0.75, 0.55, 0.7), (0.12, 0.75, 0.75, 0.97, 0.97), (0.03, 0.75, 0.75, 1.08, 1.08)])
    P.shade_band(c, 0, c.w_m, zm, 1.0, 0.38)
    P.streaks(c, 0, c.w_m, zm, 0.8, 0.10, _seed(c, "mst"))
    P.string_course(c, 4.25, 0.12, 0.03)
    K.cable(c, 4.15, 0.06, _seed(c, "cab"))


# --- Barrio Civico upper floors ------------------------------------------------------------------------------------
CIV_SILL, CIV_HEAD, CIV_W = 0.78, 2.55, 1.15


def civ_wall(c: Canvas):
    P.plaster(c, _seed(c, "cwall"), mottle=0.03, streak=0.05, relief=0.001)
    c.rect(0, 0.0, c.w_m, 0.014, mul=0.82, height=-0.006)          # the floor-line joint


def civ_window(c: Canvas, x, w, var, k, variant, sill=CIV_SILL, head=CIV_HEAD, ww=CIV_W):
    cx = x + w / 2
    x0, x1 = cx - ww / 2, cx + ww / 2
    s = _seed(c, "cv" + variant, k)
    replaced = variant == "c" and var(k, "alu") < 0.4         # an aluminium slider put in later
    if replaced:
        P.slider(c, x0, sill, x1, head, s, frame_col=P.pick((P.ALU, P.ALU_BRONZE), c.seed, var(k, "ac0")),
                 panes=2, depth=0.30, sill=False)
    else:
        fc = P.pick((P.STEEL_DARK, (0.85, 0.84, 0.80), P.STEEL_DARK, (0.24, 0.30, 0.28)), c.seed, "civframe")
        P.window(c, x0, sill, x1, head, s, depth=0.30, jamb=0.05, ft=0.05, frame_col=fc, nx=1, nz=1, bar_t=0.03,
                 sill=False, interior=P.pick(("curtain", "net", "blind", "dark", "blind_half", "curtain2"), c.seed,
                                             var(k, "in")))
    c.rect(x0 - 0.04, sill - 0.06, x1 + 0.04, sill, color=P.scale(P.WALL, 0.92), height=0.05)     # stone sill
    P.streaks(c, x0, x1, sill - 0.06, 0.7, 0.14, s)
    if variant == "b" and var(k, "blind") < 0.5:              # an exterior roll blind, pale
        R.persiana(c, x0 + 0.05, sill + 0.02, x1 - 0.03, head - 0.03, s, 0.25 + 0.7 * var(k, "bd"),
                   color=(0.78, 0.76, 0.70))
    if var(k, "ac") > (0.6 if variant == "b" else 0.9):
        P.ac_unit(c, x1 + 0.10, sill - 0.05, s, w=0.58, h=0.44)


def civ_upper(c: Canvas, b, var, variant):
    civ_wall(c)
    for k, x, w in bays(c, b.bays):
        civ_window(c, x, w, var, k, variant)
    K.dirt(c, 0, 0, c.w_m, c.h_m, 0.07, _seed(c, "cvdirt"), size=1.4)


@band
def civ_upper_a(c: Canvas, b, var):
    civ_upper(c, b, var, "a")


@band
def civ_upper_b(c: Canvas, b, var):
    civ_upper(c, b, var, "b")


@band
def civ_upper_c(c: Canvas, b, var):
    civ_upper(c, b, var, "c")


GALERIA_FASCIA = (3.85, 4.40)   # mod_galeria: the stone band over the beam


@band
def mod_galeria(c: Canvas, b, var):
    """A galeria / arcade ground floor at the archetype's 4.5 m (mod_arcade is 5 m): square columns clad in dark
    stone, deep shade, shop glazing at the back or a lit corridor going in, the beam, a clean stone sign band."""
    P.plaster(c, _seed(c, "wall"), mottle=0.025, streak=0.045)
    zb = 3.55
    stone = P.pick((P.STONE_DARK, (0.45, 0.40, 0.38), TRAVERTINE), c.seed, "col")
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "mg", k)
        col = 0.62
        x0, x1 = x + col / 2, x + w - col / 2
        P.dark_room(c, x0, 0, x1, zb, s, depth=-0.9, tone=1.0)
        c.rect(x0, 0, x1, 0.18, color=(0.42, 0.40, 0.37), height=-0.9)
        cx = (x0 + x1) / 2
        if var(k, "gal") < 0.4:              # the galeria's mouth: a corridor, lit shop fronts down it
            c.rect(cx - 1.0, 0.18, cx + 1.0, 3.0, color=(0.20, 0.19, 0.18), height=-1.0)
            for side in (-1, 1):
                for i in range(3):
                    fx = cx + side * (0.62 - i * 0.18)
                    c.rect(min(fx, fx + side * 0.15), 0.35 + i * 0.22, max(fx, fx + side * 0.15), 2.4 - i * 0.22,
                           color=P.shop_interior(c, cx - 1, 0, cx + 1, 3, s + i, 0.55), height=-1.0)
            c.rect(cx - 0.32, 0.9, cx + 0.32, 2.0, color=(0.80, 0.78, 0.70), height=-1.0)
            c.rect(cx - 0.32, 0.9, cx + 0.32, 1.15, color=(0.55, 0.52, 0.48), height=-1.0)
        else:                                # shop glazing at the back, in shade, its sign over it
            P.shopfront(c, x0 + 0.25, 0.18, x1 - 0.25, 2.85, s, frame_col=P.STEEL_DARK, door=var(k, "d") > 0.4,
                        mullions=2, lit=0.45)
            c.rect(x0 + 0.25, 0.18, x1 - 0.25, 2.85, mul=0.65)
            c.rect(x0 + 0.25, 2.85, x1 - 0.25, 3.3, color=P.pick(P.SIGNS, c.seed, var(k, "sg")), height=-0.9)
            c.rect(x0 + 0.25, 2.85, x1 - 0.25, 3.3, mul=0.45)
        for i in range(3):
            lx = x0 + (x1 - x0) * (i + 0.5) / 3
            c.rect(lx - 0.18, zb - 0.16, lx + 0.18, zb - 0.11, color=(0.95, 0.93, 0.85), height=-0.85)
        P.shade_band(c, x0, x1, zb, 1.3, 0.5)
    for k, x, w in bays(c, b.bays):
        P.stone_panels(c, x - 0.31, 0, x + 0.31, zb, stone, _seed(c, "col", k), pw=0.62, ph=0.7, height=0.05,
                       speck=0.12)
        c.rect(x - 0.31, 0, x - 0.27, zb, mul=1.2)
        c.rect(x + 0.26, 0, x + 0.31, zb, mul=0.7)
    z = P.moulding(c, zb, [(0.06, 0.0, 0.05, 0.6, 0.8), (0.18, 0.05, 0.05, 0.98, 0.98)])
    P.stone_panels(c, 0, z + 0.04, c.w_m, 4.45, stone, _seed(c, "band"), pw=1.0, ph=0.6, height=0.03,
                   speck=0.08)
    P.string_course(c, 4.42, 0.08, 0.02)
    K.dirt(c, 0, 0, c.w_m, 1.6, 0.10, _seed(c, "gdirt"), size=0.4, fade_up=1.6)


# --- 1950s ribbon block (mod_ribbon's geometry) -------------------------------------------------------------------
RIB_Z0, RIB_Z1 = 0.95, 2.35


def ribbon(c: Canvas, b, var, variant):
    P.plaster(c, _seed(c, "wall"), mottle=0.022, streak=0.04)
    z0, z1 = RIB_Z0, RIB_Z1
    c.rect(0, z0, c.w_m, z1, mul=0.8, height=-0.14)
    for k, x, w in bays(c, b.bays):
        for i in range(4):
            px0 = x + i * 1.0
            s = _seed(c, "rb" + variant, k, i)
            pane = var(k, "pane", i)
            P.glass(c, px0, z0, px0 + 1.0, z1, s, depth=-0.16, interior=P.pick(
                ("dark", "blind", "blind_half", "curtain", "net", "dark"), c.seed, var(k, "in", i)))
            c.rect(px0, 1.95, px0 + 1.0, 1.98, color=P.STEEL_DARK, height=-0.12)
            if variant == "b" and pane < 0.12:              # an AC unit in a pane, a board round it
                c.rect(px0 + 0.05, z0 + 0.05, px0 + 0.95, z0 + 0.62, color=(0.55, 0.53, 0.50), height=-0.12)
                P.ac_unit(c, px0 + 0.12, z0 + 0.08, s, w=0.72, h=0.50)
            elif variant == "b" and pane > 0.88:            # an opened top light
                c.rect(px0 + 0.06, 1.98, px0 + 0.94, z1 - 0.03, color=P.GLASS_IN, height=-0.3)
            if variant == "c" and pane < 0.25:              # a pane painted out / panelled behind
                c.rect(px0 + 0.03, z0 + 0.02, px0 + 0.97, 1.95, color=(0.80, 0.78, 0.74), height=-0.2)
    for k, x, w in bays(c, b.bays):
        for i in range(4):
            mx = x + i * 1.0
            c.rect(mx - 0.03, z0, mx + 0.03, z1, color=P.STEEL_DARK, height=-0.1, rough=0.5)
    c.rect(0, z1 - 0.04, c.w_m, z1, color=P.STEEL_DARK, height=-0.1)
    c.rect(0, z0, c.w_m, z0 + 0.04, color=P.STEEL_DARK, height=-0.1)
    P.moulding(c, z0 - 0.07, [(0.04, 0.02, 0.08, 0.7, 0.9), (0.03, 0.08, 0.08, 1.05, 1.05)])
    if variant == "c":                                       # a slim balcony slab and tube rail along the floor
        P.moulding(c, 0.0, [(0.04, 0.40, 0.45, 0.6, 0.8), (0.10, 0.45, 0.45, 0.97, 0.97)])
        tube = (0.78, 0.78, 0.76)
        for zz in (0.55, 1.02):
            c.rect(0, zz - 0.02, c.w_m, zz + 0.02, color=tube, height=0.44, rough=0.4)
            c.rect(0, zz - 0.02, c.w_m, zz - 0.01, mul=0.6)
        for k, x, w in bays(c, b.bays):
            for i in range(4):
                c.rect(x + i * 1.0 - 0.015, 0.14, x + i * 1.0 + 0.015, 1.04, color=tube, height=0.44)
        P.shade_band(c, 0, c.w_m, 0.0, 0.25, 0.25, up=True)
    P.streaks(c, 0, c.w_m, z0 - 0.07, 0.6, 0.09, _seed(c, "st"))
    c.rect(0, z1, c.w_m, z1 + 0.03, mul=0.9, height=0.01)
    K.dirt(c, 0, 0, c.w_m, c.h_m, 0.06, _seed(c, "rdirt"), size=1.2)


@band
def rib_b(c: Canvas, b, var):
    ribbon(c, b, var, "b")


@band
def rib_c(c: Canvas, b, var):
    ribbon(c, b, var, "c")


# --- 1930-40s punched block (mod_punched's geometry) --------------------------------------------------------------
PUN_Z0, PUN_Z1, PUN_W = 0.95, 2.40, 1.50


def punched(c: Canvas, b, var, variant):
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.05)
    c.rect(0, 0.0, c.w_m, 0.012, mul=0.8, height=-0.004)
    if variant == "c":                                       # streamline grooves running between the windows
        for zz in (1.35, 1.65, 1.95):
            c.rect(0, zz - 0.02, c.w_m, zz + 0.02, mul=0.78, height=-0.02)
            c.rect(0, zz + 0.02, c.w_m, zz + 0.03, mul=1.04)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "pn" + variant, k)
        x0, x1 = cx - PUN_W / 2, cx + PUN_W / 2
        fc = P.pick((P.STEEL_DARK, (0.85, 0.85, 0.82), P.WOOD_DARK, (0.25, 0.32, 0.30)), c.seed, var(k, "fc"))
        P.frame(c, x0 - 0.08, PUN_Z0 - 0.02, x1 + 0.08, PUN_Z1 + 0.08, 0.08, P.scale(P.WALL, 1.01), 0.04)
        P.window(c, x0, PUN_Z0, x1, PUN_Z1, s, depth=0.18, jamb=0.04, ft=0.04, frame_col=fc, nx=1, nz=2,
                 bar_t=0.022, sill_proj=0.08)
        if variant == "b" and var(k, "pers") < 0.7:          # wooden persianas, the 1940s favourite
            R.persiana(c, x0 + 0.04, PUN_Z0 + 0.02, x1 - 0.03, PUN_Z1 - 0.03, s, 0.2 + 0.8 * var(k, "pd"),
                       color=P.pick(((0.62, 0.48, 0.32), (0.70, 0.64, 0.52), (0.55, 0.42, 0.30)), c.seed,
                                    var(k, "pc")))
        if variant == "c" and var(k, "balc") < 0.4:          # a small balcony with a tube rail
            bx0, bx1 = x0 - 0.2, x1 + 0.2
            P.moulding(c, 0.0, [(0.04, 0.45, 0.50, 0.6, 0.8), (0.10, 0.50, 0.50, 0.97, 0.97)], bx0, bx1)
            P.railing(c, bx0 + 0.03, bx1 - 0.03, 0.14, 1.05, 0.35, 0.02, 0.035, color=P.IRON, height=0.48)
            for zz in (0.45, 0.75):
                c.rect(bx0 + 0.03, zz, bx1 - 0.03, zz + 0.025, color=P.IRON, height=0.48)
        if var(k, "ac") > (0.55 if variant == "b" else 0.85):
            P.ac_unit(c, x1 + 0.2, 0.75 + 0.9 * var(k, "acz"), s, w=0.6, h=0.45)
    K.dirt(c, 0, 0, c.w_m, c.h_m, 0.07, _seed(c, "pdirt"), size=1.2)


@band
def pun_b(c: Canvas, b, var):
    punched(c, b, var, "b")


@band
def pun_c(c: Canvas, b, var):
    punched(c, b, var, "c")
