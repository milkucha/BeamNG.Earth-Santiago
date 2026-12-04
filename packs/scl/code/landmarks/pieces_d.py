"""Pieces of task landmarks_d (stands on their own mapped outlines, a stadium's earth bank, a dome on an outline, the
Bahá'í temple's petals). Type names start with d_ so they cannot clash. Same contract as urbiq/landmarks/pieces.py
(frame coordinates s / d, heights z above the base):

  d_rake    a raked stand on a region (the footprint by default, as pieces.region): its top a plane rising from z0
            along the front edge (the side facing the landmark's bearing: the pitch, the track) to z1 at the back,
            in `mat` (the tiers' tile), its walls down to the skirt in side_mat / color (a skin of pieces_mid's via
            `skins` instead); roof {z, t, from, out, mat, color, under_mat}: a flat cantilevered roof over the back
            part of the stand (d from `from` x its depth to the back), `out` m past its front edge. Any outline, so a
            stadium mapped as its stands draws each on its own footprint.
  d_berm    a stadium's outer bank: from the outline's edge (a wall to z_out, side_mat / skins) up to an inner ring
            (the outline scaled about its middle to `inner` [w, d] metres along s / d, moved by `shift` [s, d] m) at
            z_in, in `mat`; open inside
            (the stands and the pitch are other landmarks' or other pieces).
  d_dome    a dome on a region or an ellipse of the frame (ellipse {s, d, ws, wd, n}), its drum's walls from the
            ground to z0 in `skins` when given: the foot scaled about its centroid by cos(a) at z0 + rise sin(a), `rings` steps up
            to k_top, a lid there (top_mat); mat / color its shell (an elliptical arena roof on its real outline).
  d_petals  n curved petals round a frame point (anchor, s, d) or the centroid (at: centroid): each a shell from the
            ground at radius r up to top_r at h, `gap` (share of its angular slot left open), `bulge` (outward at
            mid-height and mid-width), `twist` degrees from foot to tip; rows x cols quads, both faces (inner_color; inner: false for the outer only);
            mat / color.
Lods: lite draws d_petals with half the rows and columns and outer faces only, d_dome with half the rings, d_rake
without its roof's underside. Collision: d_rake a solid to its sloped top (its roof a floating slab), d_berm a solid
to its top over the whole outline, d_dome a solid to its top, d_petals a prism of the petals' foot to their tips.
"""
import math

from urbiq.landmarks import pieces as P
from urbiq.landmarks import pieces_east2 as E2
from urbiq.landmarks import pieces_mid as M

_UV0 = (0.0, 0.0)
_COLL = ("bne_urbiq_scl_plaster", (0.5, 0.5, 0.5))


def _f(part, k, default=0.0):
    v = part.get(k, default)
    return float(v) if v is not None else default


def _depth(fr, q):
    return fr.F - (q[0] * fr.n[0] + q[1] * fr.n[1])


def _ccw(r):
    return r if E2.geom.area(r) > 0 else r[::-1]


# ---------------------------------------------------------------------------------------------------- d_rake

def rake_top(part):
    return max(_f(part, "z1"), _f(part.get("roof") or {}, "z"))


def _rake(ctx, part):
    """(ring ccw, z of each vertex (absolute), d0, d1) of a d_rake."""
    r = _ccw(list(P.region(ctx, part)))
    ds = [_depth(ctx.fr, q) for q in r]
    d0, d1 = min(ds), max(ds)
    za, zb = ctx.base + _f(part, "z0", 0.5), ctx.base + _f(part, "z1")
    zs = [za + (zb - za) * (d - d0) / max(d1 - d0, 1e-6) for d in ds]
    return r, zs, d0, d1


def rake_draw(ctx, part):
    r, zs, d0, d1 = _rake(ctx, part)
    fr = ctx.fr
    tread = ctx.look(part.get("mat", "lm_steps"), part.get("tread_color", [1.0, 1.0, 1.0]))
    mu, mv = P._tile_m(tread[0])
    k = math.hypot(1.0, (max(zs) - min(zs)) / max(d1 - d0, 1e-6))        # (v along the slope)
    uv = [((q[0] * fr.t[0] + q[1] * fr.t[1]) / mu, (_depth(fr, q) - d0) * k / mv) for q in r]
    ctx.s.poly([(q[0], q[1], z) for q, z in zip(r, zs)], uv, tread)
    side = ctx.look(part.get("side_mat", "concrete"), part.get("color", "wall"))
    n = len(r)
    bot = ctx.bottom
    u = 0.0
    for j in range(n):
        a, b = r[j], r[(j + 1) % n]
        L = math.dist(a, b)
        if L < 1e-6:
            continue
        if part.get("skins"):        # a skin per side (a band up to the lowest of the edge's two heights)
            M.face(ctx, part, [a, b], L, bot, min(zs[j], zs[(j + 1) % n]), M.skin_for(part, M._side_of(ctx, a, b)))
            lo = min(zs[j], zs[(j + 1) % n])
            if abs(zs[j] - zs[(j + 1) % n]) > 0.05:
                ctx.s.quad((a[0], a[1], lo), (b[0], b[1], lo), (b[0], b[1], zs[(j + 1) % n]), (a[0], a[1], zs[j]),
                           (0, 0), (L / 3, 0), (L / 3, (zs[(j + 1) % n] - lo) / 3), (0, (zs[j] - lo) / 3), side)
            continue
        smu, smv = P._tile_m(side[0])
        ctx.s.quad((a[0], a[1], bot), (b[0], b[1], bot), (b[0], b[1], zs[(j + 1) % n]), (a[0], a[1], zs[j]),
                   (u / smu, (bot - ctx.base) / smv), ((u + L) / smu, (bot - ctx.base) / smv),
                   ((u + L) / smu, (zs[(j + 1) % n] - ctx.base) / smv), (u / smu, (zs[j] - ctx.base) / smv), side)
        u += L
    if part.get("roof"):
        _rake_roof(ctx, part, r, d0, d1)


def _roof_ring(ctx, part, r, d0, d1):
    rf = part["roof"]
    from shapely.geometry import Polygon
    fr = ctx.fr
    ds = d0 + (d1 - d0) * _f(rf, "from", 0.4) - _f(rf, "out", 0.0)
    cut = Polygon(fr.rect(fr.smin - 50, fr.smax + 50, ds, d1))
    grown = Polygon(r).buffer(_f(rf, "out", 0.0), join_style=2, mitre_limit=3.0)
    try:
        g = P._largest(grown.intersection(cut))
    except Exception:
        g = None
    return _ccw(list(g)) if g else None


def _rake_roof(ctx, part, r, d0, d1):
    rf = part["roof"]
    q = _roof_ring(ctx, part, r, d0, d1)
    if q is None:
        return
    z1 = ctx.base + _f(rf, "z")
    z0 = z1 - _f(rf, "t", 1.0)
    lk = ctx.look(rf.get("mat", "lm_stadium_roof"), rf.get("color", [1.0, 1.0, 1.0]))
    edge = ctx.look(rf.get("edge_mat", "metal"), rf.get("edge_color", [0.85, 0.85, 0.85]))
    P.solid(ctx, q, z0, z1, edge, lk)
    if ctx.full:
        P.lid(ctx, q, z0, ctx.look(rf.get("under_mat", "concrete"), rf.get("under_color", [0.55, 0.55, 0.56])),
              down=True)


def rake_collide(ctx, part):
    r, zs, d0, d1 = _rake(ctx, part)
    n = len(r)
    bot = ctx.bottom
    for j in range(n):
        a, b = r[j], r[(j + 1) % n]
        ctx.s.quad((a[0], a[1], bot), (b[0], b[1], bot), (b[0], b[1], zs[(j + 1) % n]), (a[0], a[1], zs[j]),
                   _UV0, _UV0, _UV0, _UV0, _COLL)
    ctx.s.poly([(q[0], q[1], z) for q, z in zip(r, zs)], [_UV0] * n, _COLL)
    if part.get("roof"):
        q = _roof_ring(ctx, part, r, d0, d1)
        if q is not None:
            z1 = ctx.base + _f(part["roof"], "z")
            M.coll_float(ctx, q, z1 - _f(part["roof"], "t", 1.0), z1)


# ---------------------------------------------------------------------------------------------------- d_berm

def berm_top(part):
    return max(_f(part, "z_in"), _f(part, "z_out"))


def _berm_rings(ctx, part):
    p = _ccw(list(P.region(ctx, part)))
    w, d = (float(x) for x in part["inner"])
    inner, _ = E2._scaled_sd(ctx, p, w, d)
    ss, dd = (float(x) for x in part.get("shift", (0.0, 0.0)))
    fr = ctx.fr
    dx, dy = fr.t[0] * ss - fr.n[0] * dd, fr.t[1] * ss - fr.n[1] * dd
    return p, [(x + dx, y + dy) for x, y in inner]


def berm_draw(ctx, part):
    p, inner = _berm_rings(ctx, part)
    zo, zi = ctx.base + _f(part, "z_out"), ctx.base + _f(part, "z_in")
    if part.get("skins"):
        M.walls(ctx, part, p, ctx.bottom, zo)
    else:
        P.solid(ctx, p, ctx.bottom, zo, ctx.look(part.get("side_mat", "concrete"), part.get("color", "wall")),
                top=False)
    E2._loft(ctx, inner, p, zi, zo, ctx.look(part.get("mat", "concrete"), part.get("top_color", "wall")), up=True)
    rim = ctx.look(part.get("rim_mat", "concrete"), part.get("rim_color", part.get("color", "wall")))
    n = len(inner)
    for j in range(n):       # its inner face, facing in (behind the stands' backs)
        a, b = inner[(j + 1) % n], inner[j]
        P.wall(ctx, a, b, ctx.base, zi, rim)


def berm_collide(ctx, part):
    # shortcut: a solid to the bank's top over the whole site (as c_bowl's), not the bank alone; a car cannot drive
    # into the bowl. Upgrade if the stadium's inside should be drivable.
    P.coll_solid(ctx, _ccw(list(P.region(ctx, part))), berm_top(part))


# ---------------------------------------------------------------------------------------------------- d_dome

def dome_top(part):
    return _f(part, "z0") + _f(part, "rise")


def _dome_ring(ctx, part):
    """The dome's foot: an ellipse of the frame (ellipse: {s, d, ws, wd, n}; s from the box's middle) or a region."""
    el = part.get("ellipse")
    if not el:
        return _ccw(list(P.region(ctx, part)))
    fr = ctx.fr
    s0, d0 = fr.anchor("box") + _f(el, "s"), _f(el, "d", fr.D / 2)
    n = int(el.get("n", 24))
    if not ctx.full:
        n = max(8, n // 2)
    return _ccw([fr.xy(s0 + _f(el, "ws") / 2 * math.cos(2 * math.pi * j / n),
                       d0 + _f(el, "wd") / 2 * math.sin(2 * math.pi * j / n)) for j in range(n)])


def dome_draw(ctx, part):
    r = _dome_ring(ctx, part)
    if part.get("skins"):       # its drum: walls from the ground to z0
        M.walls(ctx, part, r, ctx.bottom, ctx.base + _f(part, "z0"))
    c = P._centroid(r)
    n = max(2, int(part.get("rings", 6)))
    if not ctx.full:
        n = max(2, n // 2)
    k_top = _f(part, "k_top", 0.12)
    a_top = math.acos(max(min(k_top, 1.0), 0.0))
    z0, rise = _f(part, "z0"), _f(part, "rise")
    lk = ctx.look(part.get("mat", "lm_stadium_roof"), part.get("color", "roof" if "roof" in ctx.colors else "wall"))
    rings, zs = [], []
    for i in range(n + 1):
        a = a_top * i / n
        rings.append(P._scaled(r, c, math.cos(a)))
        zs.append(ctx.base + z0 + rise * math.sin(a) / math.sin(a_top) if a_top > 1e-6 else ctx.base + z0)
    m = len(r)
    for i in range(n):
        u = 0.0
        for j in range(m):
            a, b = rings[i][j], rings[i][(j + 1) % m]
            P.wall(ctx, a, b, zs[i], zs[i + 1], lk, u, rings[i + 1][j], rings[i + 1][(j + 1) % m])
            u += math.dist(a, b)
    P.lid(ctx, rings[-1], zs[-1], ctx.look(part.get("top_mat", part.get("mat", "lm_stadium_roof")),
                                         part.get("top_color", part.get("color", "wall"))))


def dome_collide(ctx, part):
    P.coll_solid(ctx, _dome_ring(ctx, part), dome_top(part))


# ---------------------------------------------------------------------------------------------------- d_petals

def petals_top(part):
    return _f(part, "h")


def _petal_centre(ctx, part):
    fr = ctx.fr
    if part.get("at") == "centroid":
        return P._centroid(ctx.p)
    return fr.xy(fr.anchor(part.get("anchor", "box")) + _f(part, "s"), _f(part, "d", fr.D / 2))


def _petal_point(c, a0, part, i, u, t):
    n = int(part.get("n", 9))
    r, top_r, h = _f(part, "r", 15.0), _f(part, "top_r", 2.0), _f(part, "h", 30.0)
    phi = math.pi / n * (1.0 - _f(part, "gap", 0.12))
    bulge = _f(part, "bulge", 0.08)
    tw = math.radians(_f(part, "twist", 12.0))
    rad = top_r + (r - top_r) * math.cos(t * math.pi / 2) ** _f(part, "power", 0.8)
    rad *= 1.0 + bulge * (1.0 - u * u) * math.sin(math.pi * min(1.0, t * 1.15))
    th = a0 + 2 * math.pi * i / n + u * phi * (1.0 - 0.35 * t) + tw * t
    return (c[0] + rad * math.cos(th), c[1] + rad * math.sin(th), h * t)


def petals_draw(ctx, part):
    c = _petal_centre(ctx, part)
    a0 = ctx.fr.angle() + math.radians(_f(part, "rot"))
    n = int(part.get("n", 9))
    rows, cols = int(part.get("rows", 6)), int(part.get("cols", 4))
    if not ctx.full:
        rows, cols = max(2, rows // 2), max(1, cols // 2)
    out = ctx.look(part.get("mat", "plaster"), part.get("color", "wall"))
    inn = ctx.look(part.get("inner_mat", part.get("mat", "plaster")), part.get("inner_color", part.get("color",
                                                                                                         "wall")))
    mu, mv = P._tile_m(out[0])
    h = _f(part, "h", 30.0)
    for i in range(n):
        g = [[_petal_point(c, a0, part, i, -1.0 + 2.0 * j / cols, k / rows) for j in range(cols + 1)]
             for k in range(rows + 1)]
        for k in range(rows):
            for j in range(cols):
                a, b, B, A = g[k][j], g[k][j + 1], g[k + 1][j + 1], g[k + 1][j]
                a, b, B, A = [(q[0], q[1], ctx.base + q[2] if q[2] > 0 else ctx.bottom) for q in (a, b, B, A)]
                w = 2 * math.pi * _f(part, "r", 15.0) / n
                uva, uvb = (j / cols * w / mu, k / rows * h / mv), ((j + 1) / cols * w / mu, k / rows * h / mv)
                uvB, uvA = ((j + 1) / cols * w / mu, (k + 1) / rows * h / mv), (j / cols * w / mu, (k + 1) / rows * h / mv)
                ctx.s.quad(a, b, B, A, uva, uvb, uvB, uvA, out)
                if ctx.full and part.get("inner", True):
                    ctx.s.quad(b, a, A, B, uvb, uva, uvA, uvB, inn)


def petals_collide(ctx, part):
    c = _petal_centre(ctx, part)
    r = _f(part, "r", 15.0)
    P.coll_solid(ctx, [(c[0] + r * math.cos(2 * math.pi * j / 9), c[1] + r * math.sin(2 * math.pi * j / 9))
                       for j in range(9)], _f(part, "h", 30.0))


PIECES = {
    "d_rake": (rake_draw, rake_collide, rake_top),
    "d_berm": (berm_draw, berm_collide, berm_top),
    "d_dome": (dome_draw, dome_collide, dome_top),
    "d_petals": (petals_draw, petals_collide, petals_top),
}
