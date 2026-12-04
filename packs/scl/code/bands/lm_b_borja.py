"""Iglesia de San Francisco de Borja (Carabineros 160, behind the Alameda; 1872-76, the Hospital San Borja's chapel,
the Carabineros' church since 1975): its own bands (sheet bne_urbiq_scl_lm_b_d), in their real colours.

From the references (MAIN data/landmark_refs/20_san_francisco_borja: Commons photos 2019, look only): neo-Gothic
after the Sainte-Chapelle, red brick with white stone dressings: a gabled porch with a pointed doorway of white
archivolts and colonnettes, the nave front with white buttress strips, string courses and a great rose window over
a statue of the Virgin, a clock in the gable, pinnacles; the flanks brick with white strips and pointed windows."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import sd_circle

BRICK = (0.56, 0.23, 0.19)
WHITE = (0.93, 0.92, 0.88)
CREAM = (0.92, 0.86, 0.66)


def _brick(c, seed, x0=0.0, z0=0.0, x1=None, z1=None):
    P.brickwork(c, x0, z0, c.w_m if x1 is None else x1, c.h_m if z1 is None else z1, seed, course=0.09,
                length=0.28, color=BRICK, mortar=(0.70, 0.66, 0.60))


def _strip(c, x, z0, z1, w=0.45):
    c.rect(x - w / 2, z0, x + w / 2, z1, color=WHITE, height=0.12, rough=0.8)
    c.rect(x + w / 2 - 0.05, z0, x + w / 2, z1, mul=0.8)


@band
def sb_porch(c, b, var):
    """The porch's front, 6 m wide and 8 m to its gable: the pointed doorway in white archivolts on colonnettes,
    the carved door, white corner strips, a string course."""
    w, h = c.w_m, c.h_m
    _brick(c, _seed(c, "brick"))
    P.flat(c, 0, 0, w, 0.6, (0.62, 0.60, 0.56), _seed(c, "plinth"), var=0.05, height=0.04)
    cx = w / 2
    for t, col in ((1.25, WHITE), (1.0, CREAM), (0.8, WHITE)):
        so = B.pointed_sdf(cx - t - 0.75, cx + t + 0.75, 0.6, 4.4, 1.0)
        c.shape(so, cx - t - 0.75, 0.6, cx + t + 0.75, so.top, color=col, height=0.1 + 0.03 * t, rough=0.8)
    sd = B.pointed_sdf(cx - 1.25, cx + 1.25, 0.6, 3.6, 1.0)
    B.opening(c, sd, cx - 1.25, 0.6, cx + 1.25, sd.top, _seed(c, "door"), "door", 0.4)
    c.shape(lambda X, Z: np.maximum(sd(X, Z), 3.6 - Z), cx - 1.25, 3.6, cx + 1.25, sd.top, color=(0.12, 0.13, 0.18),
            height=-0.35)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, 4.3, 0.45), cx - 0.5, 3.8, cx + 0.5, 4.8, color=CREAM, height=-0.3)
    for sx in (-1, 1):
        for k in range(3):
            B.column(c, cx + sx * (1.4 + 0.22 * k), 0.6, 3.6, 0.16, WHITE, proj=0.15, capital=0.25, base_h=0.15)
    for x in (0.25, w - 0.25):
        _strip(c, x, 0.6, h, 0.5)
    B.string(c, h - 0.4, WHITE, h=0.3)
    B.soot(c, 0, w, h - 0.4, _seed(c, "soot"), 0.06)


@band
def sb_front(c, b, var):
    """The nave's front over the porch, 8.6 m wide and 13 m to the eaves: white buttress strips, string courses,
    small lancets either side, the Virgin's statue on a corbel, the great rose window in a pointed frame."""
    w, h = c.w_m, c.h_m
    _brick(c, _seed(c, "brick"))
    P.flat(c, 0, 0, w, 0.6, (0.62, 0.60, 0.56), _seed(c, "plinth"), var=0.05, height=0.04)
    cx = w / 2
    B.string(c, 7.4, WHITE, h=0.3)
    for sx in (-1, 1):
        B.lancet(c, cx + sx * 3.0 - 0.35, cx + sx * 3.0 + 0.35, 4.0, 6.2, _seed(c, "l", sx), WHITE, t=0.15)
    so = B.pointed_sdf(cx - 2.2, cx + 2.2, 7.7, 9.6, 0.6)
    c.shape(so, cx - 2.2, 7.7, cx + 2.2, so.top, color=WHITE, height=0.06, rough=0.8)
    c.shape(B.pointed_sdf(cx - 1.95, cx + 1.95, 7.7, 9.6, 0.6), cx - 1.95, 7.7, cx + 1.95, so.top,
            color=P.scale(BRICK, 0.9), height=-0.1)
    B.rose(c, cx, 10.0, 1.55, _seed(c, "rose"), WHITE, spokes=8)
    c.rect(cx - 0.4, 7.4, cx + 0.4, 8.0, color=WHITE, height=0.2)
    U = B.U
    U.poly(c, [(cx - 0.32, 8.0), (cx + 0.32, 8.0), (cx + 0.22, 9.6), (cx - 0.22, 9.6)], color=(0.22, 0.21, 0.20),
           height=0.25)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, 9.8, 0.18), cx - 0.2, 9.6, cx + 0.2, 10.0, color=(0.22, 0.21, 0.20),
            height=0.25)
    for x in (0.0,):              # (a strip at each edge: it wraps)
        _strip(c, x, 0.6, h, 0.6)
    B.gothic_band(c, h - 0.5, WHITE, h=0.5)
    B.soot(c, 0, w, h - 0.5, _seed(c, "soot"), 0.06)


@band
def sb_gable(c, b, var):
    """The front gable over the eaves, 8.6 m wide and 5 m high (a triangle is cut from it): brick, white raking
    copings, the white clock dial, a small lancet."""
    w, h = c.w_m, c.h_m
    _brick(c, _seed(c, "brick"))
    cx = w / 2
    for sx in (-1, 1):
        c.shape(lambda X, Z, sx=sx: np.abs((Z - 0.0) - (h / (w / 2)) * (w / 2 - sx * (X - cx))) - 0.25,
                0, 0, w, h, color=WHITE, height=0.12)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, 1.9, 0.55), cx - 0.6, 1.3, cx + 0.6, 2.5, color=WHITE, height=0.1)
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, cx, 1.9, 0.55)) - 0.04, cx - 0.6, 1.3, cx + 0.6, 2.5,
            color=(0.15, 0.15, 0.15), height=0.12)
    c.rect(cx - 0.02, 1.9, cx + 0.02, 2.3, color=(0.1, 0.1, 0.1), height=0.12)
    c.rect(cx, 1.88, cx + 0.3, 1.92, color=(0.1, 0.1, 0.1), height=0.12)
    B.lancet(c, cx - 0.2, cx + 0.2, 3.0, 3.4, _seed(c, "l"), WHITE, fill="dark", t=0.08)


@band(period=2)
def sb_side(c, b, var):
    """The aisles and transepts, two 4 m bays, 9 m: white buttress strips on the bay lines, a pointed window with
    a white surround per bay, a white string course and corbel table."""
    w, h = c.w_m, c.h_m
    _brick(c, _seed(c, "brick"))
    P.flat(c, 0, 0, w, 0.6, (0.62, 0.60, 0.56), _seed(c, "plinth"), var=0.05, height=0.04)
    bw = w / 2
    for k in range(2):
        cx = bw * (k + 0.5)
        B.lancet(c, cx - 0.7, cx + 0.7, 3.0, 6.0, _seed(c, "w", k), WHITE, t=0.2)
    for k in range(3):
        _strip(c, k * bw, 0.6, h - 0.6, 0.5)
    B.string(c, 2.6, WHITE, h=0.2)
    B.gothic_band(c, h - 0.4, WHITE, h=0.5)
    B.soot(c, 0, w, h - 0.4, _seed(c, "soot"), 0.06)
