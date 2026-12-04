"""Parish churches (bne_urbiq_scl_church): four looks, each a front wall (a portal bay and a blind bay alternating) and
a nave wall (buttress or fin on every bay line, windows high up). One band is the whole wall, ground to eave: 9.5 m
high, 4 bays of 5 m.

What the references and the known types give: a colonial / neoclassical church is a plain rendered box, pilasters
and a pediment over a panelled door, small barred windows high up; the late-19th-c. neo-Gothic and neo-Romanesque
church (stucco, or red brick with stone dressings) has stepped buttresses, a pointed or round portal with
archivolts, a rose window over it and tall stained lancets in the nave; the mid-20th-c. church is board-marked
concrete with deep fins, a canopy over glazed doors and tall slit windows of coloured glass.

Relief is placed per bay (the layout repeats every 2 bays on a front, every bay on a nave wall); only colour and
the choice of an incidental detail use var(k, ...)."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import old_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F, sd_arch, sd_box, sd_circle, sd_poly, sd_segment

H = 9.5
EAVE = 8.65                 # the cornice starts here
PLINTH = 0.85
STONE = (0.80, 0.76, 0.68)  # dressings on brick
BRICK = (0.60, 0.31, 0.22)
CONC = (0.82, 0.81, 0.79)   # concrete is drawn near-white: the building's tint is its colour
GLASS_COLS = ((0.10, 0.18, 0.45), (0.55, 0.10, 0.12), (0.80, 0.55, 0.12), (0.12, 0.38, 0.28), (0.35, 0.16, 0.42),
              (0.20, 0.35, 0.60))
LEAD = (0.05, 0.05, 0.06)


# --- shapes ---------------------------------------------------------------------------------------------------
def sd_point(X, Z, x0, x1, zs):
    """A pointed (equilateral) arch opening from the ground up to springing zs and over: x0..x1 wide."""
    w = x1 - x0
    ar = np.maximum(sd_circle(X, Z, x0, zs, w), sd_circle(X, Z, x1, zs, w))
    return np.where(Z >= zs, ar, np.abs(X - (x0 + x1) / 2) - w / 2)


def apex(x0, x1, zs):
    return zs + (x1 - x0) * 0.866


def stained(c: Canvas, sdf, box, seed, depth=-0.22, cell=(0.22, 0.34)):
    """Coloured glass in a lead grid, filling where sdf < 0; box is (x0, z0, x1, z1)."""
    nx = max(1, round(c.w_m / cell[0]))
    cols = np.asarray(GLASS_COLS, F)
    lead = np.asarray(LEAD, F)
    main = int(noise.h01(seed, "main") * len(cols))

    def f(X, Z):
        i = np.floor(X / cell[0]).astype(np.int64)
        j = np.floor((Z - box[1]) / cell[1]).astype(np.int64)
        r = noise.hash01(i % nx, j, seed)
        pick = np.where(r < 0.62, main, (r * 997).astype(np.int64) % len(cols))
        col = cols[pick] * (0.50 + 0.38 * noise.hash01(i % nx, j, seed + 3))[..., None]
        fx = (X / cell[0]) % 1.0
        fz = ((Z - box[1]) / cell[1]) % 1.0
        e = np.minimum(np.minimum(fx, 1 - fx) * cell[0], np.minimum(fz, 1 - fz) * cell[1])
        return np.where((e < 0.022)[..., None], lead, col)
    c.shape(sdf, *box, color=f, height=depth, rough=0.12)


def rim(c: Canvas, sdf, box, t, color, proj, inside=0.7):
    """A raised moulded surround t wide round the shape sdf (drawn before the opening)."""
    x0, z0, x1, z1 = box
    c.shape(lambda X, Z: sdf(X, Z) - t, x0 - t, z0, x1 + t, z1 + t, color=color, height=proj, rough=0.85)
    c.shape(lambda X, Z: np.abs(sdf(X, Z) - t) - 0.012, x0 - t, z0, x1 + t, z1 + t, mul=1.08)
    c.shape(lambda X, Z: sdf(X, Z) - 0.01, *box, mul=inside, height=-0.18)


# --- walls ----------------------------------------------------------------------------------------------------
def wall(c: Canvas, kind: str, tint_dirt=1.0, wear=1.0):
    """The wall surface of a look ("render", "adobe", "brick", "concrete"), plinth, eave cornice and weathering."""
    s = _seed(c, "wall")
    if kind == "brick":
        P.plaster(c, s, base=(0.5, 0.5, 0.5), relief=0.0)
        P.brickwork(c, 0, PLINTH, c.w_m, EAVE + 0.1, _seed(c, "brick"), color=BRICK, height=0.0)
        P.stone_panels(c, 0, 0, c.w_m, PLINTH, STONE, _seed(c, "plinth"), pw=0.9, ph=0.42, polished=False,
                       height=0.05, speck=0.1)
        c.rect(0, PLINTH, c.w_m, PLINTH + 0.1, color=STONE, height=0.07)
    elif kind == "concrete":
        P.concrete(c, 0, 0, c.w_m, EAVE + 0.1, s, color=CONC, board=0.15, ties=(0.6, 0.5))
        c.rect(0, 0, c.w_m, 0.4, mul=0.8)
    else:
        P.plaster(c, s, mottle=0.06 if kind == "adobe" else 0.04, streak=0.06, grime_bottom=0.12, relief=0.0025)
        zk = 0.62 if kind == "adobe" else 0.74
        P.flat(c, 0, 0, c.w_m, PLINTH, P.scale(P.WALL, zk), _seed(c, "zoc"), var=0.07, height=0.03, rough=0.85)
        c.rect(0, PLINTH, c.w_m, PLINTH + 0.04, mul=1.06, height=0.035)
    c.rect(0, 0, c.w_m, 0.25, mul=lambda X, Z: 0.80 + 0.20 * np.clip(Z / 0.25, 0, 1))      # splash
    if kind == "concrete":
        c.rect(0, EAVE, c.w_m, H, color=P.scale(CONC, 0.9), height=0.12)                   # the roof slab's edge
        c.rect(0, EAVE - 0.04, c.w_m, EAVE, mul=0.6, height=-0.04)
    elif kind == "brick":
        P.moulding(c, EAVE, [(0.10, 0.0, 0.06, 0.8, 0.95), (0.12, 0.06, 0.12, 0.95, 1.0), (0.12, 0.12, 0.16, 1.0, 1.0),
                             (0.10, 0.16, 0.16, 0.95, 0.95)], base=STONE)
        c.rect(0, EAVE + 0.44, c.w_m, H, color=P.scale(STONE, 0.95), height=0.14)
    else:
        P.moulding(c, EAVE, [(0.05, 0.0, 0.03, 0.7, 0.9), (0.08, 0.03, 0.10, 0.75, 1.0), (0.10, 0.10, 0.12, 0.98, 0.98),
                             (0.05, 0.12, 0.14, 1.05, 1.0), (0.04, 0.14, 0.14, 0.9, 0.9)])
        c.rect(0, EAVE + 0.32, c.w_m, H, color=P.scale(P.WALL, 0.97), height=0.14)
    P.shade_band(c, 0, c.w_m, EAVE, 0.55, 0.40)
    if wear and kind != "concrete":
        for k, x, w in bays(c, 4):
            K.patches(c, x + 0.2, x + w - 0.2, 0.9, 3.0, _seed(c, "patch", k), n=2)
        if kind in ("adobe", "render"):
            K.peeling(c, 0, 0.4, c.w_m, 2.6, _seed(c, "peel"), amount=0.12 * wear, size=0.5)


def weather(c: Canvas, kind: str, amount=1.0):
    """Over everything: soot from the ground up, rain streaks from the cornice and the sills."""
    K.dirt(c, 0, 0, c.w_m, 3.0, 0.16 * amount, _seed(c, "dirt"), size=0.6, fade_up=3.0)
    P.streaks(c, 0, c.w_m, EAVE, 1.6, 0.10 * amount, _seed(c, "streak"))
    if kind != "concrete":
        K.dirt(c, 0, EAVE - 1.5, c.w_m, H, 0.10 * amount, _seed(c, "dirt2"), size=0.8, fade_down=1.5)


def stone_col(kind: str):
    return STONE if kind == "brick" else (CONC if kind == "concrete" else P.scale(P.WALL, 0.99))


def buttress(c: Canvas, x, kind, tiers=((4.4, 0.90), (7.6, 0.72), (8.55, 0.56)), proj=0.20, slope=True):
    """A buttress centred on x, stepping in at each tier's top (z top, width); sloped caps (weatherings)."""
    col = stone_col(kind)
    z = 0.0
    for i, (zt, w) in enumerate(tiers):
        p = proj * (1 - 0.18 * i)
        if kind == "brick":
            P.brickwork(c, x - w / 2, z, x + w / 2, zt, _seed(c, "bb", i), color=P.scale(BRICK, 0.92), height=p)
        else:
            c.rect(x - w / 2, z, x + w / 2, zt, color=col, height=p, rough=0.85)
        c.rect(x - w / 2, z, x - w / 2 + 0.03, zt, mul=1.08)
        c.rect(x + w / 2 - 0.05, z, x + w / 2, zt, mul=0.80)
        if slope and i < len(tiers) - 1:             # the weathering: a sloped cap where the tier steps in
            w2 = tiers[i + 1][1]
            pts = [(x - w / 2, zt), (x + w / 2, zt), (x + w2 / 2, zt + 0.22), (x - w2 / 2, zt + 0.22)]
            c.shape(lambda X, Z, pts=pts: sd_poly(X, Z, pts), x - w / 2, zt, x + w / 2, zt + 0.22,
                    color=P.scale(STONE if kind != "concrete" else CONC, 0.96), height=p + 0.03)
            c.rect(x - w / 2, zt, x + w / 2, zt + 0.03, mul=1.15)
            z = zt
        else:
            z = zt
    zt = tiers[-1][0]
    c.rect(x - tiers[-1][1] / 2 - 0.04, zt - 0.02, x + tiers[-1][1] / 2 + 0.04, zt + 0.10, color=P.scale(col, 1.04),
           height=proj * 0.7)
    P.shade_band(c, x - 0.6, x + 0.6, zt - 0.1, 1.0, 0.18)


def grille_win(c: Canvas, cx, z0, z1, w, var, k, arched, seed):
    """A small high window behind an iron grille, with a reveal and a sill (colonial naves)."""
    x0, x1 = cx - w / 2, cx + w / 2
    sd = (lambda X, Z: sd_arch(X, Z, x0, x1, z0, z1 - w / 2)) if arched else None
    top = z1
    if arched:
        c.shape(lambda X, Z: sd(X, Z) - 0.13, x0 - 0.14, z0 - 0.1, x1 + 0.14, top + 0.14, color=P.scale(P.WALL, 1.0),
                height=0.03)
        c.shape(sd, x0, z0, x1, top, mul=0.8, height=-0.35)
        c.shape(lambda X, Z: sd(X, Z) + 0.06, x0, z0, x1, top, color=P.GLASS_IN, height=-0.38, rough=0.1)
    else:
        P.frame(c, x0 - 0.14, z0 - 0.06, x1 + 0.14, top + 0.14, 0.14, P.scale(P.WALL, 1.0), 0.03, sides="lrt")
        P.window(c, x0, z0, x1, top, seed, depth=0.35, frame_col=K.SASH_WHITE, nx=1, nz=2, interior="dark")
    P.grille(c, x0 - 0.04, z0 - 0.02, x1 + 0.04, top + 0.02, "plain" if var(k, "g") < 0.6 else "colonial", 0.11,
             0.02, height=0.07, seed=seed)
    P.sill_ledge(c, x0 - 0.12, x1 + 0.12, z0, proj=0.05, seed=seed, stain=0.14)


# --- colonial -------------------------------------------------------------------------------------------------
@band(period=2)
def church_col_front(c: Canvas, b, var):
    wall(c, "render")
    for k, x, w in bays(c, b.bays):
        P.pilaster(c, x, 0.0, EAVE, w=0.62, proj=0.08, capital=0.32, base_h=0.45)
    for k, x, w in bays(c, b.bays):
        cx, s = x + w / 2, _seed(c, "cf", k)
        if k % 2 == 0:                                        # the portal
            x0, x1, head = cx - 1.15, cx + 1.15, 3.9
            c.rect(x0 - 0.4, 0, x1 + 0.4, PLINTH + 0.05, color=P.scale(P.WALL, 0.95), height=0.02)
            P.frame(c, x0 - 0.2, 0, x1 + 0.2, head + 0.3, 0.2, P.scale(P.WALL, 1.0), 0.05, sides="lrt")
            P.panelled_door(c, x0, 0.14, x1, head, s, P.pick(K.WOODS, c.seed, var(k, "door")), leaves=2,
                            rows=(0.3, 0.45, 0.25), depth=0.35, stile=0.13)
            for st in range(2):
                c.rect(x0 - 0.35 + st * 0.1, st * 0.13, x1 + 0.35 - st * 0.1, (st + 1) * 0.13,
                       color=P.STONE_LIGHT, height=0.08 - st * 0.03)
            z = P.hood(c, x0 - 0.3, x1 + 0.3, head + 0.3, h=0.22, proj=0.14)
            P.pediment(c, x0 - 0.45, x1 + 0.45, z, 0.8, "tri", proj=0.14, th=0.1)
            if var(k, "choir") < 0.5:                         # an arched choir window over the pediment
                grille_win(c, cx, 6.2, 7.9, 1.2, var, k, True, s)
            else:                                             # a round oculus
                c.shape(lambda X, Z: sd_circle(X, Z, cx, 7.0, 0.62), cx - 0.8, 6.2, cx + 0.8, 7.8,
                        color=P.scale(P.WALL, 1.0), height=0.04)
                c.shape(lambda X, Z: sd_circle(X, Z, cx, 7.0, 0.5), cx - 0.8, 6.2, cx + 0.8, 7.8, color=P.GLASS_IN,
                        height=-0.3, rough=0.1)
                c.rect(cx - 0.015, 6.5, cx + 0.015, 7.5, color=P.IRON, height=-0.26)
                c.rect(cx - 0.5, 6.985, cx + 0.5, 7.015, color=P.IRON, height=-0.26)
        else:                                                 # the blind bay
            if var(k, "niche") < 0.5:                         # an arched niche for a saint
                x0, x1 = cx - 0.6, cx + 0.6
                sd = lambda X, Z: sd_arch(X, Z, x0, x1, 2.6, 4.5)  # noqa: E731
                rim(c, sd, (x0, 2.6, x1, 5.1), 0.12, P.scale(P.WALL, 1.0), 0.03)
                c.shape(lambda X, Z: sd_circle(X, Z, cx, 3.6, 0.17), cx - 0.2, 3.3, cx + 0.2, 3.9,
                        color=P.scale(P.WALL, 0.86), height=-0.1)
                c.shape(lambda X, Z: sd_box(X, Z, cx, 3.0, 0.2, 0.4), cx - 0.25, 2.5, cx + 0.25, 3.5,
                        color=P.scale(P.WALL, 0.88), height=-0.1)
                c.rect(x0 - 0.05, 2.5, x1 + 0.05, 2.62, color=P.STONE_LIGHT, height=0.05)
            else:
                grille_win(c, cx, 5.4, 7.3, 0.9, var, k, False, s)
        K.patches(c, x + 0.3, x + w - 0.3, 0.9, 3.0, _seed(c, "p2", k), n=2)
    weather(c, "render")


@band
def church_col_side(c: Canvas, b, var):
    wall(c, "adobe", wear=1.3)
    for k, x, w in bays(c, b.bays):
        buttress(c, x, "adobe", tiers=((6.1, 1.0), (7.5, 0.8)), proj=0.20)
    for k, x, w in bays(c, b.bays):
        cx, s = x + w / 2, _seed(c, "cs", k)
        if var(k, "win") < 0.8:
            grille_win(c, cx, 5.0, 6.9, 0.85, var, k, var(k, "arch") < 0.5, s)
            if var(k, "ac") > 0.9:
                P.ac_unit(c, cx + 1.3, 5.3, s, w=0.7, h=0.5)
        elif var(k, "door") < 0.5:                            # a side door to the sacristy
            x0, x1 = cx - 0.65, cx + 0.65
            P.frame(c, x0 - 0.15, 0, x1 + 0.15, 2.7, 0.15, P.scale(P.WALL, 1.0), 0.04, sides="lrt")
            P.panelled_door(c, x0, 0.14, x1, 2.6, s, P.pick(K.WOODS, c.seed, var(k, "dc")), depth=0.3, stile=0.1)
    K.cable(c, EAVE - 0.4, 0.1, _seed(c, "cable"))
    weather(c, "adobe")


# --- Gothic stucco and brick ----------------------------------------------------------------------------------
def rose(c: Canvas, cx, cz, r, kind, s):
    """A rose window: stone ring, twelve spokes, a stained centre and ring of petals."""
    col = stone_col(kind)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, cz, r + 0.2), cx - r - 0.3, cz - r - 0.3, cx + r + 0.3, cz + r + 0.3,
            color=col, height=0.05, rough=0.85)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, cz, r), cx - r, cz - r, cx + r, cz + r, mul=0.75, height=-0.2)
    stained(c, lambda X, Z: sd_circle(X, Z, cx, cz, r - 0.06), (cx - r, cz - r, cx + r, cz + r), s,
            cell=(0.2, 0.2), depth=-0.24)
    for i in range(12):
        a = np.pi * i / 6
        c.shape(lambda X, Z, a=a: sd_segment(X, Z, cx, cz, cx + np.cos(a) * r, cz + np.sin(a) * r, 0.035),
                cx - r, cz - r, cx + r, cz + r, color=col, height=-0.12, rough=0.8)
    c.shape(lambda X, Z: np.abs(sd_circle(X, Z, cx, cz, r * 0.55)) - 0.04, cx - r, cz - r, cx + r, cz + r, color=col,
            height=-0.12)
    c.shape(lambda X, Z: sd_circle(X, Z, cx, cz, r * 0.16), cx - r, cz - r, cx + r, cz + r, color=col, height=-0.1)


def lancet(c: Canvas, x0, x1, zs, z0, kind, s, round_head=False, glass=True, rim_t=0.16):
    """A tall window with a moulded stone surround: pointed, or round-headed (Romanesque); stained or blind."""
    if round_head:
        sd = lambda X, Z: sd_arch(X, Z, x0, x1, z0, zs)  # noqa: E731
        top = zs + (x1 - x0) / 2
    else:
        sd = lambda X, Z: np.maximum(sd_point(X, Z, x0, x1, zs), z0 - Z)  # noqa: E731
        top = apex(x0, x1, zs)
    box = (x0, z0, x1, top)
    rim(c, sd, box, rim_t, stone_col(kind), 0.04, 0.7 if glass else 0.9)
    if glass:
        stained(c, lambda X, Z: sd(X, Z) + 0.05, box, s)
        cx = (x0 + x1) / 2
        c.rect(cx - 0.02, z0, cx + 0.02, zs, color=stone_col(kind), height=-0.15)             # a mullion
        c.rect(x0 - 0.1, z0 - 0.07, x1 + 0.1, z0, color=P.scale(stone_col(kind), 1.0), height=0.08)   # the sill
    return top


def string_course(c: Canvas, z, kind):
    P.moulding(c, z, [(0.05, 0.0, 0.05, 0.75, 0.9), (0.10, 0.05, 0.05, 1.0, 1.0), (0.04, 0.05, 0.02, 1.05, 1.0)],
               base=stone_col(kind))


def corbels(c: Canvas, kind):
    """A corbel table (small arches) under the eave."""
    n = int(c.w_m / 0.5)
    for i in range(n):
        cx = (i + 0.5) * c.w_m / n
        c.shape(lambda X, Z, cx=cx: sd_box(X, Z, cx, EAVE - 0.14, 0.17, 0.14), cx - 0.2, EAVE - 0.3, cx + 0.2, EAVE,
                color=P.scale(stone_col(kind), 0.97), height=0.1)
    c.rect(0, EAVE - 0.35, c.w_m, EAVE - 0.28, mul=0.7)


def gothic_front(c: Canvas, b, var, kind):
    wall(c, kind)
    rnd = kind == "brick" and noise.h01(c.seed, "round") < 0.4          # a neo-Romanesque brick front
    for k, x, w in bays(c, b.bays):
        buttress(c, x, kind)
    for k, x, w in bays(c, b.bays):
        cx, s = x + w / 2, _seed(c, "gf", k)
        if k % 2 == 0:                                            # the portal and the rose over it
            x0, x1 = cx - 1.25, cx + 1.25
            zs = 3.1
            for i, (t, col) in enumerate(((0.55, 0.96), (0.38, 1.0), (0.22, 0.97))):         # archivolts
                sd = (lambda X, Z, t=t: sd_arch(X, Z, x0 - t, x1 + t, 0, zs)) if rnd else \
                    (lambda X, Z, t=t: sd_point(X, Z, x0 - t, x1 + t, zs))
                c.shape(sd, x0 - 0.7, 0, x1 + 0.7, 6.4, color=P.scale(stone_col(kind), col), height=0.02 + 0.03 * i,
                        rough=0.85)
                c.shape(lambda X, Z, sd=sd: np.abs(sd(X, Z)) - 0.012, x0 - 0.7, 0, x1 + 0.7, 6.4, mul=0.8)
            sdp = (lambda X, Z: sd_arch(X, Z, x0, x1, 0, zs)) if rnd else (lambda X, Z: sd_point(X, Z, x0, x1, zs))
            c.shape(sdp, x0, 0, x1, 6.4, mul=0.7, height=-0.40)
            door_top = 2.55 if not rnd else 2.7
            P.panelled_door(c, x0 + 0.08, 0.14, x1 - 0.08, door_top, s, P.pick(K.WOODS, c.seed, var(k, "door")),
                            leaves=2, rows=(0.3, 0.45, 0.25), depth=0.4, stile=0.13)
            stained(c, lambda X, Z: np.maximum(sdp(X, Z) + 0.08, door_top + 0.12 - Z), (x0, door_top, x1, 6.4), s,
                    depth=-0.42, cell=(0.2, 0.25))                                            # the tympanum
            for st in range(2):
                c.rect(x0 - 0.7 + st * 0.1, st * 0.13, x1 + 0.7 - st * 0.1, (st + 1) * 0.13, color=P.STONE_LIGHT,
                       height=0.1 - st * 0.03)
            rose(c, cx, 7.1, 1.0, kind, s)
        else:                                                     # a pair of lancets, or a blind arcade
            for dx in (-0.62, 0.62):
                blind = var(k, "blind", dx) < 0.25
                lancet(c, cx + dx - 0.38, cx + dx + 0.38, 5.7, 2.9, kind, s + int(dx * 10), round_head=rnd,
                       glass=not blind)
            c.rect(cx - 1.4, 2.65, cx + 1.4, 2.8, color=stone_col(kind), height=0.06)
    string_course(c, 2.45, kind)
    if kind == "brick":
        corbels(c, kind)
    weather(c, kind)


def gothic_side(c: Canvas, b, var, kind):
    wall(c, kind)
    rnd = kind == "brick" and noise.h01(c.seed, "round") < 0.4
    for k, x, w in bays(c, b.bays):
        buttress(c, x, kind)
    for k, x, w in bays(c, b.bays):
        cx, s = x + w / 2, _seed(c, "gs", k)
        if var(k, "side door") > 0.93:                            # a side door under the window line
            x0, x1 = cx - 0.7, cx + 0.7
            P.frame(c, x0 - 0.2, 0, x1 + 0.2, 2.5, 0.2, stone_col(kind), 0.04, sides="lrt")
            P.panelled_door(c, x0, 0.14, x1, 2.4, s, P.pick(K.WOODS, c.seed, var(k, "dc")), depth=0.3, stile=0.1)
        lancet(c, cx - 0.55, cx + 0.55, 5.9, 3.2, kind, s, round_head=rnd, glass=var(k, "dark") > 0.12)
        if var(k, "ac") > 0.92:
            P.ac_unit(c, cx + 1.5, 2.0, s, w=0.7, h=0.5)
    string_course(c, 2.75, kind)
    if kind == "brick":
        corbels(c, kind)
    weather(c, kind)


@band(period=2)
def church_neo_front(c: Canvas, b, var):
    gothic_front(c, b, var, "render")


@band
def church_neo_side(c: Canvas, b, var):
    gothic_side(c, b, var, "render")


@band(period=2)
def church_brick_front(c: Canvas, b, var):
    gothic_front(c, b, var, "brick")


@band
def church_brick_side(c: Canvas, b, var):
    gothic_side(c, b, var, "brick")


# --- mid-20th-century concrete --------------------------------------------------------------------------------
def fin(c: Canvas, x, w=0.5, proj=0.30):
    c.rect(x - w / 2, 0, x + w / 2, EAVE, color=P.scale(CONC, 0.97), height=proj, rough=0.9)
    c.rect(x - w / 2, 0, x - w / 2 + 0.04, EAVE, mul=1.08)
    c.rect(x + w / 2 - 0.08, 0, x + w / 2, EAVE, mul=0.75)


def slit(c: Canvas, cx, z0, z1, w, s, depth=-0.32):
    x0, x1 = cx - w / 2, cx + w / 2
    c.rect(x0 - 0.1, z0 - 0.1, x1 + 0.1, z1 + 0.1, mul=0.8, height=-0.04)
    c.rect(x0, z0, x1, z1, mul=0.7, height=depth + 0.1)
    stained(c, lambda X, Z: sd_box(X, Z, cx, (z0 + z1) / 2, w / 2 - 0.02, (z1 - z0) / 2 - 0.02), (x0, z0, x1, z1), s,
            depth=depth, cell=(w, 0.4))


@band(period=2)
def church_mod_front(c: Canvas, b, var):
    wall(c, "concrete")
    for k, x, w in bays(c, b.bays):
        fin(c, x, 0.4, 0.15)
    for k, x, w in bays(c, b.bays):
        cx, s = x + w / 2, _seed(c, "mf", k)
        if k % 2 == 0:                                            # canopy, glazed doors, a cross over
            x0, x1 = cx - 1.7, cx + 1.7
            c.rect(x0, 0, x1, 3.3, mul=0.7, height=-0.20)
            P.glass(c, x0 + 0.05, 0.12, x1 - 0.05, 3.2, s, depth=-0.26, interior="dark")
            P.frame(c, x0 + 0.05, 0.12, x1 - 0.05, 3.2, 0.06, P.ALU_BRONZE, -0.2)
            P.bars(c, x0 + 0.05, 0.12, x1 - 0.05, 3.2, 3, 1, 0.05, P.ALU_BRONZE, -0.2)
            c.rect(x0 - 0.4, 3.45, x1 + 0.4, 3.85, color=P.scale(CONC, 0.95), height=0.95)           # the canopy slab
            c.rect(x0 - 0.4, 3.45, x1 + 0.4, 3.52, mul=0.75)
            P.shade_band(c, x0 - 0.4, x1 + 0.4, 3.45, 0.9, 0.5)
            for st in range(2):
                c.rect(x0 - 0.4, st * 0.14, x1 + 0.4, (st + 1) * 0.14, color=P.STONE_LIGHT, height=0.1 - st * 0.04)
            if var(k, "cross") < 0.6:                              # a cross in relief
                c.rect(cx - 0.22, 4.7, cx + 0.22, 8.2, color=P.scale(CONC, 1.0), height=0.14)
                c.rect(cx - 1.0, 6.7, cx + 1.0, 7.18, color=P.scale(CONC, 1.0), height=0.14)
                c.rect(cx - 0.22, 4.7, cx - 0.17, 8.2, mul=1.1)
            else:                                                  # a cross cut in the wall, glazed
                stained(c, lambda X, Z: np.minimum(sd_box(X, Z, cx, 6.4, 0.22, 1.8), sd_box(X, Z, cx, 7.0, 1.0, 0.24)),
                        (cx - 1.0, 4.6, cx + 1.0, 8.2), s, depth=-0.3)
        else:                                                      # tall slit windows
            for dx in (-0.9, 0.0, 0.9):
                slit(c, cx + dx, 1.4, 8.1, 0.32, s + int(dx * 10))
    weather(c, "concrete", 0.8)


@band
def church_mod_side(c: Canvas, b, var):
    wall(c, "concrete")
    for k, x, w in bays(c, b.bays):
        fin(c, x, 0.55, 0.34)
    for k, x, w in bays(c, b.bays):
        cx, s = x + w / 2, _seed(c, "ms", k)
        for dx in (-0.85, 0.0, 0.85):
            slit(c, cx + dx, 2.5, 8.0, 0.30, s + int(dx * 10))
        if var(k, "door") > 0.94:
            c.rect(cx - 0.8, 0, cx + 0.8, 2.3, color=P.scale(P.WOOD_DARK, 1.0), height=-0.2)
    weather(c, "concrete", 0.9)
