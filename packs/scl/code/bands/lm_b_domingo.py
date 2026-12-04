"""Iglesia de Santo Domingo (Santo Domingo / 21 de Mayo, 1747-1808): its own bands (sheet bne_urbiq_scl_lm_b_d), in their
real colours.

From the references (MAIN data/landmark_refs/11_santo_domingo: Commons photos, Wikipedia, look only): bare ashlar
of the Cerro Blanco stone, warm tan-grey; the front in two orders of coupled pilasters, three round-arched timber
doors in moulded frames, niches with statues and oculi between, a central window over the main door, a heavy
cornice; the two towers of stuccoed brick over the front's ends: a bell stage with an arched opening between
pilasters, a cupola (geometry); the flanks of the same stone with small high windows."""
from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands._base import _seed, band

STONE = (0.70, 0.57, 0.41)
STONE_LT = (0.78, 0.66, 0.50)
STUCCO = (0.86, 0.77, 0.60)
DOOR = (0.36, 0.20, 0.12)


def _ashlar(c, seed, color=STONE):
    B.base(c, color, seed, grime=0.2, mottle=0.07, streak=0.10)
    B.U.ashlar(c, 0, 0, c.w_m, c.h_m, color, seed + 1, bw=0.9, bh=0.45, tone=0.07)


def _door(c, cx, half, zs, seed):
    t = 0.45
    so = B.U.arch_sdf(cx - half - t, cx + half + t, 0.0, zs)
    c.shape(so, cx - half - t, 0, cx + half + t, zs + half + t, color=STONE_LT, height=0.12, rough=0.8)
    B.opening(c, B.U.arch_sdf(cx - half, cx + half, 0.0, zs), cx - half, 0, cx + half, zs + half, seed, "door", 0.5,
              color=DOOR)
    P.keystone(c, cx, zs + half + t, w=0.5, h=0.7)
    B.paint(c, cx - 0.4, zs + half - 0.3, cx + 0.4, zs + half + t + 0.1, STONE_LT)


@band
def sd_front(c, b, var):
    """The front, 34 m wide and 15 m to the top of its cornice: three arched doors, two orders of coupled
    pilasters, niches with statues, oculi, a central window, entablatures."""
    w, h = c.w_m, c.h_m
    _ashlar(c, _seed(c, "wall"))
    cx = w / 2
    _door(c, cx, 1.7, 4.6, _seed(c, "d0"))
    for sx in (-1, 1):
        _door(c, cx + sx * 9.0, 1.3, 3.8, _seed(c, "d", sx))
    xs = [cx + sx * k for sx in (-1, 1) for k in (3.0, 3.8, 6.4, 11.6, 12.4, 16.2)]
    for x in xs:
        B.column(c, x, 0.4, 7.2, 0.6, STONE_LT, capital=0.5, base_h=0.4)
    B.cornice(c, 7.2, STONE_LT, h=0.9)
    for x in xs:
        if abs(x - cx) < 15.5:
            B.column(c, x, 8.1, 13.6, 0.5, STONE_LT, capital=0.45, base_h=0.3)
    for sx in (-1, 1):
        B.niche(c, cx + sx * 5.1 - 0.5, cx + sx * 5.1 + 0.5, 2.0, 4.6, (0.84, 0.80, 0.72))
        B.niche(c, cx + sx * 5.1 - 0.45, cx + sx * 5.1 + 0.45, 9.4, 11.6, (0.84, 0.80, 0.72))
        B.oculus(c, cx + sx * 9.0, 10.8, 0.5, _seed(c, "oc", sx), STONE_LT)
        B.niche(c, cx + sx * 14.3 - 0.45, cx + sx * 14.3 + 0.45, 2.4, 4.6, (0.84, 0.80, 0.72))
    x0, x1 = cx - 0.9, cx + 0.9
    P.surround(c, x0, 9.2, x1, 12.0, t=0.25)
    B.paint(c, x0 - 0.35, 9.1, x1 + 0.35, 12.4, STONE_LT)
    P.window(c, x0, 9.2, x1, 12.0, _seed(c, "win"), depth=0.4, frame_col=DOOR, nx=2, nz=2, interior="dark",
             sill=False)
    B.cornice(c, h - 1.4, STONE_LT, h=1.3)
    B.soot(c, 0, w, h - 1.4, _seed(c, "soot"), 0.14, 4.0)
    B.soot(c, 0, w, 7.2, _seed(c, "soot2"), 0.10, 2.0)


@band(period=2)
def sd_side(c, b, var):
    """The flanks, two 5 m bays, 14 m: bare ashlar, a pilaster strip per bay line, a small high window with a
    moulded frame (bay 1 a side door below), the cornice."""
    w, h = c.w_m, c.h_m
    _ashlar(c, _seed(c, "wall"))
    bw = w / 2
    for k in range(3):
        c.rect(k * bw - 0.5, 0, k * bw + 0.5, h - 1.1, color=STONE_LT, height=0.12, rough=0.8)
    for k in range(2):
        cx = bw * (k + 0.5)
        B.arch_window(c, cx - 0.6, cx + 0.6, 9.0, 10.8, _seed(c, "w", k), STONE_LT, t=0.25, key=False)
    _door(c, bw * 1.5, 1.1, 3.2, _seed(c, "door"))
    B.cornice(c, h - 1.1, STONE_LT, h=1.0, dent=False)
    B.soot(c, 0, w, h - 1.1, _seed(c, "soot"), 0.14, 4.0)
    B.U.tags(c, 0.0, w, 2.3, _seed(c, "tags"), n=4, zmin=0.3)


@band
def sd_tower(c, b, var):
    """A tower's bell stage, 7 m wide and 8 m: stuccoed brick, corner pilasters, an arched opening with its bell
    in the dark, a cornice."""
    w, h = c.w_m, c.h_m
    B.base(c, STUCCO, _seed(c, "wall"), grime=0.0, mottle=0.06, streak=0.12)
    for x in (0.0,):                  # (corner pilasters: they wrap)
        B.column(c, x, 0.6, h - 1.0, 1.1, P.scale(STUCCO, 1.05), capital=0.5)
    B.arch_window(c, w / 2 - 1.1, w / 2 + 1.1, 1.4, 4.6, _seed(c, "op"), P.scale(STUCCO, 1.05), fill="dark", t=0.3)
    P.moulding(c, 0.0, [(0.3, 0.1, 0.1, 0.9, 0.95), (0.3, 0.1, 0.16, 0.8, 1.0)])
    B.paint(c, 0, 0, w, 0.6, STUCCO)
    B.cornice(c, h - 1.0, P.scale(STUCCO, 1.05), h=0.9)
    B.soot(c, 0, w, h - 1.0, _seed(c, "soot"), 0.10, 3.0)
