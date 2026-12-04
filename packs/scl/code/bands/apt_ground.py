"""Ground floors of apartment blocks and towers (sheets bne_urbiq_scl_apt_a, _c, _d): shops on the avenues, gardens and
fences on side streets, pilotis under the 1960-70s slabs, social-housing ground flats, office lobbies.

Sign zones (blank coloured panels; another pass writes the text): apt_shop 3.00-3.55 m over each shop,
apt_social_shop 1.95-2.40 m, apt_pilotis 2.95-3.45 m over its shops, all from the band's bottom."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import bars_grille, grime, rain, slab_edge
from urbiq.textures.canvas import Canvas, F

PIER = ((0.80, 0.78, 0.74), (0.42, 0.40, 0.38), (0.62, 0.55, 0.47), (0.86, 0.86, 0.84))


def _shop(c: Canvas, x0, x1, z0, zf0, zf1, s, var, k, frame=P.STEEL_DARK):
    """One small shop between x0 and x1: glazing or a roller shutter up to zf0, a blank sign panel zf0..zf1."""
    kind = var(k, "shop")
    behind = P.shop_interior(c, x0, z0, x1, zf0, s, 0.5)
    if kind < 0.45:                      # open, glazed
        P.shopfront(c, x0, z0, x1, zf0, s, frame_col=frame, door=True, mullions=1, lit=0.5)
        P.roller_shutter(c, x0, zf0 - 0.3, x1, zf0, down=0.0, seed=s, box=0.3, behind=behind)
    elif kind < 0.75:                    # shutter part down
        P.shopfront(c, x0, z0, x1, zf0, s, frame_col=frame, door=True, mullions=1, lit=0.45)
        P.roller_shutter(c, x0, z0, x1, zf0, down=0.25 + 0.45 * var(k, "dn"), seed=s, box=0.3, behind=behind)
    else:                                # closed, the shutter painted over its graffiti in patches
        col = P.pick((P.GALV, (0.55, 0.57, 0.58), (0.42, 0.44, 0.46), (0.70, 0.66, 0.58)), c.seed, var(k, "sc"))
        P.roller_shutter(c, x0, z0, x1, zf0, down=1.0, seed=s, box=0.3, color=col)
        grime(c, x0, z0, x1, z0 + 1.6, 0.18, s + 3, 0.35)
    P.sign(c, x0 - 0.05, zf0 + 0.05, x1 + 0.05, zf1, P.pick(P.SIGNS, c.seed, var(k, "sg")), s, height=0.12)
    if var(k, "awn") > 0.78:             # a fabric awning over a cafe / bakery
        P.awning(c, x0, x1, zf0 - 0.02, 0.6, P.pick(P.FABRIC, c.seed, var(k, "af")), s, stripes=var(k, "st") > 0.5)


@band(period=4)
def apt_shop(c: Canvas, b, var):
    """Apartment ground floor on an avenue (Providencia, Apoquindo, Alameda, Santa Isabel): 3 m shops between
    slim clad piers, each with a shutter or glazing and a sign panel on the fascia (3.0-3.55 m); every fourth bay
    the building's own entrance with a glazed door, a canopy and stone cladding; the first-floor slab over all."""
    P.plaster(c, _seed(c, "wall"), mottle=0.04, streak=0.05, grime_bottom=0.12)
    zf0, zf1, zb = 3.00, 3.55, 3.62
    pier = P.pick(PIER, c.seed, "pier")
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "sh", k)
        x0, x1 = x + 0.20, x + w - 0.20
        if k % 4 == 0:                   # the building's entrance
            P.stone_panels(c, x0, 0.0, x1, zb, P.pick((P.STONE_LIGHT, P.STONE_DARK, (0.55, 0.50, 0.45)), c.seed,
                                                       "ent"), s, pw=0.6, ph=0.6, height=0.02)
            ex0, ex1 = x0 + 0.45, x1 - 0.45
            c.rect(ex0, 0.08, ex1, 2.55, color=lambda X, Z: np.asarray((0.74, 0.66, 0.52), F) *
                   (0.5 + 0.25 * np.clip((Z - 0.1) / 2.4, 0, 1))[..., None], height=-0.3, rough=0.1)
            c.rect(ex0 + 0.3, 1.2, ex1 - 0.3, 2.2, color=(0.40, 0.34, 0.28), height=-0.3)
            P.glass(c, ex0, 0.08, ex1, 2.55, s, depth=-0.25, interior="dark", refl=0.55)
            P.frame(c, ex0, 0.08, ex1, 2.55, 0.06, P.STEEL_DARK, -0.2)
            xm = (ex0 + ex1) / 2
            c.rect(xm - 0.03, 0.08, xm + 0.03, 2.55, color=P.STEEL_DARK, height=-0.2)
            c.rect(ex0, 2.1, ex1, 2.15, color=P.STEEL_DARK, height=-0.2)
            c.rect(x1 - 0.32, 1.2, x1 - 0.12, 1.55, color=(0.70, 0.70, 0.70), height=0.05)      # intercom
            c.rect(x1 - 0.29, 1.25, x1 - 0.15, 1.36, color=(0.15, 0.15, 0.16), height=0.06)
            c.rect(x0 + 0.08, 2.62, x1 - 0.08, 2.80, color=P.scale(P.WALL, 0.94), height=0.6)     # canopy
            c.rect(x0 + 0.08, 2.62, x1 - 0.08, 2.65, mul=0.6)
            P.shade_band(c, x0, x1, 2.62, 0.9, 0.35)
            for lx in (ex0 + 0.2, ex1 - 0.2):
                c.rect(lx - 0.07, 2.58, lx + 0.07, 2.62, color=(0.98, 0.95, 0.85), height=0.6)
            c.rect(ex0 - 0.2, 0.0, ex1 + 0.2, 0.08, color=P.STONE_LIGHT, height=0.03)
        else:
            _shop(c, x0, x1, 0.06, zf0, zf1, s, var, k)
    for k, x, w in bays(c, b.bays):      # piers between the bays, clad to 2.4 m, rendered above
        P.stone_panels(c, x - 0.20, 0.0, x + 0.20, 2.4, pier, _seed(c, "pr", k), pw=0.4, ph=0.6, height=0.06)
        c.rect(x - 0.20, 2.4, x + 0.20, zb, color=P.scale(P.WALL, 0.95), height=0.05)
        c.rect(x + 0.16, 0.0, x + 0.20, zb, mul=0.75)
        if var(k, "pipe") > 0.7:
            P.downpipe(c, x + 0.1, 0.0, zb, 0.08, (0.55, 0.55, 0.55))
    grime(c, 0, 0, c.w_m, 1.4, 0.10, _seed(c, "gr"))
    slab_edge(c, zb, c.h_m - zb)
    rain(c, 0, c.w_m, c.h_m, c.h_m - zb + 0.3, 0.14, _seed(c, "rn"))
    c.rect(0, 0, c.w_m, 0.06, color=(0.45, 0.44, 0.42), height=0.04)


@band(period=4)
def apt_garden(c: Canvas, b, var):
    """Apartment ground floor on a side street (Providencia, Las Condes): an iron bar fence on a low rendered wall
    in front, a front garden of shrubs, and behind it the ground floor in shade: gridded windows, the glazed lobby
    with the conserjeria; every fourth bay a sheet-steel car gate onto the ramp down to the basement."""
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.04)
    zb = 3.55
    fence = P.pick(((0.12, 0.13, 0.13), (0.16, 0.22, 0.18), (0.80, 0.80, 0.78), (0.30, 0.22, 0.16)), c.seed, "fc")
    # the recessed ground floor behind the garden (in the shade of the first floor's balconies)
    c.rect(0, 0.0, c.w_m, zb, mul=0.74, height=-1.2)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "gd", k)
        if k % 4 == 0:                   # the lobby: glazing and a lit hall
            c.rect(x + 0.3, 0.3, x + w - 0.3, 2.9, color=lambda X, Z: np.asarray((0.70, 0.62, 0.48), F) *
                   (0.45 + 0.2 * np.clip((Z - 0.3) / 2.6, 0, 1))[..., None], height=-1.4, rough=0.1)
            P.glass(c, x + 0.3, 0.3, x + w - 0.3, 2.9, s, depth=-1.35, interior="dark", refl=0.45)
            P.bars(c, x + 0.3, 0.3, x + w - 0.3, 2.9, 2, 1, 0.05, P.STEEL_DARK, -1.3)
        elif k % 4 == 2:                 # the ramp to the car park: a dark opening
            P.dark_room(c, x + 0.2, 0.0, x + w - 0.2, 2.5, s, depth=-2.0, tone=0.8)
            c.rect(x + 0.2, 2.5, x + w - 0.2, 2.7, color=P.scale(P.WALL, 0.8), height=-1.2)
        else:                            # a ground-floor flat: window behind bars
            P.slider(c, x + 0.5, 1.0, x + w - 0.5, 2.4, s, depth=0.1, sill=True)
            bars_grille(c, x + 0.45, 0.95, x + w - 0.45, 2.45, height=-1.05)
    P.shade_band(c, 0, c.w_m, zb, 1.2, 0.45)
    # the garden: shrubs and a lawn edge
    P.foliage(c, 0, 0.0, c.w_m, 1.25, _seed(c, "hedge"), 0.72, height=-0.5)
    for k, x, w in bays(c, b.bays):
        if var(k, "tree") > 0.6 and k % 4 in (1, 3):
            tx = x + 0.6 + 1.6 * var(k, "tx")
            c.rect(tx - 0.06, 0.0, tx + 0.06, 1.9, color=(0.30, 0.26, 0.22), height=-0.3)
            P.foliage(c, tx - 0.9, 1.4, tx + 0.9, 3.3, int(var(k, "tf") * 1e6), 0.7, height=-0.2)
    # the fence: low wall, bars, top rail; gates in bays 0 and 2
    c.rect(0, 0.0, c.w_m, 0.55, color=P.scale(P.WALL, 0.93), height=0.2)
    c.rect(0, 0.55, c.w_m, 0.60, color=P.scale(P.WALL, 1.0), height=0.22)
    grime(c, 0, 0, c.w_m, 0.55, 0.2, _seed(c, "fw"), 0.3)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "gt", k)
        if k % 4 == 2:
            P.metal_gate(c, x + 0.15, 0.0, x + w - 0.15, 2.05, fence, s, rib=0.15, height=0.25)
        else:
            P.railing(c, x, x + w, 0.55, 2.05, 0.11, 0.018, 0.04, fence, height=0.28)
            if k % 4 == 0:               # the pedestrian gate: a frame and a lock box
                P.frame(c, x + 0.9, 0.0, x + 2.0, 2.15, 0.05, fence, 0.3)
                c.rect(x + 1.85, 1.0, x + 1.98, 1.2, color=(0.6, 0.6, 0.6), height=0.32)
        c.rect(x - 0.12, 0.0, x + 0.12, 2.2, color=P.scale(P.WALL, 0.9), height=0.3)      # fence posts
        c.rect(x + 0.08, 0.0, x + 0.12, 2.2, mul=0.75)
    slab_edge(c, zb, c.h_m - zb)
    rain(c, 0, c.w_m, c.h_m, 0.8, 0.12, _seed(c, "rn"))
