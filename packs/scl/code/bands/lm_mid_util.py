"""Helpers of the lm_mid landmark bands and tiles (no bands of its own): surfaces drawn in their real colours
(these bands belong to one landmark each and are not tinted), rubble and ashlar masonry, a clock dial, urns."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.canvas import Canvas, F, sd_box, sd_circle, sd_poly, sd_segment

# colours measured off the reference photos (sunlit, then toned down a little for the baked light)
SF_RED = (0.50, 0.155, 0.135)          # San Francisco's render, a deep oxide red
SF_RED_LOW = (0.42, 0.13, 0.115)       # repainted patches near the ground
SF_CREAM = (0.75, 0.71, 0.60)          # the 1857 tower stages: painted, peeling to grey
STONE_SF = (0.70, 0.66, 0.58)          # the stone portals
BN_STONE = (0.78, 0.73, 0.62)          # Biblioteca Nacional: grey-beige artificial stone
UC_STONE = (0.72, 0.68, 0.58)          # Casa Central UC: stone-grey render above
UC_OCHRE = (0.80, 0.68, 0.46)          # ... and its ochre ground floor
CORTEN = (0.43, 0.22, 0.12)            # weathered steel
CORTEN_DARK = (0.30, 0.15, 0.08)
DP_SALMON = (0.86, 0.62, 0.50)         # Divina Providencia: salmon-pink render
DP_WHITE = (0.93, 0.91, 0.86)


def rgb(v):
    return np.asarray(v, F)


def wall(c: Canvas, color, seed, mottle=0.05, streak=0.05, grime_bottom=0.12, relief=0.0015):
    """The whole canvas: render in its own colour, weathered."""
    P.plaster(c, seed, base=color, mottle=mottle, streak=streak, grime_bottom=grime_bottom, relief=relief)


def recolor(c: Canvas, x0, z0, x1, z1, color, base=P.WALL):
    """Multiply a region drawn near-white (prims' mouldings) into a colour."""
    k = tuple(a / b for a, b in zip(color, base))
    c.rect(x0, z0, x1, z1, mul=k)


def recolor_shape(c: Canvas, sdf, x0, z0, x1, z1, color, base=P.WALL):
    k = rgb(tuple(a / b for a, b in zip(color, base)))
    c.shape(sdf, x0, z0, x1, z1, mul=lambda X, Z: np.broadcast_to(k, np.broadcast_shapes(X.shape, Z.shape) + (3,)))


def patches(c: Canvas, x0, x1, z1, color, seed, n=5, zmin=0.3):
    """Repainted rectangles (graffiti covered in a not-quite-matching paint) on the lower wall."""
    for i in range(n):
        if noise.h01(seed, i, "on") < 0.3:
            continue
        pw = 0.6 + 2.2 * noise.h01(seed, i, "w")
        px = x0 + (x1 - x0 - pw) * noise.h01(seed, i, "x")
        ph = 0.5 + 1.4 * noise.h01(seed, i, "h")
        pz = zmin + (z1 - zmin - ph) * noise.h01(seed, i, "z")
        k = 0.86 + 0.16 * noise.h01(seed, i, "k")
        c.rect(px, pz, px + pw, pz + ph, color=P.scale(color, k), rough=0.85)


def tags(c: Canvas, x0, x1, z1, seed, n=6, zmin=0.4):
    """Faded spray-paint scribbles (no letters): loops and strokes in a few colours, half painted over."""
    cols = ((0.12, 0.12, 0.13), (0.85, 0.85, 0.82), (0.20, 0.30, 0.65), (0.75, 0.55, 0.15))
    for i in range(n):
        if noise.h01(seed, i, "on") < 0.35:
            continue
        cx = x0 + (x1 - x0) * noise.h01(seed, i, "x")
        cz = zmin + (z1 - zmin) * noise.h01(seed, i, "z")
        col = cols[int(noise.h01(seed, i, "c") * len(cols)) % len(cols)]
        w = 0.5 + 1.0 * noise.h01(seed, i, "w")
        hh = 0.25 + 0.35 * noise.h01(seed, i, "hh")
        pts = [(cx - w / 2 + w * k / 7, cz + hh * (noise.h01(seed, i, k, "z") - 0.5)) for k in range(8)]
        for (xa, za), (xb, zb) in zip(pts[:-1], pts[1:]):
            c.shape(lambda X, Z, xa=xa, za=za, xb=xb, zb=zb: sd_segment(X, Z, xa, za, xb, zb, 0.025),
                    min(xa, xb) - 0.05, min(za, zb) - 0.05, max(xa, xb) + 0.05, max(za, zb) + 0.05,
                    color=col, opacity=0.45)


def _cells(X, Z, cw, ch, seed, period_x, period_z=None, jitter=0.8):
    """(F1, F2, id) distances to jittered cell points (cell size cw x ch m) and the nearest cell's hash, periodic
    in x (and in z when period_z is given)."""
    nx = max(1, int(round(period_x / cw)))
    cw = period_x / nx
    nz = max(1, int(round(period_z / ch))) if period_z else 1 << 20
    if period_z:
        ch = period_z / nz
    gx, gz = np.floor(X / cw), np.floor(Z / ch)
    shp = np.broadcast_shapes(X.shape, Z.shape)
    f1 = np.full(shp, 1e9, F)
    f2 = f1.copy()
    idn = np.zeros(shp, F)
    for dz in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cz = gx + dx, gz + dz
            ix = (cx.astype(np.int64) % nx)
            iz = cz.astype(np.int64) % nz
            jx = noise.hash01(ix, iz, seed) * jitter + (1 - jitter) / 2
            jz = noise.hash01(ix, iz, seed + 1) * jitter + (1 - jitter) / 2
            px, pz = (cx + jx) * cw, (cz + jz) * ch
            d = np.broadcast_to(np.hypot((X - px) / cw, (Z - pz) / ch).astype(F), shp)
            hid = np.broadcast_to(noise.hash01(ix, iz, seed + 7).astype(F), shp)
            f2 = np.where(d < f1, f1, np.minimum(f2, d))
            idn = np.where(d < f1, hid, idn)
            f1 = np.minimum(f1, d)
    return f1, f2, idn


def rubble(c: Canvas, x0, z0, x1, z1, seed, stone=0.40, colors=((0.70, 0.63, 0.53), (0.62, 0.56, 0.48),
                                                                (0.76, 0.69, 0.58), (0.56, 0.49, 0.42)),
           mortar=(0.70, 0.66, 0.58), joint=0.11):
    """Fieldstone (rounded river boulders) laid in thick mortar, as the west front of San Francisco."""
    cols = rgb(colors)
    mor = rgb(mortar)
    pz = c.h_m if c.wrap_y else None

    def f(X, Z):
        f1, f2, idn = _cells(X, Z, stone, stone * 0.78, seed, c.w_m, pz)
        k = (idn * len(colors)).astype(np.int64) % len(colors)
        n = noise.fbm_at(X, Z, 0.08, 0.08, seed + 3, 2, c.w_m, pz)
        edge = np.clip((f2 - f1) / joint, 0, 1)
        st = cols[k] * (0.92 + 0.10 * n)[..., None] * (0.72 + 0.28 * np.sqrt(edge))[..., None]
        m = mor * (0.95 + 0.06 * n)[..., None]
        return np.where((edge < 0.3)[..., None], m, st)

    def h(X, Z):
        f1, f2, _ = _cells(X, Z, stone, stone * 0.78, seed, c.w_m, pz)
        edge = np.clip((f2 - f1) / joint, 0, 1)
        return np.where(edge < 0.3, -0.02, 0.035 * np.sqrt(edge))
    c.rect(x0, z0, x1, z1, color=f, height=h, rough=0.9)


def ashlar(c: Canvas, x0, z0, x1, z1, color, seed, bw=0.9, bh=0.45, joint=0.012, depth=0.01, tone=0.06,
           rusticated=False):
    """Squared stone blocks in running bond (rusticated: chamfered, deep joints)."""
    col = rgb(color)
    nb = max(1, int(round(c.w_m / bw)))
    bw = c.w_m / nb
    pz = None
    nrow = 4096
    if c.wrap_y:
        nrow = max(2, int(round((z1 - z0) / bh / 2)) * 2)
        bh = (z1 - z0) / nrow
        pz = c.h_m

    def f(X, Z):
        row = np.floor((Z - z0) / bh)
        xs = X - x0 + (row % 2) * (bw / 2)
        k = np.floor(xs / bw)
        t = 1 + tone * (noise.hash01(k.astype(np.int64) % nb, row.astype(np.int64) % nrow, seed) - 0.5) * 2
        n = noise.fbm_at(X, Z, 0.3, 0.3, seed + 1, 3, c.w_m, pz)
        return col * (t * (1 + 0.04 * n))[..., None]
    c.rect(x0, z0, x1, z1, color=f, height=0.0, rough=0.8)
    j = joint * (3 if rusticated else 1)
    z = z0 if c.wrap_y else z0 + bh
    while z < z1 - 1e-6:
        c.rect(x0, z - j / 2, x1, z + j / 2, mul=0.62 if rusticated else 0.78, height=-depth * (3 if rusticated else 1))
        if rusticated:
            c.rect(x0, z + j / 2, x1, z + j / 2 + 0.02, mul=1.05)
        z += bh
    z, r = z0, 0
    while z < z1 - 1e-6:
        off = (r % 2) * bw / 2
        x = x0 - off
        while x < x1 + bw:
            if x0 < x < x1:
                c.rect(x - j / 2, z, x + j / 2, min(z + bh, z1), mul=0.70 if rusticated else 0.80,
                       height=-depth * (3 if rusticated else 1))
            x += bw
        z += bh
        r += 1


def clock(c: Canvas, cx, cz, r, seed, hands=(10.1, 1.8)):
    """A clock dial: dark moulded rim, white face, black hour marks (no numerals), two hands."""
    c.shape(lambda X, Z: sd_circle(X, Z, cx, cz, r), cx - r, cz - r, cx + r, cz + r, color=(0.25, 0.24, 0.22),
            height=0.08, rough=0.5)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, cz, r * 0.86), cx - r, cz - r, cx + r, cz + r, color=(0.93, 0.92, 0.88),
            height=0.06, rough=0.3)
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, cx, cz, r * 0.80)) - r * 0.008, cx - r, cz - r, cx + r, cz + r,
            color=(0.1, 0.1, 0.1))
    for i in range(60):
        a = math.tau * i / 60
        big = i % 5 == 0
        r0 = r * (0.62 if big else 0.74)
        r1 = r * 0.78
        th = r * (0.035 if big else 0.008)
        c.shape(lambda X, Z, a=a, r0=r0, r1=r1, th=th: sd_segment(X, Z, cx + math.sin(a) * r0, cz + math.cos(a) * r0,
                                                                   cx + math.sin(a) * r1, cz + math.cos(a) * r1, th),
                cx - r, cz - r, cx + r, cz + r, color=(0.08, 0.08, 0.08))
    for k, (hh, ln, th) in enumerate(((hands[0], 0.48, 0.035), (hands[1], 0.70, 0.022))):
        a = math.tau * (hh / 12.0 if k == 0 else hh / 12.0)
        c.shape(lambda X, Z, a=a, ln=ln, th=th: sd_segment(X, Z, cx, cz, cx + math.sin(a) * r * ln,
                                                           cz + math.cos(a) * r * ln, r * th),
                cx - r, cz - r, cx + r, cz + r, color=(0.06, 0.06, 0.06), height=0.08)


def urn(c: Canvas, cx, z0, h, color, w=None):
    """A stone urn / finial seen flat: plinth, bulb, lid."""
    w = w or h * 0.55
    c.rect(cx - w * 0.5, z0, cx + w * 0.5, z0 + h * 0.25, color=color, height=0.12)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, z0 + h * 0.5, w * 0.42), cx - w, z0, cx + w, z0 + h, color=color,
            height=0.14)
    c.shape(lambda X, Z: sd_circle(X, Z, cx - w * 0.12, z0 + h * 0.55, w * 0.18), cx - w, z0, cx + w, z0 + h,
            mul=1.08)
    c.rect(cx - w * 0.12, z0 + h * 0.75, cx + w * 0.12, z0 + h, color=color, height=0.1)


def balustrade(c: Canvas, x0, x1, z0, z1, color, pitch=0.32, height=0.08):
    """A stone balustrade: plinth, balusters (lit left, shaded right, the gaps dark), handrail."""
    c.rect(x0, z0, x1, z1, mul=0.45, height=-0.15)            # the gaps: shade behind
    c.rect(x0, z0, x1, z0 + 0.14, color=color, height=height)
    c.rect(x0, z1 - 0.16, x1, z1, color=color, height=height + 0.02)
    c.rect(x0, z1 - 0.16, x1, z1 - 0.13, mul=0.7)
    n = max(1, int(round((x1 - x0) / pitch)))
    p = (x1 - x0) / n
    for i in range(n):
        bx = x0 + (i + 0.5) * p
        zb, zt = z0 + 0.14, z1 - 0.16
        hh = zt - zb

        def sdb(X, Z, bx=bx, zb=zb, hh=hh):
            t = np.clip((Z - zb) / hh, 0, 1)
            half = p * (0.16 + 0.16 * np.sin(np.clip(t * 1.25, 0, 1) * math.pi) ** 2)
            return np.abs(X - bx) - half
        c.shape(sdb, bx - p / 2, zb, bx + p / 2, zt, color=color, height=height)
        c.rect(bx + p * 0.08, zb, bx + p * 0.3, zt, mul=0.85)


def arch_sdf(x0, x1, z0, zs):
    """An opening x0..x1 from z0 to a semicircular head springing at zs."""
    r = (x1 - x0) / 2
    cx = (x0 + x1) / 2

    def f(X, Z):
        box = sd_box(X, Z, cx, (z0 + zs) / 2, r, (zs - z0) / 2)
        return np.minimum(box, np.where(Z >= zs, sd_circle(X, Z, cx, zs, r), box + 1))
    return f


def arched_opening(c: Canvas, x0, x1, z0, zs, depth=0.3, inner=None):
    """An arched recess (darker, set back), its reveal lit on the left; inner: callable(sdf) to fill it."""
    sd = arch_sdf(x0, x1, z0, zs)
    r = (x1 - x0) / 2
    c.shape(sd, x0, z0, x1, zs + r, mul=0.6, height=-depth)
    sdi = arch_sdf(x0 + 0.08, x1 - 0.05, z0, zs)
    if inner:
        inner(sdi)
    return sd


def glass_in(c: Canvas, sdf, x0, z0, x1, z1, seed, depth=0.3, dark=1.0):
    gl = P._glass_color(c, x0, z0, x1, z1, seed)
    reg = c.region(x0, z0, x1, z1)
    if reg is None:
        return
    a = np.clip(0.5 - sdf(reg.X, reg.Z) * F(c.s), 0, 1)
    col = gl(reg.X, reg.Z) * F(dark)
    c.apply(reg, a, color=col, height=-depth - 0.02, rough=0.1)


def poly(c: Canvas, pts, **kw):
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    c.shape(lambda X, Z: sd_poly(X, Z, pts), min(xs), min(zs), max(xs), max(zs), **kw)


__all__ = ["rgb", "wall", "recolor", "patches", "tags", "rubble", "ashlar", "clock", "urn", "balustrade",
           "arched_opening", "glass_in", "poly", "arch_sdf", "recolor_shape"]
