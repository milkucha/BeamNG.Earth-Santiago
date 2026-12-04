"""Bands of the Iglesia de San Vicente Ferrer de Los Dominicos and its convent (bne_urbiq_scl_lm_east_b), from the
references in data/reference/landmarks/los_dominicos (observations: MAIN/out/lm_east/observations_los_dominicos.md).

Thick whitewashed walls (adobe and brick, 18th-19th century), few and small openings: deep-set windows with dark
timber frames and iron bars, timber doors. The west front: a timber double door in a moulded stone-grey frame,
a small window over it, a moulded cornice under the gable. The towers: plain white shafts, a small square window
a storey, moulded cornices. The convent: low white wings with dark timber doors, a corredor (veranda) on dark posts
under the tile eaves. Walls near-white (whitewash, the tint barely warms it)."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas

WOOD = (0.36, 0.24, 0.15)
FRAME_DARK = (0.16, 0.13, 0.11)
STONE = (0.80, 0.78, 0.73)


def _white(c: Canvas, grime=0.10):
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.035, relief=0.003, grime_bottom=grime)
    c.full(mul=lambda X, Z: 1.0 + 0.04 * noise.fbm_at(X, Z, 0.7, 0.5, c.seed + 5, 3, c.w_m))   # uneven whitewash


def _deep_window(c: Canvas, x0, z0, x1, z1, seed, bars=True):
    P.window(c, x0, z0, x1, z1, seed, depth=0.45, jamb=0.12, ft=0.06, frame_col=FRAME_DARK, nx=1, nz=2,
             bar_t=0.03, interior="dark", sill_proj=0.03)
    if bars:
        P.grille(c, x0 + 0.1, z0 + 0.05, x1 - 0.1, z1 - 0.05, style="plain", pitch=0.13, bar=0.02)


@band
def dom_front(c: Canvas, b, var):
    """The front between the towers (one bay): the timber door in its moulded frame, a window over it, the cornice."""
    _white(c)
    cx = c.w_m / 2
    # the portal: a stone-grey moulded frame with a little entablature over it
    c.rect(cx - 1.75, 0, cx + 1.75, 4.6, color=STONE, height=0.08, rough=0.8)
    c.rect(cx - 1.95, 4.6, cx + 1.95, 5.0, color=STONE, height=0.14, rough=0.8)
    P.shade_band(c, cx - 1.95, cx + 1.95, 4.6, 0.3, 0.4)
    P.panelled_door(c, cx - 1.35, 0.0, cx + 1.35, 4.3, _seed(c, "door"), color=WOOD, leaves=2,
                    rows=(0.22, 0.26, 0.26, 0.26))
    _deep_window(c, cx - 0.55, 6.4, cx + 0.55, 8.0, _seed(c, "w1"))
    for sx in (-1, 1):                     # two small windows low in the side walls
        _deep_window(c, cx + sx * 3.1 - 0.4, 1.4, cx + sx * 3.1 + 0.4, 2.6, _seed(c, "w", sx))
    P.moulding(c, c.h_m - 0.7, [(0.15, 0.0, 0.12, 0.75, 0.9), (0.35, 0.12, 0.2, 1.0, 1.0),
                                (0.2, 0.2, 0.12, 1.05, 1.0)])
    c.rect(0, 0, c.w_m, 0.35, color=(0.70, 0.69, 0.66), height=0.03)


@band
def dom_tower_low(c: Canvas, b, var):
    """A tower's lower shaft (one face, one bay): plain white, a small window high up, a cornice at its top."""
    _white(c, 0.05)
    cx = c.w_m / 2
    _deep_window(c, cx - 0.42, c.h_m - 3.4, cx + 0.42, c.h_m - 2.0, _seed(c, "t"), bars=False)
    P.moulding(c, c.h_m - 0.6, [(0.1, 0.0, 0.1, 0.75, 0.9), (0.3, 0.1, 0.18, 1.0, 1.0), (0.2, 0.18, 0.1, 1.05, 1.0)])


@band
def dom_tower(c: Canvas, b, var):
    """A tower's upper stage (one face): a window with a dark timber frame and panes, the deep crowning cornice."""
    _white(c, 0.0)
    cx = c.w_m / 2
    P.surround(c, cx - 0.67, 1.4, cx + 0.67, 3.42, t=0.12, proj=0.04)
    P.window(c, cx - 0.55, 1.5, cx + 0.55, 3.3, _seed(c, "u"), depth=0.4, jamb=0.1, ft=0.06, frame_col=FRAME_DARK,
             nx=2, nz=3, bar_t=0.03, interior="dark", sill_proj=0.05)
    P.moulding(c, c.h_m - 1.1, [(0.15, 0.0, 0.1, 0.72, 0.88), (0.25, 0.1, 0.22, 0.95, 1.0),
                                (0.4, 0.22, 0.3, 1.02, 1.02), (0.3, 0.3, 0.15, 1.06, 1.0)])
    P.streaks(c, 0, c.w_m, c.h_m - 1.1, 1.0, 0.05, _seed(c, "st"))


@band
def dom_wall(c: Canvas, b, var):
    """The nave's and the convent's long walls: whitewash, a small deep window high up every other bay, a plinth."""
    _white(c)
    for k, x, w in bays(c, b.bays):
        if var(k, "win") > 0.35:
            cx = x + w / 2
            _deep_window(c, cx - 0.5, c.h_m - 3.3, cx + 0.5, c.h_m - 1.8, _seed(c, "dw", k))
    c.rect(0, 0, c.w_m, 0.45, color=(0.72, 0.71, 0.68), height=0.04)
    P.shade_band(c, 0, c.w_m, c.h_m, 0.9, 0.45)          # the eaves' shadow


@band
def dom_convent(c: Canvas, b, var):
    """A convent / craft-village wing: timber doors and barred windows in a white wall under the tile eaves."""
    _white(c)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "dc", k)
        cx = x + w / 2
        kind = var(k, "kind")
        if kind < 0.4:
            P.panelled_door(c, cx - 0.65, 0, cx + 0.65, 2.4, s, color=P.pick((WOOD, (0.22, 0.30, 0.24), FRAME_DARK),
                                                                           c.seed, var(k, "dcol")), leaves=2)
        elif kind < 0.85:
            _deep_window(c, cx - 0.55, 1.0, cx + 0.55, 2.3, s)
    c.rect(0, 0, c.w_m, 0.4, color=(0.70, 0.69, 0.66), height=0.04)
    P.shade_band(c, 0, c.w_m, c.h_m, 1.1, 0.5)


@band
def dom_corredor(c: Canvas, b, var):
    """A corredor: the wall set back in the veranda's shade, a dark timber post at each bay, a low balustrade."""
    _white(c)
    c.full(mul=0.62)                                       # (the veranda's shade over the whole wall)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "co", k)
        cx = x + w / 2
        if var(k, "d") < 0.5:
            P.panelled_door(c, cx - 0.6, 0, cx + 0.6, 2.4, s, color=WOOD, leaves=2)
        else:
            _deep_window(c, cx - 0.5, 1.0, cx + 0.5, 2.2, s)
    for k, x, w in bays(c, b.bays):
        c.rect(x - 0.11, 0, x + 0.11, c.h_m, color=FRAME_DARK, height=0.6, rough=0.7)
        c.rect(x - 0.11, 0, x - 0.05, c.h_m, mul=1.3)
    P.railing(c, 0, c.w_m, 0.0, 0.85, pitch=0.16, bar=0.04, rail=0.06, color=FRAME_DARK, height=0.5)
    c.rect(0, c.h_m - 0.25, c.w_m, c.h_m, color=WOOD, height=0.6, rough=0.7)


@band
def dom_pueblito(c: Canvas, b, var):
    """Pueblito Los Dominicos' adobe workshops: rough whitewash, open timber shop doors, wares glimpsed inside."""
    _white(c, 0.16)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "pu", k)
        cx = x + w / 2
        if var(k, "open") > 0.4:
            P.dark_room(c, cx - 0.8, 0, cx + 0.8, 2.3, s, depth=-0.4, tone=1.0)
            for i in range(3):
                col = P.pick(P.CLOTHES, c.seed, var(k, "w", i))
                c.rect(cx - 0.6 + i * 0.42, 0.9, cx - 0.32 + i * 0.42, 1.7, color=col, height=-0.3)
            c.rect(cx - 0.95, 0, cx - 0.8, 2.3, color=WOOD, height=0.02)
            c.rect(cx + 0.8, 0, cx + 0.95, 2.3, color=WOOD, height=0.02)
        else:
            P.panelled_door(c, cx - 0.8, 0, cx + 0.8, 2.3, s, color=WOOD, leaves=2)
    P.shade_band(c, 0, c.w_m, c.h_m, 1.0, 0.5)
