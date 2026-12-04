"""Street commerce of one or two storeys (bne_urbiq_scl_low_c, sc_ground_b on bne_urbiq_scl_low_d): Meiggs shutters and sign
bands, converted houses with a shop front, strip centres and pavilions. Signs are blank panels in their own
colours; the fascia zone of each ground band is given in its sheet entry (metres from the band's bottom).
References: out/tex_low/observations.md."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import low_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas

SHUTTERS = (P.GALV, P.GALV, P.GALV, (0.25, 0.40, 0.58), (0.58, 0.22, 0.16), (0.42, 0.32, 0.24), (0.20, 0.42, 0.30))
CLADDING = ((0.78, 0.14, 0.12), (0.15, 0.15, 0.16), (0.12, 0.30, 0.66), (0.93, 0.93, 0.90), (0.95, 0.77, 0.12),
            (0.62, 0.64, 0.66))


def _sign_band(c: Canvas, var, z0, z1, nb, w, seed):
    """A sign band across the whole front: one panel per bay, a neighbour's colour carried on now and then so it
    reads as one long board in places."""
    for k in range(nb):
        x = k * w
        same = var(k, "same") < 0.4
        col = P.pick(P.SIGNS, c.seed, var((k - 1) % nb if same else k, "sb"))
        P.sign(c, x + 0.02, z0, x + w - 0.02, z1, col, seed + k)


@band
def cm_ground_b(c: Canvas, b, var):
    s = _seed(c, "cmb")
    K.wall(c, s, mottle=0.06, streak=0.08, grime=0.18)
    w = c.w_m / b.bays
    for k, x, _w in bays(c, b.bays):
        sk = _seed(c, "cmbs", k)
        x0, x1 = x + 0.2, x + w - 0.2
        shut = P.pick(SHUTTERS, c.seed, var(k, "col"))
        if var(k, "open") < 0.35:       # an open shop with goods hung at the door
            inside = P.shop_interior(c, x0, 0, x1, 2.6, sk, 0.55)
            P.roller_shutter(c, x0, 0.0, x1, 2.85, down=0.12, color=shut, seed=sk, behind=inside, box=0.25)
            for i in range(5):
                gx = x0 + 0.1 + (x1 - x0 - 0.5) * var(k, "gx", i)
                gz = 0.9 + 0.9 * var(k, "gz", i)
                c.rect(gx, gz, gx + 0.25 + 0.2 * var(k, "gw", i), gz + 0.5 + 0.5 * var(k, "gh", i),
                       color=P.pick(P.CLOTHES, sk, i), height=-0.2, rough=0.9)
        else:                           # the shutter down to the ground
            P.roller_shutter(c, x0, 0.0, x1, 2.85, down=1.0, color=shut, seed=sk, box=0.25)
            K.graffiti(c, x0 + 0.2, x1 - 0.2, 0.3, 2.0, sk + 3, n=2 + int(3 * var(k, "tags")), scale_m=0.6)
            c.rect(x0 + 0.5, 0.0, x0 + 0.62, 0.05, color=(0.3, 0.3, 0.3), height=0.06)       # padlock hasp
    for k, x, _w in bays(c, b.bays):
        c.rect(x - 0.2, 0, x + 0.2, 2.95, color=P.scale(P.WALL, 0.93), height=0.04)
        K.flaking(c, x - 0.2, x + 0.2, 0, 1.2, s + k, 0.6)
    _sign_band(c, var, 2.95, 3.9, b.bays, w, s + 10)
    c.rect(0, 3.9, c.w_m, 4.0, color=P.scale(P.WALL, 0.9), height=0.05)
    K.cables(c, s + 7, n=2, zlo=3.4, zhi=3.95, sag=0.2)


@band(period=3)
def cm_ground_c(c: Canvas, b, var):
    s = _seed(c, "cmc")
    K.wall(c, s, mottle=0.05, streak=0.06, grime=0.14)
    fascia = P.pick(CLADDING, c.seed, var(0, "fascia"))
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "cmcs", k)
        x0, x1 = x + 0.25, x + w - 0.25
        if k == 0:              # the galeria's passage: a deep lit corridor of small shops
            P.dark_room(c, x0, 0, x1, 2.85, sk, depth=-0.6, tone=1.3)
            for i in range(4):          # shop lights receding
                lx = x0 + 0.3 + (x1 - x0 - 0.6) * i / 3
                c.rect(lx - 0.15, 2.5 - 0.1 * i, lx + 0.15, 2.56 - 0.1 * i, color=(1.0, 0.97, 0.88), height=-0.6)
            inside = P.shop_interior(c, x0 + 0.4, 0.2, x1 - 0.4, 2.2, sk, 0.35)
            c.rect(x0 + 0.4, 0.2, x1 - 0.4, 2.2, color=inside, height=-0.9, opacity=0.6)
            P.frame(c, x0, 0, x1, 2.85, 0.08, P.ALU, -0.05)
        else:
            P.shopfront(c, x0, 0.0, x1, 2.75, sk, frame_col=P.pick((P.ALU, (0.15, 0.15, 0.16)), c.seed, var(k, "fc")),
                        door=True, mullions=1, lit=0.6)
            c.rect(x0 - 0.05, 2.75, x1 + 0.05, 3.0, color=P.scale(P.GALV, 0.9), height=0.06)       # shutter box
    # the deep fascia: composite panels in their own colour, a sign box per shop, its soffit in shade
    c.rect(0, 3.0, c.w_m, 3.85, color=lambda X, Z: K.rgb(fascia) * (0.96 + 0.06 * ((Z - 3.0) / 0.85))[..., None]
           + 0 * X[..., None], height=0.35, rough=0.4)
    for k, x, w in bays(c, b.bays):
        c.rect(x - 0.01, 3.0, x + 0.01, 3.85, mul=0.6)
        P.sign(c, x + 0.4, 3.15, x + w - 0.4, 3.75, P.pick(P.SIGNS, c.seed, var(k, "sign")), _seed(c, "cs", k),
               height=0.42)
    P.shade_band(c, 0, c.w_m, 3.0, 0.6, 0.5)
    for k, x, w in bays(c, b.bays):
        c.rect(x - 0.25, 0, x + 0.25, 3.0, color=P.scale(P.WALL, 0.94), height=0.05)


@band
def cm_upper_b(c: Canvas, b, var):
    s = _seed(c, "cub")
    K.wall(c, s, mottle=0.05, streak=0.08, grime=0.0)
    col = P.pick(CLADDING, c.seed, var(0, "clad"))
    # composite cladding over most of the floor; behind it the old windows show at some bays
    c.rect(0, 0.25, c.w_m, 2.75, color=lambda X, Z: K.rgb(col) * (0.95 + 0.05 * noise.at(X, Z, 1.5, 1.5, s, c.w_m))[
        ..., None] + 0 * X[..., None], height=0.12, rough=0.35)
    for x in np.arange(0, c.w_m, 1.5):      # panel joints
        c.rect(x - 0.008, 0.25, x + 0.008, 2.75, mul=0.55, height=0.1)
    c.rect(0, 1.5 - 0.008, c.w_m, 1.5 + 0.008, mul=0.55, height=0.1)
    P.shade_band(c, 0, c.w_m, 0.25, 0.3, 0.3)
    P.streaks(c, 0, c.w_m, 0.25, 0.25, 0.2, s + 1)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "cubw", k)
        cx = x + w / 2
        v = var(k, "what")
        if v < 0.35:                    # a window cut through the cladding
            P.slider(c, cx - 0.55, 0.95, cx + 0.55, 2.0, sk, P.ALU)
            if var(k, "ac") < 0.5:
                K.ac_unit(c, cx + 0.65, 0.4, sk)
        elif v < 0.6:                   # an advertising panel
            P.sign(c, x + 0.2, 0.45, x + w - 0.2, 2.55, P.pick(P.SIGNS, c.seed, var(k, "ad")), sk, height=0.16)


@band
def cm_upper_c(c: Canvas, b, var):
    s = _seed(c, "cuc")
    K.wall(c, s, mottle=0.06, streak=0.09, grime=0.0)
    K.flaking(c, 0, c.w_m, 0, 3.0, s + 1, 0.45)
    P.string_course(c, 0.0, 0.16, 0.05)
    P.moulding(c, 2.7, [(0.08, 0.02, 0.10, 0.7, 0.9), (0.14, 0.10, 0.12, 0.98, 0.98), (0.08, 0.12, 0.06, 1.05, 1.0)])
    P.streaks(c, 0, c.w_m, 2.7, 1.0, 0.15, s + 2)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "cucw", k)
        cx = x + w / 2
        x0, x1 = cx - 0.5, cx + 0.5
        P.surround(c, x0, 0.4, x1, 2.25, t=0.11, proj=0.04)
        P.hood(c, x0 - 0.18, x1 + 0.18, 2.36, 0.14, 0.1)
        if var(k, "shut") < 0.3:        # closed timber shutters
            P.louvred(c, x0, 0.4, cx, 2.25, P.pick((P.WOOD_GREEN, P.WOOD_DARK), c.seed, var(k, "sc")), sk,
                      height=-0.12)
            P.louvred(c, cx, 0.4, x1, 2.25, P.pick((P.WOOD_GREEN, P.WOOD_DARK), c.seed, var(k, "sc")), sk + 1,
                      height=-0.12)
        else:
            P.window(c, x0, 0.4, x1, 2.25, sk, depth=0.2, frame_col=P.WOOD_DARK, nx=1, nz=2, sill=False)
        P.railing(c, x0 - 0.05, x1 + 0.05, 0.4, 1.3, 0.1, 0.016, 0.03, height=0.08)
        if var(k, "poster") < 0.4:
            px = x + 0.1
            for i in range(2):
                c.rect(px + 0.32 * i, 0.9 + 0.15 * i, px + 0.32 * i + 0.3, 1.35 + 0.15 * i,
                       color=P.pick(P.CLOTHES + P.SIGNS, sk, i), height=0.005)
        if var(k, "ac") < 0.25:
            K.ac_unit(c, x1 + 0.1, 1.5, sk)


@band(period=3)
def ch_ground_a(c: Canvas, b, var):
    s = _seed(c, "cha")
    K.wall(c, s, mottle=0.04, streak=0.05, grime=0.1)
    K.dado(c, 0, c.w_m, 0.5, s + 1, k=0.68)
    K.tile_eave(c, 3.62, seed=s + 2)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "chab", k)
        cx = x + w / 2
        if k == 0:              # the shopfront cut in, a fascia board over it
            x0, x1 = x + 0.2, x + w - 0.1
            P.shopfront(c, x0, 0.0, x1, 2.75, sk, frame_col=P.pick((P.ALU, (0.15, 0.15, 0.16), P.ALU_BRONZE),
                                                                    c.seed, var(k, "fc")), door=True, mullions=1)
            c.rect(x0 - 0.1, 2.75, x1 + 0.1, 2.88, color=(0.3, 0.3, 0.31), height=0.05)
            P.sign(c, x0 - 0.1, 2.92, x1 + 0.1, 3.48, P.pick(P.SIGNS, c.seed, var(k, "sign")), sk, height=0.1)
        elif k == 1:            # the house's own window
            P.surround(c, cx - 0.6, 1.0, cx + 0.6, 2.6, t=0.11, proj=0.04)
            P.window(c, cx - 0.6, 1.0, cx + 0.6, 2.6, sk, depth=0.18, frame_col=(0.92, 0.92, 0.9), nx=1, nz=1)
            P.grille(c, cx - 0.62, 1.0, cx + 0.62, 2.6, P.pick(("plain", "colonial"), c.seed, var(k, "g")), 0.12,
                     0.016, height=0.07)
        else:                   # the old front door, a plate, a step
            P.panelled_door(c, cx - 0.55, 0.15, cx + 0.55, 2.6, sk, P.pick((P.WOOD_DARK, P.WOOD_MID, P.WOOD_GREEN),
                                                                           c.seed, var(k, "wd")), leaves=2,
                            glazed_top=True)
            c.rect(cx - 0.8, 0, cx + 0.8, 0.15, color=(0.60, 0.58, 0.54), height=0.1)
            c.rect(cx + 0.75, 1.4, cx + 1.1, 1.65, color=(0.70, 0.60, 0.35), height=0.03, rough=0.3)
            if var(k, "ac") < 0.5:
                K.ac_unit(c, cx + 0.9, 2.7, sk)


@band(period=3)
def ch_ground_b(c: Canvas, b, var):
    s = _seed(c, "chb")
    K.wall(c, s, mottle=0.04, streak=0.05, grime=0.1)
    P.string_course(c, 3.75, 0.16, 0.05)
    fab = P.pick(P.FABRIC, c.seed, var(0, "fab"))
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "chbb", k)
        cx = x + w / 2
        if k < 2:               # glazing under the awning, a fascia panel above, a terrace railing in front
            x0, x1 = x + 0.25, x + w - 0.25
            P.shopfront(c, x0, 0.0, x1, 2.8, sk, frame_col=P.pick((P.WOOD_DARK, (0.15, 0.15, 0.16)), c.seed,
                                                                   var(0, "fc")), door=k == 0, mullions=2, lit=0.5)
            P.sign(c, x0, 3.02, x1, 3.58, P.pick(P.SIGNS, c.seed, var(0, "sign")), sk, height=0.08)
            P.awning(c, x0 - 0.1, x1 + 0.1, 2.95, 0.65, fab, sk, stripes=var(0, "str") < 0.4)
            P.railing(c, x, x + w, 0.0, 0.9, 0.12, 0.018, 0.04, height=0.5)
            for i in range(2):
                px = x + 0.5 + 2.2 * i
                c.rect(px, 0.0, px + 0.4, 0.45, color=(0.30, 0.30, 0.31), height=0.55)
                P.foliage(c, px - 0.1, 0.4, px + 0.5, 1.15, sk + i, 0.8, height=0.56)
        else:
            P.panelled_door(c, cx - 1.1, 0.12, cx - 0.1, 2.5, sk, P.WOOD_MID, leaves=1, glazed_top=True)
            P.surround(c, cx + 0.3, 1.0, cx + 1.3, 2.5, t=0.1, proj=0.04)
            P.window(c, cx + 0.3, 1.0, cx + 1.3, 2.5, sk + 1, depth=0.16, frame_col=(0.92, 0.92, 0.9), nx=1, nz=1)
            c.rect(cx - 1.3, 0, cx + 0.1, 0.12, color=(0.60, 0.58, 0.54), height=0.1)


@band
def ch_upper(c: Canvas, b, var):
    s = _seed(c, "chu")
    K.wall(c, s, mottle=0.04, streak=0.06, grime=0.0)
    P.shade_band(c, 0, c.w_m, 3.0, 0.4, 0.3)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "chuw", k)
        cx = x + w / 2
        if var(k, "sign") < 0.25:       # a blank sign panel on the wall
            P.sign(c, x + 0.2, 0.9, x + w - 0.2, 1.9, P.pick(P.SIGNS, c.seed, var(k, "sc")), sk, height=0.08)
            continue
        P.surround(c, cx - 0.5, 0.85, cx + 0.5, 2.3, t=0.1, proj=0.04)
        P.window(c, cx - 0.5, 0.85, cx + 0.5, 2.3, sk, depth=0.16, frame_col=P.pick(((0.92, 0.92, 0.9), P.ALU,
                                                                                     P.WOOD_DARK), c.seed,
                                                                                    var(k, "fr")), nx=1, nz=1)
        if var(k, "blind") < 0.4:
            P.roller_shutter(c, cx - 0.47, 2.3 - 1.45 * (0.2 + 0.6 * var(k, "down")), cx + 0.47, 2.45, down=1.0,
                             color=(0.88, 0.87, 0.83), seed=sk, slat=0.045, box=0.15, depth=0.02)
        if var(k, "ac") < 0.35:
            K.ac_unit(c, cx + 0.6, 0.6, sk)


def _canopy(c: Canvas, z0, z1, col, seed, nb, w, soffit=0.6):
    """A flat canopy's fascia across the front with a sign box per unit and the shade under it."""
    c.rect(0, z0, c.w_m, z1, color=lambda X, Z: K.rgb(col) * (0.95 + 0.07 * ((Z - z0) / (z1 - z0)))[..., None]
           + 0 * X[..., None], height=0.5, rough=0.4)
    c.rect(0, z0, c.w_m, z0 + 0.04, mul=0.6)
    P.shade_band(c, 0, c.w_m, z0, soffit, 0.55)
    for k in range(nb):
        x = k * w
        c.rect(x - 0.01, z0, x + 0.01, z1, mul=0.75)


@band
def sc_ground_a(c: Canvas, b, var):
    s = _seed(c, "sca")
    K.wall(c, s, mottle=0.03, streak=0.04, grime=0.08)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "scab", k)
        x0, x1 = x + 0.25, x + w - 0.25
        P.shopfront(c, x0, 0.0, x1, 3.05, sk, frame_col=P.pick((P.ALU, P.ALU, (0.15, 0.15, 0.16)), c.seed,
                                                                var(k, "fc")), door=True, mullions=3, lit=0.62)
        if var(k, "vinyl") < 0.35:       # window vinyl in the shop's colour
            c.rect(x0 + 0.05, 1.8, x1 - 0.05, 2.45, color=P.pick(P.SIGNS, c.seed, var(k, "vc")), height=-0.11,
                   opacity=0.85, rough=0.3)
        if var(k, "shut") < 0.2:
            P.roller_shutter(c, x0, 0.0, x1, 3.05, down=0.6 + 0.4 * var(k, "down"), color=P.GALV, seed=sk, box=0.2)
        c.rect(x - 0.25, 0, x + 0.25, 3.2, color=P.scale(P.WALL, 0.95), height=0.1)          # square column
        c.rect(x + 0.18, 0, x + 0.25, 3.2, mul=0.8)
    _canopy(c, 3.2, 4.0, P.pick(((0.93, 0.93, 0.90), (0.78, 0.14, 0.12), (0.62, 0.64, 0.66), (0.15, 0.15, 0.16)),
                                 c.seed, var(0, "canopy")), s, b.bays, c.w_m / b.bays)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        P.sign(c, cx - 1.1, 3.32, cx + 1.1, 3.88, P.pick(P.SIGNS, c.seed, var(k, "sign")), _seed(c, "scs", k),
               height=0.55)


@band(period=2)
def sc_ground_b(c: Canvas, b, var):
    s = _seed(c, "scb")
    K.wall(c, s, mottle=0.03, streak=0.05, grime=0.1)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "scbb", k)
        if k == 0:              # a glazed pavilion shop
            P.shopfront(c, x + 0.3, 0.0, x + w - 0.3, 2.9, sk, frame_col=(0.15, 0.15, 0.16), door=True, mullions=3,
                        lit=0.6)
        else:                   # the stair down/up to the galeria, a shuttered shop beside it
            P.dark_room(c, x + 0.3, 0, x + 2.9, 2.9, sk, depth=-0.6, tone=1.1)
            for i in range(8):
                z = 0.1 + 0.18 * i
                c.rect(x + 0.4, z, x + 2.8, z + 0.03, color=(0.55, 0.54, 0.50), height=-0.55 + 0.05 * i)
            P.railing(c, x + 0.4, x + 2.8, 0.0, 1.0, 0.15, 0.02, 0.04, color=P.ALU, height=-0.2)
            P.roller_shutter(c, x + 3.2, 0.0, x + w - 0.3, 2.9, down=0.5 + 0.5 * var(k, "down"),
                             color=P.pick(SHUTTERS, c.seed, var(k, "sc")), seed=sk, box=0.22)
        c.rect(x - 0.15, 0, x + 0.15, 3.1, color=(0.16, 0.16, 0.17), height=0.1)
    _canopy(c, 3.1, 3.85, (0.16, 0.16, 0.17), s, b.bays, c.w_m / b.bays, soffit=0.8)
    c.rect(0, 3.85, c.w_m, 4.0, color=P.scale(P.WALL, 0.9), height=0.05)
    for k, x, w in bays(c, b.bays):
        P.sign(c, x + 0.8, 3.2, x + w - 0.8, 3.76, P.pick(P.SIGNS, c.seed, var(k, "sign")), _seed(c, "scbs", k),
               height=0.55)
