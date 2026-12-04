"""Office towers (glass_tower, sheet bne_urbiq_scl_apt_d; core on _c) and the social block's mural gable (_c).

The curtain walls are bands, not tile materials: one floor (3.6 m) of eight 1.5 m modules over 12 m, two variants
per family picked floor by floor, each wall from its own hashed module, so floors and walls differ in what shows
through the glass (blinds at hashed heights, a lit office, an opened vent) at no cost in materials (a tile per
variant would add a draw call per tower; the corridor's tile budget allows 16 materials). The glass is drawn in its
own colour (teal mirror, dark grey, bronze); the tower's palette is near neutral and only shifts it."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import rain
from urbiq.textures.canvas import Canvas, F

MODULE = 1.5

KINDS = {
    #            glass (own colour)    reflect  spandrel h, colour (None: same glass, darker)   mullion
    "blue":   dict(glass=(0.25, 0.40, 0.46), refl=0.80, sp=0.90, sp_col=None, mull=(0.62, 0.66, 0.68), mw=0.05,
                   fins=0.0),
    "band":   dict(glass=(0.17, 0.19, 0.21), refl=0.65, sp=1.15, sp_col=(0.80, 0.81, 0.80), mull=(0.74, 0.75, 0.76),
                   mw=0.06, fins=0.28),
    "stone":  dict(glass=(0.42, 0.34, 0.25), refl=0.70, sp=1.05, sp_col=(0.74, 0.70, 0.64), mull=(0.30, 0.26, 0.22),
                   mw=0.05, fins=0.0, pier=0.55),
}
STYLES = {
    "a": dict(blind=0.30, lit=0.10, vent=0.05, empty=0.0),
    "b": dict(blind=0.65, lit=0.05, vent=0.10, empty=0.0),
    "c": dict(blind=0.20, lit=0.25, vent=0.0, empty=0.5),
}


def _skyline(X, w, seed):
    """Height (0..1 of the vision glass) of the buildings reflected opposite, along x (periodic over w)."""
    blk = noise.fbm_at(X, X * 0 + 0.5, 2.2, 1.0, seed, 2, w, None)
    step = np.floor((X / w) * 7 + 0.5 * noise.at(X, X * 0, 0.9, 1.0, seed + 1, w, None))
    tall = noise.hash01(step.astype(np.int64) % 7, 0, seed)
    return np.clip(0.05 + 0.30 * tall ** 2 + 0.08 * blk, 0.0, 0.5)


def curtain_wall(c: Canvas, kind: str, style: str):
    """One floor of curtain wall: vision glass over a spandrel at the floor line, mullions every module."""
    k = KINDS[kind]
    st = STYLES[style]
    w, h = c.w_m, c.h_m
    n = max(1, round(w / MODULE))
    mod = w / n
    seed = c.seed
    sp = k["sp"]
    glass = np.asarray(k["glass"], F)
    floor_empty = noise.h01(seed, "empty") < st["empty"]

    def colf(X, Z):
        i = (np.floor(X / mod).astype(np.int64)) % n
        u = (X % mod) / mod
        v = np.clip((Z - sp) / (h - sp), 0, 1)                    # 0..1 up the vision glass
        warp = 0.05 * (noise.hash01(i, 3, seed) - 0.5)            # each pane bends the reflection its own way
        sky = _skyline(X, w, seed + 7) + warp
        refl_bld = (v + 0.02 * np.sin(u * math.pi)) < sky
        cloud = noise.fbm_at(X, Z, 3.0, 1.2, seed + 3, 3, w, h)
        skyv = 0.72 + 0.22 * v + 0.14 * cloud
        bld = 0.52 + 0.06 * noise.hash01(np.floor(X / 0.7).astype(np.int64) % 64, 1, seed) + \
            0.03 * ((Z * 3.3) % 1.0 < 0.5)
        refl = np.where(refl_bld, bld, skyv)
        streak = 0.12 * np.exp(-((u - 0.2 - 0.5 * noise.hash01(i, 1, seed)) + (v - 0.5) * 0.7) ** 2 / 0.015)
        # what is behind the glass: an office floor, ceiling lights, blinds at hashed heights
        room = 0.10 + 0.05 * noise.at(X, Z, 0.5, 0.5, seed + 5, w, h)
        lit = noise.hash01(i, 4, seed) < st["lit"]
        room = np.where(lit, 0.30 + 0.25 * v, room)
        lights = (np.abs(v - 0.93) < 0.025) & ((X % 1.2) < 0.6) & ~np.asarray(floor_empty)
        room = np.where(lights, 0.55 if not floor_empty else room, room)
        blind_on = noise.hash01(i, 5, seed) < st["blind"]
        lvl = 1 - (0.15 + 0.75 * noise.hash01(i, 6, seed))
        slats = 0.85 + 0.15 * ((Z * 28) % 1.0 < 0.75)
        room = np.where(blind_on & (v > lvl), 0.62 * slats, room)
        a = k["refl"]
        val = room * (1 - a) + refl * a
        out = glass[None, None, :] * (val / 0.55)[..., None] + streak[..., None]
        # an opened top-hung vent: a darker wedge and a shifted reflection
        vent = (noise.hash01(i, 8, seed) < st["vent"]) & (v > 0.55) & (v < 0.95)
        out = np.where(vent[..., None], out * 0.62, out)
        # the spandrel
        if k["sp_col"] is None:
            spv = (0.55 + 0.08 * cloud) * (0.9 + 0.1 * (Z / sp))
            spc = glass[None, None, :] * spv[..., None]
        else:
            n2 = noise.fbm_at(X, Z, 1.2, 0.6, seed + 9, 3, w, h)
            spc = np.asarray(k["sp_col"], F)[None, None, :] * (0.97 + 0.04 * n2)[..., None]
            spc = spc * np.where((Z % (sp / 2)) < 0.012, 0.75, 1.0)[..., None]       # panel joint
        return np.where((Z < sp)[..., None], spc, out).astype(F)

    def hf(X, Z):
        return np.where(Z < sp, -0.01 if k["sp_col"] is None else 0.0, -0.03) + 0 * X

    c.full(color=colf, height=hf, rough=lambda X, Z: np.where(Z < sp, 0.12 if k["sp_col"] is None else 0.45,
                                                                0.05) + 0 * X)
    mc = k["mull"]
    mw = k["mw"]
    for j in range(n):
        x = j * mod
        if k.get("pier") and j % 2 == 0:       # 1990s stone-clad piers every second module
            pw = k["pier"]
            P.stone_panels(c, x - pw / 2, 0, x + pw / 2, h, k["sp_col"], seed + j, pw=pw, ph=h / 4,
                           height=0.10)
            c.rect(x + pw / 2 - 0.05, 0, x + pw / 2, h, mul=0.7)
            continue
        c.rect(x - mw / 2, 0, x + mw / 2, h, color=mc, height=0.06, rough=0.35)
        c.rect(x + mw / 4, 0, x + mw / 2, h, mul=0.8)
        if k["fins"]:                          # a deep vertical fin: lit face, its shadow on the glass
            c.rect(x - 0.03, 0, x + 0.03, h, color=P.scale(mc, 1.05), height=k["fins"], rough=0.35)
            c.rect(x + 0.03, sp, x + 0.20, h, mul=0.82)
    for z in (0.0, sp):
        c.rect(0, z - 0.03, w, z + 0.03, color=mc, height=0.05, rough=0.35)
        c.rect(0, z - 0.03, w, z - 0.015, mul=0.75)
    if kind == "stone":                        # the stone spandrel: a drip line and soot under the sill
        c.rect(0, sp - 0.05, w, sp, mul=0.8, height=0.04)
        P.streaks(c, 0, w, sp - 0.05, 0.6, 0.12, seed + 11)


LIGHT = {"shadow": 0.35, "ao": 0.4}


@band(light=LIGHT)
def apt_cw_blue_a(c: Canvas, b, var):
    curtain_wall(c, "blue", "a")


@band(light=LIGHT)
def apt_cw_blue_b(c: Canvas, b, var):
    curtain_wall(c, "blue", "b")


@band(light=LIGHT)
def apt_cw_band_a(c: Canvas, b, var):
    curtain_wall(c, "band", "a")


@band(light=LIGHT)
def apt_cw_band_b(c: Canvas, b, var):
    curtain_wall(c, "band", "c")


@band(period=2, light=LIGHT)
def apt_cw_stone_a(c: Canvas, b, var):
    curtain_wall(c, "stone", "a")


@band(period=2, light=LIGHT)
def apt_cw_stone_b(c: Canvas, b, var):
    curtain_wall(c, "stone", "b")


@band(period=4)
def apt_mural(c: Canvas, b, var):
    """A blind gable with a painted supergraphic (no text): broad diagonal colour stripes, faded. The stripes run
    one floor height up per floor exactly, so with a single side variant (every floor of the wall this band, from
    the same bay) they continue unbroken from the ground to the eaves."""
    w, h = c.w_m, c.h_m
    P.plaster(c, _seed(c, "mw"), mottle=0.05, streak=0.08, relief=0.002)
    pal = np.asarray([(0.80, 0.36, 0.26), (0.90, 0.70, 0.26), (0.24, 0.44, 0.58), (0.34, 0.56, 0.42),
                      (0.90, 0.88, 0.82), (0.52, 0.30, 0.46)], F)
    seed = c.seed

    def colf(X, Z):
        t = (X / w) * 2 + (Z / h) * 2                               # 6 stripes a floor: the colours repeat
        band_i = np.floor(t * 3).astype(np.int64) % 6
        col = pal[band_i]
        fade = 0.86 + 0.08 * noise.fbm_at(X, Z, 1.5, 1.5, seed, 3, w, h)
        return col * fade[..., None]
    c.full(color=colf, rough=0.85, opacity=0.9)
    P.downpipe(c, 0.35, 0, h, 0.1)


# --- bands ----------------------------------------------------------------------------------------------------------
GRANITE = ((0.30, 0.29, 0.29), (0.55, 0.50, 0.45), (0.70, 0.68, 0.64))


@band(period=4)
def apt_glass_lobby(c: Canvas, b, var):
    """Office tower lobby (El Golf, Nueva Las Condes; gt 63, 68, 2): structural glazing two storeys high set back
    behind granite-clad columns, the lit lobby behind, a revolving door under a glass canopy in one bay of four,
    a dark podium fascia band over it all."""
    s0 = _seed(c, "gl")
    P.plaster(c, s0, mottle=0.02, streak=0.02)
    granite = P.pick(GRANITE, c.seed, "gr")
    zt = 4.35                                    # top of the glazing
    c.rect(0, 0, c.w_m, zt, color=(0.20, 0.20, 0.21), height=-0.9)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "glb", k)
        x0, x1 = x + 0.35, x + w - 0.35
        c.rect(x0, 0.0, x1, zt, color=lambda X, Z: np.asarray((0.66, 0.62, 0.55), F) *
               (0.45 + 0.25 * np.clip(Z / zt, 0, 1))[..., None], height=-0.9, rough=0.1)
        c.rect(x0, 0.0, x1, 0.15, color=(0.72, 0.70, 0.66), height=-0.9, rough=0.2)        # polished floor
        c.rect(x0 + 0.6, 0.15, x0 + 1.6, 1.1, color=(0.30, 0.26, 0.22), height=-0.9)       # the reception desk
        c.rect(x0, zt - 0.4, x1, zt - 0.3, color=(0.95, 0.93, 0.85), height=-0.9)          # the lobby's lights
        c.rect(x0, 0.0, x1, zt, color=lambda X, Z: np.asarray(P.SKY, F) * (0.45 + 0.6 * np.clip(Z / zt, 0, 1))[
            ..., None] + 0 * X[..., None], opacity=0.35, rough=0.06)                          # reflection
        c.rect(x0, 0.0, x1, zt, mul=lambda X, Z: 1 + 0.3 * np.exp(-((((X - x0) / (x1 - x0)) - 0.3) +
                                                                   Z / zt * 0.5 - 0.25) ** 2 / 0.01))
        for j in range(1, 3):                    # glass fins / joints
            jx = x0 + (x1 - x0) * j / 3
            c.rect(jx - 0.015, 0.0, jx + 0.015, zt, color=(0.55, 0.62, 0.62), height=-0.8, rough=0.1)
        c.rect(x0, 2.6, x1, 2.63, color=(0.55, 0.62, 0.62), height=-0.8)
        if k % 4 == 1:                           # revolving door and canopy
            cx = (x0 + x1) / 2
            c.rect(cx - 1.0, 0.0, cx + 1.0, 2.4, color=(0.22, 0.22, 0.23), height=-0.6)
            P.glass(c, cx - 0.95, 0.0, cx + 0.95, 2.35, s + 1, depth=-0.55, interior="dark", refl=0.8)
            c.rect(cx - 0.03, 0.0, cx + 0.03, 2.35, color=(0.70, 0.70, 0.70), height=-0.5)
            c.rect(cx - 1.0, 2.35, cx + 1.0, 2.45, color=(0.70, 0.70, 0.70), height=-0.5)
            c.rect(x - 0.2, 2.75, x + w + 0.2, 2.9, color=(0.75, 0.76, 0.77), height=0.9, rough=0.3)  # canopy
            c.rect(x - 0.2, 2.9, x + w + 0.2, 2.95, color=(0.62, 0.72, 0.72), height=0.9, opacity=0.7)
            P.shade_band(c, x0, x1, 2.75, 1.2, 0.3)
    P.shade_band(c, 0, c.w_m, zt, 1.4, 0.45)
    for k, x, w in bays(c, b.bays):              # granite-clad columns
        P.stone_panels(c, x - 0.35, 0.0, x + 0.35, zt, granite, s0 + k, pw=0.7, ph=0.9, height=0.15)
        c.rect(x + 0.30, 0.0, x + 0.35, zt, mul=0.7)
    # the podium fascia: dark composite panel, a light reveal line
    c.rect(0, zt, c.w_m, c.h_m, color=(0.26, 0.27, 0.28), height=0.2, rough=0.4)
    c.rect(0, zt, c.w_m, zt + 0.04, mul=0.6)
    c.rect(0, c.h_m - 0.12, c.w_m, c.h_m - 0.08, color=(0.70, 0.71, 0.72), height=0.22)
    c.rect(0, 0, c.w_m, 0.06, color=P.scale(granite, 0.9), height=0.05)


@band(period=4)
def apt_glass_crown(c: Canvas, b, var):
    """The tower's top floor: the plant room behind aluminium louvres in the curtain wall's 1.5 m grid, a recessed
    shadow band, the metal coping (gt 49, 52)."""
    s0 = _seed(c, "cr")
    P.plaster(c, s0, mottle=0.02, streak=0.03)
    c.rect(0, 0, c.w_m, c.h_m, color=(0.30, 0.31, 0.32), height=-0.2)
    n = round(c.w_m / MODULE)
    mod = c.w_m / n
    zl0, zl1 = 0.5, 2.9
    for j in range(n):
        x = j * mod
        for z in np.arange(zl0, zl1, 0.12):      # louvre blades: lit top, shaded under
            c.rect(x + 0.04, z, x + mod - 0.04, z + 0.07, color=(0.68, 0.69, 0.70), height=0.02, rough=0.4)
            c.rect(x + 0.04, z - 0.04, x + mod - 0.04, z, mul=0.5)
        c.rect(x - 0.03, 0, x + 0.03, zl1 + 0.1, color=(0.70, 0.71, 0.72), height=0.06)
    c.rect(0, 0.0, c.w_m, zl0, color=(0.40, 0.42, 0.44), height=0.0, rough=0.2)
    c.rect(0, zl1, c.w_m, 3.25, color=(0.14, 0.14, 0.15), height=-0.4)          # recessed shadow band
    c.rect(0, 3.25, c.w_m, c.h_m, color=(0.72, 0.73, 0.74), height=0.15, rough=0.35)     # coping
    c.rect(0, 3.25, c.w_m, 3.28, mul=0.6)
    rain(c, 0, c.w_m, 3.25, 2.0, 0.08, s0 + 1)


@band(period=4)
def apt_glass_core(c: Canvas, b, var):
    """A tower's side at the service core (gt 12, 33, 85): cladding panels (light composite or granite) with a
    narrow vertical window per 3 m bay, a louvre band at the floor line, joints and streaks."""
    s0 = _seed(c, "co")
    P.plaster(c, s0, mottle=0.02, streak=0.03)
    clad = P.pick(((0.80, 0.80, 0.79), (0.62, 0.60, 0.57), (0.74, 0.70, 0.64)), c.seed, "cl")
    P.stone_panels(c, 0, 0, c.w_m, c.h_m, clad, s0, pw=1.5, ph=0.9, joint=0.012, polished=False, height=0.0)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "cw", k)
        if k % 4 in (1, 3):
            P.window(c, x + 1.2, 0.9, x + 1.8, 3.2, s, depth=0.15, jamb=0.03, ft=0.04, frame_col=(0.3, 0.31, 0.32),
                     nz=1, interior="dark", sill=False)
        if k % 4 == 2:                           # the plant-room louvre at the floor line
            for z in np.arange(0.1, 0.7, 0.08):
                c.rect(x + 0.6, z, x + 2.4, z + 0.05, color=(0.55, 0.56, 0.57), height=0.02)
                c.rect(x + 0.6, z - 0.03, x + 2.4, z, mul=0.5)
    rain(c, 0, c.w_m, c.h_m, 3.0, 0.08, s0 + 1)
