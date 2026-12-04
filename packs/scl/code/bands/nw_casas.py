"""Two house types of the middle-income comunas (bne_urbiq_scl_casa50, bne_urbiq_scl_condo).

casa50: 1950s-70s detached and paired houses of Nunoa, La Reina, Macul, Providencia south: stucco, a picture
window, a laja (split flagstone) panel at the porch, a garage, shutters on the upper floor, a clipped hedge at the
foot. Two 5 m bays alternate (door side / garage-or-window side), period 2.

condo: the gated-condominium houses of the 2000s-2020s (Puente Alto, La Florida, Penalolen): every 6 m bay is one
identical house, a sectional garage door and a front door under a lintel below, two windows above. Almost nothing
varies: that is the look. Families differ in cladding (smooth render, or fibre-cement lap siding with a stone
veneer base)."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import grime, rain
from urbiq.textures.bands import low_kit as K
from urbiq.textures.canvas import Canvas

LAJA = (0.62, 0.52, 0.40)
HEDGE = (0.14, 0.27, 0.11)
SHUTTER = (P.WOOD_GREEN, P.WOOD_DARK, (0.85, 0.84, 0.80), (0.20, 0.30, 0.45), P.WOOD_RED)
GARAGE = ((0.88, 0.87, 0.84), (0.50, 0.32, 0.20), (0.45, 0.47, 0.48), (0.30, 0.42, 0.32))


def _laja(c, x0, z0, x1, z1, s):
    """Split flagstone panel: irregular courses of warm stone with dark joints."""
    def f(X, Z):
        row = np.floor((Z - z0) / 0.16)
        xs = X + 0.21 * (row % 3)
        cell = np.floor(xs / 0.42)
        t = 0.8 + 0.35 * noise.hash01(cell.astype(np.int64) % 4096, row.astype(np.int64) % 64, s)
        m = ((xs - cell * 0.42) < 0.02) | (((Z - z0) - row * 0.16) < 0.02)
        return np.asarray(LAJA, np.float32) * np.where(m, 0.45, t)[..., None]
    c.rect(x0, z0, x1, z1, color=f, height=0.05, rough=0.85)


def _hedge(c, x0, x1, s, h=0.55):
    P.foliage(c, x0, 0.0, x1, h, s, 0.9, color=HEDGE, height=0.15)


def _casa_ground(c: Canvas, b, var, kind):
    s0 = _seed(c, "cg", kind)
    K.wall(c, s0, mottle=0.04, streak=0.05, grime=0.06, relief=0.002)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "cgb", k)
        if k % 2 == 0:                      # the porch side
            if kind == "garage":
                gx0 = x + 0.5
                P.metal_gate(c, gx0, 0.0, gx0 + 3.6, 2.3, P.pick(GARAGE, 0, var(k, "gc")), s, rib=0.16, height=0.03)
            else:
                _laja(c, x + 0.3, 0.0, x + 2.0, 2.5, s)                      # stone panel beside the door
                c.rect(x + 0.2, 2.5, x + 2.1, 2.62, color=P.scale(P.WALL, 0.92), height=0.08)
                P.panelled_door(c, x + 2.2, 0.0, x + 3.2, 2.15, s, color=P.pick((P.WOOD_DARK, P.WOOD_MID, P.WOOD_GREEN), 0, var(k, "dc")), leaves=1)
                c.rect(x + 2.0, 2.2, x + 3.9, 2.32, color=P.scale(P.WALL, 0.95), height=0.2)    # flat canopy
                P.shade_band(c, x + 2.0, x + 3.9, 2.2, 0.3, 0.4)
                P.light_fitting(c, x + 3.5, 1.7, s)
        else:                               # the living room: the picture window
            if kind == "garage" and k == 1:
                P.window(c, x + 0.8, 0.95, x + 2.2, 2.0, s, nx=1, frame_col=P.ALU)
                K.lattice(c, x + 0.72, 0.9, x + 2.28, 2.05)
            else:
                P.window(c, x + 0.6, 0.85, x + 3.6, 2.1, s, depth=0.14, nx=2, nz=0, bar_t=0.04, frame_col=P.ALU)
                if var(k, "rj") < 0.6:
                    P.grille(c, x + 0.55, 0.8, x + 3.65, 2.15, "plain", 0.14, 0.016, color=P.IRON, height=0.07, seed=s)
        if var(k, "hedge") < 0.7:
            _hedge(c, x + 0.1 + 0.4 * var(k, "hx"), x + 1.8 + 1.6 * var(k, "hw"), int(var(k, "fs") * 1e6))
    rain(c, 0, c.w_m, c.h_m, 0.8, 0.08, s0 + 2)
    P.shade_band(c, 0, c.w_m, c.h_m, 0.35, 0.3)


@band(period=2)
def c50_ground_a(c: Canvas, b, var):
    _casa_ground(c, b, var, "porch")


@band(period=2)
def c50_ground_b(c: Canvas, b, var):
    _casa_ground(c, b, var, "porch")
    K.cables(c, _seed(c, "cb"), n=1, zlo=2.3, zhi=2.6, sag=0.1)


@band(period=2)
def c50_garage(c: Canvas, b, var):
    _casa_ground(c, b, var, "garage")


def _casa_up(c: Canvas, b, var, style):
    s0 = _seed(c, "cu", style)
    K.wall(c, s0, mottle=0.04, streak=0.05, grime=0.0, relief=0.002)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "cub", k)
        if k % 2 == 0:
            P.window(c, x + 0.7, 0.75, x + 2.0, 2.0, s, depth=0.12, nx=1, frame_col=P.ALU)
            P.window(c, x + 2.5, 0.75, x + 3.8, 2.0, s + 1, depth=0.12, nx=1, frame_col=P.ALU)
            if style == "b":                # louvred wooden shutters, one often closed
                col = P.pick(SHUTTER, 0, var(k, "sc"))
                for sx in (x + 0.7, x + 2.5):
                    P.louvred(c, sx - 0.5, 0.75, sx - 0.05, 2.0, col, s)
                    P.louvred(c, sx + 1.35, 0.75, sx + 1.8, 2.0, col, s + 1)
        else:                               # a balcony over the garage: railing and a glazed door
            P.dark_room(c, x + 0.4, 0.0, x + 3.8, 2.3, s, depth=-0.5, tone=1.8)
            P.slider(c, x + 0.9, 0.05, x + 3.3, 2.15, s, panes=2, depth=0.25, sill=False)
            P.railing(c, x + 0.3, x + 3.9, 0.0, 0.95, 0.12, 0.016, 0.04, color=P.IRON, height=0.25,
                      style="plain" if style == "a" else "diag")
            if var(k, "pl") > 0.5:
                P.foliage(c, x + 0.5, 0.0, x + 1.2, 0.7, int(var(k, "fs") * 1e6), 0.85, height=0.2)
    c.rect(0, 0, c.w_m, 0.04, mul=0.7)
    rain(c, 0, c.w_m, c.h_m, 1.0, 0.10, s0 + 2)


@band(period=2)
def c50_up_a(c: Canvas, b, var):
    _casa_up(c, b, var, "a")


@band(period=2)
def c50_up_b(c: Canvas, b, var):
    _casa_up(c, b, var, "b")


@band(period=2)
def c50_side(c: Canvas, b, var):
    s0 = _seed(c, "cs")
    K.wall(c, s0, mottle=0.06, streak=0.08, grime=0.10, relief=0.002)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "csb", k)
        if k % 2 == 0:
            P.window(c, x + 1.8, 1.0, x + 3.0, 2.0, s, nx=1, frame_col=P.ALU)
        else:                                # the chimney's soot streak and a gas meter
            c.rect(x + 1.0, 0.0, x + 1.5, 2.8, mul=0.9)
            K.gas_meter(c, x + 3.0, 0.9, s)
    rain(c, 0, c.w_m, c.h_m, 1.5, 0.14, s0 + 2)


# --- the condominium house --------------------------------------------------------------------------------------
def _condo_ground(c: Canvas, b, var, siding: bool):
    s0 = _seed(c, "kg", siding)
    P.plaster(c, s0, mottle=0.02, streak=0.03, relief=0.002)
    if siding:
        K.siding(c, 0, 0.7, c.w_m, c.h_m, (0.93, 0.92, 0.88), s0 + 1, board=0.16, horizontal=True)
        P.stone_panels(c, 0, 0.0, c.w_m, 0.7, (0.55, 0.52, 0.47), s0 + 2, pw=0.5, ph=0.25, joint=0.012, polished=False)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "kgb", k)
        P.metal_gate(c, x + 0.4, 0.0, x + 3.0, 2.2, (0.90, 0.89, 0.86), s, rib=0.55, height=0.02)    # sectional door
        for j in range(1, 4):
            c.rect(x + 0.4, 0.55 * j, x + 3.0, 0.55 * j + 0.012, mul=0.55)
        c.rect(x + 0.35, 2.2, x + 3.05, 2.35, color=P.scale(P.WALL, 0.9), height=0.06)               # lintel
        c.rect(x + 3.6, 0.0, x + 4.7, 2.15, mul=0.75, height=-0.15)
        P.panelled_door(c, x + 3.7, 0.0, x + 4.6, 2.1, s, color=P.WOOD_MID, leaves=1)
        P.slider(c, x + 5.05, 0.9, x + 5.7, 2.0, s + 1, panes=1, interior="net")
        P.light_fitting(c, x + 4.9, 1.9, s)
    c.rect(0, c.h_m - 0.03, c.w_m, c.h_m, mul=0.75)
    rain(c, 0, c.w_m, c.h_m, 0.7, 0.05, s0 + 3)


@band
def cd_ground_a(c: Canvas, b, var):
    _condo_ground(c, b, var, False)


@band
def cd_ground_b(c: Canvas, b, var):
    _condo_ground(c, b, var, True)


def _condo_up(c: Canvas, b, var, siding: bool):
    s0 = _seed(c, "ku", siding)
    P.plaster(c, s0, mottle=0.02, streak=0.03, relief=0.002)
    if siding:
        K.siding(c, 0, 0, c.w_m, c.h_m, (0.93, 0.92, 0.88), s0 + 1, board=0.16, horizontal=True)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "kub", k)
        P.window(c, x + 0.5, 0.8, x + 2.3, 2.05, s, depth=0.12, nx=1, frame_col=(0.88, 0.88, 0.86), interior="curtain")
        P.window(c, x + 3.3, 0.8, x + 4.1, 2.05, s + 1, depth=0.12, nx=0, frame_col=(0.88, 0.88, 0.86), interior="blind")
        P.window(c, x + 4.6, 1.3, x + 5.4, 2.05, s + 2, depth=0.12, nx=0, frame_col=(0.88, 0.88, 0.86), interior="blind")
    c.rect(0, 0, c.w_m, 0.05, mul=0.8)
    P.shade_band(c, 0, c.w_m, c.h_m, 0.3, 0.3)


@band
def cd_up_a(c: Canvas, b, var):
    _condo_up(c, b, var, False)


@band
def cd_up_b(c: Canvas, b, var):
    _condo_up(c, b, var, True)


@band
def cd_side(c: Canvas, b, var):
    s0 = _seed(c, "ks")
    P.plaster(c, s0, mottle=0.03, streak=0.04, relief=0.002)
    for k, x, w in bays(c, b.bays):
        P.window(c, x + 2.0, 1.2, x + 3.2, 2.0, _seed(c, "ksb", k), nx=0, frame_col=(0.88, 0.88, 0.86), interior="blind")
    rain(c, 0, c.w_m, c.h_m, 1.0, 0.06, s0 + 3)
