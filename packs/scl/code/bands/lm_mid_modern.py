"""Torre Telefónica, the GAM and the Villavicencio tower: their own bands in their real colours (sheet
bne_urbiq_scl_lm_mid_b). References: data/reference/landmarks/{telefonica,gam}, out/lm_mid/observations_*.md."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.bands import lm_mid_util as U
from urbiq.textures.canvas import Canvas, F, sd_segment

STEEL_WHITE = (0.88, 0.90, 0.92)
ALU = (0.78, 0.79, 0.81)
GREEN_GLASS = (0.20, 0.42, 0.40)


def _mirror(c: Canvas, x0, z0, x1, z1, seed, floor=3.78, pane=1.65, base=(0.48, 0.58, 0.72)):
    """Reflective blue-silver curtain wall: sky gradient and clouds, a darker spandrel at each floor line, thin
    mullions; the panes vary a little."""
    col = U.rgb(base)

    def f(X, Z):
        i = np.floor((X - x0) / pane).astype(np.int64) % 997
        j = np.floor((Z - z0) / floor).astype(np.int64) % 997
        t = 1 + 0.07 * (noise.hash01(i, j, seed) - 0.5)
        cl = noise.fbm_at(X, Z, 3.0, 1.5, seed + 1, 4, c.w_m)
        v = (Z - z0) / max(z1 - z0, 1e-3)
        lz = np.mod(Z - z0, floor)
        spd = lz < 0.8
        out = col * (t * (0.88 + 0.18 * v + 0.12 * cl))[..., None]
        return np.where(spd[..., None], out * 0.72, out).astype(F)
    c.rect(x0, z0, x1, z1, color=f, height=-0.05, rough=0.05)
    n = max(1, int(round((x1 - x0) / pane)))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        c.rect(x - 0.025, z0, x + 0.025, z1, color=(0.80, 0.82, 0.85), height=0.0, rough=0.3)
    z = z0
    while z <= z1 + 1e-6:
        c.rect(x0, z - 0.03, x1, z + 0.03, color=(0.80, 0.82, 0.85), height=0.0, rough=0.3)
        z += floor


@band
def tf_glass(c: Canvas, b, var):
    """One diamond of the screen: mirror glass, five floors, and the white steel X of the bracing from corner to
    corner (the bays stack into the lattice of diamonds)."""
    w, h = c.w_m, c.h_m
    P.plaster(c, 1)
    _mirror(c, 0, 0, w, h, _seed(c, "glass"), floor=h / 5)
    for (xa, za, xb, zb) in ((0, 0, w, h), (0, h, w, 0)):
        c.shape(lambda X, Z, xa=xa, za=za, xb=xb, zb=zb: sd_segment(X, Z, xa, za, xb, zb, 0.24),
                0, 0, w, h, color=STEEL_WHITE, height=0.35, rough=0.4)
        c.shape(lambda X, Z, xa=xa, za=za, xb=xb, zb=zb: sd_segment(X, Z, xa, za, xb, zb, 0.07),
                0, 0, w, h, mul=1.06)
    # (the members' ends wrap round the band's corners into the next diamonds)
    for (xa, za, xb, zb) in ((w, 0, 2 * w, h), (-w, h, 0, 0), (w, h, 2 * w, 0), (-w, 0, 0, h)):
        c.shape(lambda X, Z, xa=xa, za=za, xb=xb, zb=zb: sd_segment(X, Z, xa, za, xb, zb, 0.24),
                -0.5, 0, w + 0.5, h, color=STEEL_WHITE, height=0.35, rough=0.4)


@band
def tf_truss(c: Canvas, b, var):
    """The recessed storey half-way up: dark interior behind white trusses (chords top and bottom, a W of
    diagonals)."""
    w, h = c.w_m, c.h_m
    P.plaster(c, 2)
    c.full(color=(0.10, 0.11, 0.12), height=-0.8, rough=0.3)
    _mirror(c, 0, 0.6, w, h - 0.6, _seed(c, "glass"), floor=h, base=(0.22, 0.26, 0.32))
    for z in (0.0, h - 0.55):
        c.rect(0, z, w, z + 0.55, color=STEEL_WHITE, height=0.2, rough=0.4)
    n = 4
    for i in range(n):
        xa, xb = w * i / n, w * (i + 1) / n
        za, zb = (0.5, h - 0.5) if i % 2 == 0 else (h - 0.5, 0.5)
        c.shape(lambda X, Z, xa=xa, za=za, xb=xb, zb=zb: sd_segment(X, Z, xa, za, xb, zb, 0.18),
                xa - 0.3, 0, xb + 0.3, h, color=STEEL_WHITE, height=0.15, rough=0.4)
        c.rect(xa - 0.15, 0.5, xa + 0.15, h - 0.5, color=P.scale(STEEL_WHITE, 0.95), height=0.15)


@band
def tf_body(c: Canvas, b, var):
    """The silver 'phone body': aluminium panels, a slot of green glass interrupted every few floors."""
    w, h = c.w_m, c.h_m
    P.plaster(c, 3)
    U.ashlar(c, 0, 0, w, h, ALU, _seed(c, "alu"), bw=1.6, bh=h / 10, joint=0.02, depth=0.01, tone=0.03)
    c.full(mul=lambda X, Z: 1 + 0.04 * noise.fbm_at(X, Z, 4.0, 4.0, 7, 3, w))
    x0, x1 = w * 0.30, w * 0.30 + 2.2
    for z0, z1 in ((0.4, h * 0.62), (h * 0.70, h - 0.4)):
        c.rect(x0 - 0.15, z0 - 0.15, x1 + 0.15, z1 + 0.15, mul=0.55, height=-0.3)
        _mirror(c, x0, z0, x1, z1, _seed(c, "slot", z0), floor=h / 5, pane=0.55, base=GREEN_GLASS)
    # a narrow second slot near the edge, and the corner reveal
    _mirror(c, w - 1.3, 0.4, w - 0.6, h - 0.4, _seed(c, "slot2"), floor=h / 5, pane=0.7, base=(0.30, 0.36, 0.42))
    c.rect(0, 0, 0.08, h, mul=0.7)


@band(period=2)
def tf_podium(c: Canvas, b, var):
    """The podium's office floors: a white aluminium spandrel and a dark ribbon window; bay 1 with blinds down."""
    w, h = c.w_m, c.h_m
    P.plaster(c, 4)
    c.full(color=(0.86, 0.87, 0.88), rough=0.4)
    fh = h / 2
    for f in range(2):
        zb = f * fh
        zw0, zw1 = zb + 1.25, zb + fh - 0.35
        for k in range(2):
            x0 = k * w / 2
            c.rect(x0, zw0, x0 + w / 2, zw1, mul=0.6, height=-0.35)
            _mirror(c, x0, zw0 + 0.05, x0 + w / 2, zw1 - 0.05, _seed(c, "win", k, f), floor=fh, pane=1.5,
                    base=(0.28, 0.33, 0.38))
            if (k + f) % 2 == 1:
                c.rect(x0 + 1.5, zw1 - 1.2, x0 + 4.5, zw1 - 0.05, color=(0.75, 0.74, 0.70), height=-0.3)
        c.rect(0, zw1, w, zw1 + 0.08, mul=0.6)
        P.shade_band(c, 0, w, zw1, 0.4, 0.3)
        c.rect(0, zb, w, zb + 0.04, mul=0.7)


def _perforated(c: Canvas, x0, z0, x1, z1, seed, dens=0.5, pitch=0.07, r=0.018):
    """Corten panels over a dark void, perforated with a dot grid whose density varies by panel."""
    base = U.rgb(U.CORTEN)

    def f(X, Z):
        i = np.floor((X - x0) / 1.2).astype(np.int64) % 997
        j = np.floor((Z - z0) / 2.4).astype(np.int64) % 997
        t = noise.hash01(i, j, seed)
        n = noise.fbm_at(X, Z, 0.4, 0.4, seed + 1, 4, c.w_m)
        st = noise.fbm_at(X, Z, 0.05, 1.5, seed + 2, 3, c.w_m)
        col = base * (0.85 + 0.3 * t)[..., None] * (1 + 0.12 * n + 0.08 * st)[..., None]
        gx = np.mod(X - x0, pitch) - pitch / 2
        gz = np.mod(Z - z0, pitch) - pitch / 2
        holes = (np.hypot(gx, gz) < r) & (noise.hash01(i, j, seed + 3) < dens)
        return np.where(holes[..., None], np.array([0.05, 0.045, 0.04], F), col).astype(F)
    c.rect(x0, z0, x1, z1, color=f, height=0.0, rough=0.8)
    x = x0
    while x < x1 - 1e-6:
        c.rect(x - 0.01, z0, x + 0.01, z1, mul=0.4)
        x += 1.2
    z = z0
    while z < z1 - 1e-6:
        c.rect(x0, z - 0.01, x1, z + 0.01, mul=0.4)
        z += 2.4


@band(period=2)
def gam_fascia(c: Canvas, b, var):
    """The big roof's edge: a perforated corten screen with the steel trusses (V diagonals) showing through, a
    row of small box parapets on top."""
    w, h = c.w_m, c.h_m
    P.plaster(c, 5)
    c.full(color=(0.07, 0.06, 0.05), height=-0.5, rough=0.8)
    bw = w / 2
    # the trusses behind
    for k in range(2):
        xa = k * bw
        for (x0, z0, x1, z1) in ((xa, h - 0.6, xa + bw / 2, 0.4), (xa + bw / 2, 0.4, xa + bw, h - 0.6)):
            c.shape(lambda X, Z, x0=x0, z0=z0, x1=x1, z1=z1: sd_segment(X, Z, x0, z0, x1, z1, 0.30),
                    x0 - 0.5, 0, x1 + 0.5, h, color=P.scale(U.CORTEN, 0.75), height=-0.2)
    # the screen over them: dense perforation (the trusses read as darker ghosts)
    base = U.rgb(U.CORTEN)

    def screen(X, Z):
        n = noise.fbm_at(X, Z, 0.5, 0.5, 11, 4, w)
        gx = np.mod(X, 0.09) - 0.045
        gz = np.mod(Z, 0.09) - 0.045
        hole = np.hypot(gx, gz) < 0.03
        return np.where(hole, 0.0, 1.0) * (0.8 + 0.2 * n)
    reg = c.region(0, 0.3, w, h - 0.4)
    m = screen(reg.X, reg.Z)
    cur = c.rgb[reg.ix]
    col = base * (1 + 0.15 * noise.fbm_at(reg.X, reg.Z, 0.6, 0.6, 13, 3, w))[..., None]
    c.rgb[reg.ix] = cur * (1 - m[..., None] * 0.7) + col * (m[..., None] * 0.7)
    for k in range(int(round(w / 1.2))):
        x = k * 1.2
        c.rect(x - 0.015, 0.3, x + 0.015, h - 0.4, mul=0.5)
    # top: the boxes along the parapet, bottom: the steel edge
    c.rect(0, h - 0.4, w, h, color=P.scale(U.CORTEN, 0.8), height=0.1)
    for k in range(int(round(w / 0.6))):
        x = (k + 0.25) * 0.6
        c.rect(x, h - 0.4, x + 0.3, h, color=P.scale(U.CORTEN, 1.1), height=0.15)
    c.rect(0, 0, w, 0.3, color=P.scale(U.CORTEN_DARK, 1.0), height=0.1)
    P.streaks(c, 0, w, 0.3, 0.3, 0.1, _seed(c, "streak"))


@band(period=2)
def gam_front(c: Canvas, b, var):
    """The volumes under the roof: bay 0 perforated corten over a glazed ground floor; bay 1 a glass box framed in
    white over corten."""
    w, h = c.w_m, c.h_m
    P.plaster(c, 6)
    bw = w / 2
    _perforated(c, 0, 0, w, h, _seed(c, "corten"), dens=0.55)
    # bay 0: shop windows at the ground, a 'pixel' pattern of denser holes above
    _mirror(c, 0.6, 0.0, bw - 0.6, 3.6, _seed(c, "shop"), floor=3.6, pane=2.0, base=(0.30, 0.34, 0.36))
    c.rect(0.6, 3.6, bw - 0.6, 3.9, color=(0.20, 0.20, 0.21), height=0.05)
    for i in range(6):
        for j in range(4):
            if noise.h01("gam pix", i, j) < 0.45:
                x0, z0 = 1.2 + i * 1.8, 5.0 + j * 2.0
                c.rect(x0, z0, x0 + 1.2, z0 + 1.6, mul=0.7)
    # bay 1: a glass box in a thick white frame, standing proud
    x0, x1 = bw + 2.0, w - 2.0
    c.rect(x0 - 0.6, 3.5, x1 + 0.6, h - 1.0, color=(0.90, 0.90, 0.88), height=0.6, rough=0.6)
    _mirror(c, x0, 4.1, x1, h - 1.6, _seed(c, "box"), floor=4.0, pane=2.0, base=(0.42, 0.50, 0.58))
    c.rect(x0 - 0.6, 3.5, x1 + 0.6, 3.65, mul=0.7)
    _mirror(c, bw + 0.6, 0.0, w - 0.6, 3.2, _seed(c, "shop2"), floor=3.2, pane=2.0, base=(0.28, 0.32, 0.34))
    P.shade_band(c, 0, w, h, 2.0, 0.35)        # under the big roof


@band
def gv_tower(c: Canvas, b, var):
    """Villavicencio: two floors of a face: dark glass behind close bronze-brown precast fins, the slab edges, and
    the concrete spine up the middle of the face."""
    w, h = c.w_m, c.h_m
    P.plaster(c, 7)
    c.full(color=(0.10, 0.10, 0.10), height=-0.6, rough=0.2)
    _mirror(c, 0, 0, w, h, _seed(c, "glass"), floor=h / 2, pane=1.8, base=(0.26, 0.25, 0.23))
    fin = (0.42, 0.34, 0.26)
    n = int(round(w / 0.9))
    for i in range(n):
        x = (i + 0.5) * w / n
        c.rect(x - 0.13, 0, x + 0.13, h, color=fin, height=0.25, rough=0.8)
        c.rect(x + 0.06, 0, x + 0.13, h, mul=0.7)
    for z in (0.0, h / 2):
        c.rect(0, z, w, z + 0.35, color=P.scale(fin, 1.1), height=0.3)
    cx = w / 2
    P.concrete(c, cx - 1.6, 0, cx + 1.6, h, _seed(c, "spine"), color=(0.62, 0.60, 0.56), height=0.4)
    c.rect(cx + 1.5, 0, cx + 1.6, h, mul=0.7)
    c.full(mul=lambda X, Z: 1 - 0.08 * np.clip(noise.fbm_at(X, Z, 0.3, 2.0, 9, 3, w), 0, 1))


@band
def gv_crown(c: Canvas, b, var):
    """Its open top storey under the copper-orange roof plate: columns, a recessed glazed floor, the spine."""
    w, h = c.w_m, c.h_m
    P.plaster(c, 8)
    c.full(color=(0.12, 0.12, 0.12), height=-1.2, rough=0.3)
    _mirror(c, 1.5, 0.3, w - 1.5, h - 0.6, _seed(c, "glass"), floor=h, pane=1.2, base=(0.30, 0.30, 0.28))
    for x in (0.0, w):
        c.rect(x - 0.6, 0, x + 0.6, h, color=(0.60, 0.58, 0.54), height=0.2)
    cx = w / 2
    P.concrete(c, cx - 1.6, 0, cx + 1.6, h, _seed(c, "spine"), color=(0.62, 0.60, 0.56), height=0.4)
    P.shade_band(c, 0, w, h, 1.2, 0.5)
