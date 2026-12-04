"""Bands of sheet bne_urbiq_scl_metro (task metro): Santiago Metro's elevated viaduct, piers and stations. Concrete in its
own grey (the rail tile mesh has no vertex tint), glass and steel in theirs. Every random choice is a hash of the
canvas seed."""
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas

CONC = (0.66, 0.65, 0.62)
CONC_OLD = (0.58, 0.57, 0.55)
STEEL = (0.30, 0.31, 0.33)
RAIL = (0.42, 0.40, 0.38)


def _joints(c: Canvas, pitch, z0=0.0, z1=None, mul=0.7):
    z1 = c.h_m if z1 is None else z1
    for i in range(round(c.w_m / pitch)):
        c.rect(i * pitch - 0.02, z0, i * pitch + 0.02, z1, mul=mul, height=-0.015)


@band
def mt_deck_side(c: Canvas, b, var):
    """Edge beam (z 0 - 0.6) under the parapet (0.6 - 1.7): segment joints every 3 m, a drip groove, a coping."""
    s = _seed(c, "ds")
    P.plaster(c, s, base=CONC, mottle=0.05, streak=0.08, grime_bottom=0.25, relief=0.002)
    _joints(c, 3.0)
    c.rect(0, 0.55, c.w_m, 0.62, mul=0.62, height=-0.02)            # (the drip line between beam and parapet)
    c.rect(0, 1.60, c.w_m, 1.70, mul=1.08, height=0.02)             # (the coping)
    P.streaks(c, 0, c.w_m, 1.6, 1.4, 0.12, s + 1)


@band
def mt_soffit(c: Canvas, b, var):
    """The underside, v across: wing (0 - 2.5), bottom slab (2.5 - 7.0), wing (7.0 - 9.5); joints, traffic soot."""
    s = _seed(c, "sf")
    P.plaster(c, s, base=CONC_OLD, mottle=0.07, streak=0.03, relief=0.002)
    _joints(c, 3.0, mul=0.75)
    for z in (2.5, 7.0):
        c.rect(0, z - 0.05, c.w_m, z + 0.05, mul=0.7, height=-0.02)
    c.rect(0, 3.2, c.w_m, 6.3, mul=0.88)                            # (exhaust soot under the box)


@band
def mt_track(c: Canvas, b, var):
    """Deck top, v across (0 = one parapet): walkway, a track (rails 1.44 m apart on concrete blocks), the middle,
    the other track, walkway."""
    s = _seed(c, "tk")
    P.plaster(c, s, base=CONC_OLD, mottle=0.06, streak=0.0, relief=0.002)
    for mid in (2.1, 5.9):
        c.rect(0, mid - 1.0, c.w_m, mid + 1.0, mul=0.85, height=0.02)              # (the track slab)
        for k in range(round(c.w_m / 0.6)):
            for side in (-0.72, 0.72):
                c.rect(k * 0.6 + 0.12, mid + side - 0.18, k * 0.6 + 0.42, mid + side + 0.18, color=CONC, height=0.06)
        for side in (-0.72, 0.72):
            c.rect(0, mid + side - 0.04, c.w_m, mid + side + 0.04, color=RAIL, height=0.15, rough=0.3)
    c.rect(0, 3.9, c.w_m, 4.1, color=STEEL, height=0.05)            # (the cable trough between the tracks)


@band
def mt_pier(c: Canvas, b, var):
    """Pier faces 2 m wide: board-marked concrete, formwork lifts, dark corner joints, grime from the road below."""
    s = _seed(c, "pr")
    P.plaster(c, s, base=CONC, mottle=0.05, streak=0.07, grime_bottom=0.35, relief=0.002)
    for z in range(1, int(c.h_m / 1.2) + 1):
        c.rect(0, z * 1.2 - 0.015, c.w_m, z * 1.2 + 0.015, mul=0.85, height=-0.01)
    _joints(c, 2.0, mul=0.55)
    P.streaks(c, 0, c.w_m, c.h_m, 3.0, 0.12, s + 2)


@band
def mt_station_wall(c: Canvas, b, var):
    """Concrete fascia over the road (0 - 3.0), then glazing with steel mullions in 6 m modules (3.2 - 7.1), a gutter."""
    s = _seed(c, "sw")
    P.plaster(c, s, base=CONC, mottle=0.05, streak=0.08, relief=0.002)
    _joints(c, 6.0)
    w = c.w_m / b.bays
    for k in range(b.bays):
        x0 = k * w
        P.glass(c, x0 + 0.15, 3.2, x0 + w - 0.15, 7.1, s + k, interior="dark")
        for i in range(1, 4):
            c.rect(x0 + i * w / 4 - 0.05, 3.2, x0 + i * w / 4 + 0.05, 7.1, color=STEEL, height=0.04)
        for z in (4.2, 5.2, 6.2):
            c.rect(x0 + 0.15, z - 0.06, x0 + w - 0.15, z + 0.06, color=STEEL, height=0.05)
    c.rect(0, 7.1, c.w_m, 7.5, color=STEEL, height=0.06, rough=0.4)
    P.streaks(c, 0, c.w_m, 3.0, 1.6, 0.12, s + 9)


@band
def mt_station_roof(c: Canvas, b, var):
    """The curved roof, v across: standing-seam steel (seams every 0.5 m along u), a skylight strip at the crown
    (v 10.5 - 13.5), gutters at both eaves."""
    s = _seed(c, "sr")
    c.full(color=(0.58, 0.60, 0.61), rough=0.45)
    for k in range(round(c.w_m / 0.5)):
        c.rect(k * 0.5 - 0.02, 0, k * 0.5 + 0.02, c.h_m, mul=1.15, height=0.03)
    P.glass(c, 0, 10.5, c.w_m, 13.5, s, interior="dark")
    for k in range(round(c.w_m / 1.5)):
        c.rect(k * 1.5 - 0.04, 10.5, k * 1.5 + 0.04, 13.5, color=STEEL, height=0.04)
    for z in (0.0, c.h_m - 0.3):
        c.rect(0, z, c.w_m, z + 0.3, color=STEEL, height=0.05)


@band
def mt_stair(c: Canvas, b, var):
    """A stair tower's side: concrete frame, a glazed panel per bay over a solid base, a steel canopy at 2.6 m."""
    s = _seed(c, "st")
    P.plaster(c, s, base=CONC, mottle=0.05, streak=0.08, grime_bottom=0.3, relief=0.002)
    w = c.w_m / b.bays
    for k in range(b.bays):
        x0 = k * w
        P.glass(c, x0 + 0.4, 3.0, x0 + w - 0.4, 5.6, s + k, interior="dark")
    c.rect(0, 2.55, c.w_m, 2.75, color=STEEL, height=0.08)
