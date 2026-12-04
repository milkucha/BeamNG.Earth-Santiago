"""The four facade sheets as they were drawn before the photo-referenced passes of 2026-11-27 (layout v1), for the
BNE_URBIQ_TEX=v1 A/B setup (urbiq/switches.py, docs/TEST_DRIVE.md "A/B setups").

The band functions are urbiq/textures/bands.py of 62f2b1f (the last version before cd8f9ec "Tune the neoclassic and
midrise bands to street photos"), unchanged but for this header: each registers as v1_<its old name>, a band of a
sheet bne_urbiq_scl_v1_facade_* (packs/scl/sheets/). urbiq/textures/sheets.py seeds a v1_ band with its old material and band
names (sheets.seed_names), so these sheets come out texel for texel as they were then (prims, canvas and noise have not
changed since). Do not edit the drawings: they are the "before" of the A/B comparison.

Every band is `bays` equal bays (bay k from k * w / bays): the layout is the same in each, only details vary by a
hash of the bay (a shutter closed, a sign's colour). `var(k, *keys)` is that hash in [0, 1); the tests call the
functions with a var that ignores k to check the layout repeats.
Heights in m: z = 0 is the storey's floor line, z = h_m the next one's."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import _base
from urbiq.textures.canvas import Canvas, sd_arch

PREFIX = "v1_"
# bays after which the layout repeats (1 if not listed): some bands alternate door / window or have one special bay
_PERIOD = {"colonial_door": 2, "rowhouse_ground": 2, "social_block": 2, "galpon": 2, "house_door": 3, "lobby": 3,
           "perimeter_wall": 3}


def band(fn):
    """Register fn as band v1_<its name> (with its old period); fn itself keeps its name for the calls between bands."""
    def draw(c, b, var):
        return fn(c, b, var)
    draw.__name__ = draw.__qualname__ = PREFIX + fn.__name__
    draw.__doc__ = fn.__doc__
    _base.band(period=_PERIOD.get(fn.__name__, 1))(draw)
    return fn


def bays(c: Canvas, n: int):
    w = c.w_m / n
    return [(k, k * w, w) for k in range(n)]


def _seed(c, *keys):
    return noise.seed_of(c.seed, *keys)


# ================================================================================================================
# bne_urbiq_scl_facade_old: colonial, neoclassical, 1900s row houses
# ================================================================================================================
def _colonial_wall(c: Canvas):
    P.plaster(c, _seed(c, "wall"), mottle=0.04, streak=0.05, grime_bottom=0.10, relief=0.002)
    # zocalo: the darker painted plinth, 0.8 m, with a chamfered top
    P.flat(c, 0, 0, c.w_m, 0.8, P.scale(P.WALL, 0.66), _seed(c, "zoc"), var=0.06, height=0.03, rough=0.85)
    c.rect(0, 0.8, c.w_m, 0.83, mul=1.08, height=0.02)
    c.rect(0, 0, c.w_m, 0.25, mul=lambda X, Z: 0.82 + 0.18 * np.clip(Z / 0.25, 0, 1))      # splash
    # cornice under the eave and the eave's shadow
    z = P.moulding(c, 4.06, [(0.05, 0.0, 0.03, 0.7, 0.9), (0.08, 0.03, 0.10, 0.75, 1.0),
                             (0.10, 0.10, 0.12, 0.98, 0.98), (0.05, 0.12, 0.14, 1.05, 1.0),
                             (0.04, 0.14, 0.14, 0.9, 0.9)])
    P.shade_band(c, 0, c.w_m, c.h_m, 0.45, 0.35)


def _colonial_window(c: Canvas, x, w, var, k):
    cx = x + w / 2
    ww, z0, z1 = 1.15, 0.95, 3.25
    x0, x1 = cx - ww / 2, cx + ww / 2
    s = _seed(c, "cw", k)
    # flat plaster band round the opening
    P.frame(c, x0 - 0.14, z0 - 0.06, x1 + 0.14, z1 + 0.14, 0.14, P.scale(P.WALL, 1.0), 0.02, sides="lrt")
    P.reveal(c, x0, z0, x1, z1, 0.40, jamb=0.10)
    state = var(k, "shutters")
    wood = P.pick((P.WOOD_GREEN, P.WOOD_DARK, P.WOOD_MID, P.WOOD_RED), c.seed, var(k, "wood"))
    fx0, fx1, fz0, fz1 = x0 + 0.10, x1 - 0.06, z0 + 0.04, z1 - 0.07
    if state < 0.35:            # shutters closed: two panelled leaves
        P.panelled_door(c, fx0 - 0.07, fz0, fx1 + 0.04, fz1 + 0.05, s, wood, leaves=2, rows=(0.22, 0.5, 0.28),
                        depth=0.36, stile=0.09)
    else:                        # casement with small panes; shutters folded back or one leaf shut
        P.glass(c, fx0, fz0, fx1, fz1, s, depth=-0.38)
        P.frame(c, fx0, fz0, fx1, fz1, 0.06, P.scale(P.WALL, 0.92), -0.33)
        P.bars(c, fx0 + 0.06, fz0 + 0.06, fx1 - 0.06, fz1 - 0.06, 1, 3, 0.035, P.scale(P.WALL, 0.92), -0.33)
        if state > 0.75:
            P.louvred(c, fx0, fz0, (fx0 + fx1) / 2, fz1, wood, s, height=-0.33)
    P.grille(c, x0 - 0.06, z0 - 0.04, x1 + 0.06, z1 + 0.02, "colonial", 0.115, 0.02, height=0.07, seed=s)
    P.sill_ledge(c, x0 - 0.10, x1 + 0.10, z0, proj=0.05, seed=s)


def _colonial_door(c: Canvas, x, w, var, k):
    cx = x + w / 2
    dw, zs = 1.6, 3.0
    x0, x1 = cx - dw / 2, cx + dw / 2
    s = _seed(c, "cd", k)
    ztop = zs + dw / 2
    # the plinth stops at the door: a stone threshold
    c.rect(x0 - 0.16, 0, x1 + 0.16, 0.83, color=P.scale(P.WALL, 0.95), height=0.02)
    c.shape(lambda X, Z: sd_arch(X, Z, x0 - 0.16, x1 + 0.16, 0, zs) - 0.0, x0 - 0.2, 0, x1 + 0.2, ztop + 0.2,
            color=P.scale(P.WALL, 1.0), height=0.03)
    c.shape(lambda X, Z: np.abs(sd_arch(X, Z, x0 - 0.16, x1 + 0.16, 0, zs)) - 0.012, x0 - 0.2, 0.05, x1 + 0.2,
            ztop + 0.2, mul=0.8)
    c.shape(lambda X, Z: sd_arch(X, Z, x0, x1, 0, zs), x0, 0, x1, ztop, mul=0.78, height=-0.42)
    wood = P.pick((P.WOOD_DARK, P.WOOD_GREEN, P.WOOD_MID, P.WOOD_RED), c.seed, var(k, "door"))
    P.panelled_door(c, x0, 0.12, x1, zs, s, wood, leaves=2, rows=(0.28, 0.44, 0.28), depth=0.40, stile=0.12)
    c.rect(x0, zs - 0.12, x1, zs, color=P.wood(c, P.scale(wood, 0.9), s), height=-0.36)       # transom rail
    P.fanlight(c, x0, x1, zs, s, arched=True, frame_col=wood, depth=0.40)
    P.keystone(c, cx, ztop + 0.16, 0.26, 0.36, 0.06)
    c.rect(x0 - 0.05, 0, x1 + 0.05, 0.12, color=P.STONE_LIGHT, height=0.04, rough=0.7)     # step
    if var(k, "lamp") > 0.5:
        P.light_fitting(c, x1 + 0.45, 2.6, s)


@band
def colonial_window(c: Canvas, b, var):
    _colonial_wall(c)
    for k, x, w in bays(c, b.bays):
        _colonial_window(c, x, w, var, k)


@band
def colonial_door(c: Canvas, b, var):
    _colonial_wall(c)
    for k, x, w in bays(c, b.bays):
        if k % 2:
            _colonial_door(c, x, w, var, k)
        else:
            _colonial_window(c, x, w, var, k)


@band
def neo_ground(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.03, grime_bottom=0.14)
    P.rustication(c, 0, 0.6, c.w_m, 4.12, course=0.42, groove=0.04, depth=0.035)
    # stone plinth
    P.stone_panels(c, 0, 0, c.w_m, 0.6, P.STONE_LIGHT, _seed(c, "plinth"), pw=1.0, ph=0.6, polished=False,
                   height=0.05)
    c.rect(0, 0.6, c.w_m, 0.64, mul=1.06, height=0.06)
    P.string_course(c, 4.12, 0.22, 0.08)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        ow, zs = 2.3, 2.6
        x0, x1 = cx - ow / 2, cx + ow / 2
        r = ow / 2
        s = _seed(c, "ng", k)
        # arch: plain stucco band round it, radiating joints, keystone
        c.shape(lambda X, Z: sd_arch(X, Z, x0 - 0.42, x1 + 0.42, 0.6, zs), x0 - 0.5, 0.6, x1 + 0.5,
                zs + r + 0.5, color=P.scale(P.WALL, 1.0), height=0.02)
        P.voussoirs(c, cx, zs, r, r + 0.42, n=11)
        c.shape(lambda X, Z: sd_arch(X, Z, x0, x1, 0, zs), x0, 0, x1, zs + r, mul=0.8, height=-0.35)
        kind = var(k, "kind")
        if kind < 0.45:          # timber double door with a glazed fanlight
            wood = P.pick((P.WOOD_DARK, P.WOOD_MID, P.WOOD_GREEN), c.seed, var(k, "wood"))
            P.panelled_door(c, x0 + 0.05, 0, x1 - 0.05, zs, s, wood, 2, (0.25, 0.45, 0.30), 0.35, 0.14)
            c.rect(x0, zs - 0.12, x1, zs, color=P.wood(c, wood, s), height=-0.30)
            P.fanlight(c, x0, x1, zs, s, True, frame_col=wood, depth=0.35)
        else:                    # shop window under the arch, sometimes with its roller shutter half down
            P.shopfront(c, x0 + 0.05, 0.0, x1 - 0.05, zs, s, frame_col=P.STEEL_DARK, door=kind < 0.75,
                        mullions=1, lit=0.5)
            c.rect(x0, zs - 0.1, x1, zs, color=P.STEEL_DARK, height=-0.2)
            P.fanlight(c, x0, x1, zs, s, True, frame_col=P.STEEL_DARK, depth=0.30)
            if kind > 0.85:
                P.roller_shutter(c, x0 + 0.05, 0, x1 - 0.05, zs, down=0.6, seed=s, box=0.0,
                                 behind=P.shop_interior(c, x0, 0, x1, zs, s, 0.4))
        P.keystone(c, cx, zs + r + 0.42, 0.34, 0.5, 0.1)
        c.rect(x0 - 0.05, 0, x1 + 0.05, 0.08, color=P.STONE_LIGHT, height=0.04)


@band
def neo_upper(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.04)
    P.string_course(c, 0.0, 0.16, 0.05)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        ww, z0, z1 = 1.3, 0.32, 3.0
        x0, x1 = cx - ww / 2, cx + ww / 2
        s = _seed(c, "nu", k)
        P.surround(c, x0, z0, x1, z1, 0.16, 0.05, ear=0.06)
        P.reveal(c, x0, z0, x1, z1, 0.30, 0.07)
        state = var(k, "state")
        frame_col = P.pick(((0.90, 0.89, 0.86), P.WOOD_DARK, (0.90, 0.89, 0.86)), c.seed, var(k, "frame"))
        gx0, gx1, gz0, gz1 = x0 + 0.07, x1 - 0.04, z0, z1 - 0.05
        P.glass(c, gx0, gz0, gx1, gz1, s, depth=-0.30)
        P.frame(c, gx0, gz0, gx1, gz1, 0.07, frame_col, -0.25)
        xm = (gx0 + gx1) / 2
        c.rect(xm - 0.04, gz0, xm + 0.04, gz1, color=frame_col, height=-0.25)
        c.rect(gx0, gz1 - 0.55, gx1, gz1 - 0.48, color=frame_col, height=-0.25)    # transom
        for lx0, lx1 in ((gx0 + 0.07, xm - 0.04), (xm + 0.04, gx1 - 0.07)):
            P.bars(c, lx0, gz0 + 0.07, lx1, gz1 - 0.55, 0, 2, 0.03, frame_col, -0.25)
            c.rect(lx0, gz0 + 0.07, lx1, gz0 + 0.5, color=P.wood(c, frame_col, s), height=-0.25)  # bottom panel
        if state > 0.72:         # louvred shutters closed
            sh = P.pick((P.WOOD_GREEN, P.WOOD_DARK, (0.55, 0.55, 0.52)), c.seed, var(k, "sh"))
            P.louvred(c, gx0, gz0, xm, gz1, sh, s, height=-0.22)
            if state > 0.86:
                P.louvred(c, xm, gz0, gx1, gz1, sh, s + 1, height=-0.22)
        # pediment over a hood
        zt = P.hood(c, x0 - 0.30, x1 + 0.30, z1 + 0.16, 0.18, 0.14)
        P.pediment(c, x0 - 0.30, x1 + 0.30, zt, 0.42, "tri" if var(k, "ped") < 0.6 else "seg", 0.14, 0.09)
        # shallow balcony: slab on two consoles, iron railing
        bx0, bx1 = x0 - 0.35, x1 + 0.35
        for bx in (bx0 + 0.08, bx1 - 0.2):
            c.rect(bx, 0.0, bx + 0.12, 0.16, color=P.scale(P.WALL, 0.95), height=0.30)
            c.rect(bx + 0.09, 0.0, bx + 0.12, 0.16, mul=0.8)
        P.moulding(c, 0.16, [(0.04, 0.38, 0.42, 0.7, 0.85), (0.10, 0.42, 0.42, 0.98, 0.98),
                             (0.03, 0.42, 0.40, 1.05, 1.0)], bx0, bx1)
        P.railing(c, bx0 + 0.04, bx1 - 0.04, 0.33, 1.25, 0.11, 0.016, 0.035, height=0.40, style="scroll")
        P.streaks(c, bx0 + 0.05, bx1 - 0.05, 0.16, 0.16, 0.12, s)
    for k, x, w in bays(c, b.bays):
        P.pilaster(c, x, 0.16, c.h_m, 0.55, 0.08, capital=0, base_h=0)


@band
def neo_top(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.045, grime_top=0.06)
    P.string_course(c, 0.0, 0.14, 0.04)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        ww, z0, z1 = 1.2, 0.85, 2.55
        x0, x1 = cx - ww / 2, cx + ww / 2
        s = _seed(c, "nt", k)
        P.surround(c, x0, z0, x1, z1, 0.14, 0.05, ear=0.05)
        frame_col = P.pick(((0.90, 0.89, 0.86), P.WOOD_DARK), c.seed, var(k, "frame"))
        P.window(c, x0, z0, x1, z1, s, depth=0.28, jamb=0.07, ft=0.065, frame_col=frame_col, nx=1, nz=2,
                 bar_t=0.03, sill_proj=0.07)
        if var(k, "sh") > 0.7:
            P.louvred(c, x0 + 0.07, z0 + 0.03, cx, z1 - 0.05, P.WOOD_GREEN, s, height=-0.2)
        # a carved panel under the sill
        P.panel(c, x0 + 0.05, 0.25, x1 - 0.05, z0 - 0.12, lambda X, Z: np.asarray(P.WALL, np.float32) * 0.97,
                raised=True, bevel=0.03, h=0.03)
    # frieze and the heavy cornice with dentils
    c.rect(0, 2.95, c.w_m, 3.22, mul=0.97, height=0.06)
    P.moulding(c, 2.88, [(0.04, 0.0, 0.06, 0.75, 0.9), (0.03, 0.06, 0.06, 1.02, 1.02)])
    z = P.moulding(c, 3.22, [(0.05, 0.06, 0.10, 0.7, 0.85), (0.04, 0.10, 0.12, 0.95, 1.05)])
    P.dentils(c, 0, c.w_m, z, 0.10, 0.065, 0.045, proj=0.24, back=0.16)
    z += 0.10
    z = P.moulding(c, z, [(0.05, 0.24, 0.32, 0.55, 0.8), (0.06, 0.32, 0.40, 0.8, 1.0),
                          (0.17, 0.46, 0.46, 0.97, 0.99), (0.03, 0.46, 0.46, 0.85, 0.85),
                          (0.07, 0.46, 0.50, 1.0, 1.08), (0.04, 0.50, 0.50, 1.04, 1.04)])
    for k, x, w in bays(c, b.bays):
        P.pilaster(c, x, 0.14, 2.88, 0.55, 0.08, capital=0.34, base_h=0)


def _rowhouse_wall(c: Canvas, grime=0.0):
    P.plaster(c, _seed(c, "wall"), mottle=0.035, streak=0.045, grime_bottom=grime)


@band
def rowhouse_1900(c: Canvas, b, var):
    _rowhouse_wall(c)
    P.string_course(c, 0.0, 0.20, 0.06)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        ww, z0, z1 = 1.1, 0.35, 2.85
        x0, x1 = cx - ww / 2, cx + ww / 2
        s = _seed(c, "r19", k)
        P.surround(c, x0, z0, x1, z1, 0.13, 0.04)
        zt = P.hood(c, x0 - 0.22, x1 + 0.22, z1 + 0.13, 0.16, 0.10)
        # a small console-carved panel over the hood
        c.rect(cx - 0.18, zt, cx + 0.18, zt + 0.12, color=P.scale(P.WALL, 0.97), height=0.06)
        # sash window: two sashes, the upper one 2 x 2 panes, a meeting rail
        P.reveal(c, x0, z0, x1, z1, 0.24, 0.06)
        frame_col = P.pick(((0.91, 0.90, 0.87), P.WOOD_DARK, (0.91, 0.90, 0.87), P.WOOD_GREEN), c.seed,
                           var(k, "frame"))
        gx0, gx1, gz0, gz1 = x0 + 0.06, x1 - 0.04, z0, z1 - 0.04
        P.glass(c, gx0, gz0, gx1, gz1, s, depth=-0.24)
        P.frame(c, gx0, gz0, gx1, gz1, 0.07, frame_col, -0.2)
        zm = gz0 + (gz1 - gz0) * 0.5 + (0.25 if var(k, "sash") > 0.6 else 0.0) * 0
        c.rect(gx0, zm - 0.04, gx1, zm + 0.04, color=frame_col, height=-0.18)
        P.bars(c, gx0 + 0.07, zm + 0.04, gx1 - 0.07, gz1 - 0.07, 1, 1, 0.025, frame_col, -0.2)
        P.bars(c, gx0 + 0.07, gz0 + 0.07, gx1 - 0.07, zm - 0.04, 1, 0, 0.025, frame_col, -0.2)
        if var(k, "blind") > 0.75:       # a roll-down wooden blind (persiana) half way
            P.roller_shutter(c, gx0, zm, gx1, gz1, down=1.0, color=(0.62, 0.48, 0.32), seed=s, slat=0.05,
                             box=0.0, depth=0.01)
        # balconet
        bx0, bx1 = x0 - 0.12, x1 + 0.12
        c.rect(bx0, 0.20, bx1, 0.30, color=P.scale(P.WALL, 0.97), height=0.22)
        c.rect(bx0, 0.20, bx1, 0.23, mul=0.75)
        P.railing(c, bx0 + 0.02, bx1 - 0.02, 0.30, 1.15, 0.10, 0.015, 0.03, height=0.25, style="bulge")
        P.streaks(c, bx0, bx1, 0.20, 0.2, 0.1, s)


@band
def rowhouse_ground(c: Canvas, b, var):
    _rowhouse_wall(c, grime=0.12)
    P.flat(c, 0, 0, c.w_m, 0.6, P.scale(P.WALL, 0.72), _seed(c, "plinth"), var=0.05, height=0.04)
    c.rect(0, 0.6, c.w_m, 0.64, mul=1.07, height=0.05)
    P.rustication(c, 0, 0.64, c.w_m, 3.8, course=0.45, groove=0.025, depth=0.02)
    P.string_course(c, 3.78, 0.22, 0.07)
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "rg", k)
        if k % 2 == 0:           # door with a transom light
            dw, dz1 = 1.2, 2.65
            x0, x1 = cx - dw / 2, cx + dw / 2
            P.surround(c, x0, 0.12, x1, dz1 + 0.6, 0.14, 0.05)
            P.hood(c, x0 - 0.22, x1 + 0.22, dz1 + 0.74, 0.18, 0.12)
            wood = P.pick((P.WOOD_DARK, P.WOOD_MID, P.WOOD_GREEN, P.WOOD_RED), c.seed, var(k, "wood"))
            P.panelled_door(c, x0, 0.12, x1, dz1, s, wood, leaves=1 if var(k, "lv") < 0.5 else 2,
                            rows=(0.3, 0.4, 0.3), depth=0.25, stile=0.12, glazed_top=var(k, "gl") > 0.5)
            P.reveal(c, x0, dz1, x1, dz1 + 0.6, 0.25, 0.06)
            c.rect(x0 + 0.06, dz1, x1 - 0.04, dz1 + 0.08, color=wood, height=-0.2)
            P.glass(c, x0 + 0.1, dz1 + 0.1, x1 - 0.08, dz1 + 0.55, s, depth=-0.26, interior="dark")
            P.grille(c, x0 + 0.08, dz1 + 0.08, x1 - 0.06, dz1 + 0.57, "plain", 0.1, 0.014, height=-0.2)
            c.rect(x0 - 0.05, 0, x1 + 0.05, 0.12, color=P.STONE_LIGHT, height=0.04)
        else:                    # window with an iron grille
            ww, z0, z1 = 1.1, 0.95, 3.15
            x0, x1 = cx - ww / 2, cx + ww / 2
            P.surround(c, x0, z0, x1, z1, 0.13, 0.04)
            P.hood(c, x0 - 0.2, x1 + 0.2, z1 + 0.13, 0.16, 0.10)
            P.window(c, x0, z0, x1, z1, s, depth=0.26, jamb=0.06, ft=0.07, frame_col=(0.9, 0.89, 0.86), nx=1,
                     nz=1, bar_t=0.03, sill_proj=0.06)
            P.grille(c, x0 + 0.02, z0 + 0.02, x1 - 0.02, z1 - 0.02, "colonial", 0.12, 0.018, height=0.03, seed=s)


# ================================================================================================================
# bne_urbiq_scl_facade_mod: 1930-60 modernist blocks, galerias, 1960-80 exposed concrete
# ================================================================================================================
@band
def mod_shop(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.025, streak=0.04, grime_bottom=0.08)
    w_all = c.w_m
    # fascia band for the signs and the thin concrete marquee under it
    c.rect(0, 3.25, w_all, 4.22, mul=0.97, height=0.03)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "ms", k)
        pier = 0.45
        x0, x1 = x + pier / 2, x + w - pier / 2
        kind = var(k, "kind")
        if kind < 0.55:
            P.shopfront(c, x0, 0.0, x1, 3.0, s, frame_col=P.pick((P.ALU, P.STEEL_DARK, P.ALU_BRONZE), c.seed,
                                                                   var(k, "fr")), door=True, mullions=2)
        else:
            down = 1.0 if kind > 0.8 else 0.35 + 0.3 * var(k, "down")
            col = P.pick((P.GALV, P.GALV, (0.30, 0.42, 0.55), (0.55, 0.20, 0.16), (0.30, 0.45, 0.32)), c.seed,
                         var(k, "rc"))
            P.roller_shutter(c, x0, 0.0, x1, 3.0, down=down, color=col, seed=s,
                             behind=P.shop_interior(c, x0, 0, x1, 3.0, s, 0.45))
        sx0, sx1 = x + 0.35 + 0.3 * var(k, "sl"), x + w - 0.35 - 0.3 * var(k, "sr")
        P.sign(c, sx0, 3.42, sx1, 4.08, P.pick(P.SIGNS, c.seed, var(k, "sign")), s)
    for k, x, w in bays(c, b.bays):
        P.stone_panels(c, x - 0.225, 0, x + 0.225, 3.25, P.pick((P.STONE_DARK, P.STONE_LIGHT, (0.45, 0.30, 0.25)),
                                                                c.seed, "pier"),
                       _seed(c, "pier", k), pw=0.45, ph=0.55, height=0.05)
    # the marquee: a thin projecting slab and its shadow on the shopfronts
    P.moulding(c, 3.0, [(0.04, 0.55, 0.6, 0.55, 0.7), (0.14, 0.6, 0.6, 0.97, 0.97), (0.03, 0.6, 0.6, 1.08, 1.08)])
    P.shade_band(c, 0, w_all, 3.0, 0.9, 0.35)
    P.string_course(c, 4.25, 0.1, 0.03)


@band
def mod_arcade(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.025, streak=0.045)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "ma", k)
        col = 0.62
        x0, x1 = x + col / 2, x + w - col / 2
        # the arcade's depth: dark, a little lighter low down where the floor catches light
        P.dark_room(c, x0, 0, x1, 4.0, s, depth=-0.9, tone=1.0)
        c.rect(x0, 0, x1, 0.18, color=(0.42, 0.40, 0.37), height=-0.9)
        if var(k, "gal") > 0.6:  # a galeria: a corridor going in, lit shops down it, its end bright
            cx = (x0 + x1) / 2
            c.rect(cx - 1.0, 0.18, cx + 1.0, 3.3, color=(0.20, 0.19, 0.18), height=-1.0)
            for side in (-1, 1):
                for i in range(3):
                    fx = cx + side * (0.62 - i * 0.18)
                    c.rect(min(fx, fx + side * 0.15), 0.35 + i * 0.25, max(fx, fx + side * 0.15), 2.6 - i * 0.25,
                           color=P.shop_interior(c, cx - 1, 0, cx + 1, 3, s + i, 0.55), height=-1.0)
            c.rect(cx - 0.32, 0.9, cx + 0.32, 2.2, color=(0.80, 0.78, 0.70), height=-1.0)
            c.rect(cx - 0.32, 0.9, cx + 0.32, 1.15, color=(0.55, 0.52, 0.48), height=-1.0)
        else:                    # shop glazing at the back of the arcade, in its shade
            P.shopfront(c, x0 + 0.25, 0.18, x1 - 0.25, 3.2, s, frame_col=P.STEEL_DARK, door=var(k, "d") > 0.4,
                        mullions=2, lit=0.42)
            c.rect(x0 + 0.25, 0.18, x1 - 0.25, 3.2, mul=0.62)
            c.rect(x0 + 0.25, 3.2, x1 - 0.25, 3.7, color=P.pick(P.SIGNS, c.seed, var(k, "sg")), height=-0.9)
            c.rect(x0 + 0.25, 3.2, x1 - 0.25, 3.7, mul=0.45)
        for i in range(3):       # ceiling lights in the soffit
            lx = x0 + (x1 - x0) * (i + 0.5) / 3
            c.rect(lx - 0.18, 3.82, lx + 0.18, 3.88, color=(0.95, 0.93, 0.85), height=-0.85)
        P.shade_band(c, x0, x1, 4.0, 1.4, 0.5)
    for k, x, w in bays(c, b.bays):
        P.stone_panels(c, x - 0.31, 0, x + 0.31, 4.0, P.STONE_DARK, _seed(c, "col", k), pw=0.62, ph=0.8,
                       height=0.05, speck=0.12)
        c.rect(x - 0.31, 0, x - 0.27, 4.0, mul=1.25)
        c.rect(x + 0.26, 0, x + 0.31, 4.0, mul=0.7)
    # the beam over the arcade
    P.moulding(c, 4.0, [(0.06, 0.0, 0.05, 0.6, 0.8), (0.12, 0.05, 0.05, 0.98, 0.98)])
    P.string_course(c, 4.85, 0.1, 0.03)


@band
def mod_punched(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.022, streak=0.04)
    c.rect(0, 0.0, c.w_m, 0.012, mul=0.8, height=-0.004)        # the floor joint
    for k, x, w in bays(c, b.bays):
        cx = x + w / 2
        s = _seed(c, "mp", k)
        ww, z0, z1 = 1.5, 0.95, 2.4
        x0, x1 = cx - ww / 2, cx + ww / 2
        frame_col = P.pick((P.STEEL_DARK, P.STEEL_DARK, (0.85, 0.85, 0.82), (0.25, 0.32, 0.30)), c.seed,
                           var(k, "fc"))
        # a thin projecting concrete frame round the opening, as many 1940s blocks have
        P.frame(c, x0 - 0.08, z0 - 0.02, x1 + 0.08, z1 + 0.08, 0.08, P.scale(P.WALL, 1.01), 0.04)
        P.window(c, x0, z0, x1, z1, s, depth=0.18, jamb=0.04, ft=0.04, frame_col=frame_col, nx=1, nz=3,
                 bar_t=0.022, sill_proj=0.08)
        if var(k, "bl") > 0.8:          # exterior roller blind partly down
            P.roller_shutter(c, x0 + 0.04, z0 + 0.5, x1 - 0.04, z1, 1.0, (0.72, 0.68, 0.58), s, 0.05, 0.0, 0.01)


@band
def mod_ribbon(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.022, streak=0.035)
    z0, z1 = 0.95, 2.35
    w_all = c.w_m
    c.rect(0, z0, w_all, z1, mul=0.8, height=-0.14)
    for k, x, w in bays(c, b.bays):
        for i in range(4):
            px0 = x + i * 1.0
            s = _seed(c, "rb", k, i)
            P.glass(c, px0, z0, px0 + 1.0, z1, s, depth=-0.16, interior=P.pick(
                ("dark", "blind", "blind_half", "curtain", "net", "dark"), c.seed, var(k, "in", i)))
            c.rect(px0, 1.95, px0 + 1.0, 1.98, color=P.STEEL_DARK, height=-0.12)
    for k, x, w in bays(c, b.bays):
        for i in range(4):
            mx = x + i * 1.0
            c.rect(mx - 0.03, z0, mx + 0.03, z1, color=P.STEEL_DARK, height=-0.1, rough=0.5)
    c.rect(0, z1 - 0.04, w_all, z1, color=P.STEEL_DARK, height=-0.1)
    c.rect(0, z0, w_all, z0 + 0.04, color=P.STEEL_DARK, height=-0.1)
    # a projecting concrete sill line and a thin lintel line
    P.moulding(c, z0 - 0.07, [(0.04, 0.02, 0.08, 0.7, 0.9), (0.03, 0.08, 0.08, 1.05, 1.05)])
    P.streaks(c, 0, w_all, z0 - 0.07, 0.6, 0.07, _seed(c, "st"))
    c.rect(0, z1, w_all, z1 + 0.03, mul=0.9, height=0.01)


@band
def brutal_grid(c: Canvas, b, var):
    s0 = _seed(c, "conc")
    P.concrete(c, 0, 0, c.w_m, c.h_m, s0, board=0.145, ties=None)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "bg", k)
        x0, x1 = x + 0.2, x + w - 0.2
        # solid coloured panel under the window, recessed
        col = P.pick(((0.70, 0.45, 0.22), (0.62, 0.25, 0.18), (0.25, 0.42, 0.45), (0.78, 0.74, 0.66),
                      (0.70, 0.45, 0.22)), c.seed, var(k, "panel") if var(k, "pv") > 0.7 else 0)
        P.flat(c, x0, 0.34, x1, 1.0, col, s, var=0.05, height=-0.14, rough=0.6)
        for j in range(1, 4):
            jx = x0 + (x1 - x0) * j / 4
            c.rect(jx - 0.006, 0.34, jx + 0.006, 1.0, mul=0.7, height=-0.145)
        c.rect(x0, 0.96, x1, 1.0, mul=0.7)
        P.window(c, x0, 1.0, x1, 2.6, s, depth=0.26, jamb=0.03, ft=0.05, frame_col=P.ALU, nx=2, nz=0, bar_t=0.05,
                 sill=False)
        P.shade_band(c, x0, x1, 2.6, 0.25, 0.25)
    # the frame: slab edge and columns, board-marked, proud of the infill
    P.concrete(c, 0, 0, c.w_m, 0.34, s0 + 1, board=0.17, ties=(0.6, 0.17), height=0.22, tie_off=(0.15, 0.17))
    P.concrete(c, 0, 2.6, c.w_m, c.h_m, s0 + 3, board=0.15, ties=None, height=0.22)
    for k, x, w in bays(c, b.bays):
        P.concrete(c, x - 0.2, 0, x + 0.2, c.h_m, s0 + 2 + k, board=0.145, ties=None, height=0.24)
        c.rect(x + 0.17, 0.34, x + 0.2, 2.6, mul=0.85)
    P.streaks(c, 0, c.w_m, 0.34, 0.25, 0.10, s0 + 9)
    c.rect(0, 0.0, c.w_m, 0.02, mul=0.75)


# ================================================================================================================
# bne_urbiq_scl_facade_apt: social housing, apartment blocks, lobbies
# ================================================================================================================
@band
def social_block(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.045, streak=0.06, relief=0.003)
    c.rect(0, 0, c.w_m, 0.025, mul=0.82, height=-0.005)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "sb", k)
        P.slider(c, x + 0.35, 1.0, x + 1.55, 2.0, s, open_pane=0 if var(k, "op") > 0.7 else None)
        if k % 2:                # the loggia: clothes-line slot with a low parapet
            lx0, lx1 = x + 1.95, x + 2.75
            P.dark_room(c, lx0, 0.0, lx1, 2.2, s, depth=-0.9, tone=2.3)
            c.rect(lx0 + 0.15, 0.9, lx1 - 0.1, 2.05, color=(0.30, 0.29, 0.27), height=-0.9)   # the back door
            sc = int(var(k, "clothes") * 1e6)
            P.clothes(c, lx0 + 0.02, lx1 - 0.02, 2.02, sc)
            P.clothes(c, lx0 + 0.02, lx1 - 0.02, 1.7, sc + 1, n=3)
            c.rect(lx0, 0.0, lx1, 0.95, color=P.scale(P.WALL, 0.96), height=0.0)
            P.railing(c, lx0, lx1, 0.95, 1.08, 0.2, 0.02, 0.04, height=0.02)
            c.rect(lx0, 2.08, lx1, 2.2, mul=0.6)
        else:                    # the bathroom's tiny window
            P.slider(c, x + 2.05, 1.65, x + 2.5, 2.0, s + 1, panes=2, interior="net", sill=False)
        if var(k, "gas") > 0.75:  # a gas meter / water heater box
            c.rect(x + 1.7, 0.4, x + 1.95, 0.75, color=(0.80, 0.80, 0.78), height=0.12)


@band
def midrise_balcony(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.02, streak=0.03)
    w_all = c.w_m
    # the recessed wall behind the balcony, in the shade of the slab above
    c.rect(0, 1.05, w_all, c.h_m, mul=0.85, height=-1.0)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "mb", k)
        frame_col = P.pick((P.ALU, P.ALU, P.ALU_BRONZE), c.seed, var(k, "fc"))
        P.slider(c, x + 0.35, 1.05, x + 2.75, 2.35, s, frame_col, panes=3, depth=1.1, sill=False)
        P.slider(c, x + 2.95, 1.25, x + 3.65, 2.1, s + 1, frame_col, panes=2, depth=1.1, sill=False)
    P.shade_band(c, 0, w_all, c.h_m, 0.9, 0.45)
    # the continuous balcony: slab edge and a solid white parapet
    P.moulding(c, 0.0, [(0.04, 0.4, 0.45, 0.65, 0.85), (0.16, 0.45, 0.45, 0.97, 0.97)])
    P.flat(c, 0, 0.2, w_all, 1.05, P.WALL, _seed(c, "par"), var=0.025, height=0.45, rough=0.85)
    c.rect(0, 1.0, w_all, 1.05, mul=1.06, height=0.46)
    P.streaks(c, 0, w_all, 1.0, 0.7, 0.10, _seed(c, "pst"))
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "mbx", k)
        c.rect(x - 0.08, 1.05, x + 0.08, c.h_m, color=P.scale(P.WALL, 0.95), height=0.3)   # divider fin
        c.rect(x + 0.05, 1.05, x + 0.08, c.h_m, mul=0.75)
        if var(k, "plants") > 0.5:
            px = x + 0.3 + 2.4 * var(k, "px")
            P.foliage(c, px, 1.05, px + 0.5 + 0.6 * var(k, "pw"), 1.6 + 0.4 * var(k, "ph"),
                      int(var(k, "fs") * 1e6), 0.8, height=0.3)
    c.rect(0, 0.0, w_all, 0.02, mul=0.7)


@band
def midrise_glassbal(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.015, streak=0.02)
    w_all = c.w_m
    for k, x, w in bays(c, b.bays):
        gx0, gx1 = x + 0.3, x + w - 0.3
        for i in range(3):
            px0 = gx0 + i * (gx1 - gx0) / 3
            px1 = px0 + (gx1 - gx0) / 3
            s = _seed(c, "gb", k, i)
            P.glass(c, px0, 0.28, px1, 2.45, s, depth=-1.1, refl=1.35, interior=P.pick(
                ("net", "curtain", "blind", "dark", "curtain2", "blind_half"), c.seed, var(k, "in", i)))
            c.rect(px0 - 0.03, 0.28, px0 + 0.03, 2.45, color=P.STEEL_DARK, height=-1.05)
        c.rect(gx0, 1.0, gx1, 1.04, color=P.STEEL_DARK, height=-1.05)
        c.rect(gx1 - 0.03, 0.28, gx1, 2.45, color=P.STEEL_DARK, height=-1.05)
    c.rect(0, 2.39, w_all, 2.45, color=P.STEEL_DARK, height=-1.05)
    P.shade_band(c, 0, w_all, 2.45, 0.8, 0.35)
    for k, x, w in bays(c, b.bays):   # the party walls / columns between flats, rendered white
        c.rect(x - 0.3, 0.28, x + 0.3, 2.45, color=P.scale(P.WALL, 0.97), height=-0.4)
        c.rect(x + 0.26, 0.28, x + 0.3, 2.45, mul=0.75)
        P.shade_band(c, x - 0.3, x + 0.3, 2.45, 0.6, 0.25)
    # slab edge above (soffit) and below
    c.rect(0, 2.45, w_all, c.h_m, color=P.scale(P.WALL, 1.0), height=0.5)
    c.rect(0, 2.45, w_all, 2.48, mul=0.7)
    P.moulding(c, 0.0, [(0.03, 0.45, 0.5, 0.7, 0.85), (0.25, 0.5, 0.5, 1.0, 1.0)])
    # glass balustrade: a greenish sheen over what is behind, clamps, a thin steel handrail
    c.rect(0, 0.28, w_all, 1.1, color=(0.66, 0.78, 0.76), opacity=0.30, height=0.4,
           rough=0.08)
    c.rect(0, 0.28, w_all, 1.1, mul=lambda X, Z: 1 + 0.12 * np.exp(-((X % 1.33) - 0.4 - 0.3 * (Z - 0.2)) ** 2
                                                                    / 0.02))
    for k, x, w in bays(c, b.bays):
        for i in range(4):
            px = x + w * i / 4
            c.rect(px - 0.012, 0.28, px + 0.012, 1.1, color=(0.62, 0.66, 0.66), height=0.42, opacity=0.6,
                   rough=0.1)
            for cz in (0.34, 0.97):
                c.rect(px - 0.05, cz, px + 0.05, cz + 0.06, color=(0.75, 0.76, 0.77), height=0.45)
    c.rect(0, 1.1, w_all, 1.15, color=(0.78, 0.79, 0.80), height=0.5, rough=0.3)
    c.rect(0, 1.1, w_all, 1.11, mul=0.6)


@band
def midrise_plain(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.05)
    c.rect(0, 0, c.w_m, 0.015, mul=0.85, height=-0.003)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "mpl", k)
        cx = x + w / 2
        P.slider(c, cx - 0.7, 0.95, cx + 0.7, 2.15, s, P.pick((P.ALU, P.ALU, P.ALU_BRONZE), c.seed, "fc"))
        if var(k, "pipe") > 0.85:
            P.downpipe(c, x + 0.25, 0, c.h_m)


@band
def lobby(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.02, streak=0.03)
    stone = P.pick((P.STONE_DARK, P.STONE_LIGHT, (0.52, 0.47, 0.42)), c.seed, "stone")
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "lb", k)
        x0, x1 = x + 0.35, x + w - 0.35
        P.glass(c, x0, 0.1, x1, 3.45, s, depth=-0.3, interior="dark", refl=1.1)
        for i in range(1, 3):
            mx = x0 + (x1 - x0) * i / 3
            c.rect(mx - 0.035, 0.1, mx + 0.035, 3.45, color=P.STEEL_DARK, height=-0.25)
        c.rect(x0, 2.75, x1, 2.8, color=P.STEEL_DARK, height=-0.25)
        P.frame(c, x0, 0.1, x1, 3.45, 0.06, P.STEEL_DARK, -0.25)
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
        P.stone_panels(c, x - 0.35, 0, x + 0.35, 3.6, stone, _seed(c, "lp", k), pw=0.7, ph=0.6, height=0.08)
    P.stone_panels(c, 0, 3.45, c.w_m, c.h_m, stone, _seed(c, "lt"), pw=1.0, ph=0.55, height=0.08)
    c.rect(0, 3.45, c.w_m, 3.47, mul=0.6)
    c.rect(0, 0, c.w_m, 0.1, color=P.scale(stone, 0.9), height=0.08)


# ================================================================================================================
# bne_urbiq_scl_facade_low: houses, street commerce, sheds, garden walls
# ================================================================================================================
def _house_wall(c: Canvas):
    P.plaster(c, _seed(c, "wall"), mottle=0.04, streak=0.05, relief=0.004, grime_bottom=0.06)
    P.shade_band(c, 0, c.w_m, c.h_m, 0.45, 0.4)          # the eave's shadow


def _house_window(c: Canvas, cx, var, k, frame=P.ALU, z0=0.9, z1=2.1, ww=1.6):
    s = _seed(c, "hw", k)
    x0, x1 = cx - ww / 2, cx + ww / 2
    P.slider(c, x0, z0, x1, z1, s, frame, panes=2)
    style = P.pick(("plain", "diamond", "sun", "plain", "colonial"), c.seed, var(k, "reja"))
    col = P.pick((P.IRON, P.IRON, (0.92, 0.92, 0.90), (0.15, 0.25, 0.18)), c.seed, var(k, "rc"))
    P.grille(c, x0 - 0.08, z0 - 0.06, x1 + 0.08, z1 + 0.06, style, 0.12, 0.018, color=col, height=0.08, seed=s)


@band
def house_window(c: Canvas, b, var):
    _house_wall(c)
    for k, x, w in bays(c, b.bays):
        _house_window(c, x + w / 2, var, k, P.pick((P.ALU, P.ALU_BRONZE, (0.92, 0.92, 0.9)), c.seed, "fr"))


@band
def house_door(c: Canvas, b, var):
    _house_wall(c)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "hd", k)
        if k == 0:               # front door, porch light, a small window beside it
            dx0, dx1 = x + 0.8, x + 1.75
            wood = P.pick((P.WOOD_MID, P.WOOD_DARK, P.WOOD_RED), c.seed, var(k, "wood"))
            P.panelled_door(c, dx0, 0.08, dx1, 2.1, s, wood, leaves=1, rows=(0.25, 0.5, 0.25), depth=0.15,
                            stile=0.12, glazed_top=var(k, "gl") > 0.5)
            P.frame(c, dx0 - 0.06, 0.08, dx1 + 0.06, 2.16, 0.06, P.scale(P.WALL, 0.97), 0.03, sides="lrt")
            c.rect(dx0 - 0.15, 0, dx1 + 0.15, 0.08, color=(0.62, 0.58, 0.52), height=0.04)
            P.light_fitting(c, dx1 + 0.3, 1.9, s)
            P.slider(c, x + 2.4, 1.0, x + 3.3, 2.1, s + 1, panes=2)
            P.grille(c, x + 2.34, 0.95, x + 3.36, 2.15, "plain", 0.12, 0.016, height=0.08)
        elif k == 1:
            _house_window(c, x + w / 2, var, k)
        else:                    # garage-width sliding metal gate
            gx0, gx1 = x + 0.35, x + w - 0.35
            col = P.pick(((0.22, 0.23, 0.24), (0.15, 0.25, 0.18), (0.85, 0.85, 0.82), (0.22, 0.23, 0.24)), c.seed,
                         var(k, "gate"))
            P.reveal(c, gx0, 0, gx1, 2.25, 0.2, 0.05)
            P.metal_gate(c, gx0, 0.0, gx1, 2.2, col, s, rib=0.11, height=0.02,
                         style="ribs" if var(k, "gs") < 0.6 else "grille")
            c.rect(gx0 - 0.05, 2.2, gx1 + 0.05, 2.28, color=P.STEEL_DARK, height=0.05)
            c.rect(gx0, 0, gx1, 0.03, color=(0.35, 0.35, 0.35), height=0.03)


@band
def house_brick(c: Canvas, b, var):
    s0 = _seed(c, "brick")
    P.plaster(c, s0)
    P.brickwork(c, 0, 0, c.w_m, c.h_m, s0, course=0.0875, length=0.30)
    # confined masonry: concrete tie-beam (cadena) at the window heads and the top, pillars at the bay edges
    for z0, z1 in ((2.1, 2.35), (2.6, 2.8)):
        P.concrete(c, 0, z0, c.w_m, z1, s0 + int(z0 * 10), color=(0.78, 0.77, 0.74), board=0.25, ties=None,
                   height=0.01)
    for k, x, w in bays(c, b.bays):
        P.concrete(c, x - 0.1, 0, x + 0.1, 2.8, s0 + 7 + k, color=(0.78, 0.77, 0.74), board=0.25, ties=None,
                   height=0.01)
        _house_window(c, x + w / 2, var, k, P.pick((P.ALU, P.ALU_BRONZE), c.seed, "fr"), z1=2.1)
    P.shade_band(c, 0, c.w_m, c.h_m, 0.45, 0.4)
    c.rect(0, 0, c.w_m, 0.3, mul=lambda X, Z: 0.85 + 0.15 * np.clip(Z / 0.3, 0, 1))


@band
def shop_low(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.05, streak=0.07, grime_bottom=0.15)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "sl", k)
        x0, x1 = x + 0.18, x + w - 0.18
        down = 0.15 + 0.45 * var(k, "down")
        col = P.pick((P.GALV, P.GALV, (0.25, 0.40, 0.58), (0.58, 0.22, 0.16), (0.78, 0.74, 0.30)), c.seed,
                     var(k, "rc"))
        inside = P.shop_interior(c, x0, 0, x1, 2.8, s, 0.55)
        P.roller_shutter(c, x0, 0.0, x1, 2.85, down=down, color=col, seed=s, behind=inside)
        for i in range(int(3 + 3 * var(k, "goods"))):          # goods hung at the door
            gx = x0 + 0.1 + (x1 - x0 - 0.4) * var(k, "gx", i)
            gz = 1.2 + 0.6 * var(k, "gz", i)
            c.rect(gx, gz, gx + 0.18 + 0.2 * var(k, "gw", i), gz + 0.4 + 0.5 * var(k, "gh", i),
                   color=P.pick(P.CLOTHES, s, i), height=-0.2, rough=0.9)
        if var(k, "aw") > 0.35:
            P.awning(c, x0 - 0.05, x1 + 0.05, 2.75, 0.7, P.pick(P.FABRIC, c.seed, var(k, "fab")), s,
                     stripes=var(k, "str") > 0.5)
        if var(k, "two") > 0.5:  # tall fascia: one or two sign panels
            xm = x0 + (x1 - x0) * (0.4 + 0.2 * var(k, "xm"))
            P.sign(c, x0, 2.95, xm - 0.05, 3.9, P.pick(P.SIGNS, c.seed, var(k, "s1")), s)
            P.sign(c, xm + 0.05, 3.05, x1, 3.8, P.pick(P.SIGNS, c.seed, var(k, "s2")), s + 1)
        else:
            P.sign(c, x0, 2.95, x1, 3.9, P.pick(P.SIGNS, c.seed, var(k, "s1")), s)
    for k, x, w in bays(c, b.bays):
        c.rect(x - 0.18, 0, x + 0.18, c.h_m, color=P.scale(P.WALL, 0.93), height=0.04)
        c.rect(x - 0.18, 0, x + 0.18, 0.5, mul=0.8)


@band
def shop_upper(c: Canvas, b, var):
    P.plaster(c, _seed(c, "wall"), mottle=0.05, streak=0.07, relief=0.003)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "su", k)
        cx = x + w / 2
        P.slider(c, cx - 0.6, 1.0, cx + 0.6, 2.1, s, P.pick((P.ALU, P.ALU_BRONZE), c.seed, var(k, "fc")))
        if var(k, "grl") > 0.5:
            P.grille(c, cx - 0.66, 0.95, cx + 0.66, 2.15, "plain", 0.12, 0.016, height=0.07)
        if var(k, "ac") > 0.55:
            P.ac_unit(c, cx + 0.68, 0.55 + 0.5 * var(k, "acz"), s, w=0.68, h=0.5)
        if var(k, "sign") > 0.7:
            P.sign(c, x + 0.15, 2.3, x + 1.3, 2.85, P.pick(P.SIGNS, c.seed, var(k, "sc")), s)


@band
def galpon(c: Canvas, b, var):
    s0 = _seed(c, "gal")
    P.plaster(c, s0)
    P.corrugated(c, 0, 1.0, c.w_m, c.h_m, 0.076, P.GALV, s0, 0.02, True, 0.5, rust=0.35)
    P.block_plinth(c, 0, 0, c.w_m, 1.0, s0 + 1)
    c.rect(0, 0.95, c.w_m, 1.05, color=(0.55, 0.56, 0.57), height=0.05)
    c.rect(0, c.h_m - 0.15, c.w_m, c.h_m, color=(0.70, 0.71, 0.72), height=0.06)      # flashing
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "gd", k)
        if k % 2 == 0:           # the big roller door
            dx0, dx1 = x + 1.0, x + 5.0
            c.rect(dx0 - 0.15, 0, dx1 + 0.15, 4.75, color=(0.32, 0.33, 0.34), height=0.06)
            P.roller_shutter(c, dx0, 0.0, dx1, 4.6, down=1.0, color=(0.74, 0.75, 0.74), seed=s, slat=0.11,
                             box=0.45)
            P.streaks(c, dx0, dx1, 4.15, 1.5, 0.08, s)
        else:                    # a personnel door and a band of translucent sheets
            P.metal_gate(c, x + 1.0, 0.0, x + 2.0, 2.1, (0.30, 0.40, 0.55), s, style="plain")
            c.rect(x, 4.6, x + w, 5.3, color=lambda X, Z: np.asarray((0.82, 0.84, 0.78), np.float32) *
                   (0.9 + 0.1 * np.cos((X % 0.076) / 0.076 * 2 * math.pi))[..., None], height=0.02, rough=0.3)
        for px in (x + 0.02, x + w / 2):
            c.rect(px - 0.02, 1.0, px + 0.02, c.h_m, mul=0.85)     # sheet laps


@band
def perimeter_wall(c: Canvas, b, var):
    s0 = _seed(c, "pw")
    P.plaster(c, s0, mottle=0.04, streak=0.05, grime_bottom=0.12)
    # behind the railing: the garden and the house beyond, in shade
    c.rect(0, 0.8, c.w_m, c.h_m, color=lambda X, Z: np.asarray((0.66, 0.64, 0.60), np.float32) * (
        0.75 + 0.25 * np.clip((Z - 0.8) / 1.4, 0, 1))[..., None] + 0 * X[..., None], height=-0.5, rough=0.9)
    P.foliage(c, 0, 1.4, c.w_m, c.h_m, s0 + 1, 0.55, color=(0.26, 0.40, 0.18), height=-0.45)
    P.foliage(c, 0, 0.8, c.w_m, 1.75, s0, 0.9, height=-0.3)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "pwb", k)
        if k == 2:
            P.metal_gate(c, x + 0.25, 0.02, x + w - 0.25, 2.0, P.pick(((0.15, 0.25, 0.18), (0.20, 0.20, 0.22),
                                                                      (0.35, 0.2, 0.12)), c.seed, "gate"), s,
                         rib=0.1)
        else:
            P.railing(c, x + 0.2, x + w - 0.2, 0.8, 2.0, 0.12, 0.02, 0.04, height=0.05,
                      style="plain" if var(k, "rs") < 0.6 else "diag")
            P.moulding(c, 0.74, [(0.03, 0.02, 0.06, 0.75, 0.9), (0.05, 0.06, 0.06, 1.04, 1.04)], x + 0.2,
                       x + w - 0.2)
    for k, x, w in bays(c, b.bays):
        c.rect(x - 0.2, 0, x + 0.2, 2.05, color=P.scale(P.WALL, 0.98), height=0.08)
        c.rect(x + 0.16, 0, x + 0.2, 2.05, mul=0.8)
        P.moulding(c, 2.05, [(0.04, 0.08, 0.12, 0.7, 0.9), (0.08, 0.12, 0.12, 1.04, 1.0),
                             (0.03, 0.08, 0.04, 1.08, 1.0)], x - 0.26, x + 0.26)
    c.rect(0, 0, c.w_m, 0.25, mul=lambda X, Z: 0.8 + 0.2 * np.clip(Z / 0.25, 0, 1))
