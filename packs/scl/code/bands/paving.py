"""Ground paving tiles of Santiago's public spaces (packs/scl/sheets/tiles_paving.yaml): the Paseo Ahumada slabs,
the microvibrada sidewalk tile, plaza pavers, maicillo and the yellow tactile strip. Registered in
urbiq.textures.tiles.DRAW from here. Every pattern fits a whole number of repeats of the tile and all noise is
periodic over it; features that are not (cracks, covers, patches) stay inside one cell, away from its edges.

Drawn straight into the canvas arrays per pixel (the patterns are cell grids, so one vectorised pass is faster
and cleaner than a call per slab). x = u, z = v on the ground, both in metres."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import tiles as T
from urbiq.textures.canvas import Canvas, F, sd_box, sd_circle, sd_segment

T.LIGHT.update({n: {"shadow": 0.2, "ao": 0.4, "relief": 0.15} for n in (
    "bne_urbiq_scl_paving_paseo", "bne_urbiq_scl_paving_baldosa", "bne_urbiq_scl_paving_adoquin", "bne_urbiq_scl_paving_maicillo",
    "bne_urbiq_scl_paving_tactil")})


def _xz(c: Canvas):
    X = ((np.arange(c.W) + 0.5) / c.sx).astype(F)[None, :]
    Z = (c.h_m - (np.arange(c.H) + 0.5) / c.sz).astype(F)[:, None]
    return X, Z


def _fn(X, Z, c, size, seed, octaves=3):
    return noise.fbm_at(X, Z, size, size, c.seed + seed, octaves, c.w_m, c.h_m)


def _grid(X, Z, cw, ch, nx, ny, off=0.0):
    """Cell indices (wrapped) and local metres of a grid of cw x ch cells, odd rows shifted by off (ny even)."""
    iy = np.floor(Z / ch).astype(np.int64)
    xs = X - off * (iy % 2)
    ix = np.floor(xs / cw).astype(np.int64)
    return ix % nx, iy % ny, xs - ix * cw, Z - iy * ch


def _rh(ix, iy, s, k):
    """Per-cell hash for decision k (seeds decorrelated, unlike s + k)."""
    sd = noise.seed_of(s, k)
    h = noise.hash_u32(ix, iy, sd)                  # hashed twice: one pass shows diagonal lines on a lattice
    return noise.hash01(h & 0xFFFF, h >> 16, sd + 1)


def _put(c, rgb, hgt, rough):
    c.rgb[:] = np.clip(rgb, 0, 1)
    c.hgt[:] = hgt
    c.rough[:] = np.clip(rough, 0, 1)


def _edge(lx, lz, cw, ch):
    """Distance in m from the cell's nearest edge."""
    return np.minimum(np.minimum(lx, cw - lx), np.minimum(lz, ch - lz))


# --- 1. Paseo Ahumada / Huerfanos --------------------------------------------------------------------------------
@T.tile
def paving_paseo(c: Canvas):
    """Large light-grey and pinkish stone slabs (1.2 x 0.6 m, running bond), worn, with patched slabs of grey
    cement, one cast-iron inspection cover and a few cracks. 4.8 x 4.8 m."""
    X, Z = _xz(c)
    cw, ch, nx, ny = 1.6, 0.8, 3, 6
    ix, iy, lx, lz = _grid(X, Z, cw, ch, nx, ny, 0.8)
    s = c.seed
    r0, r1, r2 = (_rh(ix, iy, s, k) for k in (1, 2, 3))
    grey, pink = np.array((0.72, 0.71, 0.69), F), np.array((0.76, 0.68, 0.65), F)
    base = grey + (pink - grey) * (r0 > 0.5)[..., None] * (0.3 + 0.5 * r1)[..., None]
    base = base * (0.92 + 0.14 * r2)[..., None]
    wear = _fn(X, Z, c, 0.8, 5)
    fine = _fn(X, Z, c, 0.12, 6, 4)
    rgb = base * (1 + 0.07 * wear + 0.04 * fine)[..., None]
    # worn faces: a darker dirt rim along the joints, lighter polished centres
    d = _edge(lx, lz, cw, ch)
    rgb = rgb * (1 - 0.22 * np.exp(-d / 0.03))[..., None]
    hgt = (r2 - 0.5) * 0.003 + 0.0015 * fine
    rough = 0.72 + 0.2 * fine - 0.1 * np.clip(wear, 0, 1)
    joint = d < 0.005
    rgb = np.where(joint[..., None], np.array((0.30, 0.29, 0.28), F) * (1 + 0.2 * fine)[..., None], rgb)
    hgt = np.where(joint, -0.008, hgt)
    rough = np.where(joint, 0.95, rough)
    # patched slabs: cement, darker, flat, with a rough edge
    for (py, px) in ((1, 1), (4, 2)):
        m = (iy == py) & (ix == px) & (d > 0.006)
        cem = np.array((0.50, 0.50, 0.49), F) * (1 + 0.12 * fine + 0.05 * wear)[..., None]
        rgb = np.where(m[..., None], cem, rgb)
        hgt = np.where(m, -0.002 + 0.002 * fine, hgt)
        rough = np.where(m, 0.9, rough)
    _put(c, rgb, hgt, rough)
    # cracks across single slabs, kept inside them
    for (py, px, a) in ((0, 2, 0.5), (3, 0, -0.4), (5, 1, 0.8)):
        x0 = px * cw + (0.8 if py % 2 else 0) + 0.15
        z0 = py * ch + 0.1
        pts = [(x0, z0), (x0 + 0.35, z0 + 0.35 * a + 0.1), (x0 + 0.7, z0 + 0.4)]
        for p, q in zip(pts, pts[1:]):
            c.shape(lambda X_, Z_, p=p, q=q: sd_segment(X_, Z_, *p, *q, 0.003), min(p[0], q[0]) - 0.01,
                    min(p[1], q[1]) - 0.01, max(p[0], q[0]) + 0.01, max(p[1], q[1]) + 0.01,
                    color=(0.18, 0.18, 0.18), height=-0.006, rough=0.95)
    # an inspection cover: square cast-iron frame, cross-hatched lid (0.6 m)
    cx, cz = 2.4, 2.0
    hatch = lambda X_, Z_: np.where((((X_ + Z_) * 40) % 1.0) < 0.35, 0.0, -0.004) + 0 * X_
    c.shape(lambda X_, Z_: sd_box(X_, Z_, cx, cz, 0.30, 0.30), cx - .31, cz - .31, cx + .31, cz + .31,
            color=(0.17, 0.16, 0.15), height=-0.003, rough=0.6)
    c.shape(lambda X_, Z_: sd_box(X_, Z_, cx, cz, 0.26, 0.26), cx - .27, cz - .27, cx + .27, cz + .27,
            color=(0.30, 0.27, 0.24), height=hatch, rough=0.55)


# --- 2. Baldosa microvibrada -------------------------------------------------------------------------------------
@T.tile
def paving_baldosa(c: Canvas):
    """The sidewalk tile: 40 x 40 cm grey concrete, mostly with a grid of small raised dots, some with parallel
    grooves, some plain; a few cracked, a few replaced by smooth newer tiles; gum spots. 3.2 x 3.2 m."""
    X, Z = _xz(c)
    cw, n = 0.4, 8
    ix, iy, lx, lz = _grid(X, Z, cw, cw, n, n)
    s = c.seed
    r = [_rh(ix, iy, s, k) for k in range(1, 6)]
    kind = np.where(r[0] < 0.55, 0, np.where(r[0] < 0.80, 1, 2))      # 0 dots, 1 grooves, 2 plain
    fresh = r[1] > 0.90                                              # a replacement: lighter, smooth, proud
    grey = np.where(fresh, 0.74, 0.54 + 0.12 * r[2])
    wear = _fn(X, Z, c, 0.7, 7)
    fine = _fn(X, Z, c, 0.05, 8, 3)
    rgb = (grey * (1 + 0.08 * wear + 0.05 * fine))[..., None] * np.array((1.0, 0.995, 0.975), F)
    hgt = np.where(fresh, 0.003, 0.0) + 0.0008 * fine
    rough = 0.82 + 0.12 * fine
    # dots: 8 x 8, pitch 5 cm, radius 1.3 cm
    p = 0.05
    dx, dz = (lx % p) - p / 2, (lz % p) - p / 2
    dist = np.hypot(dx, dz)
    dots = (kind == 0) & ~fresh & (lx > 0.02) & (lx < cw - 0.02) & (lz > 0.02) & (lz < cw - 0.02)
    prof = np.clip((0.013 - dist) / 0.004, 0, 1)
    hgt = np.where(dots, hgt + 0.004 * prof, hgt)
    rgb = rgb * np.where(dots, 1 + 0.10 * prof - 0.06 * (dist < 0.018) * (prof == 0), 1)[..., None]
    # grooves: 6 mm every 2.5 cm, vertical or horizontal by tile
    along = np.where(r[3] > 0.5, lx, lz)
    gro = (kind == 1) & ~fresh & (np.abs((along % 0.025) - 0.0125) < 0.003)
    hgt = np.where(gro, hgt - 0.003, hgt)
    rgb = rgb * np.where(gro, 0.82, 1.0)[..., None]
    # joints and a worn rim
    d = _edge(lx, lz, cw, cw)
    rgb = rgb * (1 - 0.15 * np.exp(-d / 0.02))[..., None]
    joint = d < 0.0035
    rgb = np.where(joint[..., None], np.array((0.27, 0.26, 0.24), F) * (1 + 0.3 * fine)[..., None], rgb)
    hgt = np.where(joint, -0.007, hgt)
    rough = np.where(joint, 0.95, rough)
    # gum / stains: sparse dark blobs
    gum = noise.at(X, Z, 0.03, 0.03, s + 9, c.w_m, c.h_m) > 0.985
    rgb = np.where(gum[..., None], rgb * 0.55, rgb)
    _put(c, rgb, hgt, rough)
    # cracks (not on replaced tiles), kept 5 cm inside their tile
    gi, gj = np.meshgrid(np.arange(n), np.arange(n))
    skip = (_rh(gi, gj, s, 2) > 0.90) | (_rh(gi, gj, s, 5) < 0.86)
    for j in range(n):
        for i in range(n):
            if skip[j, i]:
                continue                                    # replaced tiles stay whole
            ox, oz = i * cw, j * cw
            a = [noise.h01(s, "c", i, j, k) for k in range(6)]
            pts = [(ox + 0.05 + 0.1 * a[0], oz + 0.05), (ox + 0.10 + 0.2 * a[1], oz + 0.15 + 0.1 * a[2]),
                   (ox + 0.05 + 0.3 * a[3], oz + 0.35)]
            for p_, q_ in zip(pts, pts[1:]):
                c.shape(lambda X_, Z_, p_=p_, q_=q_: sd_segment(X_, Z_, *p_, *q_, 0.0018),
                        min(p_[0], q_[0]) - .01, min(p_[1], q_[1]) - .01, max(p_[0], q_[0]) + .01,
                        max(p_[1], q_[1]) + .01, color=(0.14, 0.14, 0.14), height=-0.005, rough=0.95)


# --- 3. Adoquin --------------------------------------------------------------------------------------------------
@T.tile
def paving_adoquin(c: Canvas):
    """Granite setts / concrete pavers, 20 x 10 cm in running bond, grey to pinkish, sand in the joints, worn
    and a few sunk. 3.2 x 3.2 m."""
    X, Z = _xz(c)
    cw, ch, nx, ny = 0.2, 0.1, 16, 32
    ix, iy, lx, lz = _grid(X, Z, cw, ch, nx, ny, 0.1)
    s = c.seed
    r = [_rh(ix, iy, s, k) for k in range(1, 5)]
    base = np.array((0.60, 0.59, 0.58), F)
    pink = np.array((0.68, 0.56, 0.53), F)
    dark = np.array((0.47, 0.47, 0.48), F)
    col = base + (pink - base) * (r[0] > 0.55)[..., None] * r[1][..., None]
    col = col + (dark - col) * (r[0] < 0.08)[..., None]
    col = col * (0.88 + 0.22 * r[2])[..., None]
    fine = _fn(X, Z, c, 0.03, 10, 2)
    wear = _fn(X, Z, c, 0.6, 11)
    grain = noise.hash01((X * c.sx).astype(np.int64) % c.W, (Z * c.sz).astype(np.int64) % c.H, s + 12) - 0.5
    rgb = col * (1 + 0.06 * wear + 0.08 * fine + 0.10 * grain)[..., None]
    # rounded corners, domed tops
    sd = sd_box(lx, lz, cw / 2, ch / 2, cw / 2 - 0.004, ch / 2 - 0.004) - 0.0
    inside = np.clip(-sd / 0.012, 0, 1)
    hgt = (0.004 * inside + (r[3] - 0.5) * 0.004) * (sd < 0)
    hgt = np.where(sd < 0, hgt, -0.01)
    sand = np.array((0.50, 0.45, 0.37), F) * (1 + 0.25 * fine)[..., None]
    rgb = np.where((sd >= 0)[..., None], sand, rgb * (0.88 + 0.12 * inside)[..., None])
    rough = np.where(sd < 0, 0.8 + 0.1 * fine, 0.97)
    _put(c, rgb, hgt, rough)


# --- 4. Maicillo -------------------------------------------------------------------------------------------------
@T.tile
def paving_maicillo(c: Canvas):
    """Compacted yellow-ochre gravel (maicillo): blotchy dust and packed patches, small pebbles, dry leaves,
    a few weed tufts at the edges of packed areas. 4 x 4 m."""
    X, Z = _xz(c)
    s = c.seed
    n = 160                                             # pebble cells of 2.5 cm
    cs = c.w_m / n
    ix, iy = np.floor(X / cs).astype(np.int64), np.floor(Z / cs).astype(np.int64)
    ix, iy = ix % n, iy % n
    lx, lz = X - np.floor(X / cs) * cs, Z - np.floor(Z / cs) * cs
    blot = _fn(X, Z, c, 0.7, 13, 4)
    mid = _fn(X, Z, c, 0.25, 14, 4)
    grain = noise.hash01((X * c.sx).astype(np.int64) % c.W, (Z * c.sz).astype(np.int64) % c.H, s + 15) - 0.5
    ochre = np.array((0.70, 0.55, 0.33), F)
    dust = np.array((0.80, 0.68, 0.46), F)
    packed = np.array((0.60, 0.46, 0.28), F)
    t = np.clip(0.55 + blot * 0.8, 0, 1)[..., None]
    rgb = packed + (dust - packed) * t
    rgb = rgb * (1 + 0.10 * mid + 0.10 * grain)[..., None] * (ochre / ochre.mean())[None, None] ** 0.3
    hgt = 0.003 * mid + 0.0015 * grain
    rough = 0.93 + 0.0 * mid
    # pebbles: a round stone in about a third of the cells, whitish to brown
    a = [_rh(ix, iy, s, 20 + k) for k in range(5)]
    rad = 0.004 + 0.006 * a[2]
    cx, cz = rad + (cs - 2 * rad) * a[0], rad + (cs - 2 * rad) * a[1]
    dist = np.hypot(lx - cx, lz - cz)
    peb = (a[3] < 0.35) & (dist < rad)
    tone = np.where(a[4] > 0.5, 0.82, 0.55)[..., None] * np.array((1.0, 0.92, 0.78), F)
    rgb = np.where(peb[..., None], tone * (1.1 - 0.4 * (dist / rad))[..., None], rgb)
    hgt = np.where(peb, 0.006 * np.sqrt(np.clip(1 - (dist / rad) ** 2, 0, 1)), hgt)
    # dry leaves (rotated 4 x 1.6 cm ellipses, 1 per 6 cells of 25 cm) and weed tufts (1 per 12 cells of 50 cm)
    for size, key, prob in ((0.25, 30, 0.17), (0.5, 40, 0.08)):
        m = int(round(c.w_m / size))
        cs2 = c.w_m / m
        jx, jy = np.floor(X / cs2).astype(np.int64), np.floor(Z / cs2).astype(np.int64)
        u, v = X - jx * cs2 - cs2 / 2, Z - jy * cs2 - cs2 / 2
        jx, jy = jx % m, jy % m
        b = [_rh(jx, jy, s, key + k) for k in range(5)]
        u, v = u - (b[0] - 0.5) * cs2 * 0.5, v - (b[1] - 0.5) * cs2 * 0.5
        if key == 30:
            ang = b[2] * math.pi
            e = np.hypot((u * np.cos(ang) + v * np.sin(ang)) / 0.02, (-u * np.sin(ang) + v * np.cos(ang)) / 0.008)
            on = (b[3] < prob) & (e < 1)
            col = np.array((0.38, 0.26, 0.13), F) * (0.8 + 0.4 * b[4])[..., None]
        else:
            e = np.hypot(u, v) / 0.022
            on = (b[3] < prob) & (e < 1) & (noise.hash01((X * c.sx).astype(np.int64), (Z * c.sz).astype(np.int64), s + 18) < 0.8)
            col = np.array((0.33, 0.40, 0.15), F) * (0.8 + 0.4 * b[4])[..., None]
            hgt = np.where(on, hgt + 0.004, hgt)
        rgb = np.where(on[..., None], col, rgb)
    _put(c, rgb, hgt, rough)


# --- 5. Tactile strip --------------------------------------------------------------------------------------------
@T.tile
def paving_tactil(c: Canvas):
    """Yellow podotactil tile, 40 x 40 cm, truncated domes on a 5 cm pitch, thin joints crossing the middle; the dome tops worn pale.
    Meant for a 40 cm wide strip: u across it, v along it (0.4 x 0.4 m repeat)."""
    X, Z = _xz(c)
    s = c.seed
    p = 0.05
    dx, dz = (X % p) - p / 2, (Z % p) - p / 2
    dist = np.hypot(dx, dz)
    fine = _fn(X, Z, c, 0.03, 21, 3)
    wear = _fn(X, Z, c, 0.15, 22)
    yellow = np.array((0.93, 0.74, 0.07), F)
    rgb = yellow * (1 + 0.06 * fine - 0.08 * np.clip(wear, 0, 1))[..., None]
    prof = np.clip((0.0135 - dist) / 0.003, 0, 1)
    top = np.clip((0.009 - dist) / 0.003, 0, 1)
    pale = np.array((0.88, 0.80, 0.50), F)
    rgb = rgb + (pale - rgb) * (top * np.clip(0.4 + wear, 0, 1) * 0.6)[..., None]
    hgt = 0.0035 * prof + 0.0005 * fine
    d = np.minimum(np.abs(X - 0.2), np.abs(Z - 0.2))                # joints cross mid-tile: a joint on the repeat edge mirrors the normals there
    joint = d < 0.003
    rgb = np.where(joint[..., None], np.array((0.30, 0.26, 0.12), F), rgb)
    hgt = np.where(joint, -0.004, hgt)
    _put(c, rgb, hgt, 0.7 + 0.15 * fine - 0.2 * top)
