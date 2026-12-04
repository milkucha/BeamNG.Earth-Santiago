"""Pieces of task landmarks_c (Cerro Santa Lucía's Neptuno terrace, Fuente Alemana, the Claro Arena, the Club
Hípico stands, Teatro Oriente, Edificio Consorcio): stairs, round fountain basins, a stadium bowl, a raked stand, a
canopy along the front. Type names start with c_ so they cannot clash. Same contract as urbiq/landmarks/pieces.py
(frame coordinates s / d, heights z above the base; s from the anchor, default "facade"):

  c_stair   a flight of steps along `path` [[s, d, z], ...] (each leg straight, z its top there), w wide: the
            sloped tread in `mat`, side walls down to the skirt in `side_mat`, the first riser; rail {h, skin}: a
            balustrade along both edges (skin: a band or "@tile", as pieces_mid's skins). Not clamped to the
            footprint: a stair may stand in front of it (the hill's terraces seated on the ground).
  c_basin   a round fountain at (anchor, s, d): rim r, h, t (its wall's thickness), water `water_mat` 0.25 m under
            the rim's top, tiers [[r, z0, z1, mat, color], ...] stacked drums on the water; segments.
  c_bowl    a stadium on the footprint: the outer wall (skins as pieces_mid's shell) to wall_z, a roof ring from the
            wall's top in to an opening `open` [w, d] (s, d metres) at roof_in_z, with a fascia (fascia skin,
            fascia_h) round the opening and its underside; stands from the pitch (pitch [w, d], z 0.3) up to
            stand_z at stand_k of the outer outline; the pitch's turf (pitch_mat). Every inner outline is the
            footprint scaled about its middle along s and d (a rounded rectangle stays one). No seats.
  c_rake    a raked stand on a frame rectangle (anchor, s, w, d, dep): the tiers (mat) from z0 at its front up to
            z1 at its back, side walls and the front and back walls down to the skirt in side_mat / color.
  c_canopy  a thin slab along the footprint's edges facing a side (front by default: their normal within ~60
            degrees of it): out m out from the wall, z0 to z1, top / underside / edge in mat, color; consecutive
            edges share mitred corners (a curved front's marquee, a visor over a curved facade).
Lods: lite draws c_stair without rails, c_basin with half the segments. Collision: c_stair a closed ramp per leg,
c_basin its rim's prism, c_bowl / c_rake solids to their tops, c_canopy a closed slab per edge.
"""
import math

from urbiq.landmarks import pieces as P
from urbiq.landmarks import pieces_mid as M
from urbiq.mesh import geom

_UV0 = (0.0, 0.0)
_COLL = ("bne_urbiq_scl_plaster", (0.5, 0.5, 0.5))


def _s0(ctx, part):
    return ctx.fr.anchor(part.get("anchor", "facade"))


def _uv_quad(ctx, a, b, c, d, lk):
    """A quad (3d points, ccw from its front) in a tile look, uv in metres of the tile along a-b and a-d."""
    mu, mv = P._tile_m(lk[0])
    L = math.dist(a, b)
    H = math.dist(a, d)
    ctx.s.quad(a, b, c, d, (0, 0), (L / mu, 0), (L / mu, H / mv), (0, H / mv), lk)


# ---------------------------------------------------------------------------------------------------- c_stair

def stair_top(part):
    return max(float(p[2]) for p in part["path"]) + float((part.get("rail") or {}).get("h", 0.0))


def _legs(ctx, part):
    """[(left0, right0, left1, right1, z0, z1)] the legs' corners (2d) and heights (absolute)."""
    fr = ctx.fr
    s0 = _s0(ctx, part)
    w = float(part.get("w", 3.0)) / 2
    pts = [(s0 + float(s), float(d), float(z)) for s, d, z in part["path"]]
    out = []
    for (sa, da, za), (sb, db, zb) in zip(pts[:-1], pts[1:]):
        L = math.hypot(sb - sa, db - da)
        if L < 1e-6:
            continue
        us, ud = (sb - sa) / L, (db - da) / L
        ps, pd = -ud, us            # (left of travel, in s / d)
        A, B = fr.xy(sa, da), fr.xy(sb, db)
        lA, rA = fr.xy(sa + ps * w, da + pd * w), fr.xy(sa - ps * w, da - pd * w)
        lB, rB = fr.xy(sb + ps * w, db + pd * w), fr.xy(sb - ps * w, db - pd * w)
        out.append((lA, rA, lB, rB, ctx.base + za, ctx.base + zb, A, B))
    return out


def _ccw(a, b, c, d):
    """True when the 2d quad a, b, c, d (in that order) turns counter-clockwise."""
    return geom.area([a, b, c, d]) > 0


def stair_draw(ctx, part):
    tread = ctx.look(part.get("mat", "lm_ashlar"), part.get("color", "wall"))
    side = ctx.look(part.get("side_mat", "plaster"), part.get("side_color", part.get("color", "wall")))
    rail = part.get("rail")
    bot = ctx.bottom
    for i, (lA, rA, lB, rB, za, zb, A, B) in enumerate(_legs(ctx, part)):
        # the tread: rA, rB, lB, lA ccw seen from above when it turns that way
        q = [(rA, za), (rB, zb), (lB, zb), (lA, za)]
        if not _ccw(rA, rB, lB, lA):
            q = q[::-1]
        _uv_quad(ctx, *[(p[0], p[1], z) for p, z in q], tread)
        # side walls (outward: the right one runs A->B, the left one B->A)
        for a, b, z0a, z0b in ((rA, rB, za, zb), (lB, lA, zb, za)):
            if not _ccw_side(a, b, A, B):
                a, b, z0a, z0b = b, a, z0b, z0a
            ctx.s.quad((a[0], a[1], bot), (b[0], b[1], bot), (b[0], b[1], z0b), (a[0], a[1], z0a),
                       (0, 0), (math.dist(a, b) / 3, 0), (math.dist(a, b) / 3, (z0b - bot) / 3),
                       (0, (z0a - bot) / 3), side)
        if i == 0:      # the first riser, facing back along the path
            a, b = (lA, rA) if _ccw_side(lA, rA, B, A) else (rA, lA)
            P.wall(ctx, a, b, bot, za, side)
        if rail and ctx.full:
            h = float(rail.get("h", 1.0))
            for a, b in ((rA, rB), (lB, lA)):
                za_, zb_ = (za, zb) if a is rA else (zb, za)
                _rail(ctx, part, rail, a, b, za_, zb_, h)


def _ccw_side(a, b, A, B):
    """True when the wall a->b has the path's axis A-B on its left (its outward side, as a ccw ring's, on the
    right)."""
    mx, my = (A[0] + B[0]) / 2, (A[1] + B[1]) / 2
    return (b[0] - a[0]) * (my - a[1]) - (b[1] - a[1]) * (mx - a[0]) > 0


def _rail(ctx, part, rail, a, b, za, zb, h):
    """A balustrade on a sloped edge: one skin face each side (its rows follow the slope)."""
    sp = M._norm(rail.get("skin", "nep_balus"))
    for p, q, z0, z1 in ((a, b, za, zb), (b, a, zb, za)):
        L = math.dist(p, q)
        if "tile" in sp:
            lk = (sp["tile"], M._tint(ctx, part, sp))
            ctx.s.quad((p[0], p[1], z0), (q[0], q[1], z1), (q[0], q[1], z1 + h), (p[0], p[1], z0 + h),
                       (0, 0), (L, 0), (L, 1), (0, 1), lk)
            continue
        from urbiq import atlas
        bd = atlas.band(sp["band"])
        n = max(1, round(L / bd.bay_m))
        v0, v1 = bd.v
        lk = (bd.material, M._tint(ctx, part, sp))
        ctx.s.quad((p[0], p[1], z0), (q[0], q[1], z1), (q[0], q[1], z1 + h), (p[0], p[1], z0 + h),
                   (0, v0), (n / bd.bays, v0), (n / bd.bays, v1), (0, v1), lk)


def _coll_ramp(ctx, q, zs):
    """A closed solid (open at bottom_z) over the 2d quad q with its top at heights zs (one per corner)."""
    bot = ctx.bottom
    if not _ccw(*q):
        q, zs = q[::-1], zs[::-1]
    for j in range(4):
        a, b = q[j], q[(j + 1) % 4]
        ctx.s.quad((a[0], a[1], bot), (b[0], b[1], bot), (b[0], b[1], zs[(j + 1) % 4]), (a[0], a[1], zs[j]),
                   _UV0, _UV0, _UV0, _UV0, _COLL)
    ctx.s.quad(*[(p[0], p[1], z) for p, z in zip(q, zs)], _UV0, _UV0, _UV0, _UV0, _COLL)


def stair_collide(ctx, part):
    rail = part.get("rail")
    h = float(rail.get("h", 1.0)) if rail else 0.0
    for lA, rA, lB, rB, za, zb, A, B in _legs(ctx, part):
        _coll_ramp(ctx, [rA, rB, lB, lA], [za, zb, zb, za])
        if rail:        # the balustrades: walls a car meets, 0.3 m thick inside each edge
            for a, b, c, d in ((rA, rB, lB, lA), (lA, lB, rB, rA)):
                k = 0.3 / max(math.dist(a, d), 1e-6)
                a2 = (a[0] + (d[0] - a[0]) * k, a[1] + (d[1] - a[1]) * k)
                b2 = (b[0] + (c[0] - b[0]) * k, b[1] + (c[1] - b[1]) * k)
                _coll_ramp(ctx, [a, b, b2, a2], [za + h, zb + h, zb + h, za + h])


# ---------------------------------------------------------------------------------------------------- c_basin

def basin_top(part):
    tiers = part.get("tiers") or []
    return max([float(part.get("h", 0.6))] + [float(t[2]) for t in tiers])


def _circle(c, r, n, a0):
    return [(c[0] + r * math.cos(a0 + 2 * math.pi * j / n), c[1] + r * math.sin(a0 + 2 * math.pi * j / n))
            for j in range(n)]


def _basin_c(ctx, part):
    fr = ctx.fr
    return fr.xy(_s0(ctx, part) + float(part.get("s", 0.0)), float(part.get("d", 0.0)))


def basin_draw(ctx, part):
    n = int(part.get("segments", 16))
    if not ctx.full:
        n = max(6, n // 2)
    c = _basin_c(ctx, part)
    a0 = ctx.fr.angle()
    r, h, t = float(part.get("r", 5.0)), float(part.get("h", 0.6)), float(part.get("t", 0.4))
    rim = ctx.look(part.get("mat", "lm_ashlar"), part.get("color", "wall"))
    outer, inner = _circle(c, r, n, a0), _circle(c, max(0.2, r - t), n, a0)
    zt, zw = ctx.base + h, ctx.base + h - 0.25
    P.solid(ctx, outer, ctx.bottom, zt, rim, top=False)
    for j in range(n):      # the rim's top (outer -> inner) and its inner face down to the water
        a, b, A, B = outer[j], outer[(j + 1) % n], inner[j], inner[(j + 1) % n]
        ctx.s.quad((a[0], a[1], zt), (b[0], b[1], zt), (B[0], B[1], zt), (A[0], A[1], zt),
                   _UV0, (0.3, 0), (0.3, 0.1), (0, 0.1), rim)
        ctx.s.quad((B[0], B[1], zw), (A[0], A[1], zw), (A[0], A[1], zt), (B[0], B[1], zt),
                   (0, 0), (0.3, 0), (0.3, 0.1), (0, 0.1), rim)
    P.lid(ctx, inner, zw, ctx.look(part.get("water_mat", "lm_water"), [1.0, 1.0, 1.0]))
    for tr in part.get("tiers") or []:
        rr, z0, z1 = float(tr[0]), float(tr[1]), float(tr[2])
        lk = ctx.look(tr[3] if len(tr) > 3 else part.get("mat", "lm_ashlar"),
                      tr[4] if len(tr) > 4 else part.get("color", "wall"))
        P.solid(ctx, _circle(c, rr, n, a0), ctx.base + z0, ctx.base + z1, lk)


def basin_collide(ctx, part):
    P.coll_solid(ctx, _circle(_basin_c(ctx, part), float(part.get("r", 5.0)), 8, 0.0), float(part.get("h", 0.6)))


# ---------------------------------------------------------------------------------------------------- c_bowl

def bowl_top(part):
    return max(float(part["wall_z"]), float(part.get("roof_in_z", part["wall_z"])))


def _scaled_sd(ctx, ring, ws, wd):
    """ring scaled about the middle of its frame extent to ws x wd metres (s, d)."""
    fr = ctx.fr
    sd = [(q[0] * fr.t[0] + q[1] * fr.t[1], fr.F - (q[0] * fr.n[0] + q[1] * fr.n[1])) for q in ring]
    s0, s1 = min(p[0] for p in sd), max(p[0] for p in sd)
    d0, d1 = min(p[1] for p in sd), max(p[1] for p in sd)
    sc, dc = (s0 + s1) / 2, (d0 + d1) / 2
    ks, kd = min(1.0, ws / max(s1 - s0, 1e-3)), min(1.0, wd / max(d1 - d0, 1e-3))
    return [fr.xy(sc + (s - sc) * ks, dc + (d - dc) * kd) for s, d in sd], (s1 - s0, d1 - d0)


def _loft(ctx, lo, hi, zlo, zhi, lk, up=True):
    """Quads between two rings of the same vertices (ccw), lo at zlo to hi at zhi; facing up (or down)."""
    n = len(lo)
    mu, mv = P._tile_m(lk[0])
    for j in range(n):
        a, b, B, A = lo[j], lo[(j + 1) % n], hi[(j + 1) % n], hi[j]
        L = math.dist(a, b)
        H = math.hypot(math.dist(a, A), zhi - zlo)
        pa, pb, pB, pA = (a[0], a[1], zlo), (b[0], b[1], zlo), (B[0], B[1], zhi), (A[0], A[1], zhi)
        if up:          # lo is the inner ring: a quad a, b, B, A turns clockwise from above; flip it
            ctx.s.quad(pb, pa, pA, pB, (L / mu, 0), (0, 0), (0, H / mv), (L / mu, H / mv), lk)
        else:
            ctx.s.quad(pa, pb, pB, pA, (0, 0), (L / mu, 0), (L / mu, H / mv), (0, H / mv), lk)


def bowl_draw(ctx, part):
    p = ctx.p
    wz, rz = float(part["wall_z"]), float(part.get("roof_in_z", part["wall_z"]))
    M.walls(ctx, part, p, ctx.bottom, ctx.base + wz)
    ow, od = (float(x) for x in part.get("open", (110.0, 75.0)))
    hole, (W, D) = _scaled_sd(ctx, p, ow, od)
    roof = ctx.look(part.get("roof_mat", "lm_stadium_roof"), part.get("roof_color", [1.0, 1.0, 1.0]))
    under = ctx.look(part.get("under_mat", "concrete"), part.get("under_color", [0.55, 0.55, 0.56]))
    t = float(part.get("roof_t", 1.2))
    _loft(ctx, hole, p, ctx.base + rz, ctx.base + wz, roof, up=True)                  # the roof's top
    _loft(ctx, hole, p, ctx.base + rz - t, ctx.base + wz - t, under, up=False)        # its underside
    fh = float(part.get("fascia_h", 3.0))
    hole_r = hole[::-1]           # (the fascia faces in: the hole's ring walked clockwise)
    for j in range(len(hole_r)):
        a, b = hole_r[j], hole_r[(j + 1) % len(hole_r)]
        M.face(ctx, part, [a, b], math.dist(a, b), ctx.base + rz - fh, ctx.base + rz,
               part.get("fascia", "@metal"))
    st = part.get("stands")
    if st:
        pw, pd = (float(x) for x in st.get("pitch", (105.0, 68.0)))
        pitch, _ = _scaled_sd(ctx, p, pw, pd)
        k = float(st.get("k", 0.95))
        top, _ = _scaled_sd(ctx, p, W * k, D * k)
        z0, z1 = ctx.base + float(st.get("z0", 0.3)), ctx.base + float(st["z"])
        lk = ctx.look(st.get("mat", "lm_steps"), st.get("color", [1.0, 1.0, 1.0]))
        _loft(ctx, pitch, top, z0, z1, lk, up=True)
        _loft(ctx, top, p, z1, z1, ctx.look("concrete", [0.6, 0.6, 0.6]), up=True)
        P.lid(ctx, pitch, z0 - 0.25, ctx.look(part.get("pitch_mat", "lm_pitch"), [1.0, 1.0, 1.0]))


def bowl_collide(ctx, part):
    P.coll_solid(ctx, ctx.p, bowl_top(part))


# ---------------------------------------------------------------------------------------------------- c_rake

def rake_top(part):
    return float(part["z1"])


def rake_draw(ctx, part):
    s0, s1, d0, d1 = P.rect_of(ctx, part)
    fr = ctx.fr
    za, zb = ctx.base + float(part.get("z0", 1.0)), ctx.base + float(part["z1"])
    bot = ctx.bottom
    tread = ctx.look(part.get("mat", "lm_steps"), part.get("tread_color", [1.0, 1.0, 1.0]))
    side = ctx.look(part.get("side_mat", "plaster"), part.get("color", "wall"))
    fl, fr_, bl, br = fr.xy(s0, d0), fr.xy(s1, d0), fr.xy(s0, d1), fr.xy(s1, d1)
    # the tiers: the front (d0) low, the back (d1) high; seen from above fl, fr, br, bl is ccw when the frame's t
    # is to the right of n (as Frame makes it)
    pts = [(fl, za), (fr_, za), (br, zb), (bl, zb)]
    if not _ccw(fl, fr_, br, bl):
        pts = pts[::-1]
    a, b, c, d = [(q[0], q[1], z) for q, z in pts]
    mu, mv = P._tile_m(tread[0])
    L, H = s1 - s0, math.hypot(d1 - d0, zb - za)
    ctx.s.quad(a, b, c, d, (0, 0), (L / mu, 0), (L / mu, H / mv), (0, H / mv), tread)
    ring = fr.rect(s0, s1, d0, d1)
    for j in range(4):          # walls round the rectangle, each from the skirt to the tiers' edge over it
        p, q = ring[j], ring[(j + 1) % 4]
        zp, zq = _rake_z(fr, p, d0, d1, za, zb), _rake_z(fr, q, d0, d1, za, zb)
        ctx.s.quad((p[0], p[1], bot), (q[0], q[1], bot), (q[0], q[1], zq), (p[0], p[1], zp),
                   (0, 0), (math.dist(p, q) / 3, 0), (math.dist(p, q) / 3, (zq - bot) / 3), (0, (zp - bot) / 3), side)


def _rake_z(fr, q, d0, d1, za, zb):
    d = fr.F - (q[0] * fr.n[0] + q[1] * fr.n[1])
    f = min(1.0, max(0.0, (d - d0) / max(d1 - d0, 1e-6)))
    return za + (zb - za) * f


def rake_collide(ctx, part):
    s0, s1, d0, d1 = P.rect_of(ctx, part)
    P.coll_solid(ctx, ctx.fr.rect(s0, s1, d0, d1), rake_top(part))


# ---------------------------------------------------------------------------------------------------- c_canopy

def canopy_top(part):
    return float(part["z1"])


def _chains(ctx, part):
    """Runs of consecutive ring edges facing the part's side: [[vertex index, ...], ...]."""
    p = ctx.p
    n = len(p)
    side = part.get("side", "front")
    want = {"front": ctx.fr.n, "back": (-ctx.fr.n[0], -ctx.fr.n[1]), "right": ctx.fr.t,
            "left": (-ctx.fr.t[0], -ctx.fr.t[1])}[side]
    cmin = float(part.get("min_dot", 0.5))
    sel = []
    for j in range(n):
        L, _, nn = geom.edge_frame(p[j], p[(j + 1) % n])
        sel.append(L > 0.3 and nn[0] * want[0] + nn[1] * want[1] >= cmin)
    if all(sel):
        return [list(range(n)) + [0]]
    start = next(j for j in range(n) if not sel[j])
    chains, cur = [], []
    for k in range(1, n + 1):
        j = (start + k) % n
        if sel[j]:
            if not cur:
                cur = [j]
            cur.append((j + 1) % n)
        elif cur:
            chains.append(cur)
            cur = []
    if cur:
        chains.append(cur)
    return chains


def _canopy_chains(ctx, part):
    """[(wall points, outer points)] of each chain of front edges."""
    p = ctx.p
    out = float(part.get("out", 2.0))
    res = []
    for ch in _chains(ctx, part):
        nrm = []
        for i, v in enumerate(ch):
            ns = []
            for e in ([(ch[i - 1], v)] if i > 0 else []) + ([(v, ch[i + 1])] if i + 1 < len(ch) else []):
                ns.append(geom.edge_frame(p[e[0]], p[e[1]])[2])
            sx, sy = sum(q[0] for q in ns), sum(q[1] for q in ns)
            k = math.hypot(sx, sy)
            ux, uy = sx / k, sy / k
            cos = max(0.5, ux * ns[0][0] + uy * ns[0][1])        # (mitre, limited)
            nrm.append((ux * out / cos, uy * out / cos))
        res.append(([p[v] for v in ch], [(p[v][0] + m[0], p[v][1] + m[1]) for v, m in zip(ch, nrm)]))
    return res


def canopy_draw(ctx, part):
    out = float(part.get("out", 2.0))
    z0, z1 = ctx.base + float(part["z0"]), ctx.base + float(part["z1"])
    lk = ctx.look(part.get("mat", "metal"), part.get("color", "wall"))
    under = ctx.look(part.get("under_mat", part.get("mat", "metal")), part.get("under_color", part.get("color",
                                                                                                      "wall")))
    for w, o in _canopy_chains(ctx, part):
        for i in range(len(w) - 1):
            a, b = w[i], w[i + 1]
            A, B = o[i], o[i + 1]
            mu, mv = P._tile_m(lk[0])
            L = math.dist(A, B)
            # top (a, b on the wall, B, A out: ccw from above as the ring is ccw), edge face, underside
            ctx.s.quad((a[0], a[1], z1), (A[0], A[1], z1), (B[0], B[1], z1), (b[0], b[1], z1),
                       (0, 0), (0, out / mv), (L / mu, out / mv), (L / mu, 0), lk)
            P.wall(ctx, A, B, z0, z1, lk)
            ctx.s.quad((b[0], b[1], z0), (B[0], B[1], z0), (A[0], A[1], z0), (a[0], a[1], z0),
                       (0, 0), (0, out / mv), (L / mu, out / mv), (L / mu, 0), under)
        if len(w) >= 2:        # end caps
            for a, A, rev in ((w[0], o[0], True), (w[-1], o[-1], False)):
                P.wall(ctx, *(((a, A) if rev else (A, a))), z0, z1, lk)


def canopy_collide(ctx, part):
    z0, z1 = ctx.base + float(part["z0"]), ctx.base + float(part["z1"])
    for w, o in _canopy_chains(ctx, part):
        for i in range(len(w) - 1):
            q = [w[i], o[i], o[i + 1], w[i + 1]]
            M.coll_float(ctx, q if _ccw(*q) else q[::-1], z0, z1)


PIECES = {
    "c_stair": (stair_draw, stair_collide, stair_top),
    "c_basin": (basin_draw, basin_collide, basin_top),
    "c_bowl": (bowl_draw, bowl_collide, bowl_top),
    "c_rake": (rake_draw, rake_collide, rake_top),
    "c_canopy": (canopy_draw, canopy_collide, canopy_top),
}
