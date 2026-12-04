"""Palacio Cousiño (Dieciocho, 1875-78) and Palacio Pereira (Huérfanos / San Martín, 1872-74): their own bands
(sheet bne_urbiq_scl_lm_b_b), in their real colours.

From the references (MAIN data/landmark_refs/01_palacio_cousino, 17_palacio_pereira: Commons photos, the palace's
own facade plaque, Mapillary, look only):
  Cousiño: French Second Empire, two tall storeys of grey-beige render with white dressings: round-arched ground
  windows, upper windows with alternate pediments and balconettes, the balustrade with urns; the entrance bay
  projecting under a pediment, a porch of columns carrying a balcony.
  Pereira: neoclassical, restored 2016-20 to its warm yellow with white dressings: Ionic pilasters, round-arched
  ground windows on a grey plinth, upper windows with straight lintels under triangular or segmental pediments;
  the main door between paired columns carrying a balcony, a large pediment over it."""
from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands._base import _seed, band

CO_WALL = (0.90, 0.84, 0.79)
CO_TRIM = (0.95, 0.94, 0.90)
PE_WALL = (0.92, 0.77, 0.42)
PE_WALL_LOW = (0.86, 0.71, 0.39)
PE_TRIM = (0.95, 0.93, 0.87)
PLINTH = (0.52, 0.50, 0.48)
WOOD = (0.32, 0.22, 0.14)


def _upper_window(c, cx, z0, z1, seed, trim, kind, bal=True):
    """A tall upper-storey window with a surround, a hood and its pediment (tri / seg), an iron balconette."""
    x0, x1 = cx - 0.65, cx + 0.65
    P.surround(c, x0, z0, x1, z1, t=0.2)
    P.window(c, x0, z0, x1, z1, seed, depth=0.25, frame_col=WOOD, nx=2, nz=2, interior="curtain", sill=False)
    zt = P.hood(c, x0 - 0.4, x1 + 0.4, z1 + 0.2, h=0.25, proj=0.14)
    P.pediment(c, x0 - 0.45, x1 + 0.45, zt, 0.55 if kind == "tri" else 0.4, kind=kind)
    B.paint(c, x0 - 0.5, z0 - 0.1, x1 + 0.5, zt + 0.6, trim)
    if bal:
        c.rect(x0 - 0.3, z0 - 0.15, x1 + 0.3, z0, color=trim, height=0.25)
        P.railing(c, x0 - 0.25, x1 + 0.25, z0, z0 + 0.9, color=P.IRON, style="plain")


def _palace_bay(c, x0, bw, seed, wall, trim, kind, ground=6.0, top=12.0, rust=False):
    """One bay of a two-storey palace front: an arched ground window, a pedimented upper window."""
    cx = x0 + bw / 2
    B.arch_window(c, cx - 0.8, cx + 0.8, 1.4, 4.4, seed, trim, t=0.25)
    c.rect(cx - 1.0, 1.0, cx + 1.0, 1.4, color=trim, height=0.1)
    P.grille(c, cx - 0.8, 1.4, cx + 0.8, 3.0, style="colonial", color=P.IRON, seed=seed + 1)
    _upper_window(c, cx, ground + 1.0, ground + 3.9, seed + 2, trim, kind)


@band(period=2)
def co_front(c, b, var):
    """Palacio Cousiño's fronts, two 5 m bays, 14 m: a channelled ground storey of arched windows, an upper storey
    of pedimented windows between pilasters, the cornice and a balustrade."""
    w, h = c.w_m, c.h_m
    B.base(c, CO_WALL, _seed(c, "wall"), grime=0.1)
    B.plinth(c, 1.0, PLINTH, _seed(c, "plinth"))
    P.rustication(c, 0, 1.0, w, 5.8, course=0.5, groove=0.03, depth=0.02)
    B.string(c, 5.8, CO_TRIM, h=0.4)
    bw = w / 2
    for k in range(2):
        _palace_bay(c, k * bw, bw, _seed(c, "bay", k), CO_WALL, CO_TRIM, "tri" if k == 0 else "seg")
    for k in range(3):
        B.column(c, k * bw, 6.2, 11.3, 0.55, CO_TRIM, capital=0.5, base_h=0.3)
    zc = B.cornice(c, 11.3, CO_TRIM, h=0.9)
    B.U.balustrade(c, 0.0, w, zc + 0.2, zc + 1.3, CO_TRIM, pitch=0.3)
    for x in (0.0, bw, w):
        c.rect(x - 0.35, zc, x + 0.35, zc + 1.5, color=CO_TRIM, height=0.12)
        B.U.urn(c, x, zc + 1.5, 0.6, CO_TRIM)
    B.soot(c, 0, w, 11.3, _seed(c, "soot"), 0.07)


@band
def co_center(c, b, var):
    """Cousiño's entrance bay, 12 m wide and 14 m to its pediment's foot: a porch of columns carrying a balcony,
    the arched door, a tall upper window, pilasters, the cornice."""
    w, h = c.w_m, c.h_m
    B.base(c, CO_WALL, _seed(c, "wall"), grime=0.1)
    B.plinth(c, 1.0, PLINTH, _seed(c, "plinth"))
    P.rustication(c, 0, 1.0, w, 5.8, course=0.5, groove=0.03, depth=0.02)
    cx = w / 2
    B.arch_window(c, cx - 1.3, cx + 1.3, 1.0, 4.4, _seed(c, "door"), CO_TRIM, fill="door", t=0.3)
    for sx in (-1, 1):
        B.column(c, cx + sx * 2.4, 1.0, 5.4, 0.6, CO_TRIM, capital=0.5)
        B.column(c, cx + sx * 3.3, 1.0, 5.4, 0.6, CO_TRIM, capital=0.5)
        B.arch_window(c, cx + sx * 4.8 - 0.7, cx + sx * 4.8 + 0.7, 1.4, 4.2, _seed(c, "gw", sx), CO_TRIM, t=0.22)
    c.rect(cx - 3.9, 5.4, cx + 3.9, 6.2, color=CO_TRIM, height=0.4)
    P.shade_band(c, cx - 3.9, cx + 3.9, 5.4, 0.8, 0.4)
    B.U.balustrade(c, cx - 3.9, cx + 3.9, 6.2, 7.1, CO_TRIM, pitch=0.28)
    _upper_window(c, cx, 7.1, 10.4, _seed(c, "uw"), CO_TRIM, "seg", bal=False)
    for sx in (-1, 1):
        _upper_window(c, cx + sx * 4.8, 7.0, 9.9, _seed(c, "uw", sx), CO_TRIM, "tri")
        B.column(c, cx + sx * 2.4, 6.2, 11.3, 0.6, CO_TRIM, capital=0.5, base_h=0.3)
    B.cornice(c, 11.3, CO_TRIM, h=0.9)
    c.rect(0, 12.2, w, h, color=CO_WALL, height=0.0)
    c.rect(1.0, 12.4, w - 1.0, h - 0.4, mul=0.9, height=-0.04)
    B.string(c, h - 0.4, CO_TRIM, h=0.35)
    B.soot(c, 0, w, 11.3, _seed(c, "soot"), 0.07)


@band(period=2)
def pe_front(c, b, var):
    """Palacio Pereira's fronts, two 5 m bays, 13 m: a grey plinth, Ionic pilasters, round-arched ground windows,
    upper windows under triangular (bay 0) or segmental (bay 1) pediments, the cornice and a parapet."""
    w, h = c.w_m, c.h_m
    B.base(c, PE_WALL, _seed(c, "wall"), grime=0.15)
    B.plinth(c, 1.0, PLINTH, _seed(c, "plinth"))
    bw = w / 2
    for k in range(2):
        _palace_bay(c, k * bw, bw, _seed(c, "bay", k), PE_WALL, PE_TRIM, "tri" if k == 0 else "seg")
    for k in range(3):
        B.column(c, k * bw, 1.0, 5.6, 0.55, PE_TRIM, capital=0.45)
        B.column(c, k * bw, 6.2, 11.0, 0.5, PE_TRIM, capital=0.45, base_h=0.3)
    B.string(c, 5.6, PE_TRIM, h=0.5)
    zc = B.cornice(c, 11.0, PE_TRIM, h=0.9)
    c.rect(0, zc, w, h, color=PE_WALL, height=0.0)
    B.string(c, h - 0.35, PE_TRIM, h=0.3)
    B.soot(c, 0, w, 11.0, _seed(c, "soot"), 0.07)
    B.U.patches(c, 0.0, w, 2.5, PE_WALL_LOW, _seed(c, "patch"), n=3, zmin=1.1)
    B.U.tags(c, 0.0, w, 2.3, _seed(c, "tags"), n=3, zmin=1.1)


@band
def pe_portal(c, b, var):
    """Pereira's main door bay on Huérfanos, 8 m wide, 13 m: the carved door between paired columns, the balcony
    they carry, a French window, pilasters; the pediment above is geometry."""
    w, h = c.w_m, c.h_m
    B.base(c, PE_WALL, _seed(c, "wall"), grime=0.15)
    B.plinth(c, 1.0, PLINTH, _seed(c, "plinth"))
    cx = w / 2
    B.arch_window(c, cx - 1.2, cx + 1.2, 0.6, 4.2, _seed(c, "door"), PE_TRIM, fill="door", t=0.3)
    for sx in (-1, 1):
        for k in (0, 1):
            B.column(c, cx + sx * (2.0 + k * 0.75), 1.0, 5.3, 0.55, PE_TRIM, capital=0.5)
    c.rect(cx - 3.2, 5.3, cx + 3.2, 6.1, color=PE_TRIM, height=0.45)
    P.shade_band(c, cx - 3.2, cx + 3.2, 5.3, 0.8, 0.4)
    B.U.balustrade(c, cx - 3.2, cx + 3.2, 6.1, 7.0, PE_TRIM, pitch=0.28)
    x0, x1 = cx - 0.9, cx + 0.9
    P.surround(c, x0, 7.0, x1, 10.3, t=0.25)
    P.window(c, x0, 7.0, x1, 10.3, _seed(c, "fw"), depth=0.25, frame_col=WOOD, nx=2, nz=3, interior="curtain",
             sill=False)
    B.paint(c, x0 - 0.4, 6.9, x1 + 0.4, 10.7, PE_TRIM)
    for sx in (-1, 1):
        B.column(c, cx + sx * 2.4, 6.2, 11.0, 0.55, PE_TRIM, capital=0.45, base_h=0.3)
    B.cornice(c, 11.0, PE_TRIM, h=0.9)
    c.rect(0, 11.9, w, h, color=PE_WALL, height=0.0)
    B.soot(c, 0, w, 11.0, _seed(c, "soot"), 0.07)
