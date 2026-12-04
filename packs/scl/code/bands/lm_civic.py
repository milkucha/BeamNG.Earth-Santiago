"""The civic landmarks of the Centro (bne_urbiq_scl_lm_civic_a..d): Museo Nacional de Bellas Artes, Correo Central, the
Real Audiencia (Museo Historico Nacional), the Municipalidad, the ex Congreso Nacional, the Teatro Municipal, San
Agustin, the Bolsa de Comercio, the Palacio Errazuriz and the Edificio Ariztia.

Walls, stone and trim are drawn near-white, so each landmark's tint (its YAML `colors`) gives the stone or the
paint: the same band serves the yellow Real Audiencia and the white ex Congreso. Glass, iron, timber, slate, the
dark granite plinths and the Bellas Artes medallions' mosaic keep their own colours.

References (looked at only; MAIN/data/landmark_refs/nNN_<key>/, refs.md in each): Wikimedia Commons photos of each
front. What is drawn is the type of each storey (its bay rhythm, openings, mouldings, ironwork), not any photo."""
import math

import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.bands.lm_mid_util import balustrade, clock, glass_in
from urbiq.textures.canvas import Canvas, sd_arch, sd_circle, sd_poly

W = P.WALL
TRIM = P.scale(W, 1.02)
IRON = (0.07, 0.07, 0.075)
WOOD = (0.28, 0.18, 0.11)
GRANITE = (0.33, 0.33, 0.32)          # the dark plinths (Correo, Municipalidad, San Agustin)
SLATE = (0.27, 0.29, 0.34)
MOSAIC = ((0.78, 0.62, 0.22), (0.20, 0.34, 0.52), (0.62, 0.24, 0.16))


# ------------------------------------------------------------------------------------------------ helpers

def _wall(c, s, grime=0.10, joints=None, rustic=False):
    P.plaster(c, s, base=W, mottle=0.035, streak=0.05, grime_bottom=grime)
    if joints:
        if rustic:
            P.rustication(c, 0, 0, c.w_m, c.h_m, course=joints, groove=0.05, depth=0.04)
        else:
            for z in np.arange(joints, c.h_m, joints):
                c.rect(0, z - 0.008, c.w_m, z + 0.008, mul=0.94)


def _plinth(c, z1, s, color=GRANITE):
    P.stone_panels(c, 0, 0, c.w_m, z1, color, s + 7, pw=1.2, ph=min(z1, 0.6), polished=False, height=0.06)
    c.rect(0, z1 - 0.06, c.w_m, z1, mul=1.08, height=0.08)


def _arch_win(c, cx, z0, zs, w, s, grille=True, frame_t=0.18, keystone=True, inner="dark"):
    """A round-arched window: moulded archivolt, glass in timber, an iron grille, keystone, sill."""
    r = w / 2
    c.shape(lambda X, Z: sd_arch(X, Z, cx - r - frame_t, cx + r + frame_t, z0, zs), cx - r - frame_t - 0.1, z0,
            cx + r + frame_t + 0.1, zs + r + frame_t + 0.1, color=TRIM, height=0.06)
    c.shape(lambda X, Z: sd_arch(X, Z, cx - r, cx + r, z0, zs), cx - r, z0, cx + r, zs + r, color=P.GLASS_IN,
            height=-0.3)
    P.glass(c, cx - r + 0.08, z0 + 0.05, cx + r - 0.08, zs, s, depth=-0.32, interior=inner, refl=0.7)
    c.shape(lambda X, Z: np.maximum(sd_arch(X, Z, cx - r + 0.08, cx + r - 0.08, zs, zs), zs + 0.05 - Z), cx - r,
            zs, cx + r, zs + r, color=(0.13, 0.14, 0.16), height=-0.3)
    c.rect(cx - r, zs - 0.03, cx + r, zs + 0.05, color=WOOD, height=-0.25)
    c.rect(cx - 0.03, z0, cx + 0.03, zs + r - 0.05, color=WOOD, height=-0.25)
    for j in range(1, 4):                               # the fanlight's radiating bars
        a = math.pi * j / 4
        c.shape(lambda X, Z, a=a: np.maximum(np.abs((X - cx) * math.sin(a) - (Z - zs) * math.cos(a)) - 0.02,
                                             zs - Z), cx - r, zs, cx + r, zs + r, color=WOOD, height=-0.26)
    if grille:
        P.grille(c, cx - r + 0.05, z0 + 0.05, cx + r - 0.05, zs, "plain", 0.13, 0.02, color=IRON, height=0.03)
    if keystone:
        P.keystone(c, cx, zs + r + frame_t + 0.15, 0.32, 0.5, 0.12)
    P.sill_ledge(c, cx - r - 0.25, cx + r + 0.25, z0, proj=0.07, seed=s, stain=0.12)


def _rect_win(c, x0, z0, x1, z1, s, head="hood", balcony=None, inner="auto"):
    """A tall window in a moulded surround with a hood, a triangular or segmental pediment (head), and an iron
    balconette or a stone balustrade under it (balcony: "iron" | "stone")."""
    P.surround(c, x0, z0, x1, z1, 0.15, 0.05, ear=0.08)
    P.reveal(c, x0, z0, x1, z1, 0.28, 0.07)
    P.glass(c, x0 + 0.09, z0 + 0.05, x1 - 0.06, z1 - 0.05, s, depth=-0.3, interior=inner)
    P.frame(c, x0 + 0.09, z0 + 0.05, x1 - 0.06, z1 - 0.05, 0.06, WOOD, -0.24)
    xm = (x0 + x1) / 2
    c.rect(xm - 0.03, z0 + 0.05, xm + 0.03, z1 - 0.05, color=WOOD, height=-0.24)
    c.rect(x0 + 0.09, z1 - 0.55, x1 - 0.06, z1 - 0.49, color=WOOD, height=-0.24)
    zt = P.hood(c, x0 - 0.3, x1 + 0.3, z1 + 0.15, 0.22, 0.14)
    if head in ("tri", "seg"):
        P.pediment(c, x0 - 0.3, x1 + 0.3, zt, 0.55 if head == "tri" else 0.4, kind=head)
    if balcony == "iron":
        c.rect(x0 - 0.3, z0 - 0.14, x1 + 0.3, z0, color=TRIM, height=0.3)
        P.streaks(c, x0 - 0.25, x1 + 0.25, z0 - 0.14, 0.7, 0.14, s)
        P.railing(c, x0 - 0.25, x1 + 0.25, z0, z0 + 0.9, 0.11, 0.016, 0.035, color=IRON, height=0.3, style="bulge")
    elif balcony == "stone":
        c.rect(x0 - 0.35, z0 - 0.16, x1 + 0.35, z0, color=TRIM, height=0.3)
        balustrade(c, x0 - 0.3, x1 + 0.3, z0, z0 + 0.85, TRIM, pitch=0.24, height=0.2)
    else:
        P.sill_ledge(c, x0 - 0.12, x1 + 0.12, z0, proj=0.08, seed=s, stain=0.12)


def _pil(c, cx, z0, z1, w=0.55, capital=0.45, fluted=False):
    P.pilaster(c, cx, z0, z1, w=w, proj=0.1, capital=capital, base_h=0.35, fluted=fluted)


def _column(c, cx, z0, z1, r, capital=0.7, fluted=True):
    """A column drawn flat on a wall (half-column): round shading across, flutes, base and capital."""
    def colf(X, Z):
        t = np.clip((X - cx) / r, -1, 1)
        k = 0.78 + 0.3 * np.sqrt(1 - t * t) - 0.08 * t
        return np.asarray(TRIM)[None, None, :] * k[..., None]
    c.rect(cx - r, z0, cx + r, z1, color=colf, height=0.35, rough=0.85)
    if fluted:
        for i in range(-3, 4):
            fx = cx + r * 0.27 * i
            c.rect(fx - 0.02, z0 + 0.5, fx + 0.02, z1 - capital, mul=0.88)
    P.moulding(c, z0, [(0.25, 0.45, 0.45, 0.95, 0.9), (0.15, 0.42, 0.38, 1.03, 0.85)], cx - r * 1.3, cx + r * 1.3)
    zc = z1 - capital
    c.rect(cx - r * 1.15, zc, cx + r * 1.15, z1, color=P.scale(TRIM, 0.97), height=0.4)
    for j in range(2):
        for i in range(5):
            lx = cx - r + (i + 0.5) * 2 * r / 5
            lz = zc + 0.08 + j * capital * 0.4
            c.shape(lambda X, Z, lx=lx, lz=lz: np.hypot((X - lx) / 0.55, Z - lz - 0.1) - 0.1, lx - 0.12, lz,
                    lx + 0.12, lz + 0.26, mul=0.8)
    c.rect(cx - r * 1.3, z1 - 0.1, cx + r * 1.3, z1, color=TRIM, height=0.45)


def _entab(c, z, h=1.0, dentil=True, x0=None, x1=None):
    x0 = 0.0 if x0 is None else x0
    x1 = c.w_m if x1 is None else x1
    z = P.moulding(c, z, [(0.1, 0.02, 0.08, 0.8, 0.95), (h * 0.22, 0.08, 0.08, 1.0, 1.0)], x0, x1)
    c.rect(x0, z, x1, z + h * 0.35, color=P.scale(W, 0.99), height=0.06)
    z += h * 0.35
    if dentil:
        P.dentils(c, x0, x1, z, h=0.1, w=0.07, gap=0.05)
        z += 0.1
    return P.moulding(c, z, [(0.08, 0.2, 0.35, 0.6, 0.9), (h * 0.18, 0.38, 0.38, 1.02, 0.98),
                             (0.06, 0.38, 0.3, 1.05, 0.95)], x0, x1)


def _cartouche(c, cx, cz, w, h):
    """An oval cartouche in a scrolled frame (arms in relief, no lettering)."""
    c.shape(lambda X, Z: np.hypot((X - cx) / (w * 0.62), (Z - cz) / (h * 0.62)) - 1, cx - w, cz - h, cx + w, cz + h,
            color=TRIM, height=0.2)
    c.shape(lambda X, Z: np.hypot((X - cx) / (w * 0.42), (Z - cz) / (h * 0.45)) - 1, cx - w, cz - h, cx + w, cz + h,
            mul=0.9, height=0.12)
    for sg in (-1, 1):
        c.shape(lambda X, Z, sg=sg: np.abs(sd_circle(X, Z, cx + sg * w * 0.62, cz - h * 0.2, w * 0.18)) - 0.04,
                cx - w, cz - h, cx + w, cz + h, mul=0.75, height=0.18)
    c.shape(lambda X, Z: sd_poly(X, Z, [(cx - w * 0.2, cz + h * 0.1), (cx + w * 0.2, cz + h * 0.1),
                                        (cx + w * 0.15, cz - h * 0.25), (cx, cz - h * 0.35),
                                        (cx - w * 0.15, cz - h * 0.25)]), cx - w, cz - h, cx + w, cz + h, mul=0.85,
            height=0.16)


def _tablet(c, x0, z0, x1, z1):
    """A plain inscription tablet (left blank: no lettering)."""
    c.rect(x0, z0, x1, z1, color=P.scale(W, 0.99), height=0.08)
    P.frame(c, x0, z0, x1, z1, 0.06, P.scale(W, 0.84), 0.1)


def _door(c, x0, z0, x1, z1, s, arched=False, iron=False):
    if arched:
        r = (x1 - x0) / 2
        zs = z1 - r
        c.shape(lambda X, Z: sd_arch(X, Z, x0, x1, z0, zs), x0, z0, x1, z1, color=(0.08, 0.07, 0.06), height=-0.4)
        P.panelled_door(c, x0 + 0.1, z0, x1 - 0.1, zs, s, color=WOOD, leaves=2)
        if iron:
            P.grille(c, x0 + 0.1, zs, x1 - 0.1, z1 - 0.1, "plain", 0.12, 0.02, color=IRON, height=0.03)
    else:
        P.panelled_door(c, x0, z0, x1, z1, s, color=WOOD, leaves=2)


def _slate(c, x0, z0, x1, z1, s):
    """Slates seen on a steep mansard face (own colour)."""
    c.rect(x0, z0, x1, z1, color=SLATE, height=-0.05, rough=0.55)
    for z in np.arange(z0, z1, 0.18):
        c.rect(x0, z, x1, z + 0.015, mul=0.75)
    c.rect(x0, z0, x1, z1, mul=lambda X, Z: 0.9 + 0.12 * np.clip(0.5 + P.noise.fbm_at(X, Z, 0.6, 0.4, s, 3, c.w_m),
                                                                      0, 1))


# ------------------------------------------------------------------------------------------------ Bellas Artes

@band
def ba_lower(c: Canvas, b, var):
    """MNBA wings, lower 8 m: granite-grey socle with basement grilles, rusticated piers, a tall arched window over
    a balustered sill per bay, pilasters at the bay lines, the string course."""
    s = _seed(c, "bal")
    _wall(c, s, grime=0.12, joints=0.45, rustic=True)
    _plinth(c, 1.3, s, P.scale(W, 0.78))
    for k, x, w in ((k, k * c.w_m / b.bays, c.w_m / b.bays) for k in range(b.bays)):
        cx = x + w / 2
        c.rect(cx - 1.6, 1.3, cx + 1.6, 7.7, color=P.scale(W, 0.995), height=0.0)      # smooth field round it
        _arch_win(c, cx, 2.4, 5.6, 2.3, s + 11 * k, grille=False, inner="dark")
        balustrade(c, cx - 1.25, cx + 1.25, 1.55, 2.35, TRIM, pitch=0.25, height=0.18)
        P.grille(c, cx - 0.6, 0.35, cx + 0.6, 0.95, "plain", 0.1, 0.02, color=IRON, height=0.03)
        _pil(c, x + 0.35, 1.3, 7.6, 0.7, 0.4)
        _pil(c, x + w - 0.35, 1.3, 7.6, 0.7, 0.4)
    P.string_course(c, 7.6, 0.3, 0.1)
    P.streaks(c, 0, c.w_m, 7.6, 1.6, 0.08, s + 3)


@band
def ba_upper(c: Canvas, b, var):
    """MNBA wings, upper 8 m: a sunk panel per bay with three mosaic medallions and two blank tablets, garlands,
    the pilasters' capitals, the frieze and the dentilled cornice."""
    s = _seed(c, "bau")
    _wall(c, s, grime=0.0, joints=0.45)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        cx = x + w / 2
        c.rect(x + 0.9, 1.0, x + w - 0.9, 4.6, color=P.scale(W, 0.97), height=-0.04)
        P.frame(c, x + 0.9, 1.0, x + w - 0.9, 4.6, 0.12, TRIM, 0.08)
        for i, dx in enumerate((-1.75, 0.0, 1.75)):
            mx = cx + dx
            c.shape(lambda X, Z, mx=mx: sd_circle(X, Z, mx, 2.8, 0.62), mx - 0.7, 2.1, mx + 0.7, 3.5, color=TRIM,
                    height=0.15)
            col = MOSAIC[(i + k) % 3]
            c.shape(lambda X, Z, mx=mx: sd_circle(X, Z, mx, 2.8, 0.46), mx - 0.5, 2.3, mx + 0.5, 3.3, color=col,
                    height=0.1, rough=0.3)
            c.shape(lambda X, Z, mx=mx: sd_circle(X, Z, mx - 0.1, 2.9, 0.2), mx - 0.5, 2.3, mx + 0.5, 3.3,
                    mul=1.25)
        for dx in (-0.88, 0.88):
            _tablet(c, cx + dx - 0.35, 1.5, cx + dx + 0.35, 1.95)
        for j in range(6):                              # a garland across the top of the panel
            gx = x + 1.2 + j * (w - 2.4) / 5
            c.shape(lambda X, Z, gx=gx: np.abs(sd_circle(X, Z, gx, 4.55, 0.38)) - 0.06, gx - 0.45, 4.0, gx + 0.45,
                    4.55, mul=0.86, height=0.1)
        _pil(c, x + 0.35, 0.0, 5.3, 0.7, 0.6)
        _pil(c, x + w - 0.35, 0.0, 5.3, 0.7, 0.6)
    _entab(c, 5.3, 2.1)
    P.streaks(c, 0, c.w_m, 5.3, 1.4, 0.10, s + 5)


@band
def ba_portal(c: Canvas, b, var):
    """MNBA central pavilion front (20 m, one face): paired giant columns each side, the great arched portal
    with its carved archivolt, the glazed fan and iron door, the blank frieze tablet, the cornice."""
    s = _seed(c, "bap")
    _wall(c, s, grime=0.1, joints=0.45)
    _plinth(c, 1.3, s, P.scale(W, 0.78))
    for cx in (2.2, 3.9, 16.1, 17.8):
        _column(c, cx, 1.3, 13.2, 0.62, 1.0)
    for x0 in (0.0, 18.9):
        c.rect(x0, 1.3, x0 + 1.1, 13.2, color=P.scale(W, 0.98), height=0.05)
    cx, r, zs = 10.0, 3.0, 9.0
    c.shape(lambda X, Z: sd_arch(X, Z, cx - r - 0.9, cx + r + 0.9, 1.3, zs), cx - r - 1.0, 1.3, cx + r + 1.0,
            zs + r + 1.0, color=TRIM, height=0.2)
    for i in range(40):                                 # the carved archivolt: leafy bosses round it
        a = math.pi * (i + 0.5) / 40
        bx, bz = cx + math.cos(a) * (r + 0.45), zs + math.sin(a) * (r + 0.45)
        c.shape(lambda X, Z, bx=bx, bz=bz: sd_circle(X, Z, bx, bz, 0.16), bx - 0.2, bz - 0.2, bx + 0.2, bz + 0.2,
                mul=0.82, height=0.28)
    for sg in (-1, 1):
        for zz in np.arange(1.6, zs, 0.42):
            bx = cx + sg * (r + 0.45)
            c.shape(lambda X, Z, bx=bx, zz=zz: sd_circle(X, Z, bx, zz, 0.15), bx - 0.2, zz - 0.2, bx + 0.2, zz + 0.2,
                    mul=0.84, height=0.28)
    c.shape(lambda X, Z: sd_arch(X, Z, cx - r, cx + r, 1.3, zs), cx - r, 1.3, cx + r, zs + r, color=P.GLASS_IN,
            height=-0.6)
    glass_in(c, lambda X, Z: np.maximum(sd_arch(X, Z, cx - r + 0.1, cx + r - 0.1, 6.0, zs), 6.0 - Z), cx - r,
             6.0, cx + r, zs + r, s, depth=0.62)
    c.shape(lambda X, Z: np.maximum(np.abs(sd_circle(X, Z, cx, zs, r - 0.05)) - 0.04, 6.0 - Z), cx - r, 6.0, cx + r,
            zs + r, color=IRON, height=-0.5)
    for j in range(1, 8):
        a = math.pi * j / 8
        c.shape(lambda X, Z, a=a: np.maximum(np.abs((X - cx) * math.sin(a) - (Z - zs) * math.cos(a)) - 0.025,
                                             zs - Z), cx - r, zs, cx + r, zs + r, color=IRON, height=-0.5)
    P.bars(c, cx - r + 0.1, 6.0, cx + r - 0.1, zs, 5, 1, 0.04, IRON, -0.5)
    c.rect(cx - 2.0, 5.4, cx + 2.0, 6.2, color=TRIM, height=0.15)                    # the lintel and its cartouche
    _cartouche(c, cx, 6.6, 0.9, 0.8)
    P.metal_gate(c, cx - 1.8, 1.3, cx + 1.8, 5.4, IRON, s, style="ribs")
    P.keystone(c, cx, zs + r + 1.0, 0.8, 1.1, 0.25)
    _tablet(c, 5.5, 13.6, 14.5, 14.6)
    _entab(c, 14.7, 1.8)
    c.rect(0, 0, c.w_m, 1.3, mul=0.92)


# ------------------------------------------------------------------------------------------------ Correo Central

@band
def co_ground(c: Canvas, b, var):
    """Correo Central, ground storey (6.5 m): dark granite socle, banded rustication, a round-arched window with
    an iron grille and a carved keystone per bay, the string course."""
    s = _seed(c, "cog")
    _wall(c, s, grime=0.14, joints=0.42, rustic=True)
    _plinth(c, 1.2, s)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        _arch_win(c, cx, 1.5, 4.3, 1.7, s + 13 * k, grille=True)
        c.shape(lambda X, Z, cx=cx: np.abs(sd_circle(X, Z, cx, 4.3, 1.45)) - 0.08, cx - 1.6, 4.3, cx + 1.6, 5.9,
                mul=0.88, height=0.1)
    P.string_course(c, 6.15, 0.35, 0.1)


@band
def co_upper(c: Canvas, b, var):
    """Correo Central, principal storey (5.2 m): a tall window on a balustered balconette under a carved
    hood per bay, panelled pilasters, the frieze of garland panels and the dentilled cornice."""
    s = _seed(c, "cou")
    _wall(c, s, grime=0.0, joints=0.42)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        cx = x + w / 2
        _rect_win(c, cx - 0.7, 0.9, cx + 0.7, 3.4, s + 17 * k, head="hood", balcony="stone")
        _cartouche(c, cx, 3.95, 0.35, 0.3)
        _pil(c, x + 0.3, 0.0, 4.1, 0.6, 0.35)
        c.rect(x + 1.2, 4.15, x + w - 1.2, 4.45, color=P.scale(W, 0.97), height=0.05)
    _entab(c, 4.1, 1.1)


@band
def co_portal(c: Canvas, b, var):
    """Correo Central, the recessed centre (12 m, one face, behind the two giant columns): the entrance with its
    iron gates, a deep arch with a glazed lunette and a balcony, panelled side bays with oval windows, the blank
    tablet of the frieze."""
    s = _seed(c, "cop")
    _wall(c, s, grime=0.1, joints=0.42)
    _plinth(c, 1.2, s)
    c.rect(3.0, 1.2, 9.0, 10.2, mul=0.82, height=-0.4)                 # the recess
    _door(c, 4.6, 0.0, 7.4, 4.4, s)
    P.metal_gate(c, 4.3, 0.0, 7.7, 3.6, IRON, s + 1, style="ribs")
    _tablet(c, 4.6, 4.6, 7.4, 5.2)
    c.rect(4.2, 5.6, 7.8, 5.8, color=TRIM, height=0.3)
    balustrade(c, 4.3, 7.7, 5.8, 6.7, TRIM, pitch=0.24, height=0.25)
    c.shape(lambda X, Z: sd_arch(X, Z, 4.4, 7.6, 6.7, 8.2), 4.4, 6.7, 7.6, 9.8, color=P.GLASS_IN, height=-0.5)
    glass_in(c, lambda X, Z: sd_arch(X, Z, 4.5, 7.5, 6.75, 8.2), 4.5, 6.75, 7.5, 9.7, s, depth=0.52)
    P.bars(c, 4.5, 6.75, 7.5, 8.2, 3, 1, 0.05, WOOD, -0.45)
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, 6.0, 8.2, 1.75)) - 0.18, 4.0, 8.0, 8.0, 10.1, color=TRIM, height=0.1)
    for x0 in (0.0, 9.0):
        cx = x0 + 1.5
        _rect_win(c, cx - 0.55, 6.5, cx + 0.55, 9.0, s + int(x0), head="hood")
        c.shape(lambda X, Z, cx=cx: np.hypot((X - cx) / 0.45, (Z - 3.4) / 0.6) - 1, cx - 0.6, 2.7, cx + 0.6, 4.1,
                color=P.GLASS_IN, height=-0.3)
        c.shape(lambda X, Z, cx=cx: np.abs(np.hypot((X - cx) / 0.6, (Z - 3.4) / 0.78) - 1) - 0.12, cx - 0.8, 2.5,
                cx + 0.8, 4.3, color=TRIM, height=0.12)
        _door(c, cx - 0.7, 0.0, cx + 0.7, 2.4, s + 3)
    _tablet(c, 2.5, 10.4, 9.5, 11.1)
    _entab(c, 11.1, 0.6, dentil=False)


@band
def co_attic(c: Canvas, b, var):
    """The crown over the Correo's central dome (3.6 m, one face): a row of oculi between scrolled corner
    brackets, the cornice."""
    s = _seed(c, "coa")
    _wall(c, s, grime=0.0)
    for i in range(8):
        cx = 1.6 + i * (c.w_m - 3.2) / 7
        c.shape(lambda X, Z, cx=cx: sd_circle(X, Z, cx, 1.7, 0.42), cx - 0.5, 1.2, cx + 0.5, 2.2, color=TRIM,
                height=0.1)
        c.shape(lambda X, Z, cx=cx: sd_circle(X, Z, cx, 1.7, 0.28), cx - 0.4, 1.3, cx + 0.4, 2.1, color=P.GLASS_IN,
                height=-0.2)
    for x0 in (0.0, c.w_m - 1.0):
        c.rect(x0, 0, x0 + 1.0, 3.0, color=TRIM, height=0.2)
        c.shape(lambda X, Z, x0=x0: np.abs(sd_circle(X, Z, x0 + 0.5, 2.4, 0.4)) - 0.07, x0, 1.8, x0 + 1.0, 3.0,
                mul=0.75, height=0.25)
    P.moulding(c, 0.0, [(0.25, 0.25, 0.1, 0.8, 1.0)])
    _entab(c, 2.9, 0.6, dentil=False)


@band
def co_dormer(c: Canvas, b, var):
    """A Correo dormer's front (3 x 3.2 m): a window in a carved stone surround with a scrolled crest, slate
    behind its cheeks."""
    s = _seed(c, "cod")
    _slate(c, 0, 0, c.w_m, c.h_m, s)
    c.rect(0.35, 0.0, 2.65, 2.4, color=TRIM, height=0.25)
    c.shape(lambda X, Z: sd_arch(X, Z, 0.35, 2.65, 2.0, 2.4), 0.35, 2.0, 2.65, 3.6, color=TRIM, height=0.25)
    P.window(c, 0.85, 0.35, 2.15, 2.1, s, depth=0.25, frame_col=WOOD, nx=1, nz=1)
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, 1.5, 2.6, 0.45)) - 0.08, 1.0, 2.3, 2.0, 3.1, mul=0.8, height=0.3)
    balustrade(c, 0.45, 2.55, 0.0, 0.35, TRIM, pitch=0.2, height=0.28)


# ------------------------------------------------------------------------------------------------ Real Audiencia

@band
def ra_ground(c: Canvas, b, var):
    """Real Audiencia, ground storey (6 m): a grey socle, a round-headed window with an iron grille per bay in
    a flat surround, plain pilaster strips, the string course."""
    s = _seed(c, "rag")
    _wall(c, s, grime=0.14)
    _plinth(c, 0.8, s)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        cx = x + w / 2
        _arch_win(c, cx, 1.3, 3.6, 1.6, s + 7 * k, grille=True, frame_t=0.16, keystone=False)
        c.rect(x, 0.8, x + 0.7, 5.5, color=P.scale(W, 1.0), height=0.08)
        c.rect(x + 0.65, 0.8, x + 0.7, 5.5, mul=0.82)
    P.string_course(c, 5.55, 0.4, 0.1)


@band
def ra_upper(c: Canvas, b, var):
    """Real Audiencia (and the Teatro's wings), upper storey (5.5 m): a French window on an iron balconette
    under a flat hood per bay, pilaster strips with capitals, the plain entablature."""
    s = _seed(c, "rau")
    _wall(c, s, grime=0.0)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        cx = x + w / 2
        _rect_win(c, cx - 0.65, 0.5, cx + 0.65, 3.4, s + 9 * k, head="hood", balcony="iron")
        c.rect(x, 0, x + 0.7, 4.4, color=P.scale(W, 1.0), height=0.08)
        c.rect(x + 0.65, 0, x + 0.7, 4.4, mul=0.82)
        P.moulding(c, 4.1, [(0.3, 0.08, 0.14, 0.85, 1.0)], x - 0.05, x + 0.75)
    _entab(c, 4.4, 1.1, dentil=False)


@band
def ra_front(c: Canvas, b, var):
    """Real Audiencia, the frontispiece under the tower (9 m x 11.5 m, one face): the arched portal between
    paired Doric pilasters, the long iron balcony with two French windows over it, the entablature."""
    s = _seed(c, "raf")
    _wall(c, s, grime=0.12)
    _plinth(c, 0.8, s)
    cx = c.w_m / 2
    c.shape(lambda X, Z: sd_arch(X, Z, cx - 2.0, cx + 2.0, 0.0, 3.6), cx - 2.1, 0, cx + 2.1, 5.7, color=TRIM,
            height=0.12)
    P.voussoirs(c, cx, 3.6, 1.55, 2.0, 11, 0.04, 0.04)
    c.shape(lambda X, Z: sd_arch(X, Z, cx - 1.55, cx + 1.55, 0.0, 3.6), cx - 1.6, 0, cx + 1.6, 5.2,
            color=(0.06, 0.06, 0.06), height=-0.6)
    _door(c, cx - 1.3, 0.0, cx + 1.3, 3.5, s)
    for x in (0.55, 1.45, c.w_m - 1.45, c.w_m - 0.55):
        _pil(c, x, 0.8, 10.2, 0.7, 0.45)
    c.rect(1.9, 5.9, c.w_m - 1.9, 6.1, color=TRIM, height=0.3)
    P.railing(c, 2.0, c.w_m - 2.0, 6.1, 7.0, 0.11, 0.016, 0.035, color=IRON, height=0.3, style="bulge")
    for dx in (-1.1, 1.1):
        _rect_win(c, cx + dx - 0.55, 6.1, cx + dx + 0.55, 8.8, s + 5, head="hood")
    _entab(c, 10.2, 1.3, dentil=False)


@band
def ra_tower(c: Canvas, b, var):
    """The Real Audiencia's clock tower, one face of a stage (6.5 x 8.5 m): an arched bell opening on a little
    iron balcony between corner pilasters, the clock dial over it, the cornice."""
    s = _seed(c, "rat")
    _wall(c, s, grime=0.0)
    cx = c.w_m / 2
    for x in (0.65, c.w_m - 0.65):
        _pil(c, x, 0.0, 7.6, 0.75, 0.45)
    c.shape(lambda X, Z: sd_arch(X, Z, cx - 1.2, cx + 1.2, 0.6, 3.9), cx - 1.3, 0.6, cx + 1.3, 5.2, color=TRIM,
            height=0.1)
    c.shape(lambda X, Z: sd_arch(X, Z, cx - 0.95, cx + 0.95, 0.6, 3.9), cx - 1.0, 0.6, cx + 1.0, 4.9,
            color=(0.05, 0.05, 0.05), height=-1.0)
    P.railing(c, cx - 1.1, cx + 1.1, 0.6, 1.5, 0.1, 0.016, 0.035, color=IRON, height=0.3, style="scroll")
    clock(c, cx, 6.2, 1.0, s)
    _entab(c, 7.6, 0.9, dentil=False)


# ------------------------------------------------------------------------------------------------ Municipalidad

@band(period=2)
def mu_upper(c: Canvas, b, var):
    """Municipalidad (and the Palacio Errazuriz), principal storey (6 m): tall windows on balustered aprons
    under triangular and segmental pediments by turns, pilasters with capitals, a frieze of panels."""
    s = _seed(c, "muu")
    _wall(c, s, grime=0.0, joints=0.5)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        cx = x + w / 2
        _rect_win(c, cx - 0.75, 0.9, cx + 0.75, 3.7, s + 5 * k, head="tri" if k % 2 == 0 else "seg")
        balustrade(c, cx - 0.8, cx + 0.8, 0.0, 0.85, TRIM, pitch=0.22, height=0.12)
        _pil(c, x + 0.35, 0.0, 5.0, 0.7, 0.5)
        _tablet(c, cx - 0.9, 4.95, cx + 0.9, 5.25)
    _entab(c, 5.0, 1.0)


@band
def mu_ground(c: Canvas, b, var):
    """Municipalidad (and the ex Congreso's flanks, the Palacio Errazuriz), ground storey (6.5 m): dark granite
    socle with a basement window, banded rustication, a round-arched window behind an iron grille per bay."""
    s = _seed(c, "mug")
    _wall(c, s, grime=0.14, joints=0.45, rustic=True)
    _plinth(c, 1.6, s)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        _arch_win(c, cx, 2.0, 4.4, 1.8, s + 3 * k, grille=True, frame_t=0.14)
        P.grille(c, cx - 0.55, 0.45, cx + 0.55, 1.15, "plain", 0.1, 0.02, color=IRON, height=0.03)
        c.rect(cx - 0.55, 0.45, cx + 0.55, 1.15, mul=0.5, height=-0.2)
    P.string_course(c, 6.15, 0.35, 0.1)


@band
def mu_attic(c: Canvas, b, var):
    """The Municipalidad's attic (3 m): a square window per bay between short pilasters, the top cornice."""
    s = _seed(c, "mua")
    _wall(c, s, grime=0.0)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        c.rect(x, 0, x + 0.55, 2.2, color=P.scale(W, 1.0), height=0.07)
        P.surround(c, cx - 0.55, 0.45, cx + 0.55, 1.6, 0.12, 0.04)
        P.window(c, cx - 0.55, 0.45, cx + 0.55, 1.6, s + k, depth=0.2, frame_col=WOOD, nx=1, nz=0)
    _entab(c, 2.2, 0.8, dentil=False)


# ------------------------------------------------------------------------------------------------ ex Congreso

@band
def cg_portico(c: Canvas, b, var):
    """The ex Congreso's wall behind its Corinthian portico (20 x 16 m, one face): three arched doors, three
    arched windows on a balcony over them, panelled pilasters, the plain frieze."""
    s = _seed(c, "cgp")
    _wall(c, s, grime=0.08, joints=0.5)
    c.rect(0, 0, c.w_m, c.h_m, mul=0.9)                                # in the portico's shade
    for i, cx in enumerate((6.0, 10.0, 14.0)):
        _door(c, cx - 1.0, 0.0, cx + 1.0, 4.6, s + i, arched=True)
        c.shape(lambda X, Z, cx=cx: np.abs(sd_circle(X, Z, cx, 3.6, 1.2)) - 0.1, cx - 1.4, 3.6, cx + 1.4, 5.0,
                color=TRIM, height=0.1)
        _arch_win(c, cx, 7.6, 10.4, 1.6, s + 9 + i, grille=False)
    c.rect(4.6, 7.4, 15.4, 7.6, color=TRIM, height=0.3)
    balustrade(c, 4.7, 15.3, 6.6, 7.4, TRIM, pitch=0.25, height=0.2)
    for x in (1.0, 3.6, 16.4, 19.0):
        c.rect(x - 0.6, 0, x + 0.6, 13.6, color=P.scale(W, 0.99), height=0.08)
        P.frame(c, x - 0.45, 1.0, x + 0.45, 12.6, 0.06, P.scale(W, 0.84), 0.1)
    _entab(c, 13.6, 2.0)
    c.rect(0, 0, c.w_m, 0.5, mul=0.85)


@band(period=2)
def cg_upper(c: Canvas, b, var):
    """The ex Congreso's upper storey (7.5 m): a tall window with a triangular or segmental pediment on a
    balustered apron per bay, giant pilaster strips, the entablature."""
    s = _seed(c, "cgu")
    _wall(c, s, grime=0.0, joints=0.5)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        cx = x + w / 2
        _rect_win(c, cx - 0.8, 1.2, cx + 0.8, 4.6, s + 3 * k, head="tri" if k % 2 == 0 else "seg", balcony="stone")
        _pil(c, x + 0.45, 0.0, 6.0, 0.9, 0.6, fluted=True)
    _entab(c, 6.0, 1.5)


# ------------------------------------------------------------------------------------------------ Teatro Municipal

@band
def te_arcade(c: Canvas, b, var):
    """Teatro Municipal, the ground arcade (6.5 m, bays of 3.7 m): round arches on piers with cream bases, deep
    in them the panelled timber doors under fanlights, the cornice over the arches."""
    s = _seed(c, "tea")
    _wall(c, s, grime=0.12, joints=0.5)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        cx = x + w / 2
        r = 1.25
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - r, cx + r, 0.0, 3.8), cx - r, 0, cx + r, 3.8 + r,
                color=(0.10, 0.09, 0.08), height=-0.9)
        c.shape(lambda X, Z, cx=cx: np.maximum(np.abs(sd_circle(X, Z, cx, 3.8, r + 0.12)) - 0.12, 3.8 - Z),
                cx - r - 0.3, 3.8, cx + r + 0.3, 5.3, color=TRIM, height=0.1)
        _door(c, cx - 0.85, 0.0, cx + 0.85, 3.3, s + k)
        P.fanlight(c, cx - 0.85, cx + 0.85, 3.4, s + k, arched=True, frame_col=WOOD, depth=0.9)
        c.rect(x, 0, x + 0.18, 0.9, mul=0.85, height=0.15)
        c.rect(x + w - 0.18, 0, x + w, 0.9, mul=0.85, height=0.15)
        P.keystone(c, cx, 5.25, 0.3, 0.5, 0.12)
    c.rect(0, 0, c.w_m, 0.9, mul=0.9)
    _entab(c, 5.7, 0.8, dentil=False)


@band
def te_loggia(c: Canvas, b, var):
    """Teatro Municipal, the loggia's back wall (9.5 m, bays of 3.7 m) behind the Ionic columns: a balustrade
    between pedestals, tall glazed doors in the shaded recess, the frieze with festoons."""
    s = _seed(c, "tel")
    _wall(c, s, grime=0.0)
    c.rect(0, 0, c.w_m, 8.2, mul=0.62, height=-0.6)                    # the loggia's shade
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        cx = x + w / 2
        P.glass(c, cx - 0.8, 0.2, cx + 0.8, 4.9, s + k, depth=-0.7, interior="curtain", refl=0.6)
        P.frame(c, cx - 0.8, 0.2, cx + 0.8, 4.9, 0.08, WOOD, -0.6)
        P.bars(c, cx - 0.8, 0.2, cx + 0.8, 4.9, 1, 3, 0.04, WOOD, -0.6)
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - 0.8, cx + 0.8, 5.1, 5.6), cx - 0.8, 5.1, cx + 0.8, 6.4,
                color=P.GLASS_IN, height=-0.7)
        c.rect(x, 0, x + 0.35, 1.05, color=TRIM, height=0.25)
        balustrade(c, x + 0.35, x + w - 0.35, 0.0, 1.05, TRIM, pitch=0.25, height=0.3)
        c.shape(lambda X, Z, cx=cx: np.abs(sd_circle(X, Z, cx, 8.9, 0.8)) - 0.07, cx - 0.9, 8.1, cx + 0.9, 8.9,
                mul=0.85, height=0.1)
    _entab(c, 8.2, 1.3)


@band
def te_pav(c: Canvas, b, var):
    """Teatro Municipal, an end pavilion of the front (6.2 x 16 m, one face): the open arch below, a balustered
    balcony, the tall arched window with its archivolt, the wreathed medallion, the entablature."""
    s = _seed(c, "tep")
    _wall(c, s, grime=0.1, joints=0.5, rustic=True)
    cx = c.w_m / 2
    c.shape(lambda X, Z: sd_arch(X, Z, cx - 1.5, cx + 1.5, 0.0, 4.0), cx - 1.5, 0, cx + 1.5, 5.5,
            color=(0.10, 0.09, 0.08), height=-1.0)
    P.keystone(c, cx, 5.8, 0.4, 0.6, 0.15)
    _entab(c, 6.0, 0.8, dentil=False)
    c.rect(cx - 1.6, 7.0, cx + 1.6, 7.15, color=TRIM, height=0.3)
    balustrade(c, cx - 1.5, cx + 1.5, 7.15, 8.0, TRIM, pitch=0.24, height=0.25)
    c.rect(0.0, 6.8, c.w_m, c.h_m, color=W, height=0.0)
    _arch_win(c, cx, 8.0, 10.6, 1.8, s, grille=False)
    c.shape(lambda X, Z: np.abs(sd_arch(X, Z, cx - 1.4, cx + 1.4, 8.0, 10.6)) - 0.15, cx - 1.6, 8.0, cx + 1.6, 12.2,
            color=TRIM, height=0.12)
    _cartouche(c, cx, 13.0, 0.9, 0.8)
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, cx, 13.0, 1.1)) - 0.12, cx - 1.3, 11.8, cx + 1.3, 14.2, mul=0.82,
            height=0.2)
    for x in (0.35, c.w_m - 0.35):
        c.rect(x - 0.35, 6.8, x + 0.35, 14.4, color=P.scale(W, 1.0), height=0.1)
    _entab(c, 14.4, 1.5)


# ------------------------------------------------------------------------------------------------ San Agustin

@band
def sa_portico(c: Canvas, b, var):
    """San Agustin, the wall behind the portico (15 x 12 m, one face): the main door in a rusticated arch with
    a glazed fan, round niches either side, the frieze of roundels and the blank dedication tablet."""
    s = _seed(c, "sap")
    _wall(c, s, grime=0.12)
    c.rect(0, 0, c.w_m, c.h_m, mul=0.88)
    _plinth(c, 0.9, s)
    cx = c.w_m / 2
    c.shape(lambda X, Z: sd_arch(X, Z, cx - 2.3, cx + 2.3, 0.0, 4.6), cx - 2.3, 0, cx + 2.3, 6.9, color=TRIM,
            height=0.1)
    P.voussoirs(c, cx, 4.6, 1.6, 2.3, 13, 0.05, 0.05)
    _door(c, cx - 1.5, 0.0, cx + 1.5, 6.1, s, arched=True, iron=True)
    for dx in (-4.6, 4.6):
        nx = cx + dx
        c.shape(lambda X, Z, nx=nx: sd_arch(X, Z, nx - 0.7, nx + 0.7, 2.0, 4.6), nx - 0.7, 2.0, nx + 0.7, 5.3,
                mul=0.62, height=-0.4)
        c.shape(lambda X, Z, nx=nx: np.hypot((X - nx) / 0.45, (Z - 7.0) / 0.45) - 1, nx - 0.5, 6.5, nx + 0.5, 7.5,
                color=P.GLASS_IN, height=-0.3)
    _entab(c, 9.2, 0.6, dentil=False)
    for i in range(12):
        rx = 0.6 + i * (c.w_m - 1.2) / 11
        c.shape(lambda X, Z, rx=rx: sd_circle(X, Z, rx, 10.6, 0.25), rx - 0.3, 10.3, rx + 0.3, 10.9, color=TRIM,
                height=0.15)
    _tablet(c, cx - 1.6, 10.3, cx + 1.6, 10.95)
    P.moulding(c, 11.2, [(0.2, 0.1, 0.4, 0.7, 1.0), (0.6, 0.4, 0.4, 1.0, 1.0)])


@band
def sag_tower(c: Canvas, b, var):
    """A San Agustin bell stage face (7 x 8 m): a deep arched opening with a bell behind an iron grille,
    engaged columns at the corners, the entablature of rosettes."""
    s = _seed(c, "sat")
    _wall(c, s, grime=0.0)
    cx = c.w_m / 2
    for x in (0.5, c.w_m - 0.5):
        _column(c, x, 0.4, 6.4, 0.38, 0.6)
    c.shape(lambda X, Z: sd_arch(X, Z, cx - 1.7, cx + 1.7, 0.8, 4.2), cx - 1.8, 0.8, cx + 1.8, 6.1, color=TRIM,
            height=0.1)
    c.shape(lambda X, Z: sd_arch(X, Z, cx - 1.4, cx + 1.4, 0.8, 4.2), cx - 1.5, 0.8, cx + 1.5, 5.7,
            color=(0.05, 0.05, 0.05), height=-1.2)
    c.shape(lambda X, Z: np.hypot((X - cx) / 0.6, (Z - 3.6) / 0.75) - 1, cx - 0.7, 2.8, cx + 0.7, 4.4,
            color=(0.28, 0.22, 0.12), height=-0.9, rough=0.4)
    P.grille(c, cx - 1.35, 0.8, cx + 1.35, 4.2, "plain", 0.14, 0.022, color=IRON, height=-0.2)
    P.railing(c, cx - 1.6, cx + 1.6, 0.0, 0.8, 0.2, 0.08, 0.1, color=TRIM, height=0.2)
    _entab(c, 6.4, 1.6)
    for i in range(10):
        rx = 0.4 + i * (c.w_m - 0.8) / 9
        c.shape(lambda X, Z, rx=rx: sd_circle(X, Z, rx, 7.0, 0.15), rx - 0.2, 6.8, rx + 0.2, 7.2, mul=0.82,
                height=0.15)


@band
def sag_side(c: Canvas, b, var):
    """San Agustin's flanks (14 m, bays of 4 m): a dark stone socle, plain render in courses, a tall round-headed
    window high in each bay, a small oculus under it, the cornice."""
    s = _seed(c, "sas")
    _wall(c, s, grime=0.15, joints=0.6)
    _plinth(c, 1.0, s, (0.42, 0.33, 0.30))
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - 0.75, cx + 0.75, 7.5, 11.0), cx - 0.8, 7.5, cx + 0.8, 11.8,
                mul=0.9, height=-0.2)
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - 0.6, cx + 0.6, 7.7, 11.0), cx - 0.6, 7.7, cx + 0.6, 11.6,
                color=(0.85, 0.85, 0.83), height=-0.25, rough=0.3)
        c.shape(lambda X, Z, cx=cx: np.maximum(sd_circle(X, Z, cx, 5.2, 0.4), 5.2 - Z), cx - 0.4, 5.2, cx + 0.4, 5.6,
                color=P.GLASS_IN, height=-0.2)
    P.streaks(c, 0, c.w_m, 13.0, 3.0, 0.1, s + 1)
    _entab(c, 13.0, 1.0, dentil=False)


# ------------------------------------------------------------------------------------------------ Bolsa de Comercio

@band
def bo_ground(c: Canvas, b, var):
    """Bolsa de Comercio, ground storey (6 m, bays of 3.5 m): banded rustication, a round-arched window behind
    a black iron grille per bay with a carved keystone, a Greek-key band at the top."""
    s = _seed(c, "bog")
    _wall(c, s, grime=0.16, joints=0.4, rustic=True)
    _plinth(c, 0.7, s, P.scale(W, 0.7))
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        _arch_win(c, cx, 0.9, 3.6, 1.7, s + 5 * k, grille=True, frame_t=0.1)
    z = 5.4
    c.rect(0, z, c.w_m, z + 0.35, color=P.scale(W, 0.98), height=0.08)
    for i in range(int(c.w_m / 0.4)):
        x = i * 0.4
        c.rect(x + 0.05, z + 0.07, x + 0.33, z + 0.1, mul=0.75)
        c.rect(x + 0.3, z + 0.07, x + 0.33, z + 0.28, mul=0.75)
        c.rect(x + 0.12, z + 0.25, x + 0.33, z + 0.28, mul=0.75)
    P.moulding(c, z + 0.35, [(0.25, 0.1, 0.25, 0.8, 1.02)])


@band
def bo_giant(c: Canvas, b, var):
    """Bolsa de Comercio, the giant order (9 m over two storeys): engaged columns at the bay lines, a window
    with an iron balcony per storey, carved spandrel panels, the entablature."""
    s = _seed(c, "bog2")
    _wall(c, s, grime=0.0, joints=0.4)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        cx = x + w / 2
        _rect_win(c, cx - 0.7, 0.4, cx + 0.7, 3.2, s + 7 * k, head="hood", balcony="iron")
        c.rect(cx - 0.9, 3.7, cx + 0.9, 4.4, color=P.scale(W, 0.97), height=0.05)
        _cartouche(c, cx, 4.05, 0.4, 0.3)
        _rect_win(c, cx - 0.7, 4.8, cx + 0.7, 7.0, s + 7 * k + 1, head=None, balcony="iron")
        _column(c, x + 0.01, 0.0, 7.6, 0.4, 0.6)
        _column(c, x + w - 0.01, 0.0, 7.6, 0.4, 0.6)
    _entab(c, 7.6, 1.4)


@band
def bo_attic(c: Canvas, b, var):
    """Bolsa de Comercio, the mansard storey seen from the street (4.5 m): slate, a stone dormer with a
    segmental pediment per bay, the zinc ridge roll."""
    s = _seed(c, "boa")
    _slate(c, 0, 0, c.w_m, c.h_m, s)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        c.rect(cx - 0.85, 0.0, cx + 0.85, 2.9, color=TRIM, height=0.3)
        P.window(c, cx - 0.55, 0.35, cx + 0.55, 2.4, s + k, depth=0.2, frame_col=WOOD, nx=1, nz=1)
        P.pediment(c, cx - 0.95, cx + 0.95, 2.9, 0.45, kind="seg")
    c.rect(0, c.h_m - 0.15, c.w_m, c.h_m, color=(0.55, 0.57, 0.58), height=0.1)


@band
def bo_prow(c: Canvas, b, var):
    """The Bolsa's rounded prow (9 x 21 m, one face): the arched door in rusticated stone, paired columns
    framing two storeys of windows (arched, then square) on iron balconies, the curved pediment with the clock
    and a blank tablet, the attic's cornice."""
    s = _seed(c, "bop")
    _wall(c, s, grime=0.12, joints=0.4, rustic=False)
    P.rustication(c, 0, 0, c.w_m, 5.4, course=0.4, groove=0.05, depth=0.04)
    cx = c.w_m / 2
    _door(c, cx - 1.2, 0.0, cx + 1.2, 4.6, s, arched=True, iron=True)
    P.voussoirs(c, cx, 3.4, 1.2, 1.7, 11, 0.04, 0.04)
    P.moulding(c, 5.4, [(0.3, 0.1, 0.3, 0.8, 1.02)])
    for x in (1.0, 2.1, c.w_m - 2.1, c.w_m - 1.0):
        _column(c, x, 5.7, 14.2, 0.45, 0.7)
    _arch_win(c, cx, 6.6, 9.4, 1.8, s + 1, grille=False)
    P.railing(c, cx - 1.1, cx + 1.1, 6.6, 7.4, 0.1, 0.016, 0.035, color=IRON, height=0.3, style="scroll")
    _rect_win(c, cx - 0.9, 10.6, cx + 0.9, 13.4, s + 2, head=None, balcony="iron")
    _entab(c, 14.2, 1.2)
    c.shape(lambda X, Z: np.maximum(sd_circle(X, Z, cx, 15.4, 3.4), 15.4 - Z), cx - 3.5, 15.4, cx + 3.5, 18.9,
            color=TRIM, height=0.2)
    clock(c, cx, 16.9, 0.75, s)
    _tablet(c, cx - 1.0, 18.0, cx + 1.0, 18.5)
    _cartouche(c, cx, 15.9, 0.5, 0.35)
    P.moulding(c, 19.6, [(0.3, 0.1, 0.4, 0.8, 1.0), (0.4, 0.4, 0.4, 1.0, 1.0)])


# ------------------------------------------------------------------------------------------------ Edificio Ariztia

@band
def az_base(c: Canvas, b, var):
    """Edificio Ariztia, the base (9 m, bays of 3.6 m): shopfronts with dark timber frames and transoms between
    stone piers, the mezzanine's windows over them, the balustered balcony's slab."""
    s = _seed(c, "azb")
    _wall(c, s, grime=0.16, joints=0.45)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        P.shopfront(c, x + 0.5, 0.0, x + w - 0.5, 3.6, s + k, frame_col=WOOD, door=var(k, "door") < 0.5,
                    mullions=2, lit=0.4)
        c.rect(x + 0.5, 3.6, x + w - 0.5, 4.5, color=(0.20, 0.15, 0.10), height=-0.1)
        P.window(c, x + 0.9, 5.2, x + w / 2 - 0.15, 7.6, s + 2 * k, depth=0.2, frame_col=(0.25, 0.25, 0.25), nx=0,
                 nz=1)
        P.window(c, x + w / 2 + 0.15, 5.2, x + w - 0.9, 7.6, s + 2 * k + 1, depth=0.2,
                 frame_col=(0.25, 0.25, 0.25), nx=0, nz=1)
    c.rect(0, 8.4, c.w_m, 9.0, color=TRIM, height=0.35)
    P.streaks(c, 0, c.w_m, 8.4, 1.2, 0.1, s + 9)


@band
def az_upper(c: Canvas, b, var):
    """Edificio Ariztia, an office storey (3.5 m, bays of 3.6 m): two sash windows per bay in plain stone with
    joints, a carved apron under them."""
    s = _seed(c, "azu")
    _wall(c, s, grime=0.0, joints=0.35)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        for i, (a, z) in enumerate(((x + 0.55, x + w / 2 - 0.2), (x + w / 2 + 0.2, x + w - 0.55))):
            P.window(c, a, 0.9, z, 2.9, s + 2 * k + i, depth=0.18, frame_col=(0.22, 0.22, 0.22), nx=1, nz=2,
                     bar_t=0.025)
        c.rect(x + 1.0, 0.25, x + w - 1.0, 0.75, color=P.scale(W, 0.97), height=0.05)


@band
def az_top(c: Canvas, b, var):
    """Edificio Ariztia, the top storey (4 m): windows between big scrolled consoles that carry the deep
    cornice, its modillions."""
    s = _seed(c, "azt")
    _wall(c, s, grime=0.0, joints=0.35)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        w = c.w_m / b.bays
        for i, (a, z) in enumerate(((x + 0.7, x + w / 2 - 0.25), (x + w / 2 + 0.25, x + w - 0.7))):
            P.window(c, a, 0.5, z, 2.3, s + 2 * k + i, depth=0.18, frame_col=(0.22, 0.22, 0.22), nx=1, nz=1)
        c.rect(x - 0.22, 1.2, x + 0.22, 3.0, color=TRIM, height=0.4)
        c.shape(lambda X, Z, x=x: np.abs(sd_circle(X, Z, x, 1.5, 0.2)) - 0.05, x - 0.3, 1.2, x + 0.3, 1.8, mul=0.75,
                height=0.45)
    for i in range(int(c.w_m / 0.6)):
        mx = i * 0.6 + 0.3
        c.rect(mx - 0.08, 3.0, mx + 0.08, 3.25, color=TRIM, height=0.45)
    P.moulding(c, 3.25, [(0.15, 0.4, 0.6, 0.6, 0.9), (0.45, 0.6, 0.6, 1.02, 1.0), (0.15, 0.6, 0.4, 1.05, 0.95)])


@band
def az_tower(c: Canvas, b, var):
    """Edificio Ariztia, a face of the corner tower's head (6 x 12.5 m, one face): an arched window, the open
    loggia on consoles with its balcony, a window between columns, the blank date tablet, the cornice."""
    s = _seed(c, "azw")
    _wall(c, s, grime=0.0, joints=0.35)
    cx = c.w_m / 2
    _arch_win(c, cx, 0.6, 2.6, 1.6, s, grille=False, frame_t=0.12)
    c.rect(cx - 2.0, 4.0, cx + 2.0, 7.2, mul=0.55, height=-0.8)
    for x in (cx - 1.6, cx + 1.6):
        c.rect(x - 0.25, 4.0, x + 0.25, 7.2, color=TRIM, height=0.2)
    c.rect(cx - 2.1, 3.8, cx + 2.1, 4.05, color=TRIM, height=0.4)
    balustrade(c, cx - 2.0, cx + 2.0, 4.05, 4.9, TRIM, pitch=0.24, height=0.3)
    for x in (cx - 2.0, cx + 2.0):
        c.rect(x - 0.2, 3.1, x + 0.2, 3.8, color=TRIM, height=0.35)
    _rect_win(c, cx - 0.7, 8.3, cx + 0.7, 9.9, s + 2, head=None, balcony="stone")
    for x in (0.6, c.w_m - 0.6):
        _column(c, x, 7.6, 11.0, 0.3, 0.5)
    _tablet(c, cx - 1.3, 10.4, cx + 1.3, 10.9)
    _entab(c, 11.2, 1.2)
