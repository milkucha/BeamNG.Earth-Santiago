"""highrise_res floors (sheet bne_urbiq_scl_apt_b): the glass-balustrade tower's variants and the cheap flat-facade tower
of Estacion Central / Santa Isabel ("nano" flats: 1-2 room units behind small windows and balcony slots)."""

from urbiq.textures import prims as P
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.bands.apt_common import CHARCOAL_PAINT, glassbal_floor, rain
from urbiq.textures.canvas import Canvas


@band
def apt_glassbal_b(c: Canvas, b, var):
    glassbal_floor(c, b, var, "b")



NANO_STYLES = {
    "a": dict(clothes=0.25, ac=0.20, curtain=0.3, plants=0.15, closed=0.10),
    "b": dict(clothes=0.55, ac=0.45, curtain=0.6, plants=0.05, closed=0.10),
    "c": dict(clothes=0.15, ac=0.25, curtain=0.2, plants=0.45, closed=0.35),
}
ACCENT = CHARCOAL_PAINT                 # times the tint: a darker shade of the building's own colour


def nano_floor(c: Canvas, b, var, style):
    """2010s tower floor of 25-35 storeys (Estacion Central, Santa Isabel; hr ids 44, 49, 53, 61, 78): flat smooth
    render; in each 3 m bay a 1.3 m balcony slot recessed 0.9 m (sliding door, a bar rail, washing) and a
    1.1 x 1.1 m window; slim proud pilasters between the bays; in one bay of four the slot is framed by a painted
    band of a darker shade, running up the whole tower (the colour stripes of the photos)."""
    st = NANO_STYLES[style]
    P.plaster(c, _seed(c, "wall"), mottle=0.03, streak=0.05)
    fc = P.pick((P.ALU, (0.90, 0.90, 0.88), P.ALU), c.seed, "fc")
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "nn", k)
        bx0, bx1 = x + 0.30, x + 1.60            # the balcony slot
        if k % 4 == 1:                           # the painted band: the whole bay, up the whole tower
            P.flat(c, x + 0.12, 0.0, x + w - 0.12, c.h_m, ACCENT, _seed(c, "acc"), var=0.05, rough=0.85)
            P.streaks(c, x + 0.12, x + w - 0.12, c.h_m, 1.5, 0.10, _seed(c, "accs"))
        c.rect(bx0, 0.12, bx1, c.h_m, color=P.scale(P.WALL, 0.78), height=-0.9)          # the slot's back wall
        P.slider(c, bx0 + 0.08, 0.15, bx1 - 0.08, 2.20, s, fc, panes=2, depth=0.95, sill=False,
                 interior="curtain" if var(k, "cu") < st["curtain"] else "auto")
        P.shade_band(c, bx0, bx1, c.h_m, 0.55, 0.5)
        c.rect(bx1 - 0.08, 0.12, bx1, c.h_m, mul=0.6)
        if var(k, "closed") < st["closed"]:      # glazed in by the owner
            P.glass(c, bx0 + 0.03, 1.0, bx1 - 0.03, c.h_m - 0.08, s + 2, depth=-0.05, refl=1.2,
                    interior=P.pick(("net", "dark", "curtain"), c.seed, var(k, "gi")))
            P.frame(c, bx0 + 0.03, 1.0, bx1 - 0.03, c.h_m - 0.08, 0.04, fc, 0.0)
        elif var(k, "clothes") < st["clothes"]:
            P.clothes(c, bx0 + 0.05, bx1 - 0.05, 1.85, int(var(k, "cl") * 1e6))
        elif var(k, "plants") < st["plants"]:
            P.foliage(c, bx0 + 0.1, 0.12, bx1 - 0.2, 0.7 + 0.5 * var(k, "ph"), int(var(k, "pf") * 1e6), 0.8,
                      height=-0.3)
        # bar rail (galvanised, sometimes with a solid lower panel)
        P.railing(c, bx0, bx1, 0.12, 1.05, 0.10, 0.016, 0.04, color=(0.78, 0.79, 0.80), height=0.05)
        c.rect(bx0, 0.0, bx1, 0.14, color=P.scale(P.WALL, 0.96), height=0.04)            # the slab lip
        P.streaks(c, bx0, bx1, 0.0, 0.5, 0.18, s + 4)
        # the window
        wx0, wx1 = x + 1.80, x + 2.85
        P.slider(c, wx0, 1.05, wx1, 2.15, s + 1, fc, panes=2, depth=0.12, sill=True,
                 interior="curtain" if var(k, "cw") < st["curtain"] else "auto")
        if var(k, "ac") < st["ac"]:
            P.ac_unit(c, wx0 + 0.15, 0.35, s + 3, w=0.62, h=0.45)
    for k, x, w in bays(c, b.bays):              # pilasters between the bays
        c.rect(x - 0.12, 0.0, x + 0.12, c.h_m, color=P.scale(P.WALL, 1.02), height=0.08)
        c.rect(x + 0.09, 0.0, x + 0.12, c.h_m, mul=0.78)
    c.rect(0, 0.0, c.w_m, 0.012, mul=0.75)
    rain(c, 0, c.w_m, c.h_m, 1.2, 0.08, _seed(c, "rn"))


@band(period=4)
def apt_nano_a(c: Canvas, b, var):
    nano_floor(c, b, var, "a")


@band(period=4)
def apt_nano_b(c: Canvas, b, var):
    nano_floor(c, b, var, "b")

