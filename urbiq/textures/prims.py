"""Shared building parts drawn on a Canvas, in metres: walls, windows, doors, grilles, railings, mouldings, shutters,
signs, awnings and the shadows and stains that go with them.

Heights (relief out of the wall plane, m): wall 0, recessed glass about -0.12 to -0.3, mouldings and sills
+0.03 to +0.5. The canvas bakes shadows and occlusion from them; they also make the normal map.
Wall colours are near-white (a building's tint multiplies them); glass, iron, wood, stone and signs are their own."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures.canvas import Canvas, F, sd_box, sd_circle, sd_poly, sd_segment

# --- colours (sRGB 0..1) ----------------------------------------------------------------------------------------
WALL = (0.935, 0.925, 0.905)
PLINTH = (0.60, 0.59, 0.57)
IRON = (0.075, 0.075, 0.082)
ALU = (0.70, 0.71, 0.72)
ALU_BRONZE = (0.33, 0.27, 0.20)
STEEL_DARK = (0.20, 0.21, 0.22)
GLASS_IN = (0.085, 0.095, 0.105)      # a dark room seen through glass
SKY = (0.50, 0.57, 0.63)              # what a window reflects, high up
SKY_LOW = (0.26, 0.29, 0.31)          # ... and lower (the buildings opposite)
CURTAIN = (0.80, 0.74, 0.62)
WOOD_DARK = (0.30, 0.19, 0.11)
WOOD_MID = (0.45, 0.29, 0.16)
WOOD_GREEN = (0.17, 0.27, 0.22)       # colonial shutters and doors are often painted dark green
WOOD_RED = (0.40, 0.14, 0.11)
STONE_DARK = (0.22, 0.21, 0.205)
STONE_LIGHT = (0.70, 0.68, 0.64)
CONCRETE = (0.74, 0.73, 0.70)
GALV = (0.64, 0.66, 0.67)
SIGNS = ((0.78, 0.14, 0.12), (0.95, 0.77, 0.12), (0.12, 0.30, 0.66), (0.10, 0.50, 0.30), (0.93, 0.93, 0.90),
         (0.92, 0.45, 0.10), (0.45, 0.18, 0.50), (0.08, 0.55, 0.70), (0.20, 0.20, 0.22), (0.85, 0.20, 0.45))
FABRIC = ((0.70, 0.12, 0.10), (0.10, 0.36, 0.22), (0.12, 0.25, 0.55), (0.90, 0.62, 0.10), (0.35, 0.35, 0.36),
          (0.55, 0.12, 0.30))
CLOTHES = ((0.85, 0.20, 0.18), (0.20, 0.35, 0.70), (0.95, 0.95, 0.92), (0.95, 0.75, 0.20), (0.30, 0.60, 0.35),
           (0.60, 0.30, 0.55), (0.25, 0.25, 0.28), (0.95, 0.55, 0.60))
LEAF = (0.16, 0.30, 0.12)


def mix(a, b, t):
    return tuple(float(x + (y - x) * t) for x, y in zip(a, b))


def scale(rgb, k):
    return tuple(float(x * k) for x in rgb)


def _rgb(v):
    return np.asarray(v, F)


def pick(seq, *keys):
    return seq[min(int(noise.h01(*keys) * len(seq)), len(seq) - 1)]


# --- surfaces ---------------------------------------------------------------------------------------------------
def plaster(c: Canvas, seed: int, base=WALL, mottle=0.03, streak=0.035, relief=0.0012, rough=0.9,
            grime_bottom=0.0, grime_top=0.0):
    """The whole canvas: painted render, near-white, with broad patches, rain streaks and fine grain."""
    n1 = c.noise(1.3, seed + 1, octaves=4)
    n2 = c.noise(0.12, seed + 2, octaves=2)
    g = c.grain(seed + 3)
    st = c.noise(0.09, seed + 4, size_z=1.6, octaves=2)
    v = 1 + F(mottle) * n1 + F(0.012) * n2 + F(0.02) * g - F(streak) * np.clip(st * 1.7 - 0.45, 0, 1)
    z = (c.h_m - (np.arange(c.H, dtype=F) + 0.5) / F(c.sz))[:, None]
    if grime_bottom:
        v = v * (1 - F(grime_bottom) * np.clip(1 - z / 0.9, 0, 1) ** 2 * (0.7 + 0.3 * n1))
    if grime_top:
        v = v * (1 - F(grime_top) * np.clip(1 - (c.h_m - z) / 0.6, 0, 1) ** 2)
    c.rgb[:] = _rgb(base) * v[..., None]
    c.hgt[:] = F(relief) * (0.6 * n2 + 0.4 * g)
    c.rough[:] = rough


def tex_mul(c: Canvas, seed: int, amount=0.05, size=0.4):
    """A colour multiplier callable: soft blotches (for stone, wood, metal)."""
    def f(X, Z):
        n = noise.fbm_at(X, Z, size, size, seed, 3, c.w_m, c.h_m if c.wrap_y else None)
        return 1 + F(amount) * n
    return f


def flat(c: Canvas, x0, z0, x1, z1, color, seed: int, var=0.04, size=0.5, height=None, rough=None, grain=0.02):
    """A rectangle of a material colour with soft blotches and grain."""
    col = _rgb(color)

    def f(X, Z):
        n = noise.fbm_at(X, Z, size, size, seed, 3, c.w_m, c.h_m if c.wrap_y else None)
        g = noise.at(X, Z, 0.006, 0.006, seed + 5, c.w_m) * 2 - 1
        return col * (1 + F(var) * n + F(grain) * g)[..., None]
    c.rect(x0, z0, x1, z1, color=f, height=height, rough=rough)


def stone_panels(c: Canvas, x0, z0, x1, z1, color, seed: int, pw=0.6, ph=0.6, joint=0.006, polished=True,
                 height=0.03, speck=0.08):
    """Cladding of stone slabs (granite or travertine) with fine joints and speckle."""
    col = _rgb(color)

    def f(X, Z):
        i = np.floor((X - x0) / pw)
        j = np.floor((Z - z0) / ph)
        tone = 1 + 0.07 * (noise.hash01(i.astype(np.int64) % 997, j.astype(np.int64) % 997, seed) - 0.5)
        n = noise.fbm_at(X, Z, 0.25, 0.25, seed + 1, 3, c.w_m)
        g = noise.at(X, Z, 0.008, 0.008, seed + 2, c.w_m) * 2 - 1
        return col * (tone * (1 + 0.05 * n + F(speck) * g))[..., None]
    c.rect(x0, z0, x1, z1, color=f, height=height, rough=0.35 if polished else 0.7)
    x = x0 + pw
    while x < x1 - 1e-6:
        c.rect(x - joint / 2, z0, x + joint / 2, z1, mul=0.55, height=height - 0.004)
        x += pw
    z = z0 + ph
    while z < z1 - 1e-6:
        c.rect(x0, z - joint / 2, x1, z + joint / 2, mul=0.55, height=height - 0.004)
        z += ph


def rustication(c: Canvas, x0, z0, x1, z1, course=0.4, groove=0.035, depth=0.03):
    """Banded (horizontal-groove) rustication of stucco, as on Centro neoclassical ground floors."""
    z = z0 + course
    while z < z1 - groove:
        c.rect(x0, z - groove / 2, x1, z + groove / 2, mul=0.80, height=-depth, hmode="add")
        c.rect(x0, z + groove / 2, x1, z + groove / 2 + 0.012, mul=1.03)      # the lit lip above the groove
        z += course


def brickwork(c: Canvas, x0, z0, x1, z1, seed: int, course=0.0875, length=0.30, joint=0.014,
              color=(0.62, 0.33, 0.23), mortar=(0.62, 0.60, 0.56), height=0.0):
    """Stretcher-bond fired clay brick in its own colour; mortar joints recessed."""
    col, mor = _rgb(color), _rgb(mortar)
    nb = max(1, round(c.w_m / length))                 # bricks per sheet width: the hash repeats with the sheet
    nr = max(1, round(c.h_m / course)) if c.wrap_y else 4096

    def f(X, Z):
        row = np.floor((Z - z0) / course)
        xs = X - x0 + (row % 2) * (length / 2)
        k = np.floor(xs / length)
        idx = (k.astype(np.int64) % nb, row.astype(np.int64) % nr)
        tone = 0.80 + 0.32 * noise.hash01(idx[0], idx[1], seed)
        hue = noise.hash01(idx[0], idx[1], seed + 1)
        burnt = (noise.hash01(idx[0], idx[1], seed + 2) > 0.9) * 0.25
        n = noise.fbm_at(X, Z, 0.05, 0.05, seed + 3, 2, c.w_m, c.h_m if c.wrap_y else None)
        b = col[None, None, :] * (tone * (1 - burnt) * (1 + 0.08 * n))[..., None]
        b = b * (1 + np.stack([0.05 * hue, -0.02 * hue, -0.06 * hue], -1))
        jx = (xs - k * length) < joint
        jz = ((Z - z0) - row * course) < joint
        m = (jx | jz)
        mg = mor * (1 + 0.06 * n)[..., None]
        return np.where(m[..., None], mg, b)

    def hgt(X, Z):
        row = np.floor((Z - z0) / course)
        xs = X - x0 + (row % 2) * (length / 2)
        k = np.floor(xs / length)
        u = (xs - k * length)
        w = (Z - z0) - row * course
        m = (u < joint) | (w < joint)
        # bricks slightly cushioned at the arrises
        e = np.minimum(np.minimum(u - joint, length - u), np.minimum(w - joint, course - w))
        return np.where(m, height - 0.008, height + np.clip(e, 0, 0.004) - 0.002)
    c.rect(x0, z0, x1, z1, color=f, height=hgt, rough=0.85)


def corrugated(c: Canvas, x0, z0, x1, z1, pitch=0.076, color=GALV, seed=0, depth=0.018, vertical=True,
               rough=0.5, rust=0.0):
    """Corrugated sheet (ribs vertical by default): cosine relief, lit crests and shaded troughs."""
    col = _rgb(color)

    def phase(X, Z):
        return ((X - x0) if vertical else (Z - z0)) * (2 * math.pi / pitch)

    def f(X, Z):
        ph = phase(X, Z)
        lit = 0.86 + 0.16 * np.cos(ph) + 0.07 * np.sin(ph)
        n = noise.fbm_at(X, Z, 0.6, 0.6, seed, 3, c.w_m, c.h_m if c.wrap_y else None)
        out = col[None, None, :] * (lit * (1 + 0.05 * n))[..., None]
        if rust:
            r = noise.fbm_at(X, Z, 0.08, 0.9, seed + 7, 3, c.w_m, c.h_m if c.wrap_y else None)
            t = np.clip(r * 2.2 - 0.9 + rust, 0, 1) * rust
            out = out * (1 - t[..., None]) + np.array([0.45, 0.25, 0.14], F) * (0.6 + 0.4 * lit)[..., None] * t[..., None]
        return out
    c.rect(x0, z0, x1, z1, color=f, height=lambda X, Z: depth * 0.5 * (1 + np.cos(phase(X, Z))), rough=rough)


def wood(c: Canvas, color, seed: int, vertical=True, amount=0.12):
    """A colour callable: painted or varnished wood with grain along the boards."""
    col = _rgb(color)

    def f(X, Z):
        if vertical:
            n = noise.fbm_at(X, Z, 0.012, 0.35, seed, 3, c.w_m)
        else:
            n = noise.fbm_at(X, Z, 0.35, 0.012, seed, 3, c.w_m)
        return col * (1 + F(amount) * n)[..., None]
    return f


# --- glass ------------------------------------------------------------------------------------------------------
def glass(c: Canvas, x0, z0, x1, z1, seed: int, depth=-0.16, interior="auto", refl=1.0, light=0.0, tint=None):
    """Window glass: a dark room (with curtains, blinds or nothing), the sky and the street reflected over it,
    darker low down; smooth (low roughness) for the game's reflections."""
    w, h = max(x1 - x0, 1e-3), max(z1 - z0, 1e-3)
    if interior == "auto":
        interior = pick(("curtain", "curtain", "net", "blind", "dark", "curtain2", "blind_half"), seed, "int")
    ph = noise.h01(seed, "ph")
    curtain = _rgb(pick((CURTAIN, (0.85, 0.82, 0.76), (0.62, 0.50, 0.42), (0.70, 0.72, 0.70), (0.55, 0.30, 0.25)),
                        seed, "cc"))
    lvl = 0.35 + 0.5 * noise.h01(seed, "lvl")
    base = _rgb(GLASS_IN) * (1 + F(light))

    def f(X, Z):
        u = (X - x0) / w
        v = (Z - z0) / h
        room = np.broadcast_to(base, np.broadcast_shapes(np.shape(u), np.shape(v)) + (3,)).copy()
        room *= (0.8 + 0.4 * noise.at(X, Z, 0.4, 0.4, seed + 3, c.w_m))[..., None]
        if interior in ("curtain", "curtain2"):
            side = 0.22 + 0.12 * ph
            m = (u < side) | (u > 1 - side) if interior == "curtain" else (u < side * 1.6)
            fold = 0.72 + 0.28 * np.cos((X - x0) * (2 * math.pi / 0.11))
            room = np.where(m[..., None], curtain * 0.62 * fold[..., None], room)
        elif interior == "net":
            fold = 0.85 + 0.15 * np.cos((X - x0) * (2 * math.pi / 0.07))
            room = room * 0.4 + curtain * 0.42 * fold[..., None]
        elif interior in ("blind", "blind_half"):
            top = 1 - (lvl if interior == "blind_half" else 0.92 * lvl + 0.08)
            slat = 0.75 + 0.25 * ((Z * 40) % 1.0 < 0.7)
            m = v > top
            room = np.where(m[..., None], _rgb((0.70, 0.68, 0.63)) * 0.62 * slat[..., None], room)
        r = (0.16 + 0.55 * np.clip(v, 0, 1) ** 1.6) * F(refl)
        sky = _rgb(SKY_LOW) + (_rgb(SKY) - _rgb(SKY_LOW)) * np.clip(v, 0, 1)[..., None] ** 0.8
        streak = np.exp(-(((u - ph) + (v - 0.5) * 0.55) / 0.13) ** 2) * 0.12 * F(refl)
        out = room * (1 - r[..., None]) + sky * r[..., None] + streak[..., None]
        if tint is not None:
            out = out * _rgb(tint)
        return out
    c.rect(x0, z0, x1, z1, color=f, height=depth, rough=0.08)


def frame(c: Canvas, x0, z0, x1, z1, t, color, height, rough=0.5, sides="lrtb", tb=None):
    """A rectangular frame t wide (tb: top / bottom width if different)."""
    tb = t if tb is None else tb
    kw = dict(color=color, height=height, rough=rough)
    if "b" in sides:
        c.rect(x0, z0, x1, z0 + tb, **kw)
    if "t" in sides:
        c.rect(x0, z1 - tb, x1, z1, **kw)
    if "l" in sides:
        c.rect(x0, z0, x0 + t, z1, **kw)
    if "r" in sides:
        c.rect(x1 - t, z0, x1, z1, **kw)


def bars(c: Canvas, x0, z0, x1, z1, nx=0, nz=0, t=0.03, color=ALU, height=-0.1, rough=0.5):
    """nx vertical and nz horizontal glazing bars evenly inside the box."""
    for i in range(1, nx + 1):
        x = x0 + (x1 - x0) * i / (nx + 1)
        c.rect(x - t / 2, z0, x + t / 2, z1, color=color, height=height, rough=rough)
    for j in range(1, nz + 1):
        z = z0 + (z1 - z0) * j / (nz + 1)
        c.rect(x0, z - t / 2, x1, z + t / 2, color=color, height=height, rough=rough)


def reveal(c: Canvas, x0, z0, x1, z1, depth, jamb=0.06):
    """The opening itself: the jamb seen at the lit (left) side and the head's soffit, a little darker than the
    wall; what sits inside is drawn over it, inset by jamb."""
    c.rect(x0, z0, x1, z1, mul=0.82, height=-depth)
    c.rect(x0, z0, x0 + jamb, z1, mul=0.92)            # the lit jamb
    c.rect(x1 - jamb * 0.6, z0, x1, z1, mul=0.70)      # the shaded one
    c.rect(x0, z1 - jamb * 0.7, x1, z1, mul=0.72)      # the head's soffit


def window(c: Canvas, x0, z0, x1, z1, seed: int, depth=0.16, jamb=0.05, ft=0.05, frame_col=ALU, nx=1, nz=0,
           bar_t=0.035, interior="auto", sill=True, sill_proj=0.05, glass_tint=None, open_frac=0.0):
    """A plain window: reveal, frame, glass, glazing bars, sill and the stain below it."""
    reveal(c, x0, z0, x1, z1, depth, jamb)
    gx0, gz0, gx1, gz1 = x0 + jamb, z0 + jamb * 0.4, x1 - jamb * 0.6, z1 - jamb * 0.7
    fh = -depth + 0.03
    glass(c, gx0 + ft, gz0 + ft, gx1 - ft, gz1 - ft, seed, depth=-depth - 0.02, interior=interior, tint=glass_tint)
    frame(c, gx0, gz0, gx1, gz1, ft, frame_col, fh)
    bars(c, gx0 + ft, gz0 + ft, gx1 - ft, gz1 - ft, nx, nz, bar_t, frame_col, fh)
    if open_frac > 0:            # one leaf ajar: darker gap
        xm = gx0 + (gx1 - gx0) * 0.5
        c.rect(xm - 0.05, gz0 + ft, xm + 0.02, gz1 - ft, mul=0.4)
    if sill:
        sill_ledge(c, x0 - 0.04, x1 + 0.04, z0, proj=sill_proj, seed=seed)


def sill_ledge(c: Canvas, x0, x1, z, proj=0.05, th=0.045, seed=0, stain=0.10):
    """A projecting sill: lit top face, front, and dirt washed down below it."""
    c.rect(x0, z - th, x1, z, color=lambda X, Z: _rgb(WALL) * (0.97 + 0.05 * ((Z - (z - th)) / th))[..., None],
           height=proj)
    c.rect(x0, z, x1, z + 0.012, mul=1.04, height=proj * 0.7)
    if stain:
        streaks(c, x0 + 0.03, x1 - 0.03, z - th, 0.6, stain, seed)


def streaks(c: Canvas, x0, x1, ztop, length, strength, seed):
    """Dirt washed down from an edge: darker, uneven, fading downward."""
    def m(X, Z):
        t = np.clip((ztop - Z) / length, 0, 1)
        n = noise.at(X, Z, 0.035, 2.0, seed + 11, c.w_m)
        edge = np.clip(np.minimum(X - x0, x1 - X) / 0.06, 0, 1)
        return 1 - F(strength) * (1 - t) ** 1.5 * (0.35 + 0.9 * n) * edge
    c.rect(x0, ztop - length, x1, ztop, mul=m)


def shade_band(c: Canvas, x0, x1, ztop, length, strength, up=False):
    """A soft shadow below an edge (or above it with up=True): a cross-band soffit, a canopy."""
    def m(X, Z):
        t = np.clip(((Z - ztop) if up else (ztop - Z)) / length, 0, 1)
        return 1 - F(strength) * (1 - t) ** 1.8
    if up:
        c.rect(x0, ztop, x1, ztop + length, mul=m)
    else:
        c.rect(x0, ztop - length, x1, ztop, mul=m)


# --- mouldings --------------------------------------------------------------------------------------------------
def moulding(c: Canvas, z0, profile, x0=None, x1=None, base=WALL):
    """A horizontal moulding from z0 up: profile is [(thickness, projection bottom, projection top, shade bottom,
    shade top)], bottom first. Returns the top z."""
    x0 = 0.0 if x0 is None else x0
    x1 = c.w_m if x1 is None else x1
    col = _rgb(base)
    z = z0
    for th, p0, p1, s0, s1 in profile:
        za = z

        def colf(X, Z, za=za, th=th, s0=s0, s1=s1):
            t = np.clip((Z - za) / th, 0, 1)
            return col * (s0 + (s1 - s0) * t)[..., None]

        def hf(X, Z, za=za, th=th, p0=p0, p1=p1):
            t = np.clip((Z - za) / th, 0, 1)
            return p0 + (p1 - p0) * t + 0 * X
        c.rect(x0, za, x1, za + th, color=colf, height=hf, rough=0.85)
        z += th
    return z


def string_course(c: Canvas, z0, h=0.18, proj=0.06, x0=None, x1=None):
    """A simple projecting band: chamfered underside, flat face, lit top."""
    return moulding(c, z0, [(h * 0.25, 0.01, proj, 0.72, 0.88), (h * 0.6, proj, proj, 0.98, 0.98),
                            (h * 0.15, proj, proj * 0.7, 1.06, 1.02)], x0, x1)


def dentils(c: Canvas, x0, x1, z0, h=0.09, w=0.06, gap=0.045, proj=0.16, back=0.12):
    """A row of dentils from z0 to z0+h: the blocks lit, the gaps between them in shadow."""
    c.rect(x0, z0, x1, z0 + h, mul=0.72, height=back)
    pitch = w + gap
    n = int(round((x1 - x0) / pitch))
    pitch = (x1 - x0) / max(n, 1)
    for i in range(n):
        x = x0 + i * pitch + gap / 2
        c.rect(x, z0, x + w, z0 + h, color=scale(WALL, 0.97), height=proj)
        c.rect(x, z0, x + w, z0 + 0.012, mul=0.85)


def surround(c: Canvas, x0, z0, x1, z1, t=0.14, proj=0.05, ear=0.0):
    """A moulded architrave around an opening: an outer fillet, a flat face and a quirk at the opening."""
    c.rect(x0 - t, z0, x1 + t, z1 + t, color=scale(WALL, 0.99), height=proj, rough=0.85)
    frame(c, x0 - t, z0, x1 + t, z1 + t, t * 0.22, scale(WALL, 1.02), proj + 0.015, rough=0.85, sides="lrt")
    frame(c, x0 - t * 0.5, z0, x1 + t * 0.5, z1 + t * 0.5, t * 0.10, scale(WALL, 0.80), proj - 0.01, rough=0.85,
          sides="lrt")
    if ear:                     # 'ears' (crossettes) at the top corners
        c.rect(x0 - t - ear, z1 + t - 0.12, x0 - t, z1 + t, color=scale(WALL, 0.99), height=proj)
        c.rect(x1 + t, z1 + t - 0.12, x1 + t + ear, z1 + t, color=scale(WALL, 0.99), height=proj)


def hood(c: Canvas, x0, x1, z, h=0.16, proj=0.12):
    """A small cornice (hood moulding) over an opening, z its bottom. Returns its top."""
    return moulding(c, z, [(h * 0.3, 0.02, proj * 0.6, 0.65, 0.85), (h * 0.25, proj * 0.6, proj, 0.9, 1.0),
                           (h * 0.3, proj, proj, 0.98, 0.98), (h * 0.15, proj, proj * 0.6, 1.07, 1.03)], x0, x1)


def pediment(c: Canvas, x0, x1, z, rise, kind="tri", proj=0.12, th=0.10):
    """A triangular or segmental pediment over an opening, z its base line (on top of a hood)."""
    cx = (x0 + x1) / 2
    if kind == "tri":
        outer = [(x0, z), (x1, z), (cx, z + rise)]
        inner = [(x0 + th * 2.2, z + th * 0.6), (x1 - th * 2.2, z + th * 0.6), (cx, z + rise - th * 1.6)]
        c.shape(lambda X, Z: sd_poly(X, Z, outer), x0, z, x1, z + rise, color=scale(WALL, 1.0), height=proj)
        c.shape(lambda X, Z: sd_poly(X, Z, inner), x0, z, x1, z + rise, color=scale(WALL, 0.93),
                height=proj * 0.45)
        # the raking cornice's lit upper edges
        c.shape(lambda X, Z: np.abs(sd_poly(X, Z, outer)) - 0.012, x0, z + 0.02, x1, z + rise,
                mul=lambda X, Z: np.where(Z > z + 0.03, 1.06, 1.0))
    else:
        half = (x1 - x0) / 2
        R = (half * half + rise * rise) / (2 * rise)
        zc = z + rise - R

        def outer(X, Z):
            return np.maximum(sd_circle(X, Z, cx, zc, R), z - Z)

        def inner(X, Z):
            return np.maximum(sd_circle(X, Z, cx, zc, R - th * 1.3), z + th * 0.6 - Z)
        c.shape(outer, x0, z, x1, z + rise, color=scale(WALL, 1.0), height=proj)
        c.shape(inner, x0, z, x1, z + rise, color=scale(WALL, 0.93), height=proj * 0.45)


def pilaster(c: Canvas, cx, z0, z1, w=0.5, proj=0.08, capital=0.35, base_h=0.3, fluted=False):
    """A flat pilaster centred on cx with a moulded base and a simple (Tuscan / Doric) capital."""
    x0, x1 = cx - w / 2, cx + w / 2
    c.rect(x0, z0, x1, z1, color=scale(WALL, 0.985), height=proj, rough=0.85)
    c.rect(x0, z0, x0 + 0.02, z1, mul=1.04)
    c.rect(x1 - 0.025, z0, x1, z1, mul=0.86)
    if fluted:
        n = 5
        for i in range(n):
            fx = x0 + 0.08 + (w - 0.16) * (i + 0.5) / n
            c.rect(fx - 0.018, z0 + base_h + 0.1, fx + 0.018, z1 - capital - 0.08, mul=0.86, height=proj - 0.012)
    if base_h:
        moulding(c, z0, [(base_h * 0.45, proj + 0.05, proj + 0.05, 0.95, 0.95),
                         (base_h * 0.3, proj + 0.05, proj + 0.02, 1.02, 0.85),
                         (base_h * 0.25, proj + 0.02, proj, 1.0, 0.95)], x0 - 0.05, x1 + 0.05)
    if capital:
        moulding(c, z1 - capital, [(capital * 0.2, proj, proj + 0.02, 0.8, 0.95),
                                   (capital * 0.35, proj + 0.02, proj + 0.02, 0.98, 0.98),
                                   (capital * 0.2, proj + 0.02, proj + 0.07, 0.7, 1.0),
                                   (capital * 0.25, proj + 0.07, proj + 0.07, 1.0, 1.03)], x0 - 0.06, x1 + 0.06)


def keystone(c: Canvas, cx, ztop, w=0.22, h=0.38, proj=0.1):
    pts = [(cx - w * 0.36, ztop - h), (cx + w * 0.36, ztop - h), (cx + w / 2, ztop), (cx - w / 2, ztop)]
    c.shape(lambda X, Z: sd_poly(X, Z, pts), cx - w, ztop - h, cx + w, ztop, color=scale(WALL, 1.0), height=proj)
    c.rect(cx + w * 0.36, ztop - h, cx + w / 2, ztop, mul=0.85)


def voussoirs(c: Canvas, cx, zs, r_in, r_out, n=9, groove=0.03, depth=0.03):
    """Radiating joints of a rusticated arch between radii r_in and r_out."""
    for i in range(1, n):
        a = math.pi * i / n
        dx, dz = math.cos(a), math.sin(a)
        c.shape(lambda X, Z, dx=dx, dz=dz: sd_segment(X, Z, cx + dx * r_in, zs + dz * r_in, cx + dx * r_out,
                                                      zs + dz * r_out, groove / 2),
                cx - r_out, zs, cx + r_out, zs + r_out, mul=0.80, height=-depth, hmode="add")
    c.shape(lambda X, Z: np.maximum(np.abs(sd_circle(X, Z, cx, zs, r_out)) - groove / 2, zs - Z),
            cx - r_out - 0.05, zs, cx + r_out + 0.05, zs + r_out + 0.05, mul=0.80, height=-depth, hmode="add")


# --- doors ------------------------------------------------------------------------------------------------------
def panel(c: Canvas, x0, z0, x1, z1, colf, raised=True, bevel=0.035, h=0.0):
    """A door panel: bevelled edge (lit top / left, shaded bottom / right), raised or sunk field."""
    c.rect(x0, z0, x1, z1, color=colf, height=h - 0.012)
    c.rect(x0, z1 - bevel, x1, z1, mul=0.70 if raised else 1.15)
    c.rect(x0, z0, x1, z0 + bevel, mul=1.12 if raised else 0.75)
    c.rect(x0, z0, x0 + bevel, z1, mul=0.82 if raised else 1.08)
    c.rect(x1 - bevel, z0, x1, z1, mul=1.06 if raised else 0.80)
    if raised:
        c.rect(x0 + bevel, z0 + bevel, x1 - bevel, z1 - bevel, color=colf, height=h + 0.006)


def panelled_door(c: Canvas, x0, z0, x1, z1, seed, color=WOOD_DARK, leaves=2, rows=(0.30, 0.45, 0.25),
                  depth=0.22, stile=0.12, glazed_top=False):
    """A panelled timber door (one or two leaves) set in its opening; rows are the panel heights' shares."""
    reveal(c, x0, z0, x1, z1, depth, 0.07)
    colf = wood(c, color, seed)
    dx0, dx1, dz1 = x0 + 0.07, x1 - 0.04, z1 - 0.05
    c.rect(dx0, z0, dx1, dz1, color=colf, height=-depth + 0.04, rough=0.6)
    lw = (dx1 - dx0) / leaves
    for k in range(leaves):
        lx0, lx1 = dx0 + k * lw, dx0 + (k + 1) * lw
        c.rect(lx1 - 0.008, z0, lx1 + 0.008, dz1, mul=0.35)            # the meeting stiles' gap
        zz = z0 + 0.15
        avail = dz1 - stile - zz
        for i, share in enumerate(rows):
            ph = avail * share
            pz0, pz1 = zz + 0.05, zz + ph - 0.05
            if glazed_top and i == len(rows) - 1:
                glass(c, lx0 + stile, pz0, lx1 - stile, pz1, seed + k, depth=-depth, interior="dark")
                bars(c, lx0 + stile, pz0, lx1 - stile, pz1, 1, 1, 0.03, color, -depth + 0.04)
            else:
                panel(c, lx0 + stile, pz0, lx1 - stile, pz1, colf, h=-depth + 0.04)
            zz += ph
    c.rect(dx0, z0, dx1, z0 + 0.12, mul=0.9)       # kick rail
    c.rect(dx0 + 0.6 * lw, z0 + 1.0, dx0 + 0.6 * lw + 0.03, z0 + 1.08, color=(0.62, 0.52, 0.30), height=-depth + 0.07)


def fanlight(c: Canvas, x0, x1, zs, seed, arched=True, rise=None, frame_col=WOOD_DARK, depth=0.22):
    """The glazed light over a door: semicircular with radiating bars, or a segment."""
    cx, r = (x0 + x1) / 2, (x1 - x0) / 2
    rise = r if rise is None else rise
    if arched and rise >= r - 1e-6:
        sd = lambda X, Z: np.maximum(sd_circle(X, Z, cx, zs, r), zs - Z)       # noqa: E731
        sdi = lambda X, Z: np.maximum(sd_circle(X, Z, cx, zs, r - 0.07), zs + 0.06 - Z)  # noqa: E731
    else:
        R = (r * r + rise * rise) / (2 * rise)
        sd = lambda X, Z: np.maximum(sd_circle(X, Z, cx, zs + rise - R, R), zs - Z)  # noqa: E731
        sdi = lambda X, Z: np.maximum(sd_circle(X, Z, cx, zs + rise - R, R - 0.07), zs + 0.06 - Z)  # noqa: E731
    c.shape(sd, x0, zs, x1, zs + rise, color=frame_col, height=-depth + 0.03, rough=0.6)
    reg = c.region(x0, zs, x1, zs + rise)
    if reg is None:
        return
    gl = _glass_color(c, x0, zs, x1, zs + rise, seed)
    a = np.clip(0.5 - sdi(reg.X, reg.Z) * F(c.s), 0, 1)
    c.apply(reg, a, color=gl, height=-depth - 0.02, rough=0.08)
    for i in range(1, 6):
        ang = math.pi * i / 6
        c.shape(lambda X, Z, ang=ang: np.maximum(
            sd_segment(X, Z, cx, zs, cx + math.cos(ang) * r, zs + math.sin(ang) * rise, 0.014), sd(X, Z)),
            x0, zs, x1, zs + rise, color=frame_col, height=-depth + 0.03)
    c.shape(lambda X, Z: np.maximum(np.abs(sd_circle(X, Z, cx, zs, r * 0.3)) - 0.015, zs - Z),
            cx - r * 0.35, zs, cx + r * 0.35, zs + r * 0.35, color=frame_col, height=-depth + 0.03)


def _glass_color(c, x0, z0, x1, z1, seed):
    """The glass() colour callable alone (to fill a shaped region)."""
    w, h = max(x1 - x0, 1e-3), max(z1 - z0, 1e-3)

    def f(X, Z):
        v = np.clip((Z - z0) / h, 0, 1)
        r = 0.25 + 0.5 * v
        sky = _rgb(SKY_LOW) + (_rgb(SKY) - _rgb(SKY_LOW)) * v[..., None]
        room = _rgb(GLASS_IN) * (0.8 + 0.4 * noise.at(X, Z, 0.3, 0.3, seed, c.w_m))[..., None]
        return room * (1 - r[..., None]) + sky * r[..., None]
    return f


# --- iron -------------------------------------------------------------------------------------------------------
def railing(c: Canvas, x0, x1, z0, z1, pitch=0.12, bar=0.016, rail=0.04, color=IRON, height=0.12, style="plain",
            seed=0):
    """An iron railing: top and bottom rails, balusters; 'scroll' adds C-scrolls between them, 'bulge' a rail
    of rings at mid-height (balconets of the 1900s)."""
    kw = dict(color=color, height=height, rough=0.5)
    c.rect(x0, z1 - rail, x1, z1, **kw)
    c.rect(x0, z1 - rail, x1, z1 - rail + 0.01, mul=0.6)
    c.rect(x0, z0, x1, z0 + rail * 0.7, **kw)
    n = max(1, int(round((x1 - x0) / pitch)))
    p = (x1 - x0) / n
    for i in range(n + 1):
        x = x0 + i * p
        c.rect(x - bar / 2, z0, x + bar / 2, z1, **kw)
    if style == "scroll":
        zm = z0 + (z1 - z0) * 0.55
        r = p * 0.42
        for i in range(n):
            x = x0 + (i + 0.5) * p
            c.shape(lambda X, Z, x=x: np.abs(sd_circle(X, Z, x, zm, r)) - bar * 0.4, x - r - 0.02, zm - r - 0.02,
                    x + r + 0.02, zm + r + 0.02, **kw)
    elif style == "bulge":
        zb = z0 + (z1 - z0) * 0.28
        c.rect(x0, zb - 0.01, x1, zb + 0.01, **kw)
        r = p * 0.3
        for i in range(n):
            x = x0 + (i + 0.5) * p
            c.shape(lambda X, Z, x=x: np.abs(sd_circle(X, Z, x, zb - r - 0.01, r)) - bar * 0.4, x - r - 0.02,
                    zb - 2 * r - 0.04, x + r + 0.02, zb, **kw)
    elif style == "diag":
        for i in range(n):
            xa = x0 + i * p
            c.shape(lambda X, Z, xa=xa: sd_segment(X, Z, xa, z0 + rail, xa + p, z1 - rail, bar * 0.45),
                    xa, z0, xa + p, z1, **kw)


def grille(c: Canvas, x0, z0, x1, z1, style="colonial", pitch=0.12, bar=0.018, color=IRON, height=0.06, seed=0):
    """A window grille (reja): vertical bars through flat rails; colonial ones with a scrolled crest and spear
    tips, suburban ones plain or with a diamond / sunburst motif."""
    kw = dict(color=color, height=height, rough=0.5)
    w = x1 - x0
    n = max(2, int(round(w / pitch)))
    p = w / n
    frame(c, x0, z0, x1, z1, bar * 1.4, color, height)
    for i in range(1, n):
        x = x0 + i * p
        c.rect(x - bar / 2, z0, x + bar / 2, z1, **kw)
    if style == "colonial":
        for zz in (z0 + 0.22, z1 - 0.32):
            c.rect(x0, zz - 0.015, x1, zz + 0.015, **kw)
        zc = z1 - 0.32
        r = p * 0.45
        for i in range(n):
            x = x0 + (i + 0.5) * p
            c.shape(lambda X, Z, x=x: np.abs(sd_circle(X, Z, x, zc + 0.16, r)) - bar * 0.35, x - r - 0.02, zc,
                    x + r + 0.02, zc + 0.32, **kw)
        for i in range(1, n):          # spear tips on the bottom rail
            x = x0 + i * p
            tri = [(x - 0.022, z0 + 0.22 + 0.015), (x + 0.022, z0 + 0.22 + 0.015), (x, z0 + 0.30)]
            c.shape(lambda X, Z, tri=tri: sd_poly(X, Z, tri), x - 0.03, z0 + 0.2, x + 0.03, z0 + 0.31, **kw)
    elif style == "diamond":
        zm = (z0 + z1) / 2
        c.rect(x0, zm - 0.012, x1, zm + 0.012, **kw)
        cx = (x0 + x1) / 2
        dw, dh = min(w * 0.3, 0.35), min((z1 - z0) * 0.3, 0.35)
        d = [(cx - dw, zm), (cx, zm - dh), (cx + dw, zm), (cx, zm + dh)]
        c.shape(lambda X, Z: np.abs(sd_poly(X, Z, d)) - bar * 0.45, cx - dw - 0.03, zm - dh - 0.03, cx + dw + 0.03,
                zm + dh + 0.03, **kw)
    elif style == "sun":
        cx, zb = (x0 + x1) / 2, z0 + bar
        r = min(w * 0.35, (z1 - z0) * 0.4)
        c.shape(lambda X, Z: np.maximum(np.abs(sd_circle(X, Z, cx, zb, r)) - bar * 0.45, zb - Z), cx - r - 0.03, zb,
                cx + r + 0.03, zb + r + 0.03, **kw)
        for k in range(1, 6):
            a = math.pi * k / 6
            c.shape(lambda X, Z, a=a: sd_segment(X, Z, cx, zb, cx + math.cos(a) * r, zb + math.sin(a) * r,
                                                 bar * 0.4), cx - r, zb, cx + r, zb + r, **kw)
    else:   # plain: two flats
        for zz in (z0 + (z1 - z0) / 3, z0 + 2 * (z1 - z0) / 3):
            c.rect(x0, zz - 0.012, x1, zz + 0.012, **kw)


# --- shutters, shopfronts, signs --------------------------------------------------------------------------------
def louvred(c: Canvas, x0, z0, x1, z1, color, seed, slat=0.045, height=0.0, stile=0.06):
    """A louvred shutter leaf: frame and slanted slats (lit top edge, shadowed underside)."""
    colf = wood(c, color, seed, vertical=False, amount=0.08)
    c.rect(x0, z0, x1, z1, color=colf, height=height, rough=0.6)
    frame(c, x0, z0, x1, z1, stile, scale(color, 1.08), height + 0.012)
    z = z0 + stile
    while z < z1 - stile - 1e-6:
        c.rect(x0 + stile, z, x1 - stile, z + slat * 0.35, mul=0.55, height=height - 0.01)
        c.rect(x0 + stile, z + slat * 0.85, x1 - stile, z + slat, mul=1.15)
        z += slat
    c.rect(x1 - 0.008, z0, x1, z1, mul=0.5)


def roller_shutter(c: Canvas, x0, z0, x1, z1, down=1.0, color=GALV, seed=0, slat=0.075, box=0.28, depth=0.05,
                   behind=None, painted=None):
    """A metal roller shutter: the box at the top, slats down to `down` of the height; below its bottom bar the
    shop (behind: a colour callable, else dark)."""
    zb = z1 - box
    c.rect(x0 - 0.05, zb, x1 + 0.05, z1, color=scale(color, 0.9), height=0.06, rough=0.5)
    c.rect(x0 - 0.05, zb, x1 + 0.05, zb + 0.02, mul=0.6)
    zbot = zb - (zb - z0) * down
    if zbot > z0 + 1e-3:
        if behind is not None:
            c.rect(x0, z0, x1, zbot, color=behind, height=-0.4, rough=0.2)
        else:
            glass(c, x0, z0, x1, zbot, seed, depth=-0.3, interior="dark", refl=0.4)
    col = _rgb(painted or color)

    def f(X, Z):
        t = ((zb - Z) / slat) % 1.0
        lit = np.where(t < 0.15, 0.62, np.where(t < 0.5, 1.02, 0.92 - 0.1 * (t - 0.5)))
        n = noise.fbm_at(X, Z, 0.5, 0.3, seed, 3, c.w_m)
        dirt = np.clip(1 - (Z - z0) / 1.2, 0, 1) * 0.12
        g = noise.at(X, Z, 0.25, 0.006, seed + 3, c.w_m)
        return col * (lit * (1 + 0.05 * n - dirt) * (0.97 + 0.06 * g))[..., None]

    def hf(X, Z):
        t = ((zb - Z) / slat) % 1.0
        return depth * (0.6 + 0.4 * np.sin(np.pi * t)) + 0 * X
    if zb > zbot:
        c.rect(x0, zbot, x1, zb, color=f, height=hf, rough=0.55)
        c.rect(x0, zbot, x1, zbot + 0.06, color=scale(color, 0.75), height=depth + 0.01)
    for gx in (x0, x1 - 0.06):           # guide rails
        c.rect(gx, z0, gx + 0.06, zb, color=scale(color, 0.85), height=depth + 0.02)


def shop_interior(c: Canvas, x0, z0, x1, z1, seed, lit=0.55):
    """A colour callable: a shop seen through its glass: shelves of goods, a light floor, lights at the top."""
    grey = np.asarray((0.5, 0.5, 0.5), F)
    pal = np.stack([np.asarray(v, F) * 0.55 + grey * 0.45 for v in CLOTHES + SIGNS[:6]])
    back = np.asarray(pick(((0.62, 0.60, 0.55), (0.55, 0.58, 0.60), (0.66, 0.58, 0.48)), seed, "wall"), F)
    shelf_h = 0.30 + 0.1 * noise.h01(seed, "sh")
    counter = noise.h01(seed, "ct")

    def f(X, Z):
        u, v = X - x0, Z - z0
        shp = np.broadcast_shapes(np.shape(u), np.shape(v))
        top = max(z1 - z0, 1e-3)
        out = np.broadcast_to(back, shp + (3,)).copy() * F(0.75)
        # shelves along the back wall, 0.3 to 2.2 m, with goods of hashed size and muted colour
        shelf = np.floor(v / shelf_h).astype(np.int64)
        cell = np.floor(u / 0.08).astype(np.int64)
        k = noise.hash01(cell % 8192, shelf % 64, seed)
        h = noise.hash01(cell % 8192, shelf % 64, seed + 1)
        cols = pal[(k * len(pal)).astype(np.int64) % len(pal)]
        inshelf = (v > 0.3) & (v < 2.2) & ((v % shelf_h) < shelf_h * (0.45 + 0.45 * h)) & (k > 0.12)
        out = np.where(inshelf[..., None], cols * (0.8 + 0.3 * h)[..., None], out)
        out = np.where(((v % shelf_h) < 0.025)[..., None] & ((v > 0.3) & (v < 2.3))[..., None],
                       back * 0.5, out)
        # a counter or display table in front, the floor, the lit ceiling
        cx0 = (0.1 + 0.4 * counter) * (x1 - x0)
        m = (v < 0.95) & (u > cx0) & (u < cx0 + 0.45 * (x1 - x0))
        out = np.where(m[..., None], np.asarray((0.30, 0.28, 0.26), F), out)
        out = np.where((v < 0.12)[..., None], np.asarray((0.55, 0.54, 0.50), F), out)
        lamp = ((u % 1.2) < 0.5) & (v > top - 0.12)
        out = np.where(lamp[..., None], np.asarray((1.2, 1.15, 1.0), F), out)
        glow = 0.6 + 0.55 * np.clip(v / top, 0, 1)
        return out * F(lit) * glow[..., None]
    return f


def shopfront(c: Canvas, x0, z0, x1, z1, seed, frame_col=ALU, door=True, mullions=2, lit=0.55):
    """Shop glazing to the street: a lit interior behind glass, aluminium frames, a glazed door."""
    inter = shop_interior(c, x0, z0, x1, z1, seed, lit)
    c.rect(x0, z0, x1, z1, color=inter, height=-0.12, rough=0.1)
    # reflection over it
    c.rect(x0, z0, x1, z1, color=lambda X, Z: _rgb(SKY) * (0.5 + 0.6 * ((Z - z0) / (z1 - z0)))[..., None] + 0 * X[
        ..., None], opacity=0.30, rough=0.08)
    ph = noise.h01(seed, "refl")
    c.rect(x0, z0, x1, z1, mul=lambda X, Z: 1 + 0.35 * np.exp(-((((X - x0) / max(x1 - x0, 1e-3)) - ph) +
                                                                 (Z - z0) / (z1 - z0) * 0.5 - 0.25) ** 2 / 0.01))
    ft = 0.05
    frame(c, x0, z0, x1, z1, ft, frame_col, -0.08)
    c.rect(x0, z0, x1, z0 + 0.35, color=scale(frame_col, 0.9), height=-0.08)       # stall riser
    w = x1 - x0
    for i in range(1, mullions + 1):
        x = x0 + w * i / (mullions + 1)
        c.rect(x - 0.025, z0, x + 0.025, z1, color=frame_col, height=-0.08)
    c.rect(x0, z1 - 0.55, x1, z1 - 0.50, color=frame_col, height=-0.08)              # transom bar
    if door:
        dx0 = x0 + w * 0.06
        dx1 = dx0 + 0.95
        c.rect(dx0, z0, dx1, z1 - 0.55, color=inter, height=-0.12, rough=0.1)
        frame(c, dx0, z0, dx1, z1 - 0.55, 0.06, frame_col, -0.06)
        c.rect(dx0, z0, dx1, z0 + 0.15, color=frame_col, height=-0.06)
        c.rect(dx1 - 0.15, z0 + 0.95, dx1 - 0.12, z0 + 1.25, color=(0.85, 0.85, 0.85), height=-0.04)


def sign(c: Canvas, x0, z0, x1, z1, color, seed, height=0.08, style=None):
    """A blank sign panel in its own colour: a thin frame, a sheen; sometimes a stripe or a disc in a second colour
    (no text)."""
    col = _rgb(color)
    style = style or pick(("plain", "stripe", "disc", "band", "plain"), seed, "style")
    second = _rgb(pick(SIGNS, seed, "second"))
    if np.allclose(second, col):
        second = _rgb((0.95, 0.95, 0.92))

    def f(X, Z):
        v = (Z - z0) / max(z1 - z0, 1e-3)
        u = (X - x0) / max(x1 - x0, 1e-3)
        out = col * (0.92 + 0.12 * v)[..., None] * np.ones_like(u)[..., None]
        if style == "stripe":
            m = (v > 0.12) & (v < 0.24)
            out = np.where(m[..., None], second, out)
        elif style == "band":
            m = u < 0.22
            out = np.where(m[..., None], second * (0.92 + 0.12 * v)[..., None], out)
        elif style == "disc":
            hh = (z1 - z0)
            d = np.hypot((X - (x0 + hh * 0.6)) / hh, (Z - (z0 + z1) / 2) / hh)
            out = np.where((d < 0.32)[..., None], second, out)
        n = noise.at(X, Z, 0.3, 0.3, seed, c.w_m)
        return out * (0.96 + 0.06 * n)[..., None]
    c.rect(x0, z0, x1, z1, color=f, height=height, rough=0.4)
    frame(c, x0, z0, x1, z1, 0.03, (0.78, 0.78, 0.78), height + 0.01, rough=0.4)
    c.rect(x0, z0 - 0.04, x1, z0, mul=0.7)


def awning(c: Canvas, x0, x1, ztop, drop, color, seed, stripes=True, proj=0.6):
    """A fabric awning seen face on: the sloping cloth (lighter at the top, which faces the sky), a scalloped
    valance, and a strong shadow under it."""
    col = _rgb(color)
    white = _rgb((0.93, 0.92, 0.88))
    sw = 0.25

    def f(X, Z):
        t = np.clip((ztop - Z) / drop, 0, 1)
        if stripes:
            m = (((X - x0) / sw) % 2.0) < 1.0
            base = np.where(m[..., None], col, white * 0.95)
        else:
            base = np.broadcast_to(col, np.broadcast_shapes(np.shape(X), np.shape(Z)) + (3,))
        n = noise.at(X, Z, 0.3, 0.2, seed, c.w_m)
        return base * (1.08 - 0.25 * t)[..., None] * (0.96 + 0.06 * n)[..., None]

    zv = ztop - drop
    c.rect(x0, zv, x1, ztop, color=f, height=lambda X, Z: proj * np.clip((ztop - Z) / drop, 0, 1) + 0 * X,
           rough=0.8)
    val = 0.22
    sc = 0.25

    def sd_val(X, Z):
        k = ((X - x0) % sc) - sc / 2
        bottom = zv - val + 0.06 * (1 - (2 * k / sc) ** 2)
        return np.maximum(bottom - Z, Z - zv)

    def fv(X, Z):
        base = f(X, np.full_like(Z, ztop - drop * 0.4))
        return base * 0.82
    c.shape(sd_val, x0, zv - val, x1, zv, color=fv, height=proj, rough=0.8)


def ac_unit(c: Canvas, x, z, seed, w=0.8, h=0.55):
    """A split AC condenser on a bracket: a pale box, a round fan grille, a drip stain below."""
    c.rect(x, z, x + w, z + h, color=(0.86, 0.86, 0.83), height=0.28, rough=0.5)
    cx, cz, r = x + w * 0.38, z + h / 2, h * 0.36
    c.shape(lambda X, Z: sd_circle(X, Z, cx, cz, r), cx - r, cz - r, cx + r, cz + r, color=(0.30, 0.30, 0.31),
            height=0.25)
    for k in range(1, 5):
        c.shape(lambda X, Z, k=k: np.abs(sd_circle(X, Z, cx, cz, r * k / 4.5)) - 0.005, cx - r, cz - r, cx + r,
                cz + r, color=(0.75, 0.75, 0.73), height=0.27)
    for gx in (x + w * 0.75, x + w * 0.82, x + w * 0.89):
        c.rect(gx, z + 0.08, gx + 0.03, z + h - 0.08, mul=0.7)
    c.rect(x + 0.05, z - 0.06, x + 0.09, z, color=IRON, height=0.2)
    c.rect(x + w - 0.09, z - 0.06, x + w - 0.05, z, color=IRON, height=0.2)
    streaks(c, x + 0.1, x + 0.25, z, 0.9, 0.18, seed)


def clothes(c: Canvas, x0, x1, z, seed, n=None):
    """Washing on a line: a sagging wire and garments in their colours."""
    c.shape(lambda X, Z: sd_segment(X, Z, x0, z, x1, z - 0.02, 0.004), x0, z - 0.03, x1, z + 0.01,
            color=(0.3, 0.3, 0.3), height=-0.1)
    n = n or int((x1 - x0) / 0.2)
    x = x0 + 0.04
    for i in range(n):
        kind = noise.h01(seed, i, "k")
        w = 0.12 + 0.12 * noise.h01(seed, i, "w")
        h = 0.18 + 0.22 * noise.h01(seed, i, "h")
        if x + w > x1 - 0.03:
            break
        col = pick(CLOTHES, seed, i, "c")
        kw = dict(color=lambda X, Z, col=col: _rgb(col) * (0.75 + 0.3 * np.clip((Z - (z - 0.5)) / 0.5, 0, 1))[
            ..., None], height=-0.08, rough=0.9)
        if kind < 0.4:           # a shirt: body and sleeves
            c.rect(x + w * 0.2, z - h, x + w * 0.8, z, **kw)
            c.rect(x, z - h * 0.35, x + w, z, **kw)
        elif kind < 0.7:         # trousers: two legs
            c.rect(x + w * 0.1, z - h * 1.3, x + w * 0.46, z, **kw)
            c.rect(x + w * 0.54, z - h * 1.3, x + w * 0.9, z, **kw)
            c.rect(x + w * 0.1, z - h * 0.3, x + w * 0.9, z, **kw)
        else:                    # a towel or sheet folded over the line
            c.rect(x, z - h * 1.1, x + w * 1.3, z, **kw)
            w *= 1.3
        c.rect(x + w - 0.015, z - h, x + w, z, mul=0.8)
        c.rect(x + w * 0.45, z - 0.01, x + w * 0.55, z + 0.03, color=(0.9, 0.9, 0.85), height=-0.07)   # peg
        x += w + 0.03 + 0.06 * noise.h01(seed, i, "g")


def foliage(c: Canvas, x0, z0, x1, z1, seed, density=0.75, color=LEAF, height=-0.2):
    """Leaves (a hedge, pot plants, a garden behind a railing): clumped dark greens with lit tops."""
    col = _rgb(color)
    full = x1 - x0 >= c.w_m - 1e-6
    per = c.w_m if full else None        # a full-width hedge wraps; a pot plant is drawn in its own coordinates
    ox = 0.0 if full else x0

    def colf(X, Z):
        n = noise.fbm_at(X - ox, Z, 0.18, 0.18, seed, 4, per)
        g = noise.at(X - ox, Z, 0.03, 0.03, seed + 1, per)
        return col * (0.75 + 0.6 * np.clip(n + 0.4, 0, 1) + 0.25 * g)[..., None]

    def a_of(X, Z):
        n = noise.fbm_at(X - ox, Z, 0.3, 0.25, seed + 2, 4, per)
        edge = np.clip((z1 - Z) / 0.25, 0, 1)
        return np.clip((n + density - 0.5) * 4 * edge + (1 - edge) * (n + density - 0.8) * 4, 0, 1)
    reg = c.region(x0, z0, x1, z1)
    if reg is None:
        return
    a = (a_of(reg.X, reg.Z) * reg.cov).astype(F)
    c.apply(reg, a, color=colf, height=height, rough=0.9)


def downpipe(c: Canvas, x, z0, z1, w=0.09, color=(0.82, 0.82, 0.80)):
    c.rect(x - w / 2, z0, x + w / 2, z1, color=lambda X, Z: _rgb(color) * (1.05 - 0.35 * np.abs((X - x) / (w / 2)))[
        ..., None], height=0.1, rough=0.5)


def light_fitting(c: Canvas, x, z, seed):
    """A small wall lamp by a door."""
    c.rect(x - 0.05, z - 0.02, x + 0.05, z + 0.02, color=IRON, height=0.12)
    c.shape(lambda X, Z: sd_box(X, Z, x, z + 0.12, 0.06, 0.1), x - 0.08, z, x + 0.08, z + 0.25,
            color=(0.95, 0.90, 0.75), height=0.14, rough=0.2)
    frame(c, x - 0.07, z + 0.02, x + 0.07, z + 0.23, 0.015, IRON, 0.15)


def dark_room(c: Canvas, x0, z0, x1, z1, seed, depth=-0.6, tone=1.0):
    """A deep dark recess (an arcade, a loggia, a doorway in shade)."""
    def f(X, Z):
        n = noise.fbm_at(X, Z, 0.5, 0.5, seed, 3, c.w_m)
        v = np.clip((Z - z0) / max(z1 - z0, 1e-3), 0, 1)
        return _rgb((0.16, 0.155, 0.15)) * F(tone) * (0.85 + 0.15 * n + 0.25 * (1 - v))[..., None]
    c.rect(x0, z0, x1, z1, color=f, height=depth, rough=0.8)


def concrete(c: Canvas, x0, z0, x1, z1, seed: int, color=CONCRETE, board=0.15, ties=(0.6, 0.5), height=0.0,
             tie_off=(0.3, 0.25)):
    """Board-marked exposed concrete: boards `board` m high with grain and a joint ridge between them, uneven
    pours, and form-tie holes on a grid."""
    col = _rgb(color)
    pz = c.h_m if c.wrap_y else None
    nb = max(1, round(c.w_m / 2.4))                    # board lengths per sheet width
    nr = max(1, round(c.h_m / board)) if c.wrap_y else 997

    def f(X, Z):
        row = np.floor((Z - z0) / board)
        tone = 1 + 0.06 * (noise.hash01(np.floor(X / (c.w_m / nb)).astype(np.int64) % nb,
                                        row.astype(np.int64) % nr, seed) - 0.5)
        grain = noise.fbm_at(X, Z, 0.30, 0.008, seed + 1, 3, c.w_m, pz)
        blot = noise.fbm_at(X, Z, 0.7, 0.5, seed + 2, 4, c.w_m, pz)
        g = noise.at(X, Z, 0.004, 0.004, seed + 3, c.w_m, pz) * 2 - 1
        t = ((Z - z0) / board) % 1.0
        joint = np.where((t < 0.05) | (t > 0.97), 0.86, 1.0)
        v = tone * (1 + 0.045 * grain + 0.07 * blot + 0.03 * g) * joint
        return col * v[..., None]

    def hf(X, Z):
        t = ((Z - z0) / board) % 1.0
        grain = noise.at(X, Z, 0.25, 0.006, seed + 1, c.w_m, pz)
        return height + 0.0015 * grain + np.where(t < 0.04, 0.002, 0.0) + 0 * X
    c.rect(x0, z0, x1, z1, color=f, height=hf, rough=0.92)
    if ties:
        tx, tz = ties
        x = x0 + tie_off[0]
        while x < x1 - 0.03:
            z = z0 + tie_off[1]
            while z < z1 - 0.03:
                c.shape(lambda X, Z, x=x, z=z: sd_circle(X, Z, x, z, 0.014), x - 0.03, z - 0.03, x + 0.03, z + 0.03,
                        mul=0.45, height=height - 0.01)
                z += tz
            x += tx


def slider(c: Canvas, x0, z0, x1, z1, seed: int, frame_col=ALU, panes=2, depth=0.12, interior="auto", sill=True,
           open_pane=None):
    """An aluminium sliding window (or door): panes in two tracks, the meeting stiles overlapping, a tiny sill."""
    reveal(c, x0, z0, x1, z1, depth, 0.04)
    ft = 0.045
    glass(c, x0 + 0.04, z0 + 0.02, x1 - 0.03, z1 - 0.03, seed, depth=-depth - 0.03, interior=interior)
    frame(c, x0 + 0.03, z0 + 0.01, x1 - 0.02, z1 - 0.02, ft, frame_col, -depth + 0.02, rough=0.4)
    pw = (x1 - x0 - 0.05) / panes
    for i in range(panes):
        px0 = x0 + 0.03 + i * pw
        frame(c, px0, z0 + 0.01, px0 + pw + (0.03 if i < panes - 1 else 0), z1 - 0.02, ft * 0.9,
              scale(frame_col, 0.96 if i % 2 else 1.0), -depth + 0.02 + 0.01 * (i % 2), rough=0.4)
        if i < panes - 1:
            c.rect(px0 + pw - 0.005, z0 + 0.03, px0 + pw + 0.01, z1 - 0.04, mul=0.6)
    if open_pane is not None:
        i = open_pane
        px0 = x0 + 0.03 + i * pw
        c.rect(px0 + ft, z0 + ft, px0 + pw * 0.45, z1 - ft, color=_rgb(GLASS_IN) * 0.8, height=-depth - 0.2)
    if sill:
        c.rect(x0 - 0.03, z0 - 0.05, x1 + 0.03, z0, color=scale(WALL, 0.92), height=0.04)
        streaks(c, x0 + 0.05, x1 - 0.05, z0 - 0.05, 0.5, 0.08, seed)


def metal_gate(c: Canvas, x0, z0, x1, z1, color, seed, rib=0.12, height=0.02, style="ribs"):
    """A sheet-steel gate or door: frame, pressed vertical ribs (or plain sheet with a top grille)."""
    col = _rgb(color)

    def f(X, Z):
        n = noise.fbm_at(X, Z, 0.5, 0.5, seed, 3, c.w_m)
        dirt = np.clip(1 - (Z - z0) / 0.8, 0, 1) * 0.15
        return col * (1 + 0.05 * n - dirt)[..., None]
    c.rect(x0, z0, x1, z1, color=f, height=height, rough=0.45)
    if style == "ribs":
        x = x0 + rib
        while x < x1 - rib * 0.5:
            c.rect(x - 0.012, z0 + 0.05, x + 0.012, z1 - 0.05, mul=1.12, height=height + 0.01)
            c.rect(x + 0.012, z0 + 0.05, x + 0.022, z1 - 0.05, mul=0.7)
            x += rib
    else:
        grille(c, x0 + 0.05, z1 - 0.5, x1 - 0.05, z1 - 0.05, "plain", 0.1, 0.016, color=scale(color, 0.8),
               height=height + 0.01)
    frame(c, x0, z0, x1, z1, 0.05, scale(color, 0.85), height + 0.015, rough=0.45)


def block_plinth(c: Canvas, x0, z0, x1, z1, seed, bw=0.40, bh=0.20, color=(0.70, 0.69, 0.66)):
    """Concrete block (bloque) courses, stack bond-ish with running joints."""
    col = _rgb(color)

    def f(X, Z):
        row = np.floor((Z - z0) / bh)
        xs = X + (row % 2) * bw / 2
        k = np.floor(xs / bw)
        tone = 0.92 + 0.12 * noise.hash01(k.astype(np.int64) % 4096, row.astype(np.int64) % 64, seed)
        g = noise.at(X, Z, 0.006, 0.006, seed + 1, c.w_m) * 2 - 1
        m = ((xs - k * bw) < 0.012) | (((Z - z0) - row * bh) < 0.012)
        return col * np.where(m, 0.72, tone * (1 + 0.06 * g))[..., None]
    c.rect(x0, z0, x1, z1, color=f, height=0.0, rough=0.9)
