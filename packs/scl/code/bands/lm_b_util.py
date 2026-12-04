"""Helpers of the landmarks_b bands (no bands of its own): the shared pieces of the Centro's churches, palaces and
the Mercado / Mapocho halls, drawn in their own colours (each band belongs to one landmark, tint white). Built on
prims (which draws near-white) and lm_mid_util: a part is drawn, then recoloured to its paint."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import lm_mid_util as U
from urbiq.textures.canvas import Canvas, F, sd_box, sd_circle, sd_poly, sd_segment

DOOR = (0.30, 0.19, 0.11)
DOOR_GREEN = (0.15, 0.22, 0.19)
LOUVRE = (0.20, 0.17, 0.14)


def base(c: Canvas, color, seed, grime=0.15, mottle=0.05, streak=0.06):
    """The whole canvas in a render of its own colour, weathered."""
    U.wall(c, color, seed, mottle=mottle, streak=streak, grime_bottom=grime)


def paint(c: Canvas, x0, z0, x1, z1, color):
    """Recolour a near-white region (prims' mouldings, pilasters) into its paint."""
    U.recolor(c, x0, z0, x1, z1, color)


def plinth(c: Canvas, h, color, seed, x0=0.0, x1=None):
    x1 = c.w_m if x1 is None else x1
    P.flat(c, x0, 0, x1, h, color, seed, var=0.06, height=0.04)
    c.rect(x0, h - 0.04, x1, h, mul=1.08, height=0.05)


def cornice(c: Canvas, z, color, h=0.7, x0=None, x1=None, dent=True):
    """A moulded cornice from z (its bottom) up h m, in color; returns its top."""
    x0 = 0.0 if x0 is None else x0
    x1 = c.w_m if x1 is None else x1
    zt = P.moulding(c, z, [(0.10 * h / 0.7, 0.02, 0.06, 0.75, 0.9), (0.18 * h / 0.7, 0.06, 0.06, 0.97, 0.97),
                           (0.12 * h / 0.7, 0.06, 0.18, 0.7, 1.0), (0.22 * h / 0.7, 0.18, 0.2, 0.98, 1.0),
                           (0.08 * h / 0.7, 0.2, 0.12, 1.05, 1.0)], x0, x1)
    if dent:
        P.dentils(c, x0, x1, z + 0.28 * h / 0.7, h=0.1 * h / 0.7, w=0.07, gap=0.05, proj=0.16, back=0.1)
    paint(c, x0, z, x1, zt, color)
    P.shade_band(c, x0, x1, z, 0.5, 0.25)
    return zt


def string(c: Canvas, z, color, h=0.25, x0=None, x1=None):
    zt = P.string_course(c, z, h=h, proj=0.07, x0=x0, x1=x1)
    paint(c, 0.0 if x0 is None else x0, z, c.w_m if x1 is None else x1, zt, color)
    return zt


def quoins(c: Canvas, x, z0, z1, color, side=1, long=0.75, short=0.45, course=0.42, proj=0.05):
    """Alternating long and short blocks up a corner at x, reaching into the wall towards side (+1 right)."""
    z, k = z0, 0
    while z < z1 - 0.05:
        L = long if k % 2 == 0 else short
        zt = min(z + course - 0.035, z1)
        xa, xb = (x, x + side * L)
        c.rect(min(xa, xb), z, max(xa, xb), zt, color=color, height=proj, rough=0.8)
        c.rect(min(xa, xb), zt - 0.03, max(xa, xb), zt, mul=1.06)
        c.rect(min(xa, xb), z, max(xa, xb), z + 0.03, mul=0.82)
        z += course
        k += 1


def column(c: Canvas, cx, z0, z1, w, color, proj=0.12, capital=0.5, base_h=0.4, fluted=False):
    """A pilaster / engaged column in its colour, shaded round (lit left, dark right)."""
    P.pilaster(c, cx, z0, z1, w=w, proj=proj, capital=capital, base_h=base_h, fluted=fluted)
    paint(c, cx - w / 2 - 0.08, z0, cx + w / 2 + 0.08, z1, color)
    c.rect(cx + w * 0.18, z0 + base_h, cx + w / 2, z1 - capital, mul=lambda X, Z: 1 - 0.25 * np.clip(
        (X - (cx + w * 0.18)) / (w * 0.32), 0, 1))


def pointed_sdf(x0, x1, z0, zs, k=1.0):
    """A lancet: an opening x0..x1 from z0 to a pointed head springing at zs (two arcs of radius k * width)."""
    w = x1 - x0
    R = k * w
    cl, cr = x1 - R, x0 + R            # the arcs' centres (left arc centred right, and vice versa)
    zt = zs + math.sqrt(max(R * R - (R - w / 2) ** 2, 0.0))

    def f(X, Z):
        box = sd_box(X, Z, (x0 + x1) / 2, (z0 + zs) / 2, w / 2, (zs - z0) / 2)
        head = np.maximum(sd_circle(X, Z, cl, zs, R), sd_circle(X, Z, cr, zs, R))
        head = np.maximum(head, zs - Z)
        return np.minimum(box, head)
    f.top = zt
    return f


def opening(c: Canvas, sdf, x0, z0, x1, z1, seed, fill="glass", depth=0.35, color=None):
    """An opening of shape sdf (in its box): a dark reveal, then glass / louvres / a door / dark."""
    c.shape(sdf, x0 - 0.05, z0 - 0.05, x1 + 0.05, z1 + 0.05, mul=0.55, height=-depth)
    if fill == "glass":
        U.glass_in(c, sdf, x0, z0, x1, z1, seed, depth + 0.02, dark=0.75)
        for i in range(1, 3):
            xb = x0 + (x1 - x0) * i / 3
            c.rect(xb - 0.02, z0, xb + 0.02, z1, color=P.IRON, height=-depth + 0.05)
        for zb in np.arange(z0 + 0.6, z1, 0.6):
            c.shape(lambda X, Z, zb=zb: np.maximum(sdf(X, Z), np.abs(Z - zb) - 0.02), x0, zb - 0.05, x1, zb + 0.05,
                    color=P.IRON, height=-depth + 0.05)
    elif fill == "stained":
        reg = c.region(x0, z0, x1, z1)
        if reg is not None:
            n = noise.at(reg.X, reg.Z, 0.18, 0.18, seed, c.w_m)
            col = np.stack([0.09 + 0.07 * n, 0.10 + 0.05 * (1 - n), 0.13 + 0.06 * n], -1).astype(F)
            a = np.clip(0.5 - sdf(reg.X, reg.Z) * F(c.s), 0, 1)
            c.apply(reg, a, color=col, height=-depth, rough=0.15)
        for i in range(1, 3):
            xb = x0 + (x1 - x0) * i / 3
            c.shape(lambda X, Z, xb=xb: np.maximum(sdf(X, Z), np.abs(X - xb) - 0.03), x0, z0, x1, z1,
                    color=(0.55, 0.52, 0.48), height=-depth + 0.08)
    elif fill == "louvre":
        c.shape(sdf, x0, z0, x1, z1, color=LOUVRE, height=-depth)
        for zb in np.arange(z0 + 0.12, z1, 0.22):
            c.shape(lambda X, Z, zb=zb: np.maximum(sdf(X, Z), np.abs(Z - zb) - 0.04), x0, zb - 0.05, x1, zb + 0.05,
                    color=P.scale(LOUVRE, 1.6), height=-depth + 0.1)
    elif fill == "door":
        colf = P.wood(c, color or DOOR, seed)
        c.shape(sdf, x0, z0, x1, z1, color=colf, height=-depth)
        c.rect((x0 + x1) / 2 - 0.015, z0, (x0 + x1) / 2 + 0.015, z1, mul=0.45)
        n = max(2, int((z1 - z0) / 1.2))
        for k in range(n):
            za = z0 + 0.25 + k * (z1 - z0 - 0.4) / n
            zb = za + (z1 - z0 - 0.4) / n - 0.2
            for xa, xb in ((x0 + 0.15, (x0 + x1) / 2 - 0.1), ((x0 + x1) / 2 + 0.1, x1 - 0.15)):
                c.shape(lambda X, Z, xa=xa, xb=xb, za=za, zb=zb: np.maximum(
                    sd_box(X, Z, (xa + xb) / 2, (za + zb) / 2, (xb - xa) / 2, (zb - za) / 2), sdf(X, Z) + 0.12),
                    xa, za, xb, zb, mul=0.82, height=-depth + 0.03)
    else:
        c.shape(sdf, x0, z0, x1, z1, color=P.GLASS_IN, height=-depth)


def arch_window(c: Canvas, x0, x1, z0, zs, seed, frame_col, fill="glass", t=0.22, key=True, depth=0.35):
    """A round-headed opening with a moulded surround (and keystone) in frame_col."""
    r = (x1 - x0) / 2
    cx = (x0 + x1) / 2
    so = U.arch_sdf(x0 - t, x1 + t, z0, zs)
    c.shape(so, x0 - t, z0, x1 + t, zs + r + t, color=frame_col, height=0.06, rough=0.8)
    c.shape(lambda X, Z: np.abs(so(X, Z)) - 0.025, x0 - t - 0.03, z0, x1 + t + 0.03, zs + r + t + 0.03, mul=1.07)
    opening(c, U.arch_sdf(x0, x1, z0, zs), x0, z0, x1, zs + r, seed, fill, depth)
    if key:
        P.keystone(c, cx, zs + r + t * 0.9, w=0.3, h=0.45)
        paint(c, cx - 0.2, zs + r - 0.4, cx + 0.2, zs + r + t + 0.1, frame_col)


def lancet(c: Canvas, x0, x1, z0, zs, seed, frame_col, fill="stained", t=0.18, k=1.0, depth=0.4):
    """A pointed window with a chamfered surround in frame_col; returns its apex."""
    so = pointed_sdf(x0 - t, x1 + t, z0, zs, k)
    c.shape(so, x0 - t, z0, x1 + t, so.top + 0.05, color=frame_col, height=0.05, rough=0.8)
    si = pointed_sdf(x0, x1, z0, zs, k)
    opening(c, si, x0, z0, x1, si.top, seed, fill, depth)
    return so.top


def rose(c: Canvas, cx, cz, r, seed, frame_col, spokes=12):
    """A rose window: a moulded ring, dark glass, radiating tracery."""
    c.shape(lambda X, Z: sd_circle(X, Z, cx, cz, r + 0.25), cx - r - 0.3, cz - r - 0.3, cx + r + 0.3, cz + r + 0.3,
            color=frame_col, height=0.08, rough=0.8)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, cz, r), cx - r, cz - r, cx + r, cz + r, color=(0.12, 0.11, 0.16),
            height=-0.3, rough=0.15)
    reg = c.region(cx - r, cz - r, cx + r, cz + r)
    if reg is not None:
        n = noise.at(reg.X, reg.Z, 0.15, 0.15, seed, c.w_m)
        a = np.clip(0.5 - sd_circle(reg.X, reg.Z, cx, cz, r * 0.92) * F(c.s), 0, 1)
        col = np.stack([0.11 + 0.10 * n, 0.11 + 0.05 * n, 0.15 + 0.06 * (1 - n)], -1).astype(F)
        c.apply(reg, a * 0.8, color=col)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        c.shape(lambda X, Z, a=a: sd_segment(X, Z, cx + math.cos(a) * r * 0.25, cz + math.sin(a) * r * 0.25,
                                              cx + math.cos(a) * r, cz + math.sin(a) * r, 0.035),
                cx - r, cz - r, cx + r, cz + r, color=frame_col, height=-0.2)
    for rr in (r * 0.25, r * 0.98):
        c.shape(lambda X, Z, rr=rr: np.abs(sd_circle(X, Z, cx, cz, rr)) - 0.04, cx - r - 0.05, cz - r - 0.05,
                cx + r + 0.05, cz + r + 0.05, color=frame_col, height=-0.15)


def oculus(c: Canvas, cx, cz, r, seed, frame_col):
    c.shape(lambda X, Z: sd_circle(X, Z, cx, cz, r + 0.18), cx - r - 0.2, cz - r - 0.2, cx + r + 0.2, cz + r + 0.2,
            color=frame_col, height=0.06, rough=0.8)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, cz, r), cx - r, cz - r, cx + r, cz + r, color=P.GLASS_IN, height=-0.3,
            rough=0.2)


def niche(c: Canvas, x0, x1, z0, zs, color, figure=(0.80, 0.78, 0.72)):
    """A round-headed niche with a pale statue (a stylised standing figure)."""
    sd = U.arch_sdf(x0, x1, z0, zs)
    c.shape(sd, x0, z0, x1, zs + (x1 - x0) / 2, mul=0.62, height=-0.3)
    cx, w = (x0 + x1) / 2, (x1 - x0)
    body = [(cx - w * 0.22, z0 + 0.1), (cx + w * 0.22, z0 + 0.1), (cx + w * 0.16, zs + w * 0.05),
            (cx - w * 0.16, zs + w * 0.05)]
    U.poly(c, body, color=figure, height=-0.1)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, zs + w * 0.18, w * 0.11), cx - w * 0.2, zs, cx + w * 0.2,
            zs + w * 0.35, color=figure, height=-0.1)


def buttress(c: Canvas, cx, z0, z1, w, color, steps=2):
    """A stepped buttress seen from the front: a pier in color with a lit offset and sloped weatherings."""
    c.rect(cx - w / 2, z0, cx + w / 2, z1, color=color, height=0.3, rough=0.85)
    c.rect(cx - w / 2, z0, cx - w / 2 + 0.05, z1, mul=1.08)
    c.rect(cx + w / 2 - 0.07, z0, cx + w / 2, z1, mul=0.78)
    for k in range(1, steps + 1):
        z = z0 + (z1 - z0) * k / (steps + 1)
        c.rect(cx - w / 2, z - 0.12, cx + w / 2, z, mul=1.12, height=0.34)
        c.rect(cx - w / 2, z - 0.2, cx + w / 2, z - 0.12, mul=0.8)


def gothic_band(c: Canvas, z, color, h=0.45, x0=None, x1=None):
    """A corbel table: a string course with a row of small pointed arches hanging under it."""
    x0 = 0.0 if x0 is None else x0
    x1 = c.w_m if x1 is None else x1
    zt = string(c, z, color, h=h * 0.5, x0=x0, x1=x1)
    n = max(1, int((x1 - x0) / 0.6))
    pw = (x1 - x0) / n
    for i in range(n):
        xa = x0 + i * pw
        sd = pointed_sdf(xa + 0.08, xa + pw - 0.08, z - h * 0.55, z - h * 0.35, 0.8)
        c.shape(lambda X, Z, sd=sd: np.abs(sd(X, Z)) - 0.025, xa, z - h * 0.6, xa + pw, z, color=color,
                height=0.05)
    return zt


def soot(c: Canvas, x0, x1, ztop, seed, strength=0.10, length=2.0):
    P.streaks(c, x0, x1, ztop, length, strength, seed)


def iron_glazing(c: Canvas, x0, z0, x1, z1, seed, pitch=0.6, iron=(0.20, 0.27, 0.25), depth=0.15):
    """Glazing in a painted iron grid (a market hall's clerestory, a station's arch)."""
    P.glass(c, x0, z0, x1, z1, seed, depth=-depth, interior="dark", refl=0.8)
    n = max(1, int((x1 - x0) / pitch))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        c.rect(x - 0.03, z0, x + 0.03, z1, color=iron, height=-depth + 0.06, rough=0.6)
    m = max(1, int((z1 - z0) / (pitch * 1.4)))
    for k in range(m + 1):
        z = z0 + (z1 - z0) * k / m
        c.rect(x0, z - 0.03, x1, z + 0.03, color=iron, height=-depth + 0.06, rough=0.6)


__all__ = ["base", "paint", "plinth", "cornice", "string", "quoins", "column", "pointed_sdf", "opening",
           "arch_window", "lancet", "rose", "oculus", "niche", "buttress", "gothic_band", "soot", "iron_glazing"]
