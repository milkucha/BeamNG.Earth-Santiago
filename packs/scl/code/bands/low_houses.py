"""Houses by district (bne_urbiq_scl_low_a, bne_urbiq_scl_low_b): the west's continuous fronts, villas and additions, old
Providencia's revival / streamline / converted houses, Las Condes' corridors and 1970-90s houses.
References and measurements: out/tex_low/observations.md."""
import math

import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands import low_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, sd_arch, sd_circle


# --- the west ---------------------------------------------------------------------------------------------------
def _west_front(c: Canvas, var, dado_h=None):
    s = _seed(c, "wall")
    K.wall(c, s, mottle=0.055, streak=0.06, grime=0.14)
    h = dado_h if dado_h is not None else 0.55 + 0.4 * var(0, "dado h")
    K.dado(c, 0, c.w_m, h, s + 1, k=0.55 + 0.25 * var(0, "dado k"))
    K.flaking(c, 0, c.w_m, 0, 1.6, s + 2, amount=0.35 + 0.4 * var(0, "flake"))
    return s


def _west_weather(c: Canvas, s, tags=3):
    K.graffiti(c, 0, c.w_m, 0.2, 1.9, s + 5, n=tags)
    K.cables(c, s + 6, n=2, zlo=2.3, zhi=2.72)


@band(period=4)
def hw_fachada(c: Canvas, b, var):
    s = _west_front(c, var)
    K.coping(c, 2.6, 0.12, 0.05)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "hf", k)
        reja = P.pick(("plain", "lattice", "plain", "diamond", "lattice"), c.seed, var(k, "reja"))
        rcol = P.pick((P.IRON, P.IRON, (0.88, 0.88, 0.85), K.STEEL_GREEN, K.STEEL_RED), c.seed, var(k, "rc"))
        if k == 0:              # the door and a narrow window
            col = P.pick(K.DOOR_COLOURS, c.seed, var(k, "door"))
            if var(k, "dkind") < 0.5:
                K.steel_door(c, x + 0.35, 0.05, x + 1.3, 2.1, col, sk, style="light" if var(k, "dl") < 0.6 else "panel")
            else:
                P.panelled_door(c, x + 0.35, 0.05, x + 1.3, 2.1, sk, col, leaves=1, rows=(0.3, 0.4, 0.3), depth=0.14)
            c.rect(x + 0.25, 0, x + 1.4, 0.06, color=(0.55, 0.54, 0.52), height=0.04)
            K.small_window(c, x + 1.85, 1.0, x + 2.6, 2.0, sk + 1, reja, reja_col=rcol)
        elif k == 3:            # the old porton: a double gate, timber boards or sheet steel
            col = P.pick(K.GATE_COLOURS, c.seed, var(k, "gate"))
            gx0, gx1 = x + 0.3, x + w - 0.3
            P.reveal(c, gx0, 0, gx1, 2.3, 0.12, 0.05)
            if var(k, "gk") < 0.5:
                K.slats(c, gx0 + 0.05, 0.02, gx1 - 0.03, 2.25, P.pick((P.WOOD_MID, P.WOOD_DARK, K.STEEL_GREEN,
                                                                      (0.55, 0.40, 0.26)), c.seed, var(k, "wc")),
                        sk, slat=0.12, gap=0.01, horizontal=False, height=-0.08)
            else:
                P.metal_gate(c, gx0 + 0.05, 0.02, gx1 - 0.03, 2.25, col, sk, rib=0.1, height=-0.08)
            c.rect((gx0 + gx1) / 2 - 0.01, 0.02, (gx0 + gx1) / 2 + 0.01, 2.25, mul=0.35)
        else:                   # a barred window, sometimes with a roller blind
            ww = 1.1 + 0.3 * var(k, "ww")
            cx = x + w / 2
            K.small_window(c, cx - ww / 2, 1.0, cx + ww / 2, 2.1, sk, reja, reja_col=rcol,
                           blind=(0.3 + 0.5 * var(k, "bd")) if var(k, "bl") < 0.3 else None)
            if var(k, "patch") < 0.4:
                K.repaint(c, cx - 0.9, 0.1, cx + 0.5, 0.9, 1.06)
    if var(0, "meter") < 0.6:
        K.gas_meter(c, 2.75, 0.7, s + 9)
    _west_weather(c, s)


@band(period=3)
def hw_corner_shop(c: Canvas, b, var):
    s = _west_front(c, var, dado_h=0.6)
    K.coping(c, 2.68, 0.1, 0.04)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "hcs", k)
        if k == 0:              # the almacen: a shutter part up, a sign panel above
            x0, x1 = x + 0.5, x + w - 0.4
            down = 1.0 if var(k, "open") < 0.35 else 0.15 + 0.4 * var(k, "down")
            inside = P.shop_interior(c, x0, 0, x1, 1.95, sk, 0.5)
            P.roller_shutter(c, x0, 0.0, x1, 2.1, down=down, seed=sk, behind=inside,
                             color=P.pick((P.GALV, P.GALV, (0.25, 0.40, 0.58), (0.58, 0.22, 0.16)), c.seed,
                                          var(k, "sc")), box=0.22)
            P.sign(c, x0 - 0.1, 2.2, x1 + 0.1, 2.65, P.pick(P.SIGNS, c.seed, var(k, "sign")), sk)
            for i in range(2):          # posters stuck beside the shop
                px = x + 0.05 + 0.2 * i
                c.rect(px, 1.1 + 0.3 * i, px + 0.3, 1.55 + 0.3 * i, color=P.pick(P.CLOTHES, sk, i), height=0.005)
        elif k == 1:            # the house door, barred
            col = P.pick(K.DOOR_COLOURS, c.seed, var(k, "door"))
            K.steel_door(c, x + 0.6, 0.05, x + 1.55, 2.1, col, sk, style="light")
            P.grille(c, x + 0.55, 0.05, x + 1.6, 2.15, "plain", 0.12, 0.018, height=0.1)
            K.small_window(c, x + 2.2, 1.0, x + 3.4, 2.05, sk + 1, "plain")
        else:
            K.small_window(c, x + 1.3, 1.0, x + 2.7, 2.1, sk, P.pick(("lattice", "diamond", "plain"), c.seed,
                                                                      var(k, "reja")))
            if var(k, "meter") < 0.7:
                K.gas_meter(c, x + 3.2, 0.8, sk)
    _west_weather(c, s, tags=4)


@band
def hw_addition(c: Canvas, b, var):
    s = _seed(c, "add")
    K.wall(c, s, grime=0.0)
    mat = var(0, "mat")
    if mat < 0.45:              # fibre-cement or painted weatherboards, tinted by the building's colour
        K.siding(c, 0, 0.2, c.w_m, 2.55, P.scale(P.WALL, 0.97), s + 1, board=0.20)
    elif mat < 0.75:            # natural or stained timber boarding (its own colour)
        K.siding(c, 0, 0.2, c.w_m, 2.55, P.pick((P.WOOD_MID, (0.55, 0.40, 0.26), (0.40, 0.30, 0.22)), c.seed,
                                                  var(0, "wood")), s + 1, board=0.16)
    else:                       # vertical board-and-batten
        K.siding(c, 0, 0.2, c.w_m, 2.55, P.scale(P.WALL, 0.95), s + 1, board=0.25, horizontal=False,
                 overlap=False)
    P.concrete(c, 0, 0, c.w_m, 0.2, s + 2, color=(0.74, 0.73, 0.70), board=0.2, ties=None, height=0.03)
    c.rect(0, 2.55, c.w_m, 2.8, color=P.scale(P.WALL, 0.96), height=0.05)        # fascia board under the eave
    P.shade_band(c, 0, c.w_m, 2.55, 0.35, 0.35)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "addw", k)
        cx = x + w / 2 + (var(k, "off") - 0.5) * 0.8
        ww = 1.0 + 0.4 * var(k, "ww")
        K.small_window(c, cx - ww / 2, 0.95, cx + ww / 2, 1.95, sk, "plain" if var(k, "rj") < 0.4 else None,
                       frame=P.pick((P.ALU, P.ALU, (0.92, 0.92, 0.9)), c.seed, var(k, "fr")))
        if var(k, "ac") < 0.3:
            K.ac_unit(c, cx + ww / 2 + 0.15, 0.6, sk)
    K.cables(c, s + 6, n=2, zlo=1.9, zhi=2.5, sag=0.25)


@band
def hw_block(c: Canvas, b, var):
    s = _seed(c, "blk")
    P.plaster(c, s)
    P.block_plinth(c, 0, 0.2, c.w_m, 2.45, s + 1, bw=0.40, bh=0.20, color=(0.80, 0.79, 0.76))
    P.concrete(c, 0, 0, c.w_m, 0.2, s + 2, color=(0.76, 0.75, 0.72), board=0.2, ties=None, height=0.03)
    P.concrete(c, 0, 2.45, c.w_m, 2.8, s + 3, color=(0.76, 0.75, 0.72), board=0.35, ties=None, height=0.03)
    P.streaks(c, 0, c.w_m, 2.45, 1.2, 0.12, s + 4)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "blkw", k)
        cx = x + w / 2
        P.concrete(c, x - 0.1, 0.2, x + 0.1, 2.45, sk, color=(0.76, 0.75, 0.72), board=0.35, ties=None, height=0.02)
        if var(k, "bal") < 0.3:          # a door onto a small balcony
            P.slider(c, cx - 0.7, 0.2, cx + 0.7, 2.1, sk, P.ALU, panes=2)
            c.rect(cx - 1.0, 0.0, cx + 1.0, 0.2, color=(0.78, 0.77, 0.74), height=0.3)
            P.railing(c, cx - 1.0, cx + 1.0, 0.2, 1.1, 0.11, 0.018, 0.035, height=0.3,
                      color=P.pick((P.IRON, K.STEEL_GREEN, (0.85, 0.85, 0.82)), c.seed, var(k, "rc")))
        else:
            K.small_window(c, cx - 0.6, 1.0, cx + 0.6, 2.0, sk, P.pick(("plain", "lattice", "diamond"), c.seed,
                                                                         var(k, "reja")))
        if var(k, "ac") < 0.25:
            K.ac_unit(c, cx + 0.8, 0.5, sk)


@band
def hw_side(c: Canvas, b, var):
    s = _seed(c, "side")
    K.wall(c, s, mottle=0.06, streak=0.07, grime=0.18)
    K.flaking(c, 0, c.w_m, 0, 2.8, s + 1, amount=0.25)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "hs", k)
        if var(k, "brick") < 0.45:       # render fallen off: the brick under it
            bx = x + 0.3 + 2.0 * var(k, "bx")
            bz = 0.2 + 1.2 * var(k, "bz")
            P.brickwork(c, bx, bz, bx + 0.8 + 0.8 * var(k, "bw"), bz + 0.5 + 0.6 * var(k, "bh"), sk,
                        height=-0.01)
        if var(k, "win") < 0.55:
            wx = x + 0.8 + 1.8 * var(k, "wx")
            K.small_window(c, wx, 1.6, wx + 0.6, 2.15, sk, "plain" if var(k, "rj") < 0.6 else None, panes=1)
        if var(k, "pipe") < 0.35:
            P.downpipe(c, x + 0.2, 0, 2.8, 0.08, (0.72, 0.72, 0.70))
        if var(k, "heater") < 0.2:     # a gas water heater's flue and box
            c.rect(x + 2.6, 1.2, x + 3.1, 1.9, color=(0.90, 0.90, 0.88), height=0.2)
            c.rect(x + 2.8, 1.9, x + 2.9, 2.8, color=(0.62, 0.62, 0.60), height=0.15)
    P.shade_band(c, 0, c.w_m, 2.8, 0.4, 0.35)
    K.graffiti(c, 0, c.w_m, 0.2, 1.7, s + 5, n=3)


# --- old Providencia ---------------------------------------------------------------------------------------------
def _prov_ground(c: Canvas, var, dado=True):
    s = _seed(c, "pg")
    K.wall(c, s, mottle=0.035, streak=0.04, grime=0.08)
    if dado:
        K.dado(c, 0, c.w_m, 0.45 + 0.2 * var(0, "dh"), s + 1, k=0.72)
    return s


@band(period=3)
def hp_ground_revival(c: Canvas, b, var):
    s = _prov_ground(c, var)
    P.string_course(c, 2.62, 0.14, 0.05)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "hr", k)
        cx = x + w / 2
        if k == 0:              # round-arched window with a wrought grille
            x0, x1, zs = cx - 0.6, cx + 0.6, 1.95
            c.shape(lambda X, Z: sd_arch(X, Z, x0 - 0.12, x1 + 0.12, 0.85, zs) , x0 - 0.15, 0.8, x1 + 0.15, 2.6,
                    color=P.scale(P.WALL, 1.0), height=0.04)
            c.shape(lambda X, Z: sd_arch(X, Z, x0, x1, 0.9, zs), x0, 0.9, x1, 2.6, mul=0.8, height=-0.18)
            gl = P._glass_color(c, x0, 0.9, x1, 2.55, sk)
            c.shape(lambda X, Z: sd_arch(X, Z, x0 + 0.06, x1 - 0.06, 0.95, zs), x0, 0.9, x1, 2.55, color=gl,
                    height=-0.2, rough=0.08)
            P.bars(c, x0 + 0.06, 0.95, x1 - 0.06, zs, 1, 2, 0.03, P.WOOD_DARK, -0.17)
            P.grille(c, x0 - 0.02, 0.88, x1 + 0.02, zs, "colonial", 0.12, 0.016, height=0.06)
            c.shape(lambda X, Z: np.maximum(np.abs(sd_circle(X, Z, cx, zs, 0.6)) - 0.01, zs - Z), x0, zs, x1, 2.6,
                    color=P.IRON, height=0.06)
            P.sill_ledge(c, x0 - 0.1, x1 + 0.1, 0.9, proj=0.06, seed=sk)
        elif k == 1:            # arched timber door with a lamp and a step
            x0, x1 = cx - 0.55, cx + 0.55
            c.shape(lambda X, Z: sd_arch(X, Z, x0 - 0.14, x1 + 0.14, 0.0, 1.95), x0 - 0.16, 0, x1 + 0.16, 2.55,
                    color=P.scale(P.WALL, 1.0), height=0.04)
            c.shape(lambda X, Z: sd_arch(X, Z, x0, x1, 0.0, 1.95), x0, 0, x1, 2.55, mul=0.75, height=-0.2)
            col = P.pick((P.WOOD_DARK, P.WOOD_MID, P.WOOD_GREEN, P.WOOD_RED), c.seed, var(k, "wood"))
            colf = P.wood(c, col, sk)
            c.shape(lambda X, Z: sd_arch(X, Z, x0 + 0.06, x1 - 0.06, 0.0, 1.95), x0, 0, x1, 2.5, color=colf,
                    height=-0.16, rough=0.6)
            P.panel(c, x0 + 0.15, 0.2, cx - 0.04, 1.0, colf, h=-0.16)
            P.panel(c, cx + 0.04, 0.2, x1 - 0.15, 1.0, colf, h=-0.16)
            P.panel(c, x0 + 0.15, 1.1, cx - 0.04, 1.9, colf, h=-0.16)
            P.panel(c, cx + 0.04, 1.1, x1 - 0.15, 1.9, colf, h=-0.16)
            c.rect(cx - 0.01, 0, cx + 0.01, 2.3, mul=0.4)
            c.rect(x0 - 0.25, 0, x1 + 0.25, 0.12, color=(0.55, 0.40, 0.32), height=0.1)       # tiled step
            P.light_fitting(c, x1 + 0.4, 1.95, sk)
        else:                   # rectangular window with a surround and a grille
            x0, x1 = cx - 0.6, cx + 0.6
            P.surround(c, x0, 0.85, x1, 2.25, t=0.12, proj=0.04)
            P.window(c, x0, 0.85, x1, 2.25, sk, depth=0.18, frame_col=P.pick((P.WOOD_DARK, (0.92, 0.92, 0.9)),
                                                                              c.seed, var(k, "fr")), nx=1, nz=1)
            P.grille(c, x0 - 0.02, 0.85, x1 + 0.02, 2.25, P.pick(("colonial", "plain"), c.seed, var(k, "g")),
                     0.12, 0.016, height=0.07)
            if var(k, "ac") < 0.3:
                K.ac_unit(c, x + w - 0.85, 2.0, sk)


@band(period=3)
def hp_ground_streamline(c: Canvas, b, var):
    s = _prov_ground(c, var, dado=var(0, "has dado") < 0.5)
    for z in (2.2, 2.38, 2.56):          # the streamline grooves
        c.rect(0, z, c.w_m, z + 0.04, mul=0.78, height=-0.02)
        c.rect(0, z + 0.04, c.w_m, z + 0.052, mul=1.04)
    c.rect(0, 2.68, c.w_m, 2.8, color=P.scale(P.WALL, 0.98), height=0.12)    # slab edge of the floor above
    P.shade_band(c, 0, c.w_m, 2.68, 0.3, 0.35)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "hs", k)
        cx = x + w / 2
        if k == 0:              # long steel window
            x0, x1 = x + 0.35, x + w - 0.25
            P.window(c, x0, 0.95, x1, 2.0, sk, depth=0.16, frame_col=P.pick((P.IRON, (0.9, 0.9, 0.88), P.WOOD_DARK),
                                                                            c.seed, var(k, "fr")), nx=4, nz=1,
                     ft=0.035, bar_t=0.025)
            c.rect(x0 - 0.1, 0.9, x1 + 0.1, 0.95, color=P.scale(P.WALL, 0.95), height=0.07)
        elif k == 1:            # porthole and a glazed door under a thin canopy
            c.shape(lambda X, Z: sd_circle(X, Z, x + 0.9, 1.6, 0.36), x + 0.5, 1.2, x + 1.3, 2.0,
                    color=P.scale(P.WALL, 1.0), height=0.04)
            c.shape(lambda X, Z: sd_circle(X, Z, x + 0.9, 1.6, 0.3), x + 0.55, 1.25, x + 1.25, 1.95, mul=0.7,
                    height=-0.12)
            gl = P._glass_color(c, x + 0.6, 1.3, x + 1.2, 1.9, sk)
            c.shape(lambda X, Z: sd_circle(X, Z, x + 0.9, 1.6, 0.27), x + 0.6, 1.3, x + 1.2, 1.9, color=gl,
                    height=-0.15, rough=0.08)
            c.shape(lambda X, Z: np.abs(sd_circle(X, Z, x + 0.9, 1.6, 0.29)) - 0.02, x + 0.55, 1.25, x + 1.25,
                    1.95, color=P.IRON, height=-0.05)
            dx0, dx1 = x + 1.8, x + 2.8
            P.reveal(c, dx0, 0.1, dx1, 2.15, 0.18, 0.05)
            P.glass(c, dx0 + 0.1, 0.2, dx1 - 0.1, 2.05, sk, depth=-0.2, interior="dark", refl=0.7)
            P.bars(c, dx0 + 0.1, 0.2, dx1 - 0.1, 2.05, 0, 5, 0.03, P.IRON, -0.15)
            P.frame(c, dx0 + 0.06, 0.12, dx1 - 0.06, 2.1, 0.05, P.IRON, -0.14)
            c.rect(dx0 - 0.3, 2.2, dx1 + 0.4, 2.3, color=P.scale(P.WALL, 0.97), height=0.4)   # canopy slab
            P.shade_band(c, dx0 - 0.3, dx1 + 0.4, 2.2, 0.5, 0.4)
            c.rect(dx0 - 0.2, 0, dx1 + 0.2, 0.12, color=(0.62, 0.60, 0.56), height=0.08)
        else:                   # garage door
            gx0, gx1 = x + 0.6, x + w - 0.6
            P.reveal(c, gx0, 0, gx1, 2.15, 0.15, 0.05)
            if var(k, "gd") < 0.5:
                K.slats(c, gx0 + 0.05, 0.02, gx1 - 0.03, 2.1, P.pick((P.WOOD_MID, P.WOOD_DARK, (0.55, 0.40, 0.26)),
                                                                    c.seed, var(k, "wc")), sk, slat=0.1, gap=0.008,
                        horizontal=False, height=-0.1)
            else:
                P.metal_gate(c, gx0 + 0.05, 0.02, gx1 - 0.03, 2.1, P.pick(K.GATE_COLOURS, c.seed, var(k, "gc")), sk,
                             rib=0.14, height=-0.1)


@band(period=3)
def hp_ground_office(c: Canvas, b, var):
    s = _seed(c, "po")
    K.wall(c, s, mottle=0.035, streak=0.04, grime=0.08)
    K.dado(c, 0, c.w_m, 0.55, s + 1, color=P.pick(((0.12, 0.12, 0.13), (0.38, 0.12, 0.10), (0.20, 0.22, 0.30),
                                                   (0.55, 0.52, 0.48)), c.seed, var(0, "dado")))
    P.string_course(c, 2.68, 0.12, 0.04)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "pof", k)
        cx = x + w / 2
        if k == 0:              # a shop window cut into the house, a sign panel over it
            x0, x1 = x + 0.25, x + w - 0.15
            c.rect(x0 - 0.06, 0.35, x1 + 0.06, 2.12, color=(0.25, 0.25, 0.26), height=0.02)
            P.shopfront(c, x0, 0.4, x1, 2.1, sk, frame_col=P.pick((P.ALU, (0.15, 0.15, 0.16)), c.seed,
                                                                   var(k, "fc")), door=False, mullions=1, lit=0.5)
            P.sign(c, x0, 2.2, x1, 2.62, P.pick(P.SIGNS, c.seed, var(k, "sign")), sk)
        elif k == 1:            # glass door, a brass plate, steps
            dx0, dx1 = cx - 0.6, cx + 0.5
            P.reveal(c, dx0, 0.15, dx1, 2.3, 0.2, 0.05)
            P.glass(c, dx0 + 0.08, 0.2, dx1 - 0.08, 2.2, sk, depth=-0.22, interior="dark", refl=0.6)
            P.frame(c, dx0 + 0.05, 0.17, dx1 - 0.05, 2.25, 0.06, P.pick((P.ALU, P.IRON), c.seed, var(k, "df")),
                    -0.18)
            c.rect(dx0 - 0.3, 0, dx1 + 0.3, 0.15, color=(0.60, 0.58, 0.54), height=0.12)
            c.rect(dx1 + 0.25, 1.3, dx1 + 0.6, 1.55, color=(0.70, 0.60, 0.35), height=0.03, rough=0.3)
            if var(k, "lamp") < 0.6:
                P.light_fitting(c, dx0 - 0.35, 1.9, sk)
        else:                   # one of the house's own windows, barred
            P.surround(c, cx - 0.6, 0.9, cx + 0.6, 2.25, t=0.1, proj=0.04)
            P.window(c, cx - 0.6, 0.9, cx + 0.6, 2.25, sk, depth=0.18, frame_col=(0.9, 0.9, 0.88), nx=1, nz=1)
            P.grille(c, cx - 0.62, 0.9, cx + 0.62, 2.25, "plain", 0.12, 0.018, height=0.07)
            if var(k, "ac") < 0.4:
                K.ac_unit(c, cx + 0.75, 1.9, sk)


@band
def hp_upper_a(c: Canvas, b, var):
    s = _seed(c, "pua")
    K.wall(c, s, mottle=0.035, streak=0.05, grime=0.0)
    K.tile_eave(c, 2.52, seed=s + 3)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "pu", k)
        cx = x + w / 2
        bal = var(k, "bal") < 0.35
        z0 = 0.1 if bal else 0.75
        x0, x1 = cx - 0.55, cx + 0.55
        P.surround(c, x0, z0, x1, 2.2, t=0.12, proj=0.04)
        P.window(c, x0, z0, x1, 2.2, sk, depth=0.18, frame_col=P.pick((P.WOOD_DARK, (0.92, 0.92, 0.9), P.WOOD_MID),
                                                                      c.seed, var(k, "fr")), nx=1, nz=1 if bal else 2,
                 sill=not bal)
        look = var(k, "look")
        if look < 0.4:          # exterior roller blind part down
            down = 0.2 + 0.7 * var(k, "down")
            P.roller_shutter(c, x0 + 0.03, 2.2 - (2.2 - z0) * down, x1 - 0.03, 2.38, down=1.0,
                             color=P.pick(((0.90, 0.89, 0.85), (0.55, 0.42, 0.30)), c.seed, var(k, "bc")), seed=sk,
                             slat=0.045, box=0.18, depth=0.02)
        elif look < 0.75:       # louvred shutters folded open
            col = P.pick((P.WOOD_GREEN, P.WOOD_DARK, (0.85, 0.85, 0.82), P.WOOD_MID), c.seed, var(k, "sh"))
            P.louvred(c, x0 - 0.62, z0 + 0.05, x0 - 0.12, 2.15, col, sk, height=0.05)
            P.louvred(c, x1 + 0.12, z0 + 0.05, x1 + 0.62, 2.15, col, sk + 1, height=0.05)
        if bal:
            c.rect(x0 - 0.35, 0.0, x1 + 0.35, 0.14, color=P.scale(P.WALL, 0.95), height=0.35)
            P.railing(c, x0 - 0.3, x1 + 0.3, 0.14, 1.0, 0.11, 0.016, 0.035, height=0.36,
                      style=P.pick(("bulge", "scroll", "plain"), c.seed, var(k, "rs")))
        if var(k, "ac") < 0.3:
            K.ac_unit(c, x + 0.1, 1.4, sk)


@band
def hp_upper_b(c: Canvas, b, var):
    s = _seed(c, "pub")
    K.wall(c, s, mottle=0.035, streak=0.05, grime=0.0)
    P.string_course(c, 0.62, 0.12, 0.04)
    P.shade_band(c, 0, c.w_m, 2.8, 0.4, 0.35)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "pb", k)
        cx = x + w / 2
        small = var(k, "small") < 0.25
        x0, x1 = (cx - 0.35, cx + 0.35) if small else (cx - 0.55, cx + 0.55)
        z0 = 1.3 if small else 0.75
        P.window(c, x0, z0, x1, 2.25, sk, depth=0.16, frame_col=(0.93, 0.93, 0.91), nx=1, nz=1 if small else 3,
                 bar_t=0.03)
        P.hood(c, x0 - 0.12, x1 + 0.12, 2.27, 0.12, 0.08)
        if not small and var(k, "sh") < 0.7:
            col = P.pick((P.WOOD_GREEN, (0.22, 0.24, 0.27), P.WOOD_DARK, (0.85, 0.85, 0.82)), c.seed, var(0, "shc"))
            P.louvred(c, x0 - 0.58, z0, x0 - 0.06, 2.25, col, sk, height=0.05)
            P.louvred(c, x1 + 0.06, z0, x1 + 0.58, 2.25, col, sk + 1, height=0.05)
        if var(k, "ac") < 0.2:
            K.ac_unit(c, x + w - 0.85, 1.0, sk)


@band
def hx_side(c: Canvas, b, var):
    s = _seed(c, "hx")
    K.wall(c, s, mottle=0.04, streak=0.06, grime=0.12)
    P.shade_band(c, 0, c.w_m, 2.8, 0.4, 0.3)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "hxw", k)
        if var(k, "win") < 0.7:
            wx = x + 1.0 + 1.6 * var(k, "wx")
            P.surround(c, wx, 1.4, wx + 0.7, 2.2, t=0.08, proj=0.03)
            P.window(c, wx, 1.4, wx + 0.7, 2.2, sk, depth=0.14, frame_col=(0.92, 0.92, 0.9), nx=0, nz=0)
        if var(k, "pipe") < 0.3:
            P.downpipe(c, x + 0.25, 0, 2.8, 0.08)
        if var(k, "ac") < 0.25:
            K.ac_unit(c, x + 0.6, 0.4, sk)


# --- Las Condes ---------------------------------------------------------------------------------------------------
@band(period=3)
def hl_ground_corridor(c: Canvas, b, var):
    s = _seed(c, "lc")
    K.wall(c, s, mottle=0.035, streak=0.04, grime=0.05)
    # the corridor: the wall behind sits in shade under the eave, a tiled floor edge, posts on a beam
    c.rect(0, 0.3, c.w_m, 2.35, mul=0.72, height=-1.2)
    c.rect(0, 0, c.w_m, 0.3, color=K.TERRACOTTA, height=0.0)
    c.rect(0, 0.27, c.w_m, 0.3, mul=0.6)
    P.brickwork(c, 0, 0, c.w_m, 0.27, s + 1, color=(0.56, 0.30, 0.22))
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "lcb", k)
        cx = x + w / 2
        if k == 0:
            P.panelled_door(c, cx - 0.95, 0.3, cx - 0.05, 2.25, sk, P.pick((P.WOOD_MID, P.WOOD_DARK), c.seed,
                                                                           var(k, "dw")), leaves=1, depth=0.1)
            P.window(c, cx + 0.4, 1.0, cx + 1.3, 2.15, sk, depth=0.1, frame_col=P.WOOD_MID, nx=1, nz=1)
        elif k == 1:
            P.window(c, cx - 1.1, 0.9, cx + 1.1, 2.15, sk, depth=0.1, frame_col=P.WOOD_MID, nx=3, nz=1)
        else:
            P.window(c, cx - 0.7, 0.9, cx + 0.7, 2.15, sk, depth=0.1, frame_col=P.WOOD_MID, nx=1, nz=1)
            for i in range(2):          # pot plants on the corridor floor
                px = x + 0.6 + 2.2 * i
                c.rect(px, 0.3, px + 0.35, 0.6, color=(0.55, 0.30, 0.20), height=0.2)
                P.foliage(c, px - 0.15, 0.55, px + 0.5, 1.2, sk + i, 0.75, height=0.25)
    P.shade_band(c, 0, c.w_m, 2.35, 0.9, 0.35)
    c.rect(0, 2.35, c.w_m, 2.8, color=P.wood(c, P.WOOD_MID, s + 2, vertical=False), height=0.5)   # beam / fascia
    c.rect(0, 2.35, c.w_m, 2.39, mul=0.5)
    for k, x, w in bays(c, b.bays):
        for px in (x + 0.12, x + w / 2):
            c.rect(px - 0.08, 0.3, px + 0.08, 2.35, color=P.wood(c, P.WOOD_MID, s + 3 + k), height=0.45)
            c.rect(px + 0.04, 0.3, px + 0.08, 2.35, mul=0.75)
            c.rect(px - 0.11, 0.27, px + 0.11, 0.4, color=(0.70, 0.69, 0.66), height=0.47)


@band(period=3)
def hl_ground_modern(c: Canvas, b, var):
    s = _seed(c, "lm")
    K.wall(c, s, mottle=0.03, streak=0.035, grime=0.05)
    brick = P.pick(((0.58, 0.30, 0.21), (0.66, 0.38, 0.26), (0.50, 0.28, 0.22)), c.seed, var(0, "brick"))
    P.shade_band(c, 0, c.w_m, 2.8, 0.35, 0.3)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "lmb", k)
        cx = x + w / 2
        if k == 0:              # brick panel with the entrance and a glazed side light
            P.brickwork(c, x, 0, x + w - 0.1, 2.8, sk, color=brick, height=0.02)
            P.panelled_door(c, cx - 0.75, 0.05, cx + 0.2, 2.2, sk, P.pick((P.WOOD_MID, P.WOOD_DARK), c.seed,
                                                                          var(k, "dw")), leaves=1, depth=0.15,
                            rows=(0.33, 0.34, 0.33))
            P.glass(c, cx + 0.3, 0.1, cx + 0.75, 2.15, sk, depth=-0.15, interior="net")
            P.frame(c, cx + 0.27, 0.07, cx + 0.78, 2.2, 0.05, P.WOOD_MID, -0.1)
            c.rect(cx - 1.0, 0, cx + 1.0, 0.1, color=(0.62, 0.60, 0.55), height=0.08)
            P.light_fitting(c, cx - 1.0, 1.9, sk)
        elif k == 1:            # wide window in render
            P.window(c, x + 0.4, 0.75, x + w - 0.4, 2.2, sk, depth=0.14,
                     frame_col=P.pick((P.WOOD_MID, (0.93, 0.93, 0.91), P.ALU_BRONZE), c.seed, var(k, "fr")), nx=2,
                     nz=0)
            c.rect(x + 0.3, 0.68, x + w - 0.3, 0.75, color=P.scale(P.WALL, 0.92), height=0.06)
        else:                   # garage door with brick piers
            P.brickwork(c, x, 0, x + 0.4, 2.8, sk, color=brick, height=0.04)
            P.brickwork(c, x + w - 0.4, 0, x + w, 2.8, sk + 1, color=brick, height=0.04)
            gx0, gx1 = x + 0.45, x + w - 0.45
            P.reveal(c, gx0, 0, gx1, 2.25, 0.12, 0.04)
            if var(k, "gd") < 0.55:
                K.slats(c, gx0 + 0.04, 0.02, gx1 - 0.03, 2.2, P.pick((P.WOOD_MID, (0.55, 0.40, 0.26)), c.seed,
                                                                    var(k, "wc")), sk, slat=0.12, gap=0.01,
                        horizontal=var(k, "hz") < 0.5, height=-0.08)
            else:               # white sectional door
                c.rect(gx0 + 0.04, 0.02, gx1 - 0.03, 2.2, color=(0.88, 0.88, 0.86), height=-0.08, rough=0.4)
                for z in np.arange(0.52, 2.2, 0.5):
                    c.rect(gx0 + 0.04, z, gx1 - 0.03, z + 0.02, mul=0.7)


@band
def hl_upper_a(c: Canvas, b, var):
    s = _seed(c, "lu")
    K.wall(c, s, mottle=0.03, streak=0.04, grime=0.0)
    brick = P.pick(((0.58, 0.30, 0.21), (0.66, 0.38, 0.26)), c.seed, var(0, "brick"))
    spandrel = var(0, "sp") < 0.5
    P.shade_band(c, 0, c.w_m, 2.8, 0.5, 0.4)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "lub", k)
        cx = x + w / 2
        fr = P.pick((P.WOOD_MID, (0.93, 0.93, 0.91), P.WOOD_DARK), c.seed, var(0, "fr"))
        if spandrel:
            P.brickwork(c, x + 0.3, 0.1, x + w - 0.3, 0.85, sk, color=brick, height=0.02)
        if var(k, "bal") < 0.3:       # a timber balcony in front of a glazed door
            P.window(c, cx - 0.8, 0.12, cx + 0.8, 2.2, sk, depth=0.14, frame_col=fr, nx=1, nz=0, sill=False)
            c.rect(cx - 1.2, 0.0, cx + 1.2, 0.14, color=P.wood(c, P.WOOD_MID, sk, vertical=False), height=0.4)
            K.slats(c, cx - 1.2, 0.14, cx + 1.2, 1.0, P.WOOD_MID, sk + 1, slat=0.06, gap=0.05, horizontal=False,
                    height=0.4)
            c.rect(cx - 1.2, 0.95, cx + 1.2, 1.05, color=P.wood(c, P.WOOD_MID, sk + 2, vertical=False), height=0.42)
        else:
            ww = 1.5 + 0.5 * var(k, "ww")
            P.window(c, cx - ww / 2, 0.85, cx + ww / 2, 2.15, sk, depth=0.14, frame_col=fr, nx=1, nz=0)
