"""Bands of sheet bne_urbiq_scl_lm_lx_a (task landmarks_e): the Edificios Turri's storeys and rooftop boards, the Facultad
de Derecho's red base and beige upper storeys, the Puente Pio Nono's green edge girder. Drawn from the user's aerial
of the Turri blocks and Commons photos of the faculty and the bridge (data/landmark_refs/turri, lx_e), for looking
only. Walls near-white (the part's band_color tints them). The boards are invented colour fields: no brands, no text.
Every random choice is a hash of the canvas seed."""
import math

from urbiq.textures import prims as P
from urbiq.textures.bands import old_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas

CREAM = (0.95, 0.93, 0.88)
RED = (0.72, 0.42, 0.40)
GREEN = (0.13, 0.27, 0.20)
POSTER = ((0.85, 0.22, 0.18), (0.18, 0.32, 0.62), (0.95, 0.78, 0.20), (0.15, 0.55, 0.42), (0.92, 0.92, 0.90),
          (0.30, 0.18, 0.45), (0.95, 0.55, 0.15))


# ---------------------------------------------------------------------------------------------------- Turri

@band
def lx_turri_upper(c: Canvas, b, var):
    """One upper storey: cream render, per bay a tall window with a French balcony and an iron rail; some blinds
    closed, an AC unit here and there, streaks under the sills, a faint slab line."""
    s = _seed(c, "tu")
    P.plaster(c, s, base=CREAM, mottle=0.035, streak=0.05)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "tb", k)
        x0, x1 = x + 0.75, x + w - 0.75
        P.window(c, x0, 0.25, x1, 2.45, sk, depth=0.22, nx=2, frame_col=P.ALU,
                 interior="blind" if var(k, "bl") < 0.3 else "auto", sill=False)
        P.railing(c, x0 - 0.05, x1 + 0.05, 0.25, 1.15, 0.11, 0.016, 0.03, color=P.IRON, height=0.12)
        c.rect(x0 - 0.12, 0.18, x1 + 0.12, 0.27, color=P.scale(CREAM, 0.97), height=0.1)
        P.streaks(c, x0, x1, 0.18, 0.9, 0.12, sk)
        if var(k, "ac") < 0.25:
            P.ac_unit(c, x1 + 0.08, 1.4, sk, w=0.6, h=0.42)
    c.rect(0, 2.88, c.w_m, 3.0, mul=0.9, height=0.03)
    K.dirt(c, 0, 0, c.w_m, 0.4, 0.04, s + 1, size=0.8, fade_up=0.4)


@band
def lx_turri_shops(c: Canvas, b, var):
    """The ground storey: a render pier per bay, a lit shopfront under a blank sign board and its shutter box."""
    s = _seed(c, "ts")
    P.plaster(c, s, base=CREAM, mottle=0.04, streak=0.04)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "sb", k)
        x0, x1 = x + 0.45, x + w - 0.45
        P.shopfront(c, x0, 0.05, x1, 3.0, sk, door=var(k, "dr") < 0.7, mullions=2)
        c.rect(x0, 3.0, x1, 3.25, color=P.GALV, height=0.06)
        P.sign(c, x0 + 0.1, 3.35, x1 - 0.1, 4.15, P.pick(P.SIGNS, sk, "col"), sk)
    c.rect(0, 4.3, c.w_m, 4.5, color=P.scale(CREAM, 0.95), height=0.08)
    K.dirt(c, 0, 0, c.w_m, 1.0, 0.08, s + 2, size=0.8, fade_up=1.0)


@band
def lx_board(c: Canvas, b, var):
    """A rooftop billboard: an invented poster (a ground colour, a big shape, a band) in a steel frame, lamp arms on
    the top rail. Each bay is one board."""
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "bd", k)
        g = P.pick(POSTER, sk, "g")
        a = P.pick([q for q in POSTER if q != g], sk, "a")
        c.rect(x, 0, x + w, c.h_m, color=P.scale(P.STEEL_DARK, 1.2), height=0.0)
        x0, x1, z0, z1 = x + 0.25, x + w - 0.25, 0.35, c.h_m - 0.55
        c.rect(x0, z0, x1, z1, color=g, height=0.05, rough=0.5)
        style = k % 3
        if style == 0:                                  # a disc and a band
            r = (z1 - z0) * 0.32
            cx, cz = x0 + (x1 - x0) * 0.7, (z0 + z1) / 2
            for i in range(24):
                h = r * math.sqrt(max(0.0, 1 - ((i + 0.5) / 12 - 1) ** 2))
                zz = cz - r + 2 * r * i / 24
                c.rect(cx - h, zz, cx + h, zz + 2 * r / 24 + 0.01, color=a)
            c.rect(x0, z0 + 0.5, x0 + (x1 - x0) * 0.5, z0 + 1.1, color=P.scale(a, 0.8))
        elif style == 1:                                # a diagonal split
            for i in range(30):
                u = i / 30
                c.rect(x0 + (x1 - x0) * u, z0, x0 + (x1 - x0) * (u + 1 / 30), z0 + (z1 - z0) * (1 - u) * 0.9, color=a)
        else:                                           # stripes and a block
            for i in range(4):
                c.rect(x0, z0 + 0.4 + i * 0.6, x0 + (x1 - x0) * 0.45, z0 + 0.7 + i * 0.6, color=a)
            c.rect(x0 + (x1 - x0) * 0.55, z0 + 0.4, x1 - 0.6, z1 - 0.4, color=P.scale(a, 0.85))
        P.frame(c, x0, z0, x1, z1, 0.1, P.GALV, 0.08)
        for i in range(4):                              # lamp arms
            lx = x0 + (x1 - x0) * (i + 0.5) / 4
            c.rect(lx - 0.05, z1, lx + 0.05, c.h_m - 0.1, color=P.IRON, height=0.1)
            c.rect(lx - 0.3, c.h_m - 0.25, lx + 0.3, c.h_m - 0.05, color=P.GALV, height=0.12)


# ---------------------------------------------------------------------------------------------------- Derecho

@band
def lx_der_lo(c: Canvas, b, var):
    """The faculty's base: dusty-red render with fine joint lines, a tall round-arched steel window per bay."""
    s = _seed(c, "dl")
    P.plaster(c, s, base=RED, mottle=0.05, streak=0.05)
    for z in (1.5, 3.0, 4.5):
        c.rect(0, z - 0.01, c.w_m, z + 0.01, mul=0.88)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "da", k)
        cx, hw, zs = x + w / 2, 1.6, 3.4
        P.window(c, cx - hw, 0.6, cx + hw, zs, sk, depth=0.35, nx=4, nz=3, frame_col=P.STEEL_DARK, sill=False)
        for i in range(16):                             # the round head in strips
            a0 = math.pi * i / 16
            xa = cx + hw * math.cos(a0 + math.pi / 16)
            hz = hw * math.sin(a0 + math.pi / 32)
            c.rect(min(cx, xa) if i < 8 else cx, zs, max(cx, xa) if i < 8 else xa, zs + hz,
                   color=P.GLASS_IN, height=-0.35)
        P.bars(c, cx - hw, zs, cx + hw, zs + hw, 3, 1, 0.04, P.STEEL_DARK, -0.3)
        P.light_fitting(c, x + 0.6, 3.0, sk)
    c.rect(0, 5.25, c.w_m, 5.5, color=P.scale(CREAM, 0.9), height=0.1)
    K.dirt(c, 0, 0, c.w_m, 0.8, 0.08, s + 3, size=0.8, fade_up=0.8)


@band
def lx_der_hi(c: Canvas, b, var):
    """Upper storeys: beige render, a pair of deep-set steel windows per bay over a recessed spandrel strip."""
    s = _seed(c, "dh")
    P.plaster(c, s, base=(0.90, 0.87, 0.78), mottle=0.04, streak=0.06)
    for k, x, w in bays(c, b.bays):
        sk = _seed(c, "dw", k)
        for j in (0, 1):
            x0 = x + 1.4 + j * (w / 2 - 0.6)
            P.window(c, x0, 0.9, x0 + 1.6, 3.1, sk + j, depth=0.3, nx=2, nz=2, frame_col=P.STEEL_DARK)
        c.rect(x + 1.2, 0.3, x + w - 1.2, 0.75, mul=0.85, height=-0.06)
    P.streaks(c, 0, c.w_m, c.h_m, 2.0, 0.08, s + 1)


# ---------------------------------------------------------------------------------------------------- Pio Nono

@band
def lx_pio_fascia(c: Canvas, b, var):
    """The bridge's edge girder: dark green steel, a top flange, diagonal stiffeners every 1.5 m, rivet lines, a
    white strip of the soffit at the bottom, dirt streaks."""
    s = _seed(c, "pf")
    c.rect(0, 0, c.w_m, c.h_m, color=GREEN, height=0.0, rough=0.45)
    c.rect(0, 0, c.w_m, 0.22, color=(0.88, 0.88, 0.85), height=-0.1)
    c.rect(0, c.h_m - 0.18, c.w_m, c.h_m, color=P.scale(GREEN, 1.15), height=0.06)
    n = round(c.w_m / 1.5)
    for i in range(n):
        x0 = i * 1.5
        for j in range(12):
            u = (j + 0.5) / 12
            zz = 0.3 + 1.0 * u
            xx = x0 + 0.15 + 1.2 * (u if i % 2 == 0 else 1 - u)
            c.rect(xx - 0.05, zz - 0.05, xx + 0.05, zz + 0.05, color=P.scale(GREEN, 1.25), height=0.03)
        c.rect(x0 - 0.03, 0.22, x0 + 0.03, c.h_m - 0.18, color=P.scale(GREEN, 1.2), height=0.04)
    for z in (0.3, c.h_m - 0.25):
        for i in range(int(c.w_m / 0.15)):
            c.rect(i * 0.15, z - 0.012, i * 0.15 + 0.024, z + 0.012, mul=1.3, height=0.01)
    P.streaks(c, 0, c.w_m, c.h_m - 0.18, 1.2, 0.12, s)
