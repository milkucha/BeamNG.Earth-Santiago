"""Tile materials of the western landmarks (packs/scl/sheets/tiles_lm_west.yaml): drawn here and registered in
urbiq.textures.tiles.DRAW when the bands package is imported (it always is before a sheet is drawn). In their own
colours: the landmarks tint them white or nearly."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures import tiles as T
from urbiq.textures.canvas import Canvas, F

IRON = (0.355, 0.455, 0.405)


def tile(fn):
    name = "bne_urbiq_scl_" + fn.__name__
    if name in T.DRAW:
        raise ValueError(f"tile {name} is drawn twice")
    T.DRAW[name] = fn
    return fn


T.LIGHT.setdefault("bne_urbiq_scl_lmw_iron", {"ao": 0.3})
T.LIGHT.setdefault("bne_urbiq_scl_lmw_shed_under", {"shadow": 0.2, "ao": 0.3})


@tile
def lmw_iron(c: Canvas):
    """Painted riveted iron, sage green: plates with lapped joints and rows of rivet heads, the paint worn."""
    w, h = c.w_m, c.h_m
    seed = c.seed

    def colf(X, Z):
        n = noise.fbm_at(X, Z, 0.3, 0.3, seed, 3, w, h)
        g = noise.at(X, Z, 0.005, 0.005, seed + 1, w, h) * 2 - 1
        v = 1 + 0.06 * n + 0.03 * g
        return np.asarray(IRON, F) * v[..., None]
    c.full(color=colf, height=0.0, rough=0.5)
    c.rect(0, h / 2 - 0.01, w, h / 2 + 0.01, mul=0.75, height=-0.004)
    c.rect(0, h / 2 + 0.01, w, h / 2 + 0.02, mul=1.08)
    for zr in (0.06, h / 2 - 0.06, h / 2 + 0.06, h - 0.06):
        for i in range(10):
            x = (i + 0.5) * w / 10
            c.shape(lambda X, Z, x=x, zr=zr: np.hypot(X - x, Z - zr) - 0.012, x - 0.02, zr - 0.02, x + 0.02,
                    zr + 0.02, color=P.scale(IRON, 1.12), height=0.008)


@tile
def lmw_copper(c: Canvas):
    """The Planetario's cone: copper sheet in standing seams running up the slope, weathered brown with a red and
    a dark cast, the sheets' cross laps staggered."""
    w, h = c.w_m, c.h_m
    seed = c.seed
    pitch = w / round(w / 0.45)

    def colf(X, Z):
        i = np.floor(X / pitch).astype(np.int64) % 97
        tone = 1 + 0.10 * (noise.hash01(i, 0, seed) - 0.5)
        n = noise.fbm_at(X, Z, 0.5, 1.5, seed + 1, 3, w, h)
        v = tone * (1 + 0.10 * n)
        return np.stack([0.50 * v, 0.27 * v, 0.20 * v], -1).astype(F)
    c.full(color=colf, height=0.0, rough=0.35)
    for k in range(round(w / pitch)):
        x = k * pitch
        c.rect(x - 0.015, 0, x + 0.015, h, color=(0.62, 0.36, 0.27), height=0.03, rough=0.3)
        c.rect(x + 0.015, 0, x + 0.04, h, mul=0.7)
        zl = (noise.h01(seed, k) * h)
        c.rect(x, zl, x + pitch, zl + 0.012, mul=0.75)


@tile
def lmw_red_tile(c: Canvas):
    """Glazed red-orange ceramic tiles 0.25 m square with pale joints (the Planetario's walls and cylinders)."""
    w, h = c.w_m, c.h_m
    seed = c.seed
    t = 0.25

    def colf(X, Z):
        i = np.floor(X / t).astype(np.int64) % 991
        j = np.floor(Z / t).astype(np.int64) % 991
        tone = 1 + 0.08 * (noise.hash01(i, j, seed) - 0.5)
        return np.asarray((0.72, 0.27, 0.15), F) * tone[..., None]
    c.full(color=colf, height=0.0, rough=0.3)
    for k in range(round(w / t)):
        c.rect(k * t - 0.006, 0, k * t + 0.006, h, color=(0.62, 0.45, 0.38), height=-0.003)
    for k in range(round(h / t)):
        c.rect(0, k * t - 0.006, w, k * t + 0.006, color=(0.62, 0.45, 0.38), height=-0.003)


@tile
def lmw_aggregate(c: Canvas):
    """Exposed-aggregate precast concrete, warm brown-beige with dark pebbles, panel joints every 3 m."""
    w, h = c.w_m, c.h_m
    seed = c.seed

    def colf(X, Z):
        g = noise.at(X, Z, 0.008, 0.008, seed, w, h)
        n = noise.fbm_at(X, Z, 0.6, 0.6, seed + 1, 3, w, h)
        v = 0.95 + 0.35 * (g - 0.5) + 0.05 * n
        return np.stack([0.60 * v, 0.52 * v, 0.43 * v], -1).astype(F)
    c.full(color=colf, height=lambda X, Z: 0.004 * noise.at(X, Z, 0.008, 0.008, seed, w, h), rough=0.9)
    c.rect(0, 0, 0.02, h, mul=0.6, height=-0.01)


@tile
def lmw_shed_roof(c: Canvas):
    """The shed's roof seen from above: dark grey ribbed sheet running down the slope, a glazed skylight panel in
    every truss bay with its glazing bars, dust and streaks."""
    w, h = c.w_m, c.h_m
    seed = c.seed
    pitch = w / round(w / 0.2)
    P.corrugated(c, 0, 0, w, h, pitch, (0.34, 0.35, 0.36), seed, 0.03, True, 0.6, rust=0.05)
    gx0, gx1, gz0, gz1 = 1.4, w - 1.4, 1.2, h - 1.6

    def glass(X, Z):
        n = noise.fbm_at(X, Z, 0.8, 0.8, seed + 2, 3, w, h)
        v = 0.50 + 0.08 * n + 0.06 * ((Z - gz0) / (gz1 - gz0))
        return np.stack([v * 0.95, v, v * 1.03], -1).astype(F)
    c.rect(gx0, gz0, gx1, gz1, color=glass, height=0.01, rough=0.1)
    nb = round((gx1 - gx0) / 0.6)
    for i in range(nb + 1):
        x = gx0 + (gx1 - gx0) * i / nb
        c.rect(x - 0.03, gz0, x + 0.03, gz1, color=(0.25, 0.27, 0.27), height=0.04)
    for z in (gz0, (gz0 + gz1) / 2, gz1):
        c.rect(gx0, z - 0.05, gx1, z + 0.05, color=(0.25, 0.27, 0.27), height=0.05)
    c.rect(0, 0, w, h, mul=lambda X, Z: 1 - 0.12 * np.clip(noise.fbm_at(X, Z, 1.5, 3.0, seed + 5, 3, w, h), 0, 1))


@tile
def lmw_shed_under(c: Canvas):
    """The shed's roof seen from below: dark sheeting between purlins, the skylights glowing in every bay."""
    w, h = c.w_m, c.h_m
    seed = c.seed

    def dark(X, Z):
        n = noise.fbm_at(X, Z, 1.0, 1.0, seed, 3, w, h)
        v = 0.11 * (1 + 0.2 * n)
        return np.stack([v * 1.05, v, v * 0.92], -1).astype(F)
    c.full(color=dark, height=0.0, rough=0.9)
    gx0, gx1, gz0, gz1 = 1.4, w - 1.4, 1.2, h - 1.6

    def lit(X, Z):
        n = noise.fbm_at(X, Z, 0.6, 0.6, seed + 3, 3, w, h)
        v = 0.78 + 0.08 * n
        return np.stack([v, v * 0.99, v * 0.94], -1).astype(F)
    c.rect(gx0, gz0, gx1, gz1, color=lit, height=0.02, rough=0.2)
    nb = round((gx1 - gx0) / 0.6)
    for i in range(nb + 1):
        x = gx0 + (gx1 - gx0) * i / nb
        c.rect(x - 0.035, gz0, x + 0.035, gz1, color=(0.12, 0.12, 0.11), height=-0.02)
    for z in (gz0, (gz0 + gz1) / 2, gz1):
        c.rect(gx0, z - 0.06, gx1, z + 0.06, color=(0.12, 0.12, 0.11), height=-0.03)
    for z in np.arange(0.3, h, 1.3):              # purlins along the shed
        c.rect(0, z - 0.09, w, z + 0.09, color=(0.17, 0.20, 0.18), height=-0.12)
        c.rect(0, z - 0.09, w, z - 0.05, mul=0.6)
    c.rect(w / 2 - 0.12, 0, w / 2 + 0.12, h, color=(0.20, 0.24, 0.22), height=-0.15)      # a rafter
