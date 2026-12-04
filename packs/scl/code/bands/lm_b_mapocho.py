"""Estación Mapocho (Jecquier, 1905-12): its own bands (sheet bne_urbiq_scl_lm_b_b), in their real colours.

From the references (MAIN data/landmark_refs/03_estacion_mapocho: Commons photos, Mapillary, look only): Beaux-Arts
fronts of brick-coloured render (a warm salmon since the 1990s restoration) with cream stone dressings; the head
on the east: three great arched windows of iron glazing between rusticated piers, rich surrounds and cartouches,
a glass-and-iron marquee across the ground storey, a balustrade; corner pavilions with a tall arched window and a
dark slate dome (geometry); the long river side in two storeys of arched windows."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import sd_circle

SALMON = (0.86, 0.62, 0.48)
SALMON_LOW = (0.78, 0.55, 0.43)
CREAM = (0.90, 0.84, 0.70)
STONE = (0.50, 0.46, 0.43)
IRON = (0.16, 0.19, 0.20)


def _rusticate(c, x0, z0, x1, z1, color):
    c.rect(x0, z0, x1, z1, color=color, height=0.08, rough=0.8)
    P.rustication(c, x0, z0, x1, z1, course=0.45, groove=0.05, depth=0.04)


def _great_arch(c, cx, half, z0, zs, seed, glass=True):
    """A great arched opening: a cream rusticated surround with a keystone and cartouche, iron glazing."""
    t = 0.7
    so = B.U.arch_sdf(cx - half - t, cx + half + t, z0, zs)
    c.shape(so, cx - half - t, z0, cx + half + t, zs + half + t, color=CREAM, height=0.1, rough=0.8)
    P.voussoirs(c, cx, zs, half, half + t, n=15)
    sd = B.U.arch_sdf(cx - half, cx + half, z0, zs)
    c.shape(sd, cx - half, z0, cx + half, zs + half, color=P.GLASS_IN, height=-0.4)
    if glass:
        reg = c.region(cx - half, z0, cx + half, zs + half)
        if reg is not None:
            a = np.clip(0.5 - sd(reg.X, reg.Z) * np.float32(c.s), 0, 1)
            v = np.clip((reg.Z - z0) / (zs + half - z0), 0, 1)
            col = (np.asarray(P.SKY_LOW, np.float32) + (np.asarray(P.SKY, np.float32) -
                   np.asarray(P.SKY_LOW, np.float32)) * v[..., None] * 0.7) * 0.8
            c.apply(reg, a * 0.85, color=col, rough=0.1)
        for x in np.arange(cx - half + 0.5, cx + half, 0.5):
            c.shape(lambda X, Z, x=x: np.maximum(sd(X, Z), np.abs(X - x) - 0.03), x - 0.1, z0, x + 0.1,
                    zs + half, color=IRON, height=-0.3)
        for z in np.arange(z0 + 0.8, zs + half, 0.8):
            c.shape(lambda X, Z, z=z: np.maximum(sd(X, Z), np.abs(Z - z) - 0.03), cx - half, z - 0.1, cx + half,
                    z + 0.1, color=IRON, height=-0.3)
        for r in (half * 0.45, half * 0.8):
            c.shape(lambda X, Z, r=r: np.maximum(np.abs(sd_circle(X, Z, cx, zs, r)) - 0.05, zs - Z),
                    cx - half, zs, cx + half, zs + half, color=IRON, height=-0.28)
    P.keystone(c, cx, zs + half + t, w=0.9, h=1.2)
    B.paint(c, cx - 0.6, zs + half - 0.6, cx + 0.6, zs + half + t + 0.1, CREAM)


@band
def mp_front(c, b, var):
    """The head between the pavilions, 36 m wide, 21 m high: three great arched windows over a rusticated ground
    storey, the iron marquee, garlanded piers, the cornice and balustrade."""
    w, h = c.w_m, c.h_m
    B.base(c, SALMON, _seed(c, "wall"), grime=0.12)
    _rusticate(c, 0, 0, w, 1.2, STONE)
    for k in range(4):
        x = min(max(k * w / 3, 1.2), w - 1.2)
        _rusticate(c, x - 1.2, 1.2, x + 1.2, 15.6, CREAM)
        for z in (9.0, 12.0):
            c.shape(lambda X, Z, x=x, z=z: np.abs(sd_circle(X, Z, x, z, 0.55)) - 0.12, x - 0.8, z - 0.8, x + 0.8,
                    z + 0.8, color=CREAM, height=0.14)
    for k in range(3):
        cx = w * (k + 0.5) / 3
        _great_arch(c, cx, 4.0, 1.2, 10.0, _seed(c, "arch", k))
        # the doors under the marquee
        for dx in (-2.2, 0.0, 2.2):
            c.rect(cx + dx - 0.9, 1.2, cx + dx + 0.9, 4.2, color=P.scale(IRON, 1.2), height=-0.35)
            P.glass(c, cx + dx - 0.75, 1.4, cx + dx + 0.75, 4.0, _seed(c, "door", k, dx), depth=-0.38,
                    interior="dark")
    # the marquee: a dark glazed canopy edge across the ground storey
    c.rect(0.6, 4.4, w - 0.6, 5.0, color=IRON, height=0.6, rough=0.5)
    c.rect(0.6, 4.95, w - 0.6, 5.15, color=(0.55, 0.62, 0.64), height=0.62, rough=0.2)
    P.shade_band(c, 0.6, w - 0.6, 4.4, 0.9, 0.35)
    zc = B.cornice(c, 16.0, CREAM, h=1.2)
    c.rect(0, zc, w, h, color=SALMON, height=0.0)
    B.U.balustrade(c, 0.0, w, zc + 0.5, zc + 1.8, CREAM, pitch=0.3)
    for x in np.arange(0.0, w + 0.1, w / 6):
        c.rect(x - 0.4, zc, x + 0.4, h - 0.6, color=CREAM, height=0.12)
    B.string(c, h - 0.6, CREAM, h=0.4)
    B.soot(c, 0, w, 16.0, _seed(c, "soot"), 0.08, 3.0)


@band
def mp_pav(c, b, var):
    """A corner pavilion's face, 13 m wide, 24 m to the dome's foot: rusticated corners, a tall arched window on a
    balconied base, an oculus in a cartouche, cornice and attic."""
    w, h = c.w_m, c.h_m
    B.base(c, SALMON, _seed(c, "wall"), grime=0.12)
    _rusticate(c, 0, 0, w, 1.2, STONE)
    for x in (0.0, w - 1.6):
        _rusticate(c, x, 1.2, x + 1.6, 18.6, CREAM)
    cx = w / 2
    P.window(c, cx - 1.6, 1.4, cx + 1.6, 4.6, _seed(c, "door"), depth=0.35, frame_col=IRON, nx=2, nz=1,
             interior="dark", sill=False)
    _great_arch(c, cx, 2.6, 6.0, 12.6, _seed(c, "arch"))
    B.U.balustrade(c, cx - 3.2, cx + 3.2, 5.0, 6.0, CREAM, pitch=0.28)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, 17.2, 1.5), cx - 1.6, 15.6, cx + 1.6, 18.8, color=CREAM, height=0.12)
    B.oculus(c, cx, 17.2, 0.9, _seed(c, "oc"), CREAM)
    zc = B.cornice(c, 18.8, CREAM, h=1.2)
    c.rect(0, zc, w, h, color=SALMON, height=0.0)
    for x in (1.0, w - 1.0):
        c.rect(x - 0.6, zc, x + 0.6, h - 0.5, color=CREAM, height=0.12)
    B.string(c, h - 0.5, CREAM, h=0.4)
    B.soot(c, 0, w, 18.8, _seed(c, "soot"), 0.08, 3.0)


@band(period=2)
def mp_side(c, b, var):
    """The long sides, two 6 m bays, 14 m: a rusticated ground storey of arched windows (bay 1 a door), an upper
    storey of tall arched windows with balconettes between pilasters, the cornice and parapet."""
    w, h = c.w_m, c.h_m
    B.base(c, SALMON, _seed(c, "wall"), grime=0.15)
    _rusticate(c, 0, 0, w, 6.0, P.mix(SALMON, CREAM, 0.6))
    B.string(c, 6.0, CREAM, h=0.45)
    bw = w / 2
    for k in range(2):
        cx = bw * (k + 0.5)
        if k == 0:
            B.arch_window(c, cx - 1.1, cx + 1.1, 1.2, 4.0, _seed(c, "g", k), CREAM, t=0.3)
        else:
            B.arch_window(c, cx - 1.3, cx + 1.3, 0.3, 3.6, _seed(c, "d", k), CREAM, fill="door", t=0.3)
        B.arch_window(c, cx - 1.0, cx + 1.0, 7.3, 10.6, _seed(c, "u", k), CREAM, t=0.25)
        P.railing(c, cx - 1.0, cx + 1.0, 7.3, 8.2, color=P.IRON)
    for k in range(3):
        B.column(c, k * bw, 6.45, 12.2, 0.6, CREAM, capital=0.5, base_h=0.3)
    zc = B.cornice(c, 12.2, CREAM, h=0.9)
    c.rect(0, zc, w, h, color=SALMON, height=0.0)
    B.string(c, h - 0.35, CREAM, h=0.3)
    B.soot(c, 0, w, 12.2, _seed(c, "soot"), 0.09, 2.5)
    B.U.tags(c, 0.0, w, 2.6, _seed(c, "tags"), n=5, zmin=0.4)
