"""Residential towers outside the core (bne_urbiq_scl_torre): the 2000s-2020s glass-balcony towers of Nunoa and La Florida
(floor-to-ceiling sliders behind a glass balustrade, strong slab edges, owners' blinds, AC, plants, washing), and the
'guetos verticales' of Estacion Central (very tall, very dense: 2.4 m bays of prefab panel with one small punched
window each, a coloured stripe, AC units and cables). 12 m bands of 4 or 5 bays. Podium floors, a side wall and a
crown complete the sheet."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import GRILLE, bars_grille, grime, rain, slab_edge
from urbiq.textures.bands import low_kit as K
from urbiq.textures.canvas import Canvas

BLINDS = ((0.90, 0.88, 0.82), (0.75, 0.70, 0.60), (0.55, 0.58, 0.60), (0.85, 0.80, 0.70))
ACCENT = ((0.78, 0.30, 0.22), (0.20, 0.45, 0.60), (0.90, 0.70, 0.20), (0.35, 0.55, 0.35), (0.30, 0.30, 0.34))


def _glassbal(c: Canvas, b, var, st):
    """4 bays of 3 m: a 2.3 m slider onto a balcony closed by a glass balustrade 1.05 m high in aluminium shoes."""
    s0 = _seed(c, "gb")
    P.plaster(c, s0, mottle=0.03, streak=0.05, relief=0.002)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "gbk", k)
        P.dark_room(c, x + 0.25, 0.0, x + 2.75, 2.3, s, depth=-0.4, tone=1.8)
        P.slider(c, x + 0.45, 0.1, x + 2.55, 2.25, s, panes=3 if var(k, "p3") > 0.5 else 2, depth=0.3, sill=False,
                 interior="blind" if var(k, "bl") < st["blind"] else "curtain")
        glassy = var(k, "enc") < st["closed"]          # a balcony glazed in by its owner: frameless sliding panes
        # the balustrade: a glass pane in aluminium rails
        c.rect(x + 0.1, 0.0, x + 2.9, 1.05, color=(0.55, 0.62, 0.64), opacity=0.55 if not glassy else 0.35, height=0.14, rough=0.1)
        c.rect(x + 0.1, 1.02, x + 2.9, 1.08, color=(0.78, 0.79, 0.80), height=0.18, rough=0.4)
        c.rect(x + 0.1, 0.0, x + 2.9, 0.06, color=(0.78, 0.79, 0.80), height=0.16)
        if glassy:
            for i in range(5):
                c.rect(x + 0.1 + 0.56 * i, 0.06, x + 0.1 + 0.56 * i + 0.014, 2.3, color=(0.78, 0.79, 0.80), height=0.1)
        if var(k, "pl") < st["plants"]:
            P.foliage(c, x + 0.3, 0.06, x + 1.0, 0.9, int(var(k, "fs") * 1e6), 0.85, height=0.2)
        if var(k, "wash") < st["wash"]:
            P.clothes(c, x + 0.3, x + 2.7, 1.75, int(var(k, "fs") * 1e6))
        if var(k, "ac") < st["ac"]:
            P.ac_unit(c, x + 2.1, 0.06, s + 4, w=0.6, h=0.42)
        c.rect(x + 2.95, 0.0, x + 3.0, c.h_m, mul=0.93)    # bay joint of the cladding
    # the slab edge across, a pale deep band with a drip line, lit on top
    c.rect(0, 2.3, c.w_m, c.h_m, color=P.scale(P.WALL, 0.97), height=0.28)
    c.rect(0, 2.3, c.w_m, 2.33, mul=0.5)
    P.shade_band(c, 0, c.w_m, 2.3, 0.35, 0.45)
    rain(c, 0, c.w_m, 2.3, 1.2, 0.10, s0 + 1)


@band(period=1)
def tw_gb_a(c: Canvas, b, var):
    _glassbal(c, b, var, dict(blind=0.25, closed=0.12, plants=0.35, wash=0.1, ac=0.15))


@band(period=1)
def tw_gb_b(c: Canvas, b, var):
    _glassbal(c, b, var, dict(blind=0.65, closed=0.40, plants=0.15, wash=0.30, ac=0.30))


def _ghetto(c: Canvas, b, var, st):
    """5 bays of 2.4 m: prefab concrete panel painted off-white, one 1.1 x 0.95 m window each, panel joints at the
    bay lines, a coloured stripe at the slab, an AC unit or two, cables; no balconies at all."""
    s0 = _seed(c, "gh")
    P.plaster(c, s0, mottle=0.03, streak=0.07, relief=0.002)
    acc = P.pick(ACCENT, 0, var(0, "acc"))
    c.rect(0, 0, c.w_m, 0.22, color=lambda X, Z: np.asarray(acc, np.float32) + 0 * X[..., None] + 0 * Z[..., None], height=0.02, rough=0.8) if st["stripe"] else None
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "ghk", k)
        P.slider(c, x + 0.6, 0.95, x + 1.8, 1.95, s, panes=2, depth=0.18,
                 interior="blind" if var(k, "bl") < st["blind"] else "curtain", open_pane=0 if var(k, "op") > 0.8 else None)
        if var(k, "ac") < st["ac"]:
            P.ac_unit(c, x + 0.15 + 0.9 * var(k, "acx"), 0.3, s + 1, w=0.6, h=0.42)
        if var(k, "drain") < 0.15:
            P.downpipe(c, x + 0.1, 0.0, c.h_m)
        c.rect(x - 0.008, 0.22, x + 0.008, c.h_m, mul=0.78)     # panel joint
    c.rect(0, c.h_m - 0.04, c.w_m, c.h_m, mul=0.7)
    rain(c, 0, c.w_m, c.h_m, 1.4, 0.15, s0 + 2)
    K.cables(c, s0 + 3, n=1, zlo=2.0, zhi=2.3, sag=0.1)


@band
def tw_gh_a(c: Canvas, b, var):
    _ghetto(c, b, var, dict(blind=0.3, ac=0.10, stripe=True))


@band
def tw_gh_b(c: Canvas, b, var):
    _ghetto(c, b, var, dict(blind=0.6, ac=0.25, stripe=True))


@band(period=2)
def tw_lobby(c: Canvas, b, var):
    """Podium of a tower: a double-height glazed lobby with a pale stone column on each bay line, a canopy and
    planters, a concierge desk lit behind the glass."""
    s0 = _seed(c, "lb")
    P.plaster(c, s0, mottle=0.03, streak=0.05, relief=0.002, grime_bottom=0.1)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "lbk", k)
        P.stone_panels(c, x - 0.25, 0.0, x + 0.25, c.h_m, (0.70, 0.67, 0.62), s, pw=0.5, ph=0.7)
        if k % 2 == 0:
            P.shopfront(c, x + 0.45, 0.3, x + 2.55, 3.0, s, frame_col=P.ALU_BRONZE, door=bool(var(k, "dr") > 0.4), mullions=2, lit=0.7)
        else:
            P.window(c, x + 0.5, 0.9, x + 2.5, 3.0, s, nx=2, frame_col=P.ALU, depth=0.16)
            bars_grille(c, x + 0.45, 0.85, x + 2.55, 3.05, 0.14, GRILLE, 0.1, rails=2)
        P.foliage(c, x + 0.4, 0.0, x + 1.4, 0.5, int(var(k, "fs") * 1e6), 0.85, height=0.15)
    c.rect(0, 3.1, c.w_m, 3.3, color=P.scale(P.WALL, 0.9), height=0.4)
    P.shade_band(c, 0, c.w_m, 3.1, 0.5, 0.5)
    grime(c, 0, 0, c.w_m, 1.0, 0.12, s0 + 1, 0.5)


@band
def tw_podium(c: Canvas, b, var):
    """Residential podium over parking: louvred vent grilles and a steel gate to the ramp, a small shop with a
    roller shutter, a fenced garden strip; the dirt of a busy avenue."""
    s0 = _seed(c, "pd")
    P.plaster(c, s0, mottle=0.04, streak=0.06, relief=0.002, grime_bottom=0.15)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "pdk", k)
        m = var(k, "kind")
        if m < 0.35:
            P.metal_gate(c, x + 0.3, 0.0, x + 2.7, 2.5, P.pick(K.GATE_COLOURS, 0, var(k, "gc")), s, rib=0.14, height=0.03)
        elif m < 0.7:
            P.louvred(c, x + 0.3, 0.8, x + 2.7, 2.8, (0.72, 0.73, 0.72), s, slat=0.06)
            P.railing(c, x + 0.1, x + 2.9, 0.0, 0.8, 0.12, 0.016, 0.04, color=GRILLE, height=0.2)
        else:
            behind = P.shop_interior(c, x + 0.3, 0.1, x + 2.7, 2.6, s, 0.4)
            P.roller_shutter(c, x + 0.3, 0.1, x + 2.7, 2.6, down=0.4 + 0.6 * var(k, "dn"), seed=s, box=0.25, behind=behind)
            P.sign(c, x + 0.2, 2.75, x + 2.8, 3.3, P.pick(P.SIGNS, 0, var(k, "sg")), s, height=0.08)
    grime(c, 0, 0, c.w_m, 1.4, 0.18, s0 + 1, 0.5)
    K.graffiti(c, 0, c.w_m, 0.2, 1.5, s0 + 2, n=2, scale_m=0.7)
    rain(c, 0, c.w_m, c.h_m, 1.0, 0.12, s0 + 3)


@band(period=2)
def tw_side(c: Canvas, b, var):
    """The blank end of a tower: painted concrete with long rain streaks, an occasional stair window, a vertical
    joint every 3 m, slab lines."""
    s0 = _seed(c, "sd")
    P.plaster(c, s0, mottle=0.05, streak=0.10, relief=0.002)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "sdk", k)
        c.rect(x - 0.01, 0, x + 0.01, c.h_m, mul=0.75)
        if k % 2 == 0:
            P.slider(c, x + 1.2, 0.9, x + 1.8, 1.9, s, panes=1, interior="net", sill=False)
    c.rect(0, 0, c.w_m, 0.04, mul=0.7)
    rain(c, 0, c.w_m, c.h_m, 2.2, 0.22, s0 + 1)


@band
def tw_top(c: Canvas, b, var):
    """Top floor: windows as below but a recessed terrace with a railing and pergola posts, the parapet cap."""
    s0 = _seed(c, "tp")
    P.plaster(c, s0, mottle=0.03, streak=0.05, relief=0.002)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "tpk", k)
        P.dark_room(c, x + 0.1, 0.0, x + 2.9, 2.3, s, depth=-0.6, tone=1.8)
        P.slider(c, x + 0.45, 0.1, x + 2.55, 2.25, s, panes=3, depth=0.4, sill=False)
        P.railing(c, x + 0.1, x + 2.9, 0.0, 1.05, 0.12, 0.016, 0.04, color=(0.74, 0.75, 0.76), height=0.2)
        c.rect(x + 0.05, 0.0, x + 0.15, 2.3, color=P.scale(P.WALL, 0.95), height=0.25)
    K.coping(c, c.h_m - 0.3, h=0.3, proj=0.12)
    rain(c, 0, c.w_m, c.h_m - 0.3, 1.0, 0.12, s0 + 1)
