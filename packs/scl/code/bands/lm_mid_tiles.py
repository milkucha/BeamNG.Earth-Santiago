"""The lm_mid tile materials (packs/scl/sheets/tiles_lm_mid.yaml), registered in urbiq.textures.tiles.DRAW from
here (this package is imported with the generator). Every pattern fits a whole number of repeats of the tile and
all noise is periodic over it."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures import tiles as T
from urbiq.textures.bands import lm_mid_util as U
from urbiq.textures.canvas import Canvas, F, sd_circle

T.LIGHT.update({"bne_urbiq_scl_lm_mirror": {"ao": 0.2, "shadow": 0.2}, "bne_urbiq_scl_lm_alu": {"ao": 0.4}})


def _fit(total, size):
    n = max(1, int(round(total / size)))
    return n, total / n


@T.tile
def lm_rubble(c: Canvas):
    P.plaster(c, 3)
    U.rubble(c, 0, 0, c.w_m, c.h_m, 41)


@T.tile
def lm_ashlar(c: Canvas):
    P.plaster(c, 5)
    U.ashlar(c, 0, 0, c.w_m, c.h_m, P.WALL, 43, bw=0.9, bh=0.45)


@T.tile
def lm_patina(c: Canvas):
    """Standing-seam sheet: seams every 0.5 m running up the slope, a mottled patina, dark run-off."""
    w, h = c.w_m, c.h_m
    seed = c.seed

    def colf(X, Z):
        n = noise.fbm_at(X, Z, 0.5, 0.5, seed, 4, w, h)
        s = noise.fbm_at(X, Z, 0.05, 0.9, seed + 1, 3, w, h)
        v = 0.86 * (1 + 0.10 * n) * (1 - 0.10 * np.clip(s, 0, 1))
        return np.stack([v, v * 0.99, v * 0.93], -1).astype(F)
    c.full(color=colf, height=0.0, rough=0.55)
    n, p = _fit(w, 0.5)
    for i in range(n):
        x = i * p
        c.rect(x - 0.02, 0, x + 0.02, h, mul=1.12, height=0.03)
        c.rect(x + 0.02, 0, x + 0.05, h, mul=0.8)


@T.tile
def lm_slate(c: Canvas):
    """Fish-scale slates: courses 0.2 m, scales 0.25 m wide with round tails, staggered; lichen spots."""
    w, h = c.w_m, c.h_m
    seed = c.seed
    nx, sw = _fit(w, 0.25)
    nz, sh = _fit(h, 0.2)

    def colf(X, Z):
        row = np.floor(Z / sh)
        xs = X + (row % 2) * sw / 2
        k = np.floor(xs / sw)
        u = xs - k * sw - sw / 2
        v = Z - row * sh
        tone = 0.88 + 0.16 * noise.hash01(k.astype(np.int64) % nx, row.astype(np.int64) % nz, seed)
        # the round tail of each scale: darker at its rim (the shadow line of the scale above)
        r = np.hypot(u / (sw / 2), (v - sh * 0.55) / (sh * 0.55))
        rim = np.clip((r - 0.85) / 0.15, 0, 1) * (v < sh * 0.55)
        lich = np.clip(noise.fbm_at(X, Z, 0.3, 0.3, seed + 2, 3, w, h) * 2 - 0.9, 0, 1) * 0.15
        val = tone * (1 - 0.45 * rim)
        out = np.stack([val, val * 1.0, val * 0.98], -1) * (1 - lich[..., None]) + lich[..., None] * np.array(
            [0.75, 0.72, 0.5], F)
        return out.astype(F)
    c.full(color=colf, height=lambda X, Z: (np.mod(Z, sh) / sh) * 0.01 + 0 * X, rough=0.6)


@T.tile
def lm_corten(c: Canvas):
    """GAM's weathering-steel skin: 1.2 x 2.4 m panels, seams in shadow; about half perforated with a 6 cm dot
    grid (dark behind), some panels' holes thinned out in bands; rust tones vary per panel, orange run-off."""
    w, h = c.w_m, c.h_m
    seed = c.seed
    nx, pw = _fit(w, 1.2)
    nz, ph = _fit(h, 2.4)
    base = U.rgb(U.CORTEN)

    def colf(X, Z):
        i = np.floor(X / pw).astype(np.int64) % nx
        j = np.floor(Z / ph).astype(np.int64) % nz
        t = noise.hash01(i, j, seed)
        n = noise.fbm_at(X, Z, 0.4, 0.4, seed + 1, 4, w, h)
        st = noise.fbm_at(X, Z, 0.04, 1.2, seed + 2, 3, w, h)
        col = base * (0.85 + 0.3 * t)[..., None] * (1 + 0.12 * n)[..., None] * (1 + 0.10 * st)[..., None]
        col = col * np.array([1.0 + 0.08 * 0, 1.0, 1.0], F)
        # perforations
        perf = noise.hash01(i, j, seed + 3) > 0.45
        dens = noise.hash01(i, j, seed + 4)
        gx = np.mod(X, 0.06) - 0.03
        gz = np.mod(Z, 0.06) - 0.03
        lz = np.mod(Z, ph) / ph
        holes = (np.hypot(gx, gz) < 0.014) & perf & ((lz < dens) | (dens > 0.7))
        col = np.where(holes[..., None], np.array([0.06, 0.05, 0.05], F), col)
        return col.astype(F)
    c.full(color=colf, height=0.0, rough=0.8)
    for i in range(nx):
        c.rect(i * pw - 0.012, 0, i * pw + 0.012, h, mul=0.35, height=-0.02)
    for j in range(nz):
        c.rect(0, j * ph - 0.012, w, j * ph + 0.012, mul=0.35, height=-0.02)


@T.tile
def lm_mirror(c: Canvas):
    """Reflective silver-blue glass, panes 1.8 m x one floor, thin white mullions and transoms, a sky gradient
    with clouds and a faint reflection of the next tower."""
    w, h = c.w_m, c.h_m
    seed = c.seed
    nx, pw = _fit(w, 1.8)

    def colf(X, Z):
        i = np.floor(X / pw).astype(np.int64) % nx
        tone = 1 + 0.06 * (noise.hash01(i, 0, seed) - 0.5)
        v = np.mod(Z, h) / h
        cl = noise.fbm_at(X, Z, 2.0, 1.2, seed + 3, 4, w, h)
        val = (0.62 + 0.12 * v + 0.10 * cl) * tone
        out = np.stack([val * 0.80, val * 0.90, val * 1.04], -1)
        sp = Z < 0.9            # the spandrel at the floor line
        spc = np.stack([val * 0.62, val * 0.70, val * 0.82], -1)
        return np.where(sp[..., None], spc, out).astype(F)
    c.full(color=colf, height=lambda X, Z: np.where(Z < 0.9, -0.005, -0.01) + 0 * X, rough=0.05)
    for i in range(nx):
        c.rect(i * pw - 0.025, 0, i * pw + 0.025, h, color=(0.86, 0.88, 0.90), height=0.03, rough=0.3)
    for z in (0.0, 0.9):
        c.rect(0, z - 0.025, w, z + 0.025, color=(0.86, 0.88, 0.90), height=0.03, rough=0.3)


@T.tile
def lm_alu(c: Canvas):
    """Silver aluminium composite panels (1.5 m x half a floor), recessed dark joints, a soft sheen."""
    w, h = c.w_m, c.h_m
    seed = c.seed
    nx, pw = _fit(w, 1.5)
    nz, ph = _fit(h, 1.875)

    def colf(X, Z):
        i = np.floor(X / pw).astype(np.int64) % nx
        j = np.floor(Z / ph).astype(np.int64) % nz
        t = 1 + 0.05 * (noise.hash01(i, j, seed) - 0.5)
        n = noise.fbm_at(X, Z, 0.8, 0.8, seed + 1, 3, w, h)
        v = 0.78 * t * (1 + 0.03 * n)
        return np.stack([v, v * 1.01, v * 1.03], -1).astype(F)
    c.full(color=colf, height=0.0, rough=0.35)
    for i in range(nx):
        c.rect(i * pw - 0.01, 0, i * pw + 0.01, h, mul=0.4, height=-0.01)
    for j in range(nz):
        c.rect(0, j * ph - 0.01, w, j * ph + 0.01, mul=0.4, height=-0.01)


@T.tile
def lm_brickstone(c: Canvas):
    """Rough rubble stone with lacing courses of brick every 1 m (Castillo Hidalgo's 1816-1870s walls), worn
    limewash over both."""
    w, h = c.w_m, c.h_m
    P.plaster(c, 7)
    U.rubble(c, 0, 0, w, h, 47, stone=0.28, colors=((0.62, 0.58, 0.52), (0.55, 0.52, 0.48), (0.68, 0.63, 0.55)),
             mortar=(0.70, 0.67, 0.60), joint=0.1)
    nz, ph = _fit(h, 1.0)
    for j in range(nz):
        z = j * ph
        P.brickwork(c, 0, z, w, z + 0.26, 53 + j, course=0.065, length=0.29, color=(0.62, 0.34, 0.25))
    # worn limewash
    c.full(mul=lambda X, Z: 1 + 0.10 * np.clip(noise.fbm_at(X, Z, 0.6, 0.6, 59, 3, w, h), 0, 1))
