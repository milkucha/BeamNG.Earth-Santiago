"""Social housing, apartment blocks, lobbies (bne_urbiq_scl_facade_apt)."""

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import glassbal_floor, ribbon_floor
from urbiq.textures.bands.apt_social import social_floor
from urbiq.textures.canvas import Canvas, F


@band(period=2)
def social_block(c: Canvas, b, var):
    social_floor(c, b, var, "a")


# --- Providencia apartment blocks 1970-2000 (tuned to street photos, see out/ab/observations.md) -----------------
# The photos show: each floor a solid balcony front (slab edge + parapet, about 1.1 m, weathered, streaked under
# its corners) over a ribbon of aluminium sliding glazing deep in shade; flats divided by thin walls; many owners
# have glazed their balcony in with aluminium frames flush on the parapet; split AC units on the parapets; a thin
# steel handrail on some; plants and blinds. Sides are plain render with one or two windows a bay, AC, pipes.
def _rain(c: Canvas, x0, x1, ztop, length, strength, seed):
    """Long vertical rain / dirt streaks below an edge (concrete and render weather like this)."""
    def m(X, Z):
        t = np.clip((ztop - Z) / length, 0, 1)
        n = noise.at(X, Z, 0.05, 3.0, seed, c.w_m)
        g = np.clip(n * 2.4 - 1.25, 0, 1)
        return 1 - F(strength) * g * (1 - t) ** 1.2
    c.rect(x0, ztop - length, x1, ztop, mul=m)


@band
def midrise_balcony(c: Canvas, b, var):
    ribbon_floor(c, b, var, "a")


@band
def midrise_glassbal(c: Canvas, b, var):
    glassbal_floor(c, b, var, "a")


@band
def midrise_plain(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.04, streak=0.07)
    # the slab line shows as a slightly proud band (b41, b43, b46)
    c.rect(0, 0, c.w_m, 0.22, mul=0.97, height=0.02)
    c.rect(0, 0.22, c.w_m, 0.235, mul=0.85)
    fc = P.pick((P.ALU, P.ALU, P.ALU_BRONZE), c.seed, "fc")
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "mpl", k)
        cx = x + w / 2
        P.slider(c, cx - 0.65, 0.95, cx + 0.65, 2.15, s, fc)
        if var(k, "small") > 0.5:              # a bathroom / kitchen light
            P.slider(c, x + w - 0.62, 1.6, x + w - 0.2, 2.05, s + 1, fc, panes=2, interior="net", sill=False)
        if var(k, "ac") > 0.7:
            P.ac_unit(c, cx + 0.75, 0.55, s, w=0.62, h=0.46)
        if var(k, "pipe") > 0.85:
            P.downpipe(c, x + 0.25, 0, c.h_m)
    _rain(c, 0, c.w_m, 0.22, 0.6, 0.10, _seed(c, "rain"))


@band(period=3)
def lobby(c: Canvas, b, var):
    """Ground floor of apartment and office blocks: glazing recessed under the first-floor slab, slim stone-clad
    piers, an entrance with a canopy, and (Providencia photos a20, a92, b6, b49) a shop with its sign panel."""
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.04)
    stone = P.pick((P.STONE_DARK, P.STONE_LIGHT, (0.52, 0.47, 0.42)), c.seed, "stone")
    zb = 3.40                                    # underside of the first-floor slab / beam
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "lb", k)
        x0, x1 = x + 0.30, x + w - 0.30
        if k == 2:                               # a shop: glazing, its sign panel, the shutter part down
            P.shopfront(c, x0 + 0.05, 0.1, x1 - 0.05, 2.75, s, frame_col=P.STEEL_DARK, door=True, mullions=2,
                        lit=0.5)
            if var(k, "rs") > 0.5:
                P.roller_shutter(c, x0 + 0.05, 0.1, x1 - 0.05, 2.75, down=0.35 + 0.4 * var(k, "dn"), seed=s,
                                 box=0.0, behind=P.shop_interior(c, x0, 0.1, x1, 2.75, s, 0.45))
            c.rect(x0, 2.75, x1, zb, color=P.STEEL_DARK, height=-0.25)
            P.sign(c, x0 + 0.05, 2.82, x1 - 0.05, zb - 0.06, P.pick(P.SIGNS, c.seed, var(k, "sc")), s,
                   height=-0.1)
            P.shade_band(c, x0, x1, zb, 0.7, 0.35)
            continue
        P.glass(c, x0, 0.1, x1, zb, s, depth=-0.5, interior="dark", refl=0.9)
        for i in range(1, 3):
            mx = x0 + (x1 - x0) * i / 3
            c.rect(mx - 0.035, 0.1, mx + 0.035, zb, color=P.STEEL_DARK, height=-0.45)
        c.rect(x0, 2.75, x1, 2.8, color=P.STEEL_DARK, height=-0.45)
        P.frame(c, x0, 0.1, x1, zb, 0.06, P.STEEL_DARK, -0.45)
        P.shade_band(c, x0, x1, zb, 1.1, 0.45)
        if k == 1:               # the entrance: lit hall behind glass doors, a canopy over it
            ex0, ex1 = x0 + 0.6, x1 - 0.6
            c.rect(ex0, 0.1, ex1, 2.7, color=lambda X, Z: np.asarray((0.78, 0.70, 0.55), np.float32) *
                   (0.55 + 0.2 * np.clip((Z - 0.1) / 2.6, 0, 1))[..., None], height=-0.32, rough=0.1)
            c.rect(ex0, 0.1, ex1, 0.4, color=(0.55, 0.50, 0.44), height=-0.32, rough=0.1)
            c.rect(ex0 + 0.4, 1.4, ex1 - 0.4, 2.3, color=(0.42, 0.36, 0.30), height=-0.32, rough=0.1)   # back wall
            P.frame(c, ex0, 0.1, ex1, 2.7, 0.06, P.STEEL_DARK, -0.25)
            xm = (ex0 + ex1) / 2
            c.rect(xm - 0.03, 0.1, xm + 0.03, 2.7, color=P.STEEL_DARK, height=-0.25)
            for hx in (xm - 0.12, xm + 0.09):
                c.rect(hx, 0.9, hx + 0.03, 1.6, color=(0.82, 0.82, 0.8), height=-0.2)
            c.rect(x + 0.05, 2.75, x + w - 0.05, 2.95, color=P.scale(P.WALL, 0.95), height=0.7)
            c.rect(x + 0.05, 2.75, x + w - 0.05, 2.78, mul=0.7)
            for lx in (ex0 + 0.3, ex1 - 0.3):
                c.rect(lx - 0.08, 2.71, lx + 0.08, 2.75, color=(0.98, 0.95, 0.85), height=0.6)
            P.shade_band(c, x0, x1, 2.75, 0.8, 0.3)
            c.rect(ex0 - 0.2, 0.0, ex1 + 0.2, 0.1, color=P.STONE_LIGHT, height=0.03)
    for k, x, w in bays(c, b.bays):
        P.stone_panels(c, x - 0.30, 0, x + 0.30, zb, stone, _seed(c, "lp", k), pw=0.6, ph=0.6, height=0.08)
        c.rect(x + 0.26, 0, x + 0.30, zb, mul=0.75)
    # the first-floor slab edge / beam over the recessed ground floor, rendered like the floors above (a90, a21)
    P.moulding(c, zb, [(0.03, 0.30, 0.35, 0.55, 0.75), (c.h_m - zb - 0.03, 0.35, 0.35, 0.95, 0.97)])
    _rain(c, 0, c.w_m, c.h_m, c.h_m - zb, 0.12, _seed(c, "brain"))
    c.rect(0, 0, c.w_m, 0.1, color=P.scale(stone, 0.9), height=0.08)
