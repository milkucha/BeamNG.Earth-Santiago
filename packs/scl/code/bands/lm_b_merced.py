"""Basílica de la Merced (Merced / Mac Iver): its own bands (sheet bne_urbiq_scl_lm_b_a), in their real colours.

From the references (MAIN data/landmark_refs/10_basilica_merced: Commons photos 2009-2019, look only): an oxide red
render with cream (buff) dressings: quoins up the tower shafts, pilaster strips and window surrounds on the flanks;
the front between the towers in two orders of paired cream columns: the arched portal below, a rose window in an
arched recess above, statues in niches either side, a pediment; the towers' belfries of paired cream columns round
twin arched openings; octagonal clock stages and slate spires above (geometry)."""
from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands._base import _seed, band

RED = (0.60, 0.25, 0.21)
RED_LOW = (0.52, 0.21, 0.18)
CREAM = (0.90, 0.81, 0.58)
BASE = (0.46, 0.40, 0.36)


@band
def me_front(c, b, var):
    """The front between the towers (16 m, to the pediment's foot at 19 m)."""
    w, h = c.w_m, c.h_m
    B.base(c, RED, _seed(c, "wall"))
    B.plinth(c, 0.8, BASE, _seed(c, "plinth"))
    cx = w / 2
    # lower order: paired columns either side of the portal, entablature at 9.4 m
    for sx in (-1, 1):
        for k in (0, 1):
            B.column(c, cx + sx * (2.6 + k * 0.85), 0.8, 8.6, 0.6, CREAM, capital=0.6)
        B.column(c, cx + sx * 7.4, 0.8, 8.6, 0.7, CREAM, capital=0.6)
        B.niche(c, cx + sx * 5.2 - 0.6, cx + sx * 5.2 + 0.6, 3.0, 5.4, CREAM)
        B.oculus(c, cx + sx * 5.2, 7.4, 0.35, _seed(c, "oc", sx), CREAM)
    B.arch_window(c, cx - 1.6, cx + 1.6, 0.8, 5.2, _seed(c, "door"), CREAM, fill="door", t=0.35)
    B.cornice(c, 8.6, CREAM, h=0.8)
    # upper order: the rose in its arched recess between paired columns
    for sx in (-1, 1):
        for k in (0, 1):
            B.column(c, cx + sx * (2.9 + k * 0.8), 9.4, 16.6, 0.5, CREAM, capital=0.5)
        P.surround(c, cx + sx * 5.6 - 0.5, 11.0, cx + sx * 5.6 + 0.5, 13.8, t=0.2)
        B.paint(c, cx + sx * 5.6 - 0.75, 11.0, cx + sx * 5.6 + 0.75, 14.1, CREAM)
        B.opening(c, lambda X, Z, x=cx + sx * 5.6: B.U.arch_sdf(x - 0.5, x + 0.5, 11.0, 13.3)(X, Z),
                  cx + sx * 5.6 - 0.5, 11.0, cx + sx * 5.6 + 0.5, 13.8, _seed(c, "uw", sx), "glass", 0.3)
    c.shape(B.U.arch_sdf(cx - 2.2, cx + 2.2, 9.6, 14.0), cx - 2.3, 9.5, cx + 2.3, 16.3, mul=0.82, height=-0.2)
    B.rose(c, cx, 13.0, 1.6, _seed(c, "rose"), CREAM)
    B.cornice(c, 16.6, CREAM, h=0.8)
    # the attic under the pediment: a panel per side, the base of the crest
    for sx in (-1, 1):
        c.rect(cx + sx * 2.0 - 1.4, 17.6, cx + sx * 2.0 + 1.4, 18.7, mul=0.88, height=-0.05)
    B.string(c, 18.7, CREAM, h=0.3)
    B.soot(c, 0, w, 8.5, _seed(c, "s1"), 0.10)
    B.soot(c, 0, w, 16.5, _seed(c, "s2"), 0.08)
    B.U.patches(c, 0.0, w, 2.4, RED_LOW, _seed(c, "patch"), n=4, zmin=0.9)


@band
def me_tower(c, b, var):
    """A tower's shaft, 8 m wide, to the belfry's foot at 19 m: cream quoins, a string course at 9 m, a tall
    arched window with a cream surround, a small round window high up, the cornice."""
    w, h = c.w_m, c.h_m
    B.base(c, RED, _seed(c, "wall"))
    B.plinth(c, 0.8, BASE, _seed(c, "plinth"))
    B.quoins(c, 0.0, 0.8, h - 0.9, CREAM, side=1)
    B.quoins(c, w, 0.8, h - 0.9, CREAM, side=-1)
    B.string(c, 8.6, CREAM, h=0.35)
    B.arch_window(c, w / 2 - 0.6, w / 2 + 0.6, 10.2, 12.6, _seed(c, "win"), CREAM, t=0.25)
    B.oculus(c, w / 2, 15.6, 0.45, _seed(c, "oc"), CREAM)
    B.cornice(c, h - 1.0, CREAM, h=0.9)
    B.U.patches(c, 0.0, w, 2.4, RED_LOW, _seed(c, "patch"), n=3, zmin=0.9)
    B.soot(c, 0, w, h - 1.0, _seed(c, "soot"), 0.08)


@band
def me_belfry(c, b, var):
    """A belfry face, 7 m wide and 7.5 m high: a pedestal, paired cream columns at the corners and between two
    arched louvred openings, the entablature."""
    w, h = c.w_m, c.h_m
    B.base(c, RED, _seed(c, "wall"), grime=0.0)
    P.moulding(c, 0.0, [(0.3, 0.12, 0.12, 0.9, 0.95), (0.5, 0.08, 0.08, 0.98, 0.98), (0.15, 0.08, 0.16, 0.8, 1.0)])
    B.paint(c, 0, 0, w, 0.95, CREAM)
    for x in (0.45, w - 0.45):
        B.column(c, x, 0.95, h - 1.0, 0.5, CREAM, capital=0.45)
        B.column(c, x + (0.6 if x < w / 2 else -0.6), 0.95, h - 1.0, 0.4, CREAM, capital=0.45)
    B.column(c, w / 2, 0.95, h - 1.0, 0.45, CREAM, capital=0.45)
    for cx in (w * 0.31, w * 0.69):
        B.arch_window(c, cx - 0.8, cx + 0.8, 1.6, 4.6, _seed(c, "op", cx), CREAM, fill="louvre", t=0.18)
    B.cornice(c, h - 1.0, CREAM, h=0.95)


@band(period=2)
def me_side(c, b, var):
    """The flanks, two 5 m bays, 13 m to the eaves: cream pilaster strips on the bay lines, a tall arched window
    high in bay 0, a small one and a side door's blind arch in bay 1, the cornice."""
    w, h = c.w_m, c.h_m
    B.base(c, RED, _seed(c, "wall"))
    B.plinth(c, 0.9, BASE, _seed(c, "plinth"))
    bw = w / 2
    for k in range(3):
        x = k * bw
        c.rect(x - 0.45, 0.9, x + 0.45, h - 1.0, color=CREAM, height=0.12, rough=0.8)
        c.rect(x + 0.35, 0.9, x + 0.45, h - 1.0, mul=0.85)
    B.arch_window(c, bw / 2 - 0.85, bw / 2 + 0.85, 6.6, 9.8, _seed(c, "w0"), CREAM, t=0.25)
    cx = bw * 1.5
    B.arch_window(c, cx - 0.6, cx + 0.6, 7.8, 9.8, _seed(c, "w1"), CREAM, t=0.22)
    c.shape(B.U.arch_sdf(cx - 1.1, cx + 1.1, 0.9, 4.2), cx - 1.2, 0.9, cx + 1.2, 5.4, mul=0.9, height=-0.08)
    B.cornice(c, h - 1.0, CREAM, h=0.9)
    B.soot(c, 0, w, h - 1.0, _seed(c, "soot"), 0.10)
    B.U.patches(c, 0.0, w, 2.5, RED_LOW, _seed(c, "patch"), n=4, zmin=1.0)
    B.U.tags(c, 0.0, w, 2.2, _seed(c, "tags"), n=3, zmin=1.0)
