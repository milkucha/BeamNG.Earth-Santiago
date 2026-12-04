"""The Santiago street-furniture and public-space kit, drawn as types from several references
(data/reference/space_kit/index.json), not copied from any one object.

Conventions (MAIN/out/space-interface.md): metres, z up, origin at the base centre; a bench faces -y; a railing
panel runs along +x from 0 to its length; a lamp's arm reaches towards -y (the road, as a bench faces the walk).
Each piece is (near, far) meshes and a collision mesh (None: nothing to hit).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .mesh import Mesh

P = "bne_urbiq_scl_kit_"
# base colour (near sRGB), metallic, roughness
COLOURS = {
    P + "iron_green": ((.075, .13, .095), .3, .55),     # park bench castings
    P + "iron_black": ((.035, .036, .036), .4, .5),     # lamps, railings, bollards
    P + "steel": ((.36, .38, .39), .7, .45),             # avenue poles
    P + "wood": ((.24, .15, .09), 0., .8),
    P + "concrete": ((.60, .59, .55), 0., .9),
    P + "stone": ((.80, .77, .70), 0., .85),             # light granite / marble plinths and basins
    P + "bronze": ((.12, .15, .12), .6, .5),             # dark patinated bronze
    P + "water": ((.13, .21, .22), 0., .08),
    P + "glass": ((.88, .85, .72), 0., .2),
}
IRON, GREEN, STEEL, WOOD = P + "iron_black", P + "iron_green", P + "steel", P + "wood"
CONCRETE, STONE, BRONZE, WATER, GLASS = P + "concrete", P + "stone", P + "bronze", P + "water", P + "glass"


@dataclass
class Piece:
    name: str
    near: Mesh
    far: Mesh
    col: Mesh | None
    meta: dict = field(default_factory=dict)       # kit.yaml fields besides dae and height_m

    @property
    def height(self) -> float:
        return round(float(self.near.bounds()[1][2]), 2)


def _lods(fn: Callable[[bool], Mesh]) -> tuple[Mesh, Mesh]:
    return fn(False), fn(True)


# --- benches ------------------------------------------------------------------------------------------------

def bench_park(far: bool) -> Mesh:
    """Cast-iron scroll sides (painted dark green) with wood slats: Plaza de Armas, Parque Forestal, plazas."""
    m = Mesh()
    for x in (-.78, .78):
        b = lambda a, c, w=.028, d=.03: m.bar(GREEN, (x, *a), (x, *c), w, d)
        b((-.25, 0.), (-.19, .43), d=.035)                  # front leg, splayed
        b((.27, 0.), (.17, .42), d=.035)                    # rear leg
        b((-.27, .41), (.22, .40))                          # seat rail
        b((.17, .40), (.31, .86), d=.035)                   # back standard
        b((-.30, .66), (.20, .70))                          # armrest
        b((-.24, .42), (-.29, .64))                         # arm support
        if not far:
            m.tube(GREEN, (x - .03, -.31, .655), (x + .03, -.31, .655), .045, sides=6, phase=math.pi / 6)  # scroll
            for y in (-.27, .30):                           # feet
                m.box(GREEN, (x, y, .015), (.04, .06, .015), skip="z")
    n_seat, n_back = (4, 3) if not far else (2, 1)
    for i in range(n_seat):
        y = -.24 + i * .44 / max(n_seat - 1, 1) if n_seat > 1 else 0.
        m.box(WOOD, (0., y, .445), (.92, .045 if not far else .11, .018), skip="z")
    up = np.array([0., .14, .46])                           # up the back standard
    tilt = up / np.linalg.norm(up)
    out = np.cross(np.array([1., 0., 0.]), tilt)            # its face normal (towards -y, up)
    for i in range(n_back):
        t = .45 + i * .2 if not far else .65
        c = np.array([0., .17, .40]) + up * t + out * .045
        m.box(WOOD, c, (.92, .05 if not far else .17, .016), axes=((1, 0, 0), tilt, out))
    return m


def bench_stone(far: bool) -> Mesh:
    """A backless concrete bench on two blocks (Paseo Bulnes, Ahumada, the newer plazas)."""
    m = Mesh()
    m.box(CONCRETE, (0., 0., .40), (1.0, .24, .05), skip="")
    for x in (-.72, .72):
        m.box(CONCRETE, (x, 0., .175), (.09, .20, .175), skip="z")
    return m


# --- lamps --------------------------------------------------------------------------------------------------

def lamp_farol(far: bool) -> Mesh:
    """The historic-centre farol: black cast-iron post with a fluted foot and a tapered lantern."""
    m = Mesh()
    segs = 10 if not far else 6
    post = [(.17, 0.), (.17, .10), (.14, .16), (.125, .42), (.095, .50), (.07, .62), (.058, .70), (.046, 2.85),
            (.07, 2.90), (.07, 3.00), (.045, 3.06), (.10, 3.13), (.10, 3.18)]
    if far:
        post = [(.16, 0.), (.12, .45), (.06, .65), (.046, 2.9), (.10, 3.15)]
    m.lathe(IRON, post, segs)
    m.lathe(GLASS, [(.10, 3.18), (.18, 3.58)], 6, smooth=False, phase=math.pi / 6)
    cap = [(.18, 3.58), (.23, 3.62), (.22, 3.66), (.06, 3.82), (.035, 3.86), (.035, 3.92), (0., 4.0)]
    m.lathe(IRON, cap if not far else [(.23, 3.6), (0., 3.95)], 6, smooth=False, phase=math.pi / 6)
    if not far:
        for k in range(6):                                  # lantern frame ribs
            a = math.pi / 6 + k * math.pi / 3
            d = np.array([math.cos(a), math.sin(a), 0.])
            m.bar(IRON, d * .105 + (0, 0, 3.18), d * .185 + (0, 0, 3.585), .008, .008, side=d)
        for a in (0., math.pi):                             # the arms that hold the lantern
            d = (math.cos(a), math.sin(a))
            m.bar(IRON, (d[0] * .03, d[1] * .03, 3.0), (d[0] * .16, d[1] * .16, 3.2), .012, .012)
    return m


def lamp_avenue(far: bool) -> Mesh:
    """The modern avenue pole of Providencia / Apoquindo / Bulnes: tapered grey steel, a swan-neck arm, a flat
    LED head reaching -y over the road."""
    m = Mesh()
    top = 8.6
    m.lathe(STEEL, [(.30, 0.), (.30, .02), (.11, .05), (.11, .55), (.085, .6), (.068, top)], 8 if not far else 6,
            smooth=not far)
    r, steps = 1.1, (6 if not far else 3)
    pts = [(0., -r * (1 - math.cos(t)), top + r * math.sin(t))
           for t in (math.pi / 2 * i / steps for i in range(steps + 1))]
    pts.append((0., -r - .55, top + r))
    for a, b in zip(pts, pts[1:]):
        m.tube(STEEL, a, b, .055, sides=6, caps=False)
    y0, z0 = -r - .45, top + r
    m.box(STEEL, (0., y0 - .30, z0 - .01), (.17, .38, .05))
    m.box(GLASS, (0., y0 - .30, z0 - .062), (.14, .32, .002), skip="xXyYZ")
    return m


# --- railing, bollard ---------------------------------------------------------------------------------------

RAIL_L = 2.5


def railing_park(far: bool) -> Mesh:
    """A park railing panel: iron bars with spear tops on a low stone plinth, a post at x=0 (the next panel
    brings the other one). Runs along +x from 0 to RAIL_L."""
    m = Mesh()
    m.box(STONE, (RAIL_L / 2, 0., .15), (RAIL_L / 2, .14, .15), skip="z")
    m.box(IRON, (0., 0., .66), (.045, .045, .36), skip="z")
    m.lathe(IRON, [(.075, 1.02), (.075, 1.06), (.0, 1.16)], 4, (0., 0., 0.), smooth=False, phase=math.pi / 4)
    for z in (.40, 1.00):
        m.box(IRON, (RAIL_L / 2, 0., z), (RAIL_L / 2 - .045, .016, .018), skip="xX" + ("" if not far else "zY"))
    if far:
        return m
    bars = 11
    for i in range(bars):
        x = .045 + (RAIL_L - .09) * (i + .5) / bars
        m.tube(IRON, (x, 0., .30), (x, 0., 1.06), .016, sides=4, caps=False, phase=math.pi / 4)
        m.lathe(IRON, [(.03, 1.06), (0., 1.17)], 4, (x, 0., 0.), smooth=False, phase=math.pi / 4)
    return m


def bollard(far: bool) -> Mesh:
    """The short dark bollard of the Paseos: a cylinder with a collar and a domed cap."""
    m = Mesh()
    prof = [(.105, 0.), (.105, .66), (.118, .68), (.118, .74), (.09, .79), (.05, .815), (0., .825)]
    m.lathe(IRON, prof if not far else [(.105, 0.), (.11, .74), (0., .82)], 10 if not far else 6, smooth=True)
    return m


# --- fountains ----------------------------------------------------------------------------------------------

def _basin(m: Mesh, R: float, segs: int, smooth: bool, phase: float = 0.) -> None:
    m.lathe(STONE, [(R, 0.), (R, .42), (R + .05, .46), (R + .05, .56), (R - .28, .56), (R - .28, .32)], segs,
            smooth=smooth, phase=phase)
    m.lathe(WATER, [(R - .28, .32), (0., .32)], segs, smooth=smooth, phase=phase)


def _centre(m: Mesh, k: float, segs: int, far: bool) -> None:
    """A central pedestal with a bowl and a small top tier, scaled by k."""
    s = lambda pts: [(r * k, z * k + (.32 if z else .32)) for r, z in pts]
    if far:
        m.lathe(STONE, s([(.55, 0.), (.2, .5), (.18, 1.1), (.95, 1.45), (.08, 1.55), (.06, 1.95), (0., 2.05)]), segs)
        return
    m.lathe(STONE, s([(.60, 0.), (.60, .22), (.42, .30), (.26, .42), (.19, .70), (.17, 1.10), (.26, 1.18),
                      (.88, 1.40), (.95, 1.47), (.95, 1.52), (.86, 1.52), (.86, 1.46)]), segs)
    m.lathe(WATER, s([(.86, 1.46), (0., 1.46)]), segs)
    m.lathe(STONE, s([(.11, 1.46), (.085, 1.80), (.30, 1.92), (.32, 1.97), (.20, 2.00), (.07, 2.06),
                      (.05, 2.20), (.0, 2.28)]), max(segs // 2, 6))


def fountain_round(R: float) -> Callable[[bool], Mesh]:
    def build(far: bool) -> Mesh:
        m = Mesh()
        _basin(m, R, 32 if not far else 12, True)
        _centre(m, max(1., R / 3.), 16 if not far else 8, far)
        return m
    return build


def fountain_octagon(R: float) -> Callable[[bool], Mesh]:
    """An octagonal plaza basin with an octagonal plinth and a round bowl on it."""
    def build(far: bool) -> Mesh:
        m = Mesh()
        ph = math.pi / 8
        _basin(m, R, 8, False, ph)
        k = max(1., R / 3.5)
        m.lathe(STONE, [(.9 * k, .32), (.9 * k, .32 + .35 * k), (.75 * k, .32 + .42 * k), (.75 * k, .32 + .45 * k)],
                8, smooth=False, phase=ph)
        m.lathe(STONE, [(.75 * k, .32 + .45 * k), (.0, .32 + .45 * k)], 8, smooth=False, phase=ph)
        z = .32 + .45 * k
        segs = 16 if not far else 8
        m.lathe(STONE, [(.30 * k, z), (.22 * k, z + .25 * k), (.16 * k, z + .7 * k), (.25 * k, z + .78 * k),
                        (1.05 * k, z + 1.0 * k), (1.1 * k, z + 1.06 * k), (1.0 * k, z + 1.06 * k),
                        (1.0 * k, z + 1.0 * k)], segs)
        m.lathe(WATER, [(1.0 * k, z + 1.0 * k), (0., z + 1.0 * k)], segs)
        if not far:
            m.lathe(STONE, [(.10 * k, z + 1.0 * k), (.07 * k, z + 1.35 * k), (.16 * k, z + 1.42 * k),
                            (.10 * k, z + 1.55 * k), (0., z + 1.65 * k)], 8)
        return m
    return build


# --- monuments ----------------------------------------------------------------------------------------------

def _plinth(m: Mesh, w: float, d: float, h: float) -> float:
    """Two steps, a die, a cornice; returns the top height."""
    m.box(STONE, (0., 0., .15), (w / 2 + .45, d / 2 + .45, .15), skip="z")
    m.box(STONE, (0., 0., .42), (w / 2 + .22, d / 2 + .22, .12), skip="z")
    m.box(STONE, (0., 0., .62), (w / 2 + .10, d / 2 + .10, .08), skip="z")
    m.box(STONE, (0., 0., .70 + h / 2), (w / 2, d / 2, h / 2), skip="zZ")
    top = .70 + h
    m.box(STONE, (0., 0., top + .09), (w / 2 + .12, d / 2 + .12, .09), skip="")
    m.box(STONE, (0., 0., top + .24), (w / 2 + .02, d / 2 + .02, .06), skip="z")
    return top + .30


def _person(m: Mesh, base: tuple[float, float, float], s: float, sides: int, riding: bool) -> None:
    """An abstract figure: legs, a coat, a torso, a head, one arm bent across the chest (standing) or forward (riding)."""
    x, y, z = base
    v = lambda dx, dy, dz: (x + dx * s, y + dy * s, z + dz * s)
    if riding:
        for sy in (-1, 1):
            m.tube(BRONZE, v(0., sy * .17, .95), v(.30, sy * .34, .62), .09 * s, .075 * s, sides)
            m.tube(BRONZE, v(.30, sy * .34, .62), v(.22, sy * .33, .20), .065 * s, .05 * s, sides)
        hip = 0.95
    else:
        for sy in (-1, 1):
            m.tube(BRONZE, v(.02 * sy, sy * .11, 0.), v(0., sy * .10, .85), .07 * s, .09 * s, sides)
        m.tube(BRONZE, v(0., 0., .55), v(0., 0., 1.0), .30 * s, .19 * s, sides + 2)   # coat skirt
        hip = .95
    m.tube(BRONZE, v(0., 0., hip), v(.02, 0., hip + .55), .17 * s, .21 * s, sides + 2)  # torso
    m.blob(BRONZE, v(.02, 0., hip + .68), (.12 * s, .10 * s, .10 * s), segs=sides, rings=4)
    sh = hip + .50
    m.tube(BRONZE, v(.02, .21, sh), v(.10, .30, sh - .45), .055 * s, .045 * s, sides)    # one arm down
    if riding:
        m.tube(BRONZE, v(.02, -.21, sh), v(.40, -.24, sh - .30), .055 * s, .045 * s, sides)
    else:   # (the other arm bent across the chest, holding a book: a raised straight arm read as a fascist salute)
        el = v(.16, -.26, sh - .30)
        m.tube(BRONZE, v(.02, -.21, sh), el, .055 * s, .05 * s, sides)
        m.tube(BRONZE, el, v(.20, -.02, sh - .18), .05 * s, .045 * s, sides)


def _horse(m: Mesh, z0: float, s: float, sides: int) -> float:
    """An abstract horse walking forward (+x), one foreleg raised; returns the saddle's height."""
    v = lambda dx, dy, dz: (dx * s, dy * s, z0 + dz * s)
    m.blob(BRONZE, v(0., 0., 1.30), (1.0 * s, .40 * s, .46 * s), axis=(1., 0., .08), segs=sides + 4, rings=5)
    m.tube(BRONZE, v(.75, 0., 1.45), v(1.12, 0., 2.0), .27 * s, .15 * s, sides)          # neck
    m.tube(BRONZE, v(1.10, 0., 2.05), v(1.45, 0., 1.68), .13 * s, .075 * s, sides)       # head
    for sy in (-1, 1):
        m.tube(BRONZE, v(1.05, sy * .07, 2.12), v(1.02, sy * .08, 2.28), .035 * s, .01 * s, 4)  # ears
    legs = [((.62, -.17, 1.08), (.66, -.17, .55), (.64, -.17, 0.)),      # foreleg down
            ((.62, .17, 1.08), (.92, .17, .78), (.82, .17, .48)),        # foreleg raised
            ((-.68, -.17, 1.12), (-.80, -.17, .55), (-.70, -.17, 0.)),
            ((-.68, .17, 1.12), (-.62, .17, .52), (-.48, .17, 0.))]
    for a, b, c in legs:
        m.tube(BRONZE, v(*a), v(*b), .10 * s, .06 * s, sides)
        m.tube(BRONZE, v(*b), v(*c), .055 * s, .05 * s, sides)
    m.tube(BRONZE, v(-.98, 0., 1.42), v(-1.18, 0., .70), .08 * s, .05 * s, sides)        # tail
    if sides > 4:
        m.box(BRONZE, (0., 0., z0 + .06), (1.0 * s, .32 * s, .06))                        # cast base plate
    return z0 + 1.62 * s


def monument_equestrian(far: bool) -> Mesh:
    m = Mesh()
    top = _plinth(m, 2.4, 1.2, 2.3)
    sides = 6 if not far else 4
    saddle = _horse(m, top, 1.35, sides)
    _person(m, (-.05, 0., saddle - .95 * 1.35), 1.35, sides, riding=True)
    return m


def monument_standing(far: bool) -> Mesh:
    m = Mesh()
    top = _plinth(m, 1.0, 1.0, 1.9)
    m.box(BRONZE, (0., 0., top + .05), (.42, .42, .05), skip="z")
    _person(m, (0., 0., top + .1), 1.45, 6 if not far else 4, riding=False)
    return m


def obelisk(far: bool) -> Mesh:
    m = Mesh()
    m.box(STONE, (0., 0., .15), (1.05, 1.05, .15), skip="z")
    m.box(STONE, (0., 0., .42), (.85, .85, .12), skip="z")
    m.box(STONE, (0., 0., 1.14), (.62, .62, .60), skip="z")
    m.box(STONE, (0., 0., 1.80), (.70, .70, .06), skip="")
    m.box(STONE, (0., 0., 1.92), (.56, .56, .06), skip="z")
    r = math.sqrt(2)
    m.lathe(STONE, [(.46 * r, 1.98), (.30 * r, 7.6), (0., 8.2)], 4, smooth=False, phase=math.pi / 4)
    return m


# --- collision ----------------------------------------------------------------------------------------------

def _box_col(cx: float, cy: float, cz: float, hx: float, hy: float, hz: float) -> Mesh:
    m = Mesh()
    m.box(CONCRETE, (cx, cy, cz), (hx, hy, hz))
    return m


def _cyl_col(r: float, h: float, segs: int = 8) -> Mesh:
    m = Mesh()
    m.lathe(CONCRETE, [(0., 0.), (r, 0.), (r, h), (0., h)], segs, smooth=False)
    return m


def pieces() -> list[Piece]:
    out = [
        Piece("scl_bench_park", *_lods(bench_park), _box_col(0, .02, .3, .82, .3, .3),
              {"max_m": 150, "collide": True}),
        Piece("scl_bench_stone", *_lods(bench_stone), _box_col(0, 0, .225, 1.0, .24, .225),
              {"max_m": 150, "collide": True}),
        Piece("scl_lamp_farol", *_lods(lamp_farol), _cyl_col(.15, 3.0, 6),
              {"max_m": 400, "collide": True, "spacing_m": 20}),
        Piece("scl_lamp_avenue", *_lods(lamp_avenue), _cyl_col(.12, 6.0, 6),
              {"max_m": 600, "collide": True, "spacing_m": 30}),
        Piece("scl_railing_park", *_lods(railing_park), _box_col(RAIL_L / 2, 0, .55, RAIL_L / 2, .12, .55),
              {"max_m": 250, "collide": True, "length_m": RAIL_L}),
        Piece("scl_bollard", *_lods(bollard), _cyl_col(.11, .8, 6),
              {"max_m": 150, "collide": True, "spacing_m": 1.5}),
    ]
    for tag, R in (("s", 2.2), ("l", 4.2)):
        out.append(Piece(f"scl_fountain_round_{tag}", *_lods(fountain_round(R)), _cyl_col(R + .05, .56, 12),
                         {"max_m": 600, "collide": True, "radius_m": R + .05}))
    for tag, R in (("s", 3.0), ("l", 5.5)):
        out.append(Piece(f"scl_fountain_octagon_{tag}", *_lods(fountain_octagon(R)), _cyl_col(R + .05, .56, 8),
                         {"max_m": 600, "collide": True, "radius_m": R + .05}))
    out += [
        Piece("scl_monument_equestrian", *_lods(monument_equestrian), _box_col(0, 0, 1.6, 1.65, 1.1, 1.6),
              {"max_m": 800, "collide": True}),
        Piece("scl_monument_standing", *_lods(monument_standing), _box_col(0, 0, 1.3, .95, .95, 1.3),
              {"max_m": 600, "collide": True}),
        Piece("scl_obelisk", *_lods(obelisk), _box_col(0, 0, 1.0, 1.05, 1.05, 1.0),
              {"max_m": 800, "collide": True}),
    ]
    return out


# triangle caps per piece (near LOD), from the brief
CAPS = {"bench": 400, "lamp": 600, "railing": 200, "bollard": 200, "fountain": 2500, "monument": 3000,
        "obelisk": 3000}


def cap(name: str) -> int:
    return next(v for k, v in CAPS.items() if k in name)
