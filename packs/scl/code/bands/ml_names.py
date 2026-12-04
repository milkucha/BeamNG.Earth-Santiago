"""Bands of sheet bne_urbiq_scl_lm_ml_b (task malls): each mall's name as plain stroke lettering (urbiq/signs/font.py, our
own font: no logo, no brand typeface) on a board filling one bay; two names per band. The letters carry no relief,
so the band's layout repeats every bay as the sheet tests ask; board and letter colours are neutral, not a brand's
scheme. A mall's `decal` part picks its band and bay."""
import numpy as np

from urbiq.signs import font
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas

DARK, LIGHT = (0.16, 0.17, 0.18), (0.94, 0.94, 0.92)
WARM = (0.93, 0.90, 0.82)

# band -> ((text, board, letters, style), (text, board, letters, style)): bay 0, bay 1
NAMES = {
    "ml_name_a": (("PARQUE ARAUCO", DARK, LIGHT, "sans"), ("ALTO LAS CONDES", LIGHT, DARK, "sans")),
    "ml_name_b": (("APUMANQUE", WARM, (0.35, 0.20, 0.14), "sans"), ("MALL PLAZA LOS DOMINICOS", DARK, LIGHT, "cond")),
    "ml_name_c": (("MALL PLAZA EGAÑA", DARK, LIGHT, "cond"), ("FLORIDA CENTER", LIGHT, (0.14, 0.24, 0.45), "sans")),
    "ml_name_d": (("MALL PLAZA VESPUCIO", DARK, LIGHT, "cond"), ("MALL PLAZA TOBALABA", DARK, LIGHT, "cond")),
    "ml_name_e": (("MALL PASEO QUILÍN", LIGHT, DARK, "cond"), ("MALL PLAZA ALAMEDA", DARK, LIGHT, "cond")),
    "ml_name_f": (("ARAUCO ESTACIÓN", DARK, LIGHT, "sans"), ("MALL DEL CENTRO", WARM, (0.45, 0.12, 0.10), "sans")),
    "ml_name_g": (("PORTAL LA REINA", LIGHT, DARK, "sans"), ("ESTACIONAMIENTOS", (0.12, 0.25, 0.52), LIGHT, "cond")),
}
CAP_MAX = 1.5           # m: capital height on a 3 m board
FILL = 0.86             # share of the bay's width the longest line may take


def letters(c: Canvas, text, cx, zb, cap, color, style):
    """text in the stroke font, capitals `cap` m high, its baseline at zb, centred on x = cx; colour only."""
    a, base, k = font.render_line(text, cap * c.sz, style)
    h, w = a.shape
    wm = w / c.sz                       # the mask is square-pixel at the vertical scale: stretch it to metres
    x0, ztop = cx - wm / 2, zb + base / c.sz
    reg = c.region(x0, ztop - h / c.sz, x0 + wm, ztop)
    if reg is None:
        return
    iz = np.clip(((ztop - reg.Z[:, 0]) * c.sz).astype(int), 0, h - 1)
    ix = np.clip(((reg.X[0] - x0) * c.sz).astype(int), 0, w - 1)
    c.apply(reg, a[np.ix_(iz, ix)] * reg.cov, color=color, rough=0.35)


def cap_for(text, style, width_m):
    return min(CAP_MAX, FILL * width_m / (font.text_width(text, style) / font.CAP))


def _board(c: Canvas, b, name):
    s = _seed(c, name)
    w = c.w_m / b.bays
    for k, (text, board, ink, style) in enumerate(NAMES[name]):
        x0 = k * w
        c.rect(x0, 0, x0 + w, c.h_m, color=board, height=0.1, rough=0.5)
        P.frame(c, x0 + 0.05, 0.05, x0 + w - 0.05, c.h_m - 0.05, 0.08, P.scale(P.ALU, 0.9), 0.14)
        cap = cap_for(text, style, w)
        letters(c, text, x0 + w / 2, c.h_m / 2 - cap / 2, cap, ink, style)
    P.streaks(c, 0, c.w_m, c.h_m - 0.1, 1.2, 0.04, s)


@band
def ml_name_a(c, b, var):
    _board(c, b, "ml_name_a")


@band
def ml_name_b(c, b, var):
    _board(c, b, "ml_name_b")


@band
def ml_name_c(c, b, var):
    _board(c, b, "ml_name_c")


@band
def ml_name_d(c, b, var):
    _board(c, b, "ml_name_d")


@band
def ml_name_e(c, b, var):
    _board(c, b, "ml_name_e")


@band
def ml_name_f(c, b, var):
    _board(c, b, "ml_name_f")


@band
def ml_name_g(c, b, var):
    _board(c, b, "ml_name_g")
