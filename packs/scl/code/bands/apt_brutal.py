"""brutalist_slab floors (sheet bne_urbiq_scl_apt_c): variants of the San Borja grid (brutal_grid, drawn in modern.py, with
the life of its flats over it), the Tajamar / Unidad Vecinal Providencia exposed frame of continuous concrete
balcony bands between full-height fins, and the pilotis ground floor under both."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import CONCRETE_GREY, grime, rain
from urbiq.textures.bands import modern
from urbiq.textures.canvas import Canvas

BORJA_STYLES = {
    "b": dict(ac=0.35, blind=0.45, clothes=0.20, closed=0.15, dish=0.10, stain=0.10),
    "c": dict(ac=0.20, blind=0.25, clothes=0.35, closed=0.05, dish=0.20, stain=0.16),
}
_GRID_SEED = noise.seed_of("bne_scl_facade_mod", "brutal_grid")      # (the name before the rename: same drawing)


def borja_floor(c: Canvas, b, var, style):
    """brutal_grid's floor exactly (its canvas seed, so its panels and boards match floor to floor), then what the
    flats add: blinds and curtains, a window glazed over the panel, AC units, washing, a dish, rust stains."""
    st = BORJA_STYLES[style]
    own = c.seed
    c.seed = _GRID_SEED
    modern.brutal_grid(c, b, var)
    c.seed = own
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "bj", k)
        x0, x1 = x + 0.2, x + w - 0.2
        if var(k, "blind") < st["blind"]:       # a blind drawn down part way, seen through the glass
            lvl = 1.0 + 1.5 * (1 - var(k, "lv") * 0.7)
            c.rect(x0 + 0.1, lvl, x1 - 0.1, 2.5, color=(0.74, 0.71, 0.64), opacity=0.75, rough=0.6)
            c.rect(x0 + 0.1, lvl, x1 - 0.1, lvl + 0.03, mul=0.7)
        if var(k, "closed") < st["closed"]:     # the panel replaced by glass (a flat's renovation)
            P.glass(c, x0, 0.34, x1, 1.0, s, depth=-0.16, interior="dark", refl=0.9)
            P.frame(c, x0, 0.34, x1, 1.0, 0.04, P.ALU, -0.12)
        if var(k, "ac") < st["ac"]:
            P.ac_unit(c, x0 + 0.2 + 1.4 * var(k, "ax"), 0.38, s + 1, w=0.66, h=0.48)
        if var(k, "clothes") < st["clothes"]:
            P.clothes(c, x0 + 0.1, x1 - 0.1, 0.95, int(var(k, "cl") * 1e6), n=5)
        if var(k, "dish") < st["dish"]:
            cx = x0 + 0.3 + 1.6 * var(k, "dx")
            c.shape(lambda X, Z, cx=cx: np.hypot((X - cx) / 0.32, (Z - 1.6) / 0.36) - 1, cx - 0.35, 1.2, cx + 0.35,
                    2.0, color=(0.86, 0.86, 0.84), height=0.3)
        if var(k, "stain") < st["stain"]:       # rust run from a rail fixing
            P.streaks(c, x0 + 0.5 + var(k, "sx"), x0 + 0.62 + var(k, "sx"), 1.0, 0.9, 0.35, s + 2)


@band
def apt_borja_b(c: Canvas, b, var):
    borja_floor(c, b, var, "b")



# --- Tajamar / Unidad Vecinal Providencia: exposed frame and continuous balcony bands ------------------------------
FRAME_STYLES = {
    "a": dict(closed=0.25, clothes=0.25, ac=0.20, plants=0.30, blind=0.30),
    "b": dict(closed=0.50, clothes=0.15, ac=0.40, plants=0.15, blind=0.50),
    "c": dict(closed=0.15, clothes=0.45, ac=0.25, plants=0.45, blind=0.20),
}


def frame_floor(c: Canvas, b, var, style):
    """1960s exposed-frame slab (Torres de Tajamar, UV Providencia): each floor a continuous balcony band of
    board-marked concrete (slab edge + parapet, 1.0 m) in front of a recess with aluminium sliding doors, the flats
    split by concrete fins that run the whole height, 4 m apart; painted pale grey, streaked dark under every
    parapet. Owners glaze in their part of the balcony, hang washing, put plants and AC units on it."""
    st = FRAME_STYLES[style]
    s0 = _seed(c, "fr")
    P.plaster(c, s0, mottle=0.03, streak=0.04)
    zp = 1.0
    c.rect(0, zp, c.w_m, c.h_m, mul=0.78, height=-1.3)                      # the recess, back wall
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "fb", k)
        gx0, gx1 = x + 0.25, x + w - 0.25
        P.slider(c, gx0 + 0.1, zp - 0.15, gx0 + (gx1 - gx0) * 0.62, 2.55, s, P.ALU, panes=3, depth=1.4,
                 sill=False, interior="blind" if var(k, "bl") < st["blind"] else "auto")
        P.slider(c, gx0 + (gx1 - gx0) * 0.66, 1.2, gx1 - 0.1, 2.3, s + 1, P.ALU, panes=2, depth=1.4,
                 sill=False)
        if var(k, "closed") < st["closed"]:
            P.glass(c, gx0, zp, gx1, 2.6, s + 2, depth=-0.05, refl=1.3,
                    interior=P.pick(("net", "curtain", "dark", "blind_half"), c.seed, var(k, "gi")))
            P.frame(c, gx0, zp, gx1, 2.6, 0.045, P.pick((P.ALU, P.ALU_BRONZE), c.seed, var(k, "gf")), 0.0)
            P.bars(c, gx0, zp, gx1, 2.6, 3, 0, 0.04, P.ALU, 0.0)
        elif var(k, "clothes") < st["clothes"]:
            P.clothes(c, gx0 + 0.2, gx1 - 0.3, 2.25, int(var(k, "cl") * 1e6))
        elif var(k, "plants") < st["plants"]:
            px = gx0 + 0.2 + 2.0 * var(k, "px")
            P.foliage(c, px, zp - 0.1, px + 0.7 + 0.5 * var(k, "pw"), zp + 0.5 + 0.6 * var(k, "ph"),
                      int(var(k, "pf") * 1e6), 0.8, height=0.2)
    P.shade_band(c, 0, c.w_m, c.h_m, 0.9, 0.55)
    # the balcony band: slab edge and parapet in board-marked concrete
    P.concrete(c, 0, 0.0, c.w_m, zp, s0 + 1, color=CONCRETE_GREY, board=0.16, ties=(0.75, 0.5), height=0.35,
               tie_off=(0.37, 0.25))
    c.rect(0, zp - 0.04, c.w_m, zp, mul=1.08, height=0.36)
    c.rect(0, 0.0, c.w_m, 0.025, mul=0.6)
    rain(c, 0, c.w_m, zp - 0.04, 0.95, 0.22, s0 + 2)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "fx", k)
        if var(k, "ac") < st["ac"]:
            P.ac_unit(c, x + 0.6 + 2.6 * var(k, "ax"), 0.30, s, w=0.70, h=0.50)
        # the fin between flats, proud of the balcony band
        P.concrete(c, x - 0.13, 0.0, x + 0.13, c.h_m, s + 3, color=CONCRETE_GREY, board=0.16, ties=None,
                   height=0.5)
        c.rect(x + 0.09, 0.0, x + 0.13, c.h_m, mul=0.7)
        c.rect(x - 0.13, 0.0, x - 0.10, c.h_m, mul=1.06)
        P.streaks(c, x - 0.12, x + 0.12, c.h_m, 1.4, 0.18, s + 4)


@band
def apt_frame_a(c: Canvas, b, var):
    frame_floor(c, b, var, "a")


@band
def apt_frame_b(c: Canvas, b, var):
    frame_floor(c, b, var, "b")



@band(period=3)
def apt_pilotis(c: Canvas, b, var):
    """Ground floor of the 1960-70s slabs (San Borja, Tajamar br 67, taj 6): the block stands on thick concrete
    columns; under the first-floor slab, in deep shade, the glazed lobby, a row of small shops (blank sign panels
    2.95-3.45 m over them) and a passage through to the garden behind."""
    s0 = _seed(c, "pl")
    P.plaster(c, s0, mottle=0.03, streak=0.04)
    zb = 3.5
    P.dark_room(c, 0, 0.0, c.w_m, zb, s0, depth=-1.8, tone=1.6)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "pb", k)
        x0, x1 = x + 0.55, x + w - 0.55
        if k % 3 == 0:                           # the lobby
            c.rect(x0, 0.0, x1, 2.8, color=lambda X, Z: np.asarray((0.62, 0.56, 0.46), np.float32) *
                   (0.45 + 0.2 * np.clip(Z / 2.8, 0, 1))[..., None], height=-1.6, rough=0.1)
            P.glass(c, x0, 0.0, x1, 2.8, s, depth=-1.55, interior="dark", refl=0.4)
            P.bars(c, x0, 0.0, x1, 2.8, 3, 1, 0.05, P.STEEL_DARK, -1.5)
            P.frame(c, x0, 0.0, x1, 2.8, 0.05, P.STEEL_DARK, -1.5)
        elif k % 3 == 1:                         # a shop
            P.shopfront(c, x0, 0.0, x1, 2.8, s, frame_col=P.STEEL_DARK, door=True, mullions=1, lit=0.45)
            if var(k, "rs") > 0.55:
                P.roller_shutter(c, x0, 0.0, x1, 2.8, down=0.4 + 0.6 * var(k, "dn"), seed=s, box=0.25,
                                 behind=P.shop_interior(c, x0, 0.0, x1, 2.8, s, 0.4))
            P.sign(c, x0, 2.95, x1, 3.45, P.pick(P.SIGNS, c.seed, var(k, "sg")), s, height=-0.3)
        else:                                    # the passage: daylight and green at the far end
            c.rect(x0 + 0.4, 0.0, x1 - 0.4, 2.6, color=(0.50, 0.52, 0.46), height=-2.2)
            P.foliage(c, x0 + 0.4, 0.0, x1 - 0.4, 1.6, int(var(k, "pf") * 1e6) + 3, 0.7, height=-2.1)
            P.shade_band(c, x0 + 0.4, x1 - 0.4, 2.6, 1.0, 0.4)
    P.shade_band(c, 0, c.w_m, zb, 1.4, 0.5)
    for k, x, w in bays(c, b.bays):              # the columns, board-marked, dirty at the foot
        P.concrete(c, x - 0.30, 0.0, x + 0.30, zb, s0 + 5 + k, color=CONCRETE_GREY, board=0.15, ties=None,
                   height=0.2)
        c.rect(x + 0.22, 0.0, x + 0.30, zb, mul=0.65)
        c.rect(x - 0.30, 0.0, x - 0.25, zb, mul=1.06)
        grime(c, x - 0.3, 0.0, x + 0.3, 1.2, 0.25, s0 + 9 + k, 0.25)
    P.concrete(c, 0, zb, c.w_m, c.h_m, s0 + 4, color=CONCRETE_GREY, board=0.17, ties=None, height=0.3)
    c.rect(0, zb, c.w_m, zb + 0.03, mul=0.55)
    rain(c, 0, c.w_m, c.h_m, c.h_m - zb, 0.15, s0 + 6)
    c.rect(0, 0, c.w_m, 0.05, color=(0.48, 0.47, 0.45), height=0.02)
