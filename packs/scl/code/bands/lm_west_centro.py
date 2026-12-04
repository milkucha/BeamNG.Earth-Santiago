"""The Centro's palaces in their own colours: Club de la Union and the Casa Central de la Universidad de Chile
(bne_urbiq_scl_lm_west_c), the Palacio de los Tribunales (bne_urbiq_scl_lm_west_b and _c).

References (MAIN/data/reference/landmarks/<key>/; observations in MAIN/out/lm_west/observations_<key>.md):
  club_union  beige-grey stone; a rusticated ground storey of round arches with black iron doors (the Alameda
              loggia's paired columns stand in front), a balustraded balcony, a giant Corinthian order over two
              storeys (arched windows with oculi, square windows over them), a heavy cornice and an attic.
  uchile      ochre render with white trim: round-arched ground-floor windows, upper windows with segmental
              pediments between white pilasters, a white balustrade; the central pavilion's sculpted gable.
  tribunales  grey-beige stone: a rusticated ground storey, a giant Corinthian order over the two upper storeys
              (balustered balconies and alternating pediments, then windows with garland panels), the dentilled
              cornice and balustrade."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band
from urbiq.textures.canvas import Canvas, F, sd_arch, sd_circle, sd_poly

CLUB = (0.67, 0.61, 0.50)
UCH = (0.93, 0.79, 0.42)
UCH_TRIM = (0.95, 0.93, 0.86)
TRIB = (0.67, 0.63, 0.53)
IRON = (0.07, 0.07, 0.075)
WOOD = (0.30, 0.20, 0.13)


def _wall(c, seed, base, grime=0.10, joints=None):
    P.plaster(c, seed, base=base, mottle=0.04, streak=0.06, grime_bottom=grime)
    if joints:                                          # ashlar courses
        for z in np.arange(joints, c.h_m, joints):
            c.rect(0, z - 0.01, c.w_m, z + 0.01, mul=0.93)


def _soot(c, x0, z0, x1, z1, k, seed):
    def m(X, Z):
        n = noise.fbm_at(X, Z, 0.7, 0.9, seed, 3, c.w_m)
        return 1 - k * np.clip(0.5 + n, 0, 1.2)
    c.rect(x0, z0, x1, z1, mul=m)


def _pil(c, cx, z0, z1, w, base, capital=0.5, corinthian=False):
    """A pilaster in a given colour: lit left edge, shaded right, base, capital (leafy when Corinthian)."""
    c.rect(cx - w / 2, z0, cx + w / 2, z1, color=P.scale(base, 1.01), height=0.12, rough=0.85)
    c.rect(cx - w / 2, z0, cx - w / 2 + 0.03, z1, mul=1.06)
    c.rect(cx + w / 2 - 0.06, z0, cx + w / 2, z1, mul=0.8)
    for i in range(4):                                  # flutes
        fx = cx - w / 2 + w * (i + 1) / 5
        c.rect(fx - 0.02, z0 + 0.4, fx + 0.02, z1 - capital - 0.1, mul=0.9)
    P.moulding(c, z0, [(0.2, 0.18, 0.18, 0.95, 0.95), (0.1, 0.18, 0.14, 1.03, 0.85)], cx - w / 2 - 0.1,
               cx + w / 2 + 0.1, base=base)
    if corinthian:
        zc = z1 - capital
        c.rect(cx - w / 2 - 0.05, zc, cx + w / 2 + 0.05, z1, color=P.scale(base, 0.98), height=0.2)
        for j in range(3):
            for i in range(4):
                lx = cx - w / 2 + (i + 0.5) * w / 4
                lz = zc + 0.1 + j * capital / 3.2
                c.shape(lambda X, Z, lx=lx, lz=lz: np.hypot((X - lx) / 0.6, Z - lz - 0.1) - 0.09, lx - 0.1, lz,
                        lx + 0.1, lz + 0.25, mul=0.78)
        c.rect(cx - w / 2 - 0.12, z1 - 0.1, cx + w / 2 + 0.12, z1, color=P.scale(base, 1.03), height=0.24)
    else:
        P.moulding(c, z1 - capital, [(capital * 0.4, 0.12, 0.16, 0.8, 0.95), (capital * 0.6, 0.18, 0.18, 1.0, 1.04)],
                   cx - w / 2 - 0.1, cx + w / 2 + 0.1, base=base)


def _entab(c, z, base, h=1.0, dentil=True):
    z = P.moulding(c, z, [(0.1, 0.02, 0.08, 0.8, 0.95), (h * 0.22, 0.08, 0.08, 1.0, 1.0)], base=base)
    c.rect(0, z, c.w_m, z + h * 0.35, color=P.scale(base, 0.985), height=0.06)
    z += h * 0.35
    if dentil:
        c.rect(0, z, c.w_m, z + 0.1, mul=0.7, height=0.12)
        for i in range(int(c.w_m / 0.12)):
            x = i * 0.12
            c.rect(x, z, x + 0.07, z + 0.1, color=P.scale(base, 0.98), height=0.2)
        z += 0.1
    return P.moulding(c, z, [(0.08, 0.2, 0.35, 0.6, 0.9), (h * 0.18, 0.38, 0.38, 1.02, 0.98),
                             (0.06, 0.38, 0.3, 1.05, 0.95)], base=base)


def _arched_window(c, cx, z0, zs, w, seed, trim, grille=False, inner="dark"):
    r = w / 2
    c.shape(lambda X, Z: sd_arch(X, Z, cx - r - 0.2, cx + r + 0.2, z0, zs), cx - r - 0.3, z0, cx + r + 0.3,
            zs + r + 0.3, color=trim, height=0.06)
    c.shape(lambda X, Z: sd_arch(X, Z, cx - r, cx + r, z0, zs), cx - r, z0, cx + r, zs + r, color=P.GLASS_IN,
            height=-0.3)
    P.glass(c, cx - r + 0.08, z0 + 0.05, cx + r - 0.08, zs, seed, depth=-0.32, interior=inner, refl=0.8)
    c.shape(lambda X, Z: np.maximum(sd_arch(X, Z, cx - r + 0.08, cx + r - 0.08, zs, zs), zs + 0.06 - Z), cx - r,
            zs, cx + r, zs + r, color=(0.14, 0.15, 0.17), height=-0.3)
    c.rect(cx - r, zs - 0.03, cx + r, zs + 0.06, color=WOOD, height=-0.25)
    c.rect(cx - 0.03, z0, cx + 0.03, zs + r - 0.05, color=WOOD, height=-0.25)
    if grille:
        P.grille(c, cx - r + 0.05, z0 + 0.05, cx + r - 0.05, zs, "plain", 0.13, 0.02, color=IRON, height=0.03)
    P.keystone(c, cx, zs + r + 0.3, 0.3, 0.45, 0.12)
    P.sill_ledge(c, cx - r - 0.25, cx + r + 0.25, z0, proj=0.07, seed=seed, stain=0.12)


def _tone(c, x0, z0, x1, z1, base):
    """Recolour what prims drew in near-white (surrounds, hoods, pediments) to the stone's own colour."""
    c.rect(x0, z0, x1, z1, mul=np.asarray(base, F) / np.asarray(P.WALL, F))


def _rect_window(c, x0, z0, x1, z1, seed, trim, inner="auto", frame_col=WOOD):
    P.surround(c, x0, z0, x1, z1, 0.15, 0.05)
    _tone(c, x0 - 0.2, z0, x1 + 0.2, z1 + 0.2, P.scale(trim, 1.03))
    P.window(c, x0, z0, x1, z1, seed, depth=0.25, frame_col=frame_col, nx=1, nz=1, interior=inner)


# ------------------------------------------------------------------------------------------------ Club de la Union

@band
def cu_ground(c: Canvas, b, var):
    """Club de la Union, ground storey (7 m, bays 3 of 4 m): rusticated stone, round arches with black iron doors
    and fanlights, keystones, a granite plinth."""
    s = _seed(c, "cug")
    _wall(c, s, CLUB, grime=0.16)
    P.rustication(c, 0, 0.8, c.w_m, 6.0, course=0.5, groove=0.05, depth=0.04)
    P.stone_panels(c, 0, 0, c.w_m, 0.8, (0.42, 0.40, 0.38), s + 1, pw=1.0, ph=0.8, polished=False, height=0.05)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        sk = s + 13 * k
        r, zs = 1.15, 3.9
        c.shape(lambda X, Z, cx=cx: sd_arch(X, Z, cx - r, cx + r, 0.0, zs), cx - r, 0, cx + r, zs + r,
                color=(0.06, 0.06, 0.07), height=-0.45)
        P.voussoirs(c, cx, zs, r, r + 0.55, 9, 0.04, 0.04)
        P.metal_gate(c, cx - r + 0.12, 0.05, cx + r - 0.12, zs - 0.1, IRON, sk, style="ribs")
        c.shape(lambda X, Z, cx=cx: np.maximum(sd_arch(X, Z, cx - r + 0.1, cx + r - 0.1, zs, zs), zs - Z),
                cx - r, zs, cx + r, zs + r, color=(0.10, 0.11, 0.12), height=-0.4)
        for j in range(1, 6):
            a = math.pi * j / 6
            c.shape(lambda X, Z, a=a, cx=cx: np.abs((X - cx) * math.sin(a) - (Z - zs) * math.cos(a)) - 0.02
                    + 0 * np.maximum(0, Z - zs - r), cx - r, zs, cx + r, zs + r - 0.1, mul=1.6)
        P.keystone(c, cx, zs + r + 0.6, 0.45, 0.7, 0.15)
    P.moulding(c, 6.0, [(0.12, 0.05, 0.15, 0.7, 0.95), (0.6, 0.15, 0.15, 1.0, 0.98), (0.12, 0.15, 0.3, 0.8, 1.05),
                        (0.16, 0.3, 0.2, 1.05, 1.0)], base=CLUB)
    _soot(c, 0, 0, c.w_m, 2.0, 0.08, s + 5)


@band
def cu_giant(c: Canvas, b, var):
    """Club de la Union, the giant order (9.5 m, bays 3 of 4 m): fluted Corinthian pilasters, an arched window
    over a balustered panel, an oculus, a square window above, the entablature."""
    s = _seed(c, "cug2")
    _wall(c, s, CLUB, grime=0.0, joints=0.6)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        sk = s + 17 * k
        _arched_window(c, cx, 0.9, 3.2, 1.6, sk, P.scale(CLUB, 1.04), inner=P.pick(("dark", "curtain", "net"), s, k,
                                                                                    var(k, "in")))
        c.rect(cx - 1.0, 0.1, cx + 1.0, 0.9, color=P.scale(CLUB, 0.98), height=0.1)
        for i in range(6):
            bx = cx - 0.85 + (i + 0.5) * 1.7 / 6
            c.rect(bx - 0.05, 0.2, bx + 0.05, 0.8, color=(0.2, 0.19, 0.17), height=-0.1)
        c.shape(lambda X, Z, cx=cx: np.abs(sd_circle(X, Z, cx + 1.25, 4.55, 0.32)) - 0.06, cx + 0.85, 4.1,
                cx + 1.65, 5.0, color=P.scale(CLUB, 1.05), height=0.1)
        _rect_window(c, cx - 0.72, 5.3, cx + 0.72, 7.4, sk + 3, CLUB, inner="dark")
        P.hood(c, cx - 1.0, cx + 1.0, 7.6, 0.2, 0.15)
        _tone(c, cx - 1.0, 7.6, cx + 1.0, 7.8, CLUB)
    for k in range(b.bays):
        _pil(c, k * c.w_m / b.bays, 0.0, 8.4, 0.75, CLUB, capital=0.7, corinthian=True)
    z = _entab(c, 8.4, CLUB, h=1.0)
    c.rect(0, z, c.w_m, c.h_m, color=CLUB)
    P.streaks(c, 0, c.w_m, 8.4, 2.0, 0.14, s + 9)
    _soot(c, 0, 0, c.w_m, c.h_m, 0.05, s + 11)


@band
def cu_attic(c: Canvas, b, var):
    """Club de la Union, the attic (3.5 m, bays 3): short windows between piers, a top cornice."""
    s = _seed(c, "cua")
    _wall(c, s, CLUB, grime=0.0)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        _rect_window(c, cx - 0.65, 0.5, cx + 0.65, 2.2, s + k, CLUB, inner="dark")
        c.rect(k * c.w_m / b.bays - 0.4, 0, k * c.w_m / b.bays + 0.4, 2.8, color=P.scale(CLUB, 1.02), height=0.1)
    P.moulding(c, 2.8, [(0.1, 0.05, 0.15, 0.7, 0.95), (0.4, 0.15, 0.15, 1.0, 0.98), (0.1, 0.15, 0.25, 1.05, 1.0)],
               base=CLUB)
    P.streaks(c, 0, c.w_m, 2.8, 1.5, 0.14, s + 2)


# ------------------------------------------------------------------------------------------------ Universidad de Chile

@band
def uch_ground(c: Canvas, b, var):
    """Casa Central, ground storey (6.5 m, bays 2 of 4.5 m): ochre render, round-arched windows in white
    surrounds with keystones, white rusticated piers, a grey plinth."""
    s = _seed(c, "ucg")
    _wall(c, s, UCH, grime=0.14)
    c.rect(0, 0, c.w_m, 0.7, color=(0.60, 0.58, 0.54), height=0.05)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        c.rect(x - 0.45, 0.7, x + 0.45, 5.7, color=UCH_TRIM, height=0.08)
        P.rustication(c, x - 0.45, 0.7, x + 0.45, 5.7, course=0.42)
        _arched_window(c, cx, 1.1, 3.6, 1.7, s + k, UCH_TRIM, grille=True,
                       inner=P.pick(("dark", "curtain", "blind_half"), s, k, var(k, "in")))
    P.moulding(c, 5.75, [(0.1, 0.04, 0.12, 0.75, 0.95), (0.45, 0.12, 0.12, 1.0, 1.0), (0.1, 0.12, 0.05, 1.05, 1.0)],
               base=UCH_TRIM)
    P.streaks(c, 0, c.w_m, 5.75, 1.4, 0.1, s + 2)


@band
def uch_upper(c: Canvas, b, var):
    """Casa Central, upper storey (6.5 m, bays 2): windows with segmental pediments between white Ionic
    pilasters, the white entablature."""
    s = _seed(c, "ucu")
    _wall(c, s, UCH, grime=0.0)
    for k in range(b.bays):
        x = k * c.w_m / b.bays
        cx = x + c.w_m / b.bays / 2
        sk = s + 7 * k
        P.surround(c, cx - 0.8, 0.8, cx + 0.8, 3.7, 0.18, 0.05, ear=0.1)
        P.window(c, cx - 0.8, 0.8, cx + 0.8, 3.7, sk, depth=0.25, frame_col=(0.90, 0.89, 0.85), nx=1, nz=1,
                 interior=P.pick(("dark", "curtain", "net", "blind_half"), s, k, var(k, "in")))
        P.hood(c, cx - 1.1, cx + 1.1, 3.95, 0.18, 0.14)
        P.pediment(c, cx - 1.1, cx + 1.1, 4.13, 0.5, kind="seg", proj=0.14)
        P.railing(c, cx - 0.75, cx + 0.75, 0.82, 1.7, 0.11, 0.016, 0.035, height=0.1)
        _pil(c, x, 0.0, 5.2, 0.6, UCH_TRIM, capital=0.35)
    z = _entab(c, 5.2, UCH_TRIM, h=1.0, dentil=False)
    c.rect(0, z, c.w_m, c.h_m, color=UCH_TRIM)
    P.streaks(c, 0, c.w_m, 5.2, 1.6, 0.12, s + 3)


@band
def uch_pavilion(c: Canvas, b, var):
    """Casa Central, the central pavilion over both storeys (13 m, bays 1, 18 m): the arched main door, a big
    window over it, paired white pilasters, the white entablature."""
    w = c.w_m
    xc = w / 2
    s = _seed(c, "ucp")
    _wall(c, s, UCH, grime=0.12)
    c.rect(0, 0, w, 0.7, color=(0.60, 0.58, 0.54), height=0.05)
    r, zs = 1.6, 3.6
    c.shape(lambda X, Z: sd_arch(X, Z, xc - r - 0.4, xc + r + 0.4, 0.0, zs), xc - r - 0.5, 0, xc + r + 0.5,
            zs + r + 0.5, color=UCH_TRIM, height=0.08)
    P.voussoirs(c, xc, zs, r, r + 0.4, 11)
    c.shape(lambda X, Z: sd_arch(X, Z, xc - r, xc + r, 0.0, zs), xc - r, 0, xc + r, zs + r, color=(0.2, 0.14, 0.1),
            height=-0.4)
    P.panelled_door(c, xc - r + 0.1, 0.0, xc + r - 0.1, zs, s, WOOD, 2)
    for cx in (xc - 5.5, xc + 5.5):
        _arched_window(c, cx, 1.1, 3.6, 1.7, s + int(cx), UCH_TRIM, grille=True)
    P.moulding(c, 6.2, [(0.1, 0.04, 0.12, 0.75, 0.95), (0.4, 0.12, 0.12, 1.0, 1.0)], base=UCH_TRIM)
    P.surround(c, xc - 1.3, 7.3, xc + 1.3, 10.6, 0.2, 0.06)
    P.window(c, xc - 1.3, 7.3, xc + 1.3, 10.6, s + 3, depth=0.3, frame_col=(0.90, 0.89, 0.85), nx=2, nz=2,
             interior="dark")
    P.railing(c, xc - 1.8, xc + 1.8, 7.3, 8.3, 0.11, 0.018, 0.04, height=0.25)
    c.rect(xc - 2.0, 7.15, xc + 2.0, 7.3, color=UCH_TRIM, height=0.3)
    for cx in (xc - 5.5, xc + 5.5):
        P.surround(c, cx - 0.8, 7.3, cx + 0.8, 10.2, 0.18, 0.05)
        P.window(c, cx - 0.8, 7.3, cx + 0.8, 10.2, s + int(cx) + 5, depth=0.25, frame_col=(0.90, 0.89, 0.85), nx=1,
                 nz=1)
    for x in (0.5, 1.4, xc - 2.6, xc - 3.5, xc + 2.6, xc + 3.5, w - 1.4, w - 0.5):
        _pil(c, x, 0.7, 11.7, 0.65, UCH_TRIM, capital=0.45)
    z = _entab(c, 11.7, UCH_TRIM, h=1.0, dentil=True)
    c.rect(0, z, w, c.h_m, color=UCH_TRIM)
    P.streaks(c, 0, w, 11.7, 1.8, 0.12, s + 1)


@band
def uch_gable(c: Canvas, b, var):
    """Casa Central, the central pavilion's gable (6 m, bays 1, 18 m): a lunette with a round clock-like window in
    a deep arch, the sculpted group and arms either side of it (simplified to relief), the raking cornice."""
    w = c.w_m
    xc = w / 2
    s = _seed(c, "ucga")
    _wall(c, s, UCH, grime=0.0)
    c.rect(0, 0, w, 0.5, color=UCH_TRIM, height=0.1)
    r = 2.3
    c.shape(lambda X, Z: np.maximum(sd_circle(X, Z, xc, 0.5, r + 0.45), 0.5 - Z), xc - r - 0.5, 0.5, xc + r + 0.5,
            r + 1.0, color=UCH_TRIM, height=0.1)
    c.shape(lambda X, Z: np.maximum(sd_circle(X, Z, xc, 0.5, r), 0.5 - Z), xc - r, 0.5, xc + r, r + 0.6,
            color=P.scale(UCH, 0.75), height=-0.3)
    c.shape(lambda X, Z: sd_circle(X, Z, xc, 1.3, 0.55), xc - 0.6, 0.7, xc + 0.6, 1.9, color=(0.12, 0.13, 0.14),
            height=-0.2)
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, xc, 1.3, 0.55)) - 0.06, xc - 0.7, 0.6, xc + 0.7, 2.0,
            color=UCH_TRIM, height=-0.1)
    # the sculpture group: two reclining figures and the arms, as grey stone relief
    stone = (0.80, 0.78, 0.72)
    for sg in (-1, 1):
        fx = xc + sg * 3.3
        c.shape(lambda X, Z, fx=fx: np.hypot((X - fx) / 1.3, (Z - 2.6) / 0.9) - 1.0, fx - 1.4, 1.6, fx + 1.4, 3.6,
                color=stone, height=0.25)
        c.shape(lambda X, Z, fx=fx: np.hypot((X - fx - 0.3 * sg) / 0.35, (Z - 3.4) / 0.35) - 1.0, fx - 0.5, 3.0,
                fx + 0.5, 3.8, color=P.scale(stone, 1.05), height=0.3)
    c.rect(xc - 0.7, 2.8, xc + 0.7, 4.2, color=(0.78, 0.18, 0.15), height=0.2)
    c.rect(xc - 0.7, 3.6, xc + 0.7, 4.2, color=(0.15, 0.25, 0.60), height=0.21)
    c.shape(lambda X, Z: sd_circle(X, Z, xc, 3.4, 0.18), xc - 0.2, 3.2, xc + 0.2, 3.6, color=(0.95, 0.95, 0.95),
            height=0.22)
    # the raking cornice of the triangular gable (its outline is the slab's)
    tri = [(0.0, 0.5), (w, 0.5), (xc, c.h_m)]
    c.shape(lambda X, Z: np.abs(sd_poly(X, Z, tri)) - 0.35, 0, 0.5, w, c.h_m, color=UCH_TRIM, height=0.3)
    c.shape(lambda X, Z: np.abs(sd_poly(X, Z, tri)) - 0.06, 0, 0.5, w, c.h_m, mul=1.1)


# ------------------------------------------------------------------------------------------------ Tribunales

@band
def tr_ground(c: Canvas, b, var):
    """Tribunales, ground storey (7 m, bays 2 of 5 m): banded rustication, tall windows with keystones behind
    iron grilles, a granite plinth, the string course."""
    s = _seed(c, "trg")
    _wall(c, s, TRIB, grime=0.16)
    P.rustication(c, 0, 0.9, c.w_m, 6.2, course=0.5, groove=0.05, depth=0.04)
    P.stone_panels(c, 0, 0, c.w_m, 0.9, (0.40, 0.39, 0.37), s + 1, pw=1.25, ph=0.9, polished=False, height=0.05)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        sk = s + 11 * k
        x0, x1 = cx - 0.85, cx + 0.85
        P.reveal(c, x0, 1.2, x1, 5.0, 0.4, 0.1)
        P.glass(c, x0 + 0.1, 1.25, x1 - 0.08, 4.95, sk, depth=-0.42, interior="dark", refl=0.6)
        P.bars(c, x0 + 0.1, 1.25, x1 - 0.08, 4.95, 1, 2, 0.06, WOOD, -0.35)
        P.grille(c, x0 + 0.05, 1.25, x1 - 0.05, 4.95, "plain", 0.13, 0.022, color=IRON, height=0.03)
        P.keystone(c, cx, 5.55, 0.5, 0.7, 0.15)
        P.sill_ledge(c, x0 - 0.2, x1 + 0.2, 1.2, proj=0.08, seed=sk, stain=0.15)
    P.moulding(c, 6.2, [(0.12, 0.05, 0.15, 0.7, 0.95), (0.5, 0.15, 0.15, 1.0, 0.98), (0.12, 0.15, 0.28, 0.8, 1.05),
                        (0.16, 0.28, 0.2, 1.05, 1.0)], base=TRIB)
    _soot(c, 0, 0, c.w_m, 2.2, 0.08, s + 4)


@band(period=2)
def tr_upper(c: Canvas, b, var):
    """Tribunales, the principal storey (6.5 m, bays 2): giant fluted pilasters, tall windows on balustered
    balconies under alternating triangular and segmental pediments."""
    s = _seed(c, "tru")
    _wall(c, s, TRIB, grime=0.0, joints=0.55)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        sk = s + 7 * k
        P.surround(c, cx - 0.85, 0.8, cx + 0.85, 4.3, 0.18, 0.06, ear=0.12)
        _tone(c, cx - 1.2, 0.8, cx + 1.2, 4.5, P.scale(TRIB, 1.04))
        P.window(c, cx - 0.85, 0.8, cx + 0.85, 4.3, sk, depth=0.28, frame_col=WOOD, nx=1, nz=1,
                 interior=P.pick(("dark", "curtain", "blind_half", "net"), s, k, var(k, "in")))
        c.rect(cx - 1.3, 0.6, cx + 1.3, 0.8, color=P.scale(TRIB, 1.02), height=0.35)
        for i in range(8):
            bx = cx - 1.2 + (i + 0.5) * 2.4 / 8
            c.rect(bx - 0.06, 0.0, bx + 0.06, 0.6, color=P.scale(TRIB, 0.98), height=0.3)
            c.rect(bx + 0.06, 0.0, bx + 0.12, 0.6, color=(0.18, 0.17, 0.15), height=0.1)
        P.hood(c, cx - 1.2, cx + 1.2, 4.55, 0.2, 0.16)
        P.pediment(c, cx - 1.2, cx + 1.2, 4.75, 0.6, kind="tri" if k % 2 == 0 else "seg", proj=0.16)
        _tone(c, cx - 1.3, 4.5, cx + 1.3, 5.4, P.scale(TRIB, 1.04))
    for k in range(b.bays):
        _pil(c, k * c.w_m / b.bays, 0.0, c.h_m, 0.85, TRIB, capital=0.0)
    P.streaks(c, 0, c.w_m, 4.75, 1.8, 0.12, s + 2)
    _soot(c, 0, 0, c.w_m, c.h_m, 0.05, s + 3)


@band
def tr_top(c: Canvas, b, var):
    """Tribunales, the top storey (7.5 m, bays 2): windows with garland panels, the giant pilasters' Corinthian
    capitals, the dentilled cornice."""
    s = _seed(c, "trt")
    _wall(c, s, TRIB, grime=0.0, joints=0.55)
    for k in range(b.bays):
        cx = (k + 0.5) * c.w_m / b.bays
        sk = s + 5 * k
        P.surround(c, cx - 0.8, 0.6, cx + 0.8, 3.4, 0.18, 0.06)
        _tone(c, cx - 1.05, 0.6, cx + 1.05, 3.65, P.scale(TRIB, 1.04))
        P.window(c, cx - 0.8, 0.6, cx + 0.8, 3.4, sk, depth=0.25, frame_col=WOOD, nx=1, nz=1,
                 interior=P.pick(("dark", "blind_half", "net"), s, k, var(k, "in")))
        c.shape(lambda X, Z, cx=cx: np.maximum(np.abs(sd_circle(X, Z, cx, 4.6, 0.9)) - 0.08, Z - 4.6), cx - 1.0,
                3.6, cx + 1.0, 4.6, color=P.scale(TRIB, 1.05), height=0.12)
        c.rect(cx - 1.1, 3.55, cx + 1.1, 3.7, color=P.scale(TRIB, 1.02), height=0.12)
    for k in range(b.bays):
        _pil(c, k * c.w_m / b.bays, 0.0, 5.2, 0.85, TRIB, capital=0.9, corinthian=True)
    z = _entab(c, 5.2, TRIB, h=1.4)
    c.rect(0, z, c.w_m, c.h_m, color=TRIB)
    P.streaks(c, 0, c.w_m, 5.2, 2.0, 0.15, s + 4)
    _soot(c, 0, 3.0, c.w_m, 5.4, 0.12, s + 5)
