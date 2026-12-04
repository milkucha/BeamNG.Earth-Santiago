"""Mercado Central de Santiago: its own bands (sheet bne_urbiq_scl_lm_b_a), in their real colours.

From the references (MAIN data/landmark_refs/04_mercado_central: Commons photos, Mapillary, look only): the brick
perimeter (1868-72) rendered a warm salmon-ochre with white pilasters and cornice, round-arched shop openings with
roll shutters or glazed fronts under white canvas awnings, a grey stone plinth; the portals: a white temple front,
a round arch filled with an iron fan grille between pilasters, a plain frieze (the lettering left out); the cast-
iron hall (Laidlaw, Glasgow) above: a glazed / louvred clerestory between iron posts, a lantern of arched windows
under the central dome."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import sd_circle, sd_segment

OCHRE = (0.88, 0.66, 0.48)
OCHRE_LOW = (0.80, 0.58, 0.42)
WHITE = (0.93, 0.91, 0.86)
STONE = (0.47, 0.44, 0.42)
IRON = (0.17, 0.22, 0.20)
AWN = (0.92, 0.91, 0.87)


@band(period=2)
def mc_arcade(c, b, var):
    """The perimeter, two 6 m bays, 8 m high: white pilasters on the bay lines, a round-arched opening per bay
    (bay 0 a glazed shopfront under an awning, bay 1 a roll shutter half down), cornice and parapet."""
    w, h = c.w_m, c.h_m
    B.base(c, OCHRE, _seed(c, "wall"), grime=0.2)
    B.plinth(c, 0.6, STONE, _seed(c, "plinth"))
    bw = w / 2
    for k in range(3):
        x = k * bw
        B.column(c, x, 0.6, 6.4, 0.7, WHITE, proj=0.1, capital=0.4, base_h=0.3)
    for k in range(2):
        cx = bw * (k + 0.5)
        x0, x1 = cx - 1.7, cx + 1.7
        so = B.U.arch_sdf(x0 - 0.25, x1 + 0.25, 0.6, 4.3)
        c.shape(so, x0 - 0.25, 0.6, x1 + 0.25, 6.3, color=WHITE, height=0.05, rough=0.8)
        sd = B.U.arch_sdf(x0, x1, 0.6, 4.3)
        if k == 0:
            P.shopfront(c, x0, 0.6, x1, 4.3, _seed(c, "shop"), frame_col=IRON, mullions=2, lit=0.6)
            c.shape(lambda X, Z: np.maximum(sd(X, Z), 4.3 - Z), x0, 4.3, x1, 6.0, color=P.GLASS_IN, height=-0.25)
            for i in range(1, 6):
                a = np.pi * i / 6
                c.shape(lambda X, Z, a=a: np.maximum(sd_segment(X, Z, cx, 4.3, cx + np.cos(a) * 1.7,
                                                                4.3 + np.sin(a) * 1.7, 0.03), -(Z - 4.3)),
                        x0, 4.3, x1, 6.0, color=IRON, height=-0.15)
            P.awning(c, x0 - 0.2, x1 + 0.2, 4.3, 1.1, AWN, _seed(c, "awn"), stripes=False)
        else:
            c.shape(sd, x0, 0.6, x1, 6.0, color=P.GLASS_IN, height=-0.3)
            P.roller_shutter(c, x0, 0.6, x1, 4.3, down=0.55, color=(0.62, 0.64, 0.64), seed=_seed(c, "sh"))
            c.shape(lambda X, Z: np.maximum(sd(X, Z), 4.3 - Z), x0, 4.3, x1, 6.0, color=(0.25, 0.27, 0.27),
                    height=-0.25)
            P.sign(c, cx - 1.3, 4.45, cx + 1.3, 4.95, (0.86, 0.84, 0.78), _seed(c, "sg"))
    B.cornice(c, 6.5, WHITE, h=0.7)
    c.rect(0, 7.2, w, h, color=OCHRE, height=0.0)
    B.string(c, h - 0.3, WHITE, h=0.25)
    B.soot(c, 0, w, 6.5, _seed(c, "soot"), 0.08)
    B.U.tags(c, 0.0, w, 2.2, _seed(c, "tags"), n=3, zmin=0.8)


@band
def mc_portal(c, b, var):
    """A portal, 10 m wide, 11 m to the pediment's foot: white pilasters, the round arch with its iron fan
    grille and doors, sculpted spandrels, entablature with a plain frieze."""
    w, h = c.w_m, c.h_m
    B.base(c, WHITE, _seed(c, "wall"), grime=0.2)
    B.plinth(c, 0.6, STONE, _seed(c, "plinth"))
    cx = w / 2
    for sx in (-1, 1):
        B.column(c, cx + sx * 3.9, 0.6, 8.6, 1.0, WHITE, capital=0.6)
        B.column(c, cx + sx * 2.8, 0.6, 8.6, 0.6, WHITE, capital=0.5)
        c.rect(cx + sx * 4.4 - (0.6 if sx > 0 else 0), 0.6, cx + sx * 4.4 + (0.6 if sx < 0 else 0), 8.6,
               color=OCHRE, height=0.0)
    x0, x1, zs = cx - 2.1, cx + 2.1, 5.0
    c.shape(B.U.arch_sdf(x0 - 0.35, x1 + 0.35, 0.6, zs), x0 - 0.35, 0.6, x1 + 0.35, zs + 2.5, color=WHITE,
            height=0.08)
    sd = B.U.arch_sdf(x0, x1, 0.6, zs)
    c.shape(sd, x0, 0.6, x1, zs + 2.1, color=(0.10, 0.10, 0.10), height=-0.5)
    # the iron fan grille in the arch's head and the open doors' grilles below
    for i in range(1, 12):
        a = np.pi * i / 12
        c.shape(lambda X, Z, a=a: np.maximum(sd_segment(X, Z, cx, zs, cx + np.cos(a) * 2.1, zs + np.sin(a) * 2.1,
                                                        0.035), zs - Z), x0, zs, x1, zs + 2.1, color=IRON,
                height=-0.35)
    for r in (0.6, 1.3, 2.0):
        c.shape(lambda X, Z, r=r: np.maximum(np.abs(sd_circle(X, Z, cx, zs, r)) - 0.04, zs - Z), x0, zs, x1,
                zs + 2.1, color=IRON, height=-0.35)
    P.grille(c, x0 + 0.1, 0.6, x1 - 0.1, zs, style="plain", color=IRON, seed=_seed(c, "gr"))
    # sculpted spandrels: dark iron scrolls either side of the arch
    for sx in (-1, 1):
        for k in range(3):
            c.shape(lambda X, Z, k=k, sx=sx: np.abs(sd_circle(X, Z, cx + sx * (2.3 + 0.35 * k), 7.4 - 0.15 * k,
                                                              0.35)) - 0.05,
                    cx + sx * 2.3 - 1.0, 6.5, cx + sx * 2.3 + 1.6, 8.3, color=IRON, height=0.1)
    P.keystone(c, cx, zs + 2.5, w=0.5, h=0.7)
    B.cornice(c, 8.6, WHITE, h=0.5, dent=False)
    c.rect(0.4, 9.1, w - 0.4, 10.2, color=P.scale(WHITE, 0.96), height=0.06)
    B.cornice(c, 10.2, WHITE, h=0.8)
    B.soot(c, 0, w, 8.6, _seed(c, "soot"), 0.08)


@band(period=2)
def mc_clere(c, b, var):
    """The iron hall's clerestory, two 4 m bays, 3 m high: iron posts with brackets, glazing in bay 0, louvres
    in bay 1, a cast-iron fascia under the eaves."""
    w, h = c.w_m, c.h_m
    c.full(color=IRON, height=0.0, rough=0.6)
    bw = w / 2
    B.iron_glazing(c, 0.15, 0.25, bw - 0.15, h - 0.45, _seed(c, "g"), pitch=0.5, iron=IRON)
    P.louvred(c, bw + 0.15, 0.25, w - 0.15, h - 0.45, (0.30, 0.34, 0.32), _seed(c, "l"))
    for k in range(3):
        x = k * bw
        c.rect(x - 0.15, 0, x + 0.15, h, color=P.scale(IRON, 1.3), height=0.1)
    c.rect(0, h - 0.45, w, h, color=P.scale(IRON, 1.2), height=0.12)
    for x in np.arange(0.1, w, 0.25):
        c.shape(lambda X, Z, x=x: sd_circle(X, Z, x, h - 0.45, 0.07), x - 0.1, h - 0.55, x + 0.1, h - 0.38,
                color=P.scale(IRON, 1.3), height=0.1)
    c.rect(0, 0, w, 0.25, color=P.scale(IRON, 0.8), height=0.05)


@band
def mc_lantern(c, b, var):
    """A face of the central lantern under the dome, 10 m wide and 5 m high: white pilasters, three arched windows
    of small iron panes, a cornice."""
    w, h = c.w_m, c.h_m
    B.base(c, WHITE, _seed(c, "wall"), grime=0.0)
    for x in (0.4, w - 0.4, w / 3, 2 * w / 3):
        B.column(c, x, 0.0, h - 0.6, 0.45, WHITE, capital=0.35, base_h=0.2)
    for k in range(3):
        cx = w * (k + 0.5) / 3
        B.arch_window(c, cx - 1.0, cx + 1.0, 0.6, 3.0, _seed(c, "win", k), WHITE, t=0.15, key=False)
    B.cornice(c, h - 0.6, WHITE, h=0.6)
