"""Shared parts of the low-rise bands (houses, street commerce, sheds, garden walls): the weathering, cables,
small barred windows, siding, profiled metal and fences the street photos show (out/tex_low/observations.md).

No band is drawn here; the low_* modules use these. Decorative things that do not repeat bay by bay (cables,
graffiti, flaking) change the colour only, never the relief, so a wall can start at any bay."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.canvas import Canvas, F, sd_circle, sd_segment

TERRACOTTA = (0.62, 0.30, 0.20)
FIBRE_CEMENT = (0.80, 0.79, 0.75)
STEEL_GREEN = (0.15, 0.27, 0.20)
STEEL_GREY = (0.30, 0.31, 0.32)
STEEL_BLACK = (0.10, 0.10, 0.11)
STEEL_BROWN = (0.30, 0.20, 0.14)
STEEL_BLUE = (0.16, 0.26, 0.42)
STEEL_RED = (0.45, 0.13, 0.11)
GATE_COLOURS = (STEEL_GREEN, STEEL_GREY, STEEL_BLACK, STEEL_BROWN, STEEL_BLUE, STEEL_RED, (0.85, 0.84, 0.80))
DOOR_COLOURS = (P.WOOD_MID, P.WOOD_DARK, P.WOOD_RED, STEEL_GREY, STEEL_GREEN, STEEL_BROWN, (0.90, 0.89, 0.86))
TAG_INK = ((0.08, 0.08, 0.09), (0.70, 0.12, 0.15), (0.15, 0.35, 0.70), (0.85, 0.75, 0.20), (0.55, 0.25, 0.60),
           (0.20, 0.55, 0.30), (0.92, 0.92, 0.90))
HEDGE = (0.14, 0.27, 0.11)


def rgb(v):
    return np.asarray(v, F)


# --- walls and weathering ---------------------------------------------------------------------------------------
def wall(c: Canvas, seed: int, mottle=0.045, streak=0.05, grime=0.10, relief=0.003, base=P.WALL):
    """Painted render, near-white, dirtier at the foot."""
    P.plaster(c, seed, base=base, mottle=mottle, streak=streak, relief=relief, grime_bottom=grime)


def dado(c: Canvas, x0, x1, h, seed: int, k=0.62, color=None):
    """A painted base (zocalo): a darker shade of the tint (or its own colour), a chipped upper edge, scuffs."""
    def m(X, Z):
        n = noise.fbm_at(X, Z, 0.4, 0.3, seed, 3, c.w_m)
        edge = h + 0.03 * noise.at(X, Z, 0.07, 1.0, seed + 1, c.w_m)
        inside = np.clip((edge - Z) / 0.01, 0, 1)
        return 1 + (F(k) * (1 + 0.06 * n) - 1) * inside
    if color is None:
        c.rect(x0, 0, x1, h + 0.05, mul=m)
    else:
        col = rgb(color)
        c.rect(x0, 0, x1, h, color=lambda X, Z: col * (1 + 0.06 * noise.fbm_at(X, Z, 0.4, 0.3, seed, 3, c.w_m))[
            ..., None])
    c.rect(x0, h - 0.015, x1, h, mul=0.85)


def flaking(c: Canvas, x0, x1, z0, z1, seed: int, amount=0.5, under=(0.80, 0.78, 0.74)):
    """Paint flaking off in patches, showing the grey render under it (colour only)."""
    u = rgb(under)

    def f(X, Z):
        n = noise.fbm_at(X, Z, 0.5, 0.3, seed, 4, c.w_m)
        t = np.clip((n - (0.62 - 0.3 * amount)) * 6, 0, 1)
        return t * 0.7
    reg = c.region(x0, z0, x1, z1)
    if reg is None:
        return
    a = (f(reg.X, reg.Z) * reg.cov).astype(F)
    c.apply(reg, a, color=lambda X, Z: u * (0.95 + 0.1 * noise.at(X, Z, 0.05, 0.05, seed + 3, c.w_m))[..., None]
            + 0 * X[..., None], rough=0.95)


def repaint(c: Canvas, x0, x1, z0, z1, k=1.05):
    """A patch painted over in a slightly different shade (over graffiti or damp), with crisp edges."""
    c.rect(x0, z0, x1, z1, mul=k)


def _tag_sd(pts, r):
    def sd(X, Z):
        d = None
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            e = sd_segment(X, Z, ax, az, bx, bz, r)
            d = e if d is None else np.minimum(d, e)
        return d
    return sd


def graffiti(c: Canvas, x0, x1, z0, z1, seed: int, n=4, scale_m=0.5):
    """Abstract graffiti, colour only and with no letters: bubble 'throw-ups' (a fat rounded fill with a dark
    outline), thin scribbled tags, and blocks painted over in a slightly different shade."""
    rng = np.random.default_rng(seed & 0xFFFFFFFF)
    for i in range(n):
        w = min(scale_m * (1.0 + 1.4 * rng.random()), max(x1 - x0 - 0.1, 0.2))
        h = min(scale_m * (0.45 + 0.35 * rng.random()), max(z1 - z0, 0.2))
        cx = x0 + w / 2 + max(x1 - x0 - w, 0) * rng.random()
        cz = z0 + h / 2 + max(z1 - z0 - h, 0) * rng.random()
        kind = rng.random()
        if kind < 0.4:          # painted over: a block in a near-wall shade, crisp edges
            c.rect(cx - w / 2, cz - h / 2, cx + w / 2, cz + h / 2, mul=0.9 + 0.16 * rng.random())
            continue
        steps = 4 + int(rng.integers(4))
        pts = [(cx - w / 2 + w * s / (steps - 1), cz + (rng.random() - 0.5) * h * 0.5) for s in range(steps)]
        box = (cx - w / 2 - h, cz - h, cx + w / 2 + h, cz + h)
        if kind < 0.8:          # a throw-up: fill, then outline
            r = h * (0.32 + 0.12 * rng.random())
            sd = _tag_sd(pts, r)
            fill = rgb(TAG_INK[int(rng.integers(1, len(TAG_INK)))])
            line = rgb(TAG_INK[0] if rng.random() < 0.7 else TAG_INK[int(rng.integers(len(TAG_INK)))])
            c.shape(lambda X, Z, sd=sd: np.abs(sd(X, Z)) - 0.022, *box, color=line, opacity=0.92)
            c.shape(lambda X, Z, sd=sd: sd(X, Z) + 0.022, *box, color=fill, opacity=0.88)
            for k in range(1, steps - 1):    # the gaps between 'letters'
                gx = (pts[k][0] + pts[k - 1][0]) / 2 + w / (steps - 1) / 2
                c.shape(lambda X, Z, gx=gx: np.maximum(np.abs(X - gx) - 0.012, np.abs(Z - cz) - r * 0.8), *box,
                        color=line, opacity=0.85)
        else:                   # a scribbled tag: one thin looping stroke
            r = 0.012 + 0.008 * rng.random()
            loop = []
            for s in range(24):
                t = s / 23
                loop.append((cx - w / 2 + w * t + 0.08 * math.cos(t * 31), cz + h * 0.4 * math.sin(t * 27 + i)))
            ink = rgb(TAG_INK[int(rng.integers(len(TAG_INK)))])
            c.shape(_tag_sd(loop, r), *box, color=ink, opacity=0.9)


def cables(c: Canvas, seed: int, n=3, zlo=2.35, zhi=2.75, sag=0.18):
    """Overhead cables sagging across the whole band (they wrap with the sheet), colour only."""
    for i in range(n):
        z = zlo + (zhi - zlo) * noise.h01(seed, i, "z")
        s = sag * (0.4 + noise.h01(seed, i, "s"))
        ph = noise.h01(seed, i, "p")
        th = 0.008 + 0.01 * noise.h01(seed, i, "t")

        def sd(X, Z, z=z, s=s, ph=ph, th=th):
            t = (X / c.w_m) + ph
            zc = z - s * (0.5 - 0.5 * np.cos(2 * math.pi * t))      # a smooth sag that wraps with the sheet
            return np.abs(Z - zc) - th
        c.shape(sd, 0, zlo - sag * 1.5 - 0.05, c.w_m, zhi + 0.05, color=(0.06, 0.06, 0.06), opacity=0.95)


def coping(c: Canvas, z, h=0.12, proj=0.05, x0=None, x1=None):
    """A plain parapet cap with the stain it sheds."""
    x0 = 0.0 if x0 is None else x0
    x1 = c.w_m if x1 is None else x1
    c.rect(x0, z, x1, z + h, color=P.scale(P.WALL, 0.97), height=proj)
    c.rect(x0, z + h - 0.02, x1, z + h, mul=1.05)
    c.rect(x0, z - 0.012, x1, z, mul=0.7)
    P.shade_band(c, x0, x1, z, 0.25, 0.2)


def tile_eave(c: Canvas, z0, x0=None, x1=None, depth=0.30, seed=0):
    """Clay-tile eave seen from the street: rafter shadow on the wall and the row of round tile ends, in their own
    terracotta colour, at the top of the band (z0 up to the band top)."""
    x0 = 0.0 if x0 is None else x0
    x1 = c.w_m if x1 is None else x1
    top = c.h_m
    P.shade_band(c, x0, x1, z0, 0.5, 0.45)
    col = rgb(TERRACOTTA)
    pitch = 0.20

    def f(X, Z):
        u = ((X - x0) / pitch) % 1.0
        lit = 0.75 + 0.35 * np.sin(u * math.pi)
        n = noise.fbm_at(X, Z, 0.3, 0.3, seed, 3, c.w_m)
        tone = 0.9 + 0.2 * noise.hash01(np.floor((X - x0) / pitch).astype(np.int64) % 4096, 0, seed)
        return col * (lit * tone * (1 + 0.08 * n))[..., None]
    c.rect(x0, z0, x1, top, color=f, height=depth, rough=0.8)
    c.rect(x0, z0, x1, z0 + 0.03, mul=0.45)


def small_window(c: Canvas, x0, z0, x1, z1, seed: int, reja="plain", frame=P.ALU, reja_col=P.IRON, panes=2,
                 blind=None):
    """An aluminium slider with its reja (plain, diamond, sun, colonial, lattice or None) and maybe an exterior
    roller blind (persiana) partly down."""
    P.slider(c, x0, z0, x1, z1, seed, frame, panes=panes)
    if blind is not None:
        down = blind
        bz = z1 - (z1 - z0) * down
        P.roller_shutter(c, x0 + 0.04, bz, x1 - 0.03, z1 + 0.18, down=1.0,
                         color=P.pick(((0.90, 0.89, 0.85), (0.55, 0.42, 0.30), (0.80, 0.78, 0.72)), seed, "pb"),
                         seed=seed, slat=0.045, box=0.18, depth=0.02)
    if reja == "lattice":
        lattice(c, x0 - 0.07, z0 - 0.05, x1 + 0.07, z1 + 0.05, reja_col)
    elif reja:
        P.grille(c, x0 - 0.07, z0 - 0.05, x1 + 0.07, z1 + 0.05, reja, 0.11, 0.017, color=reja_col, height=0.08,
                 seed=seed)


def lattice(c: Canvas, x0, z0, x1, z1, color=P.IRON, cell=0.22, bar=0.016):
    """A diamond-lattice reja (flat bars crossing at 45 degrees inside a frame)."""
    P.frame(c, x0, z0, x1, z1, bar * 1.5, color, 0.08)
    w, h = x1 - x0, z1 - z0

    def sd(X, Z):
        u = (X - x0 + Z - z0) / cell
        v = (X - x0 - (Z - z0)) / cell
        du = np.abs(u - np.round(u)) * cell / math.sqrt(2)
        dv = np.abs(v - np.round(v)) * cell / math.sqrt(2)
        return np.minimum(du, dv) - bar / 2
    c.shape(sd, x0, z0, x1, z1, color=color, height=0.08, rough=0.5)


def steel_door(c: Canvas, x0, z0, x1, z1, color, seed: int, style="panel", depth=0.12):
    """A sheet-steel house door: plain panels, a barred glass light at the top, or ribbed."""
    P.reveal(c, x0, z0, x1, z1, depth, 0.05)
    col = rgb(color)

    def f(X, Z):
        n = noise.fbm_at(X, Z, 0.4, 0.4, seed, 3, c.w_m)
        dirt = np.clip(1 - (Z - z0) / 0.7, 0, 1) * 0.15
        return col * (1 + 0.05 * n - dirt)[..., None]
    c.rect(x0 + 0.05, z0, x1 - 0.03, z1 - 0.04, color=f, height=-depth + 0.03, rough=0.45)
    if style == "panel":
        P.panel(c, x0 + 0.15, z0 + 0.15, x1 - 0.13, z0 + (z1 - z0) * 0.45, f, h=-depth + 0.03)
        P.panel(c, x0 + 0.15, z0 + (z1 - z0) * 0.52, x1 - 0.13, z1 - 0.18, f, h=-depth + 0.03)
    elif style == "light":
        gz0 = z0 + (z1 - z0) * 0.55
        P.glass(c, x0 + 0.18, gz0, x1 - 0.16, z1 - 0.2, seed, depth=-depth - 0.02, interior="dark", refl=0.6)
        P.grille(c, x0 + 0.18, gz0, x1 - 0.16, z1 - 0.2, "plain", 0.09, 0.016, color=P.scale(color, 0.8),
                 height=-depth + 0.06)
        P.panel(c, x0 + 0.15, z0 + 0.15, x1 - 0.13, gz0 - 0.08, f, h=-depth + 0.03)
    else:
        x = x0 + 0.15
        while x < x1 - 0.12:
            c.rect(x, z0 + 0.08, x + 0.025, z1 - 0.1, mul=1.12, height=-depth + 0.045)
            x += 0.1
    c.rect(x1 - 0.2, z0 + 0.95, x1 - 0.17, z0 + 1.1, color=(0.75, 0.72, 0.62), height=-depth + 0.07)


def siding(c: Canvas, x0, z0, x1, z1, color, seed: int, board=0.20, horizontal=True, height=0.01, overlap=True):
    """Timber or fibre-cement weatherboarding: boards with a shadow line under each lap."""
    col = rgb(color)

    def f(X, Z):
        q = ((Z - z0) if horizontal else (X - x0)) / board
        t = q % 1.0
        idx = np.floor(q).astype(np.int64)
        tone = 0.93 + 0.12 * noise.hash01(idx % 4096, 0, seed)
        g = noise.fbm_at(X, Z, 0.6 if horizontal else 0.012, 0.012 if horizontal else 0.6, seed + 1, 3, c.w_m)
        lap = np.where(t < 0.12, 0.62 + 2.5 * t, 1.0) if overlap else np.where(t < 0.05, 0.6, 1.0)
        return col * (tone * lap * (1 + 0.06 * g))[..., None]

    def hf(X, Z):
        t = (((Z - z0) if horizontal else (X - x0)) / board) % 1.0
        return height + 0.012 * t + 0 * X + 0 * Z
    c.rect(x0, z0, x1, z1, color=f, height=hf, rough=0.8)


def ribbed(c: Canvas, x0, z0, x1, z1, color, seed: int, pitch=0.25, rib=0.05, depth=0.03, horizontal=False,
           rust=0.0, dirt=0.15):
    """Trapezoidal profiled metal sheet (big-box and shed cladding): flat pans and narrow ribs, the ribs' lit and
    shaded flanks, dirt streaks from the top and splash at the foot."""
    col = rgb(color)

    def ph(X, Z):
        return (((Z - z0) if horizontal else (X - x0)) / pitch) % 1.0

    def f(X, Z):
        t = ph(X, Z)
        w = rib / pitch
        lit = np.where(t < w * 0.3, 1.12, np.where(t < w * 0.7, 1.0, np.where(t < w, 0.70, 0.95)))
        n = noise.fbm_at(X, Z, 0.8, 1.2, seed, 3, c.w_m)
        st = noise.fbm_at(X, Z, 0.12, 2.5, seed + 2, 3, c.w_m)
        streak = np.clip(st * 1.6 - 0.3, 0, 1) * np.clip((Z - z0) / max(z1 - z0, 1e-3), 0, 1) * F(dirt)
        foot = np.clip(1 - (Z - z0) / 0.6, 0, 1) * F(dirt)
        out = col[None, None, :] * (lit * (1 + 0.04 * n - streak - foot))[..., None]
        if rust:
            r = noise.fbm_at(X, Z, 0.1, 0.8, seed + 7, 3, c.w_m)
            a = (np.clip(r * 2.2 - 0.9 + rust, 0, 1) * rust)[..., None]
            out = out * (1 - a) + rgb((0.45, 0.26, 0.15)) * lit[..., None] * a
        return out

    def hf(X, Z):
        t = ph(X, Z)
        return np.where(t < rib / pitch, depth, 0.0) + 0 * X + 0 * Z
    c.rect(x0, z0, x1, z1, color=f, height=hf, rough=0.45)


def slats(c: Canvas, x0, z0, x1, z1, color, seed: int, slat=0.09, gap=0.012, horizontal=True, height=0.04):
    """A timber slat fence or gate: boards with dark gaps and grain."""
    col = rgb(color)

    def f(X, Z):
        q = ((Z - z0) if horizontal else (X - x0)) / (slat + gap)
        t = (q % 1.0) * (slat + gap)
        idx = np.floor(q).astype(np.int64)
        tone = 0.88 + 0.2 * noise.hash01(idx % 4096, 1, seed)
        g = noise.fbm_at(X, Z, 0.5 if horizontal else 0.01, 0.01 if horizontal else 0.5, seed + 1, 3, c.w_m)
        out = col * (tone * (1 + 0.12 * g))[..., None]
        return np.where((t > slat)[..., None], col * 0.25, out)
    c.rect(x0, z0, x1, z1, color=f, height=height, rough=0.85)


def electric_fence(c: Canvas, x0, x1, z, posts=1.5, wires=5, gap=0.11):
    """Electric-fence brackets on a wall top and the thin wires between them."""
    x = x0 + posts / 2
    while x < x1:
        c.rect(x - 0.012, z - 0.05, x + 0.012, z + gap * wires + 0.04, color=P.STEEL_DARK, height=0.06)
        for i in range(wires):
            c.rect(x - 0.03, z + gap * (i + 0.5) - 0.01, x + 0.03, z + gap * (i + 0.5) + 0.01,
                   color=(0.9, 0.9, 0.85), height=0.07)
        x += posts
    for i in range(wires):
        zz = z + gap * (i + 0.5)
        c.rect(x0, zz - 0.003, x1, zz + 0.003, color=(0.55, 0.56, 0.57), height=0.065)


def pier(c: Canvas, cx, z1, w=0.36, proj=0.08, cap=True, brick=None, seed=0):
    """A wall pier (render or brick) with a cap."""
    x0, x1 = cx - w / 2, cx + w / 2
    if brick is not None:
        P.brickwork(c, x0, 0, x1, z1, seed, color=brick, height=proj)
    else:
        c.rect(x0, 0, x1, z1, color=P.scale(P.WALL, 0.98), height=proj)
    c.rect(x0, 0, x0 + 0.03, z1, mul=1.04)
    c.rect(x1 - 0.04, 0, x1, z1, mul=0.78)
    if cap:
        c.rect(x0 - 0.04, z1, x1 + 0.04, z1 + 0.07, color=P.scale(P.WALL, 0.96), height=proj + 0.04)
        c.rect(x0 - 0.04, z1 - 0.012, x1 + 0.04, z1, mul=0.65)


def behind(c: Canvas, z0, seed: int, garden=True, tone=(0.62, 0.62, 0.58)):
    """What is seen through a fence: the house front in shade, and shrubs."""
    col = rgb(tone)
    c.rect(0, z0, c.w_m, c.h_m, color=lambda X, Z: col * (0.65 + 0.25 * np.clip((Z - z0) / 1.6, 0, 1) + 0.05 *
                                                           noise.fbm_at(X, Z, 0.8, 0.6, seed, 3, c.w_m))[..., None],
           height=-0.5, rough=0.9)
    if garden:
        P.foliage(c, 0, z0, c.w_m, c.h_m, seed + 1, 0.55, color=(0.22, 0.36, 0.16), height=-0.45)


def ac_unit(c: Canvas, x, z, seed):
    P.ac_unit(c, x, z, seed, w=0.72, h=0.5)


def gas_meter(c: Canvas, x, z, seed):
    """A small grey meter box with a pipe down to the ground."""
    c.rect(x, z, x + 0.32, z + 0.42, color=(0.70, 0.71, 0.70), height=0.08)
    c.rect(x + 0.02, z + 0.24, x + 0.30, z + 0.36, color=(0.25, 0.27, 0.28), height=0.07)
    c.rect(x + 0.13, 0, x + 0.17, z, color=(0.78, 0.66, 0.25), height=0.05)
