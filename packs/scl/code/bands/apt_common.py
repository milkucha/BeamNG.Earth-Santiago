"""Parts shared by the apartment and tower bands (apartments.py, apt_*.py): no bands of its own.

A family's upper variants call one floor function with a different `style` (the odds of the incidental things:
a glazed-in balcony, an AC unit, a blind down), so they share their layout exactly and differ only in detail.
References and what they show: out/tex_apt/observations.md (Mapillary ids)."""
import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, bays
from urbiq.textures.canvas import Canvas, F

BRICK = (0.60, 0.33, 0.24)              # Santiago's machine-made red brick (ladrillo princesa / fiscal)
BRICK_MORTAR = (0.66, 0.63, 0.58)
CONCRETE_GREY = (0.66, 0.65, 0.62)      # weathered exposed concrete, before the tint
TERRACOTTA_PAINT = (0.74, 0.42, 0.30)
CHARCOAL_PAINT = (0.36, 0.36, 0.37)
GRILLE = (0.16, 0.16, 0.17)             # painted window bars (rejas)


def rain(c: Canvas, x0, x1, ztop, length, strength, seed):
    """Long vertical rain / dirt streaks below an edge (concrete and render weather like this)."""
    def m(X, Z):
        t = np.clip((ztop - Z) / length, 0, 1)
        n = noise.at(X, Z, 0.05, 3.0, seed, c.w_m)
        g = np.clip(n * 2.4 - 1.25, 0, 1)
        return 1 - F(strength) * g * (1 - t) ** 1.2
    c.rect(x0, ztop - length, x1, ztop, mul=m)


def grime(c: Canvas, x0, z0, x1, z1, amount, seed, size=0.6):
    """Patchy dirt / patched paint over a zone (the lower 2 m of a ground floor)."""
    def m(X, Z):
        n = noise.fbm_at(X, Z, size, size, seed, 3, c.w_m)
        return 1 - F(amount) * np.clip(n * 1.5 + 0.3, 0, 1)
    c.rect(x0, z0, x1, z1, mul=m)


def bars_grille(c: Canvas, x0, z0, x1, z1, pitch=0.11, color=GRILLE, height=0.08, rails=2):
    """Plain vertical-bar security grille (the reja of every ground-floor and social-housing window)."""
    P.frame(c, x0, z0, x1, z1, 0.025, color, height)
    n = max(2, int(round((x1 - x0) / pitch)))
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        c.rect(x - 0.008, z0, x + 0.008, z1, color=color, height=height, rough=0.5)
    for j in range(1, rails + 1):
        z = z0 + (z1 - z0) * j / (rails + 1)
        c.rect(x0, z - 0.012, x1, z + 0.012, color=color, height=height, rough=0.5)


def slab_edge(c: Canvas, z0, th, x0=None, x1=None, shade=(0.55, 0.95)):
    """A floor slab's edge seen face on: a band th high, lit on top, a drip line under it."""
    P.moulding(c, z0, [(0.03, 0.30, 0.35, 0.50, 0.75), (th - 0.03, 0.35, 0.35, shade[1] - 0.02, shade[1])],
               x0, x1)


# --- the 1970s ribbon-and-parapet floor (midrise_balcony and its variants) ------------------------------------------
RIBBON_STYLES = {
    #        glazed-in  plants  handrail  AC     blinds   store room
    "a": dict(closed=0.38, plants=0.45, rail=0.55, ac=0.18, blind=0.0, store=0.0),
    "b": dict(closed=0.62, plants=0.25, rail=0.40, ac=0.45, blind=0.5, store=0.0),
    "c": dict(closed=0.25, plants=0.65, rail=0.75, ac=0.25, blind=0.2, store=0.3),
}


def ribbon_floor(c: Canvas, b, var, style: str = "a"):
    """1970-90 Providencia apartment floor: a solid balcony front (slab edge + parapet ~1.1 m, weathered, streaked
    under its joints) over a ribbon of aluminium sliding glazing deep in shade; flats divided by thin walls; balconies
    glazed in by their owners, AC units on the parapets, handrails, plants, blinds."""
    st = RIBBON_STYLES[style]
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.05)
    w_all = c.w_m
    zp, zs = 1.08, 2.42
    c.rect(0, zp, w_all, c.h_m, mul=0.80, height=-1.0)
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "mb", k)
        frame_col = P.pick((P.ALU, P.ALU, P.ALU_BRONZE, (0.88, 0.88, 0.86)), c.seed, var(k, "fc"))
        enclosed = var(k, "closed") < st["closed"]
        gx0, gx1 = x + 0.14, x + w - 0.14
        inter = "blind_half" if var(k, "bl") < st["blind"] else "auto"
        P.slider(c, gx0, zp - 0.1, gx0 + (gx1 - gx0) * 0.58, zs - 0.08, s, frame_col, panes=3, depth=1.1,
                 sill=False, interior=inter)
        P.slider(c, gx0 + (gx1 - gx0) * 0.62, zp - 0.1, gx1, zs - 0.08, s + 1, frame_col, panes=2, depth=1.1,
                 sill=False, interior="blind" if var(k, "bl2") < st["blind"] else "auto")
        if enclosed:
            P.glass(c, x + 0.1, zp, x + w - 0.1, zs, s + 5, depth=0.40, refl=1.25, interior=P.pick(
                ("blind_half", "curtain", "net", "dark", "blind"), c.seed, var(k, "ei")))
            P.frame(c, x + 0.1, zp, x + w - 0.1, zs, 0.05, frame_col, 0.42, rough=0.4)
            P.bars(c, x + 0.1, zp, x + w - 0.1, zs, 3, 0, 0.045, frame_col, 0.42)
            c.rect(x + 0.1, zp + 0.95, x + w - 0.1, zp + 1.0, color=frame_col, height=0.42)
        elif var(k, "store") < st["store"]:      # the balcony as a store room: boxes, a bicycle, a drying rack
            for j in range(3):
                bx = x + 0.4 + j * 0.9 + 0.3 * var(k, "sx", j)
                bh = 0.25 + 0.35 * var(k, "sh", j)
                c.rect(bx, zp, bx + 0.5 + 0.3 * var(k, "sw", j), zp + bh,
                       color=P.pick(((0.55, 0.45, 0.32), (0.30, 0.42, 0.62), (0.75, 0.74, 0.70)), c.seed,
                                    var(k, "sc", j)), height=0.25)
            P.clothes(c, x + 0.3, x + w - 0.5, zp + 1.0, int(var(k, "cl") * 1e6), n=5)
        elif var(k, "plants") < st["plants"]:
            px = x + 0.3 + 2.4 * var(k, "px")
            P.foliage(c, px, zp - 0.05, px + 0.5 + 0.6 * var(k, "pw"), zp + 0.4 + 0.5 * var(k, "ph"),
                      int(var(k, "fs") * 1e6), 0.8, height=0.3)
    P.shade_band(c, 0, w_all, zs, 0.75, 0.50)
    c.rect(0, zs, w_all, c.h_m, mul=0.70, height=-0.2)
    P.moulding(c, zs + 0.02, [(0.03, 0.40, 0.45, 0.55, 0.75), (c.h_m - zs - 0.05, 0.45, 0.45, 0.93, 0.95)])
    P.moulding(c, 0.0, [(0.03, 0.40, 0.45, 0.60, 0.80), (0.22, 0.45, 0.45, 0.96, 0.96)])
    c.rect(0, 0.25, w_all, 0.27, mul=0.8, height=0.44)
    P.flat(c, 0, 0.27, w_all, zp, P.WALL, _seed(c, "par"), var=0.035, height=0.45, rough=0.85)
    c.rect(0, zp - 0.05, w_all, zp, mul=1.07, height=0.46)
    rain(c, 0, w_all, zp - 0.05, 0.8, 0.16 + (0.06 if style == "b" else 0.0), _seed(c, "pst"))
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "mbx", k)
        c.rect(x - 0.16, zp, x + 0.16, zs, color=P.scale(P.WALL, 0.92), height=0.35)
        c.rect(x + 0.12, zp, x + 0.16, zs, mul=0.72)
        P.streaks(c, x - 0.25, x + 0.25, zp - 0.05, 0.85, 0.22, s)
        if not var(k, "closed") < st["closed"] and var(k, "rail") < st["rail"]:
            P.railing(c, x + 0.12, x + w - 0.12, zp, zp + 0.14, 1.0, 0.02, 0.03, color=P.STEEL_DARK,
                      height=0.47)
        if var(k, "ac") < st["ac"]:
            P.ac_unit(c, x + 0.4 + 2.4 * var(k, "acx"), 0.42, s, w=0.70, h=0.50)
    c.rect(0, 0.0, w_all, 0.02, mul=0.7)


# --- the post-2000 glass-balustrade floor (midrise_glassbal and its variants) ---------------------------------------
GLASSBAL_STYLES = {
    "a": dict(clothes=0.0, ac=0.0, plants=0.0, frost=0.0, bike=0.0),
    "b": dict(clothes=0.35, ac=0.35, plants=0.15, frost=0.0, bike=0.25),
    "c": dict(clothes=0.10, ac=0.15, plants=0.55, frost=0.30, bike=0.0),
}


def glassbal_floor(c: Canvas, b, var, style: str = "a"):
    """Post-2000 tower floor (Las Condes, Santa Isabel): floor-to-ceiling glazing behind a balcony with a glass
    balustrade and a thin steel handrail, white slab edges, rendered party walls between the flats; behind the glass
    what people keep on their balconies."""
    st = GLASSBAL_STYLES[style]
    P.plaster(c, _seed(c, "wall"), mottle=0.015, streak=0.02)
    w_all = c.w_m
    for k, x, w in bays(c, b.bays):
        gx0, gx1 = x + 0.3, x + w - 0.3
        for i in range(3):
            px0 = gx0 + i * (gx1 - gx0) / 3
            px1 = px0 + (gx1 - gx0) / 3
            s = _seed(c, "gb", k, i)
            P.glass(c, px0, 0.28, px1, 2.45, s, depth=-1.1, refl=1.35, interior=P.pick(
                ("net", "curtain", "blind", "dark", "curtain2", "blind_half"), c.seed, var(k, "in", i)))
            c.rect(px0 - 0.03, 0.28, px0 + 0.03, 2.45, color=P.STEEL_DARK, height=-1.05)
        c.rect(gx0, 1.0, gx1, 1.04, color=P.STEEL_DARK, height=-1.05)
        c.rect(gx1 - 0.03, 0.28, gx1, 2.45, color=P.STEEL_DARK, height=-1.05)
        s = _seed(c, "gbx", k)
        if var(k, "bike") < st["bike"]:          # a bicycle leant on the glass
            bx = x + 0.6 + 1.5 * var(k, "bx")
            for wx in (bx, bx + 1.05):
                c.shape(lambda X, Z, wx=wx: np.abs(np.hypot(X - wx, Z - 0.62) - 0.31) - 0.015, wx - 0.35, 0.28,
                        wx + 0.35, 0.96, color=(0.12, 0.12, 0.12), height=-0.6)
            c.rect(bx, 0.9, bx + 1.05, 0.94, color=P.pick(P.CLOTHES, c.seed, var(k, "bc")), height=-0.6)
        if var(k, "clothes") < st["clothes"]:    # a drying rack behind the balustrade
            P.clothes(c, x + 0.5, x + w - 0.6, 1.25, int(var(k, "cl") * 1e6), n=6)
        if var(k, "plants") < st["plants"]:
            px = x + 0.4 + 2.2 * var(k, "px")
            P.foliage(c, px, 0.28, px + 0.6 + 0.5 * var(k, "pw"), 0.9 + 0.6 * var(k, "ph"), int(var(k, "pf") * 1e6),
                      0.8, height=-0.5)
    c.rect(0, 2.39, w_all, 2.45, color=P.STEEL_DARK, height=-1.05)
    P.shade_band(c, 0, w_all, 2.45, 0.8, 0.35)
    for k, x, w in bays(c, b.bays):
        c.rect(x - 0.3, 0.28, x + 0.3, 2.45, color=P.scale(P.WALL, 0.97), height=-0.4)
        c.rect(x + 0.26, 0.28, x + 0.3, 2.45, mul=0.75)
        P.shade_band(c, x - 0.3, x + 0.3, 2.45, 0.6, 0.25)
    c.rect(0, 2.45, w_all, c.h_m, color=P.scale(P.WALL, 1.0), height=0.5)
    c.rect(0, 2.45, w_all, 2.48, mul=0.7)
    P.moulding(c, 0.0, [(0.03, 0.45, 0.5, 0.7, 0.85), (0.25, 0.5, 0.5, 1.0, 1.0)])
    c.rect(0, 0.28, w_all, 1.1, color=(0.66, 0.78, 0.76), opacity=0.30, height=0.4, rough=0.08)
    c.rect(0, 0.28, w_all, 1.1, mul=lambda X, Z: 1 + 0.12 * np.exp(-((X % 1.33) - 0.4 - 0.3 * (Z - 0.2)) ** 2
                                                                    / 0.02))
    for k, x, w in bays(c, b.bays):
        if var(k, "frost") < st["frost"]:        # the balustrade covered with frosted film for privacy
            c.rect(x + 0.05, 0.3, x + w - 0.05, 1.08, color=(0.80, 0.82, 0.82), opacity=0.55, rough=0.3)
        for i in range(4):
            px = x + w * i / 4
            c.rect(px - 0.012, 0.28, px + 0.012, 1.1, color=(0.62, 0.66, 0.66), height=0.42, opacity=0.6,
                   rough=0.1)
            for cz in (0.34, 0.97):
                c.rect(px - 0.05, cz, px + 0.05, cz + 0.06, color=(0.75, 0.76, 0.77), height=0.45)
        if var(k, "ac") < st["ac"]:              # a condenser on the balcony floor
            P.ac_unit(c, x + 0.5 + 2.0 * var(k, "ax"), 0.30, _seed(c, "gac", k), w=0.7, h=0.5)
    c.rect(0, 1.1, w_all, 1.15, color=(0.78, 0.79, 0.80), height=0.5, rough=0.3)
    c.rect(0, 1.1, w_all, 1.11, mul=0.6)
