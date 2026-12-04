"""Pieces of the eastern landmarks (task lm_east): towers that taper on their real footprint, a crown of glass
blades, fins, masts (plain or lattice, banded), a revolved figure with arms (a statue), a church bell tower with
its dome. Same contract as urbiq/landmarks/pieces.py (frame coordinates s / d, heights z above the base):

  ptower    the footprint (region) as a tower from z0 to z1, scaled about its centroid by
            k(z) = 1 - (1 - k_top) * (z / top) ** power (k_top: the scale at `top`, the crown's top), in `segments`
            steps; edges shorter than short_m (a notched corner, a curved flank's facets) in short_mat / short_color,
            by_length [[max_len, mat, color], ...] for more classes of edge, the others in mat / color; a lid at z1 (roof_mat). crown {top, t, mat, color, beams [z..], min_edge}: the
            long edges go on past z1 as glass blades `t` thick to `top` (the corners between them open), with ring
            beams inside; rim {h, out, mat, color}: a band round the top (a cornice, a visor).
  fins      vertical fins on the edges of a region at `step` m: depth (out of the wall), t (thickness), z0, z1;
            only the edges at least min_edge and under max_edge long (or `edges` [i, ...] of the region)
  mast      a pole at a frame point (anchor, s, d): r0 at z0 to r1 at z1, `sides` (4: square), stripes [c0, c1] of
            stripe_h m alternating (red and white), platforms [[z, r], ...]; mat (lattice tile for a lattice mast)
  figure    a revolved body (profile [[r, z], ...]) at a frame point, arms {z, len, drop, t, spread}: two tapered
            arms opening forward from the shoulders (a statue)
  belltower a square tower at a frame point: w, z1 (shaft, banded walls or a tile), stage {w, z1, mat|bands}
            (the belfry), drum {r, h, sides}, dome {r, rise, rings, color, mat}, lantern {r, h}, cross {h}
Lods: lite draws fewer segments and leaves out crown beams and fins (fins are lite: false by default here);
collision: a closed solid to the piece's top.
"""
import math

from urbiq.landmarks import pieces as P
from urbiq.mesh import building as mb
from urbiq.mesh import geom

_UV0 = (0.0, 0.0)


def _f(part, k, default=0.0):
    v = part.get(k, default)
    return float(v) if v is not None else default


# ---------------------------------------------------------------------------------------------------- ptower

def _k(part, z):
    top = _f(part, "top", _f(part, "z1"))
    kt = _f(part, "k_top", 1.0)
    pw = _f(part, "power", 2.0)
    f = min(max(z / max(top, 1e-6), 0.0), 1.0)
    return 1.0 - (1.0 - kt) * f ** pw


def ptower_top(part):
    tops = [_f(part, "z1")]
    if part.get("crown"):
        tops.append(float(part["crown"]["top"]))
    if part.get("rim"):
        tops.append(_f(part, "z1") + float(part["rim"].get("h", 1.0)))
    return max(tops)


def _ring_at(r, c, k):
    return [(c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k) for x, y in r]


def ptower_draw(ctx, part):
    r = P.region(ctx, part)
    c = P._centroid(r)
    n = len(r)
    z0, z1 = _f(part, "z0"), _f(part, "z1")
    long_lk = ctx.look(part.get("mat", "glass"), part.get("color", "wall"))
    short_lk = ctx.look(part.get("short_mat", part.get("mat", "glass")),
                        part.get("short_color", part.get("color", "wall")))
    short_m = _f(part, "short_m", 0.0)
    lens = [math.hypot(r[(j + 1) % n][0] - r[j][0], r[(j + 1) % n][1] - r[j][1]) for j in range(n)]
    bands = [(float(b[0]), ctx.look(b[1], b[2] if len(b) > 2 else part.get("color", "wall")))
             for b in part.get("by_length", [])]
    if short_m > 0:
        bands.append((short_m, short_lk))
    bands.sort(key=lambda b: b[0])

    def look_of(L):
        for mx, lk in bands:
            if L < mx:
                return lk
        return long_lk
    looks = [look_of(L) for L in lens]
    segs = max(1, int(part.get("segments", 6)))
    if not ctx.full:
        segs = max(1, int(part.get("lite_segments", 2)))
    zs = [z0 + (z1 - z0) * i / segs for i in range(segs + 1)]
    rings = [_ring_at(r, c, _k(part, z)) for z in zs]
    for i in range(segs):
        za = ctx.z(zs[i]) if i == 0 else ctx.base + zs[i]
        zb = ctx.base + zs[i + 1]
        lo, hi = rings[i], rings[i + 1]
        u = 0.0
        for j in range(n):
            P.wall(ctx, lo[j], lo[(j + 1) % n], za, zb, looks[j], u, hi[j], hi[(j + 1) % n])
            u += lens[j]
    roof = ctx.look(part.get("roof_mat", "roof_flat"), part.get("roof_color", "roof" if "roof" in ctx.colors else None),
                    (0.45, 0.45, 0.46))
    P.lid(ctx, rings[-1], ctx.base + z1, roof)
    if part.get("rim"):
        _rim(ctx, part, rings[-1], c, z1)
    if part.get("crown"):
        _crown(ctx, part, r, c, z1, lens)


def _rim(ctx, part, top, c, z1):
    rm = part["rim"]
    h, out = float(rm.get("h", 1.0)), float(rm.get("out", 0.3))
    lk = ctx.look(rm.get("mat", "plaster"), rm.get("color", "trim" if "trim" in ctx.colors else "wall"))
    q = geom.offset(top, out) if out > 0 else top
    if len(q) != len(top) or not geom._simple(q):
        q = top
    za, zb = ctx.base + z1 - float(rm.get("down", 0.0)), ctx.base + z1 + h
    P.solid(ctx, q, za, zb, lk, top=False, under=out > 0)
    m = len(q)
    for j in range(m):       # its inside face (a parapet seen from the roof)
        P.wall(ctx, top[(j + 1) % m], top[j], ctx.base + z1, zb, lk)
    for j in range(m):       # its top
        a, b, ia, ib = q[j], q[(j + 1) % m], top[j], top[(j + 1) % m]
        ctx.s.quad((ia[0], ia[1], zb), (a[0], a[1], zb), (b[0], b[1], zb), (ib[0], ib[1], zb),
                   _UV0, (0.0, 0.1), (1.0, 0.1), (1.0, 0.0), lk)


def _crown(ctx, part, r, c, z1, lens):
    cr = part["crown"]
    top, t = float(cr["top"]), float(cr.get("t", 0.6))
    lk = ctx.look(cr.get("mat", part.get("mat", "glass")), cr.get("color", part.get("color", "wall")))
    min_edge = float(cr.get("min_edge", part.get("short_m", 0.0)))
    segs = max(1, int(cr.get("segments", 3))) if ctx.full else 1
    zs = [z1 + (top - z1) * i / segs for i in range(segs + 1)]
    ks = [_k(part, z) for z in zs]
    n = len(r)
    for j in range(n):
        if lens[j] < min_edge:
            continue
        a, b = r[j], r[(j + 1) % n]
        L, u, nn = geom.edge_frame(a, b)
        for i in range(segs):
            za, zb = ctx.base + zs[i], ctx.base + zs[i + 1]
            ka, kb = ks[i], ks[i + 1]
            A0, B0 = _ring_at([a, b], c, ka)
            A1, B1 = _ring_at([a, b], c, kb)
            ia0, ib0 = (A0[0] - nn[0] * t, A0[1] - nn[1] * t), (B0[0] - nn[0] * t, B0[1] - nn[1] * t)
            ia1, ib1 = (A1[0] - nn[0] * t, A1[1] - nn[1] * t), (B1[0] - nn[0] * t, B1[1] - nn[1] * t)
            P.wall(ctx, A0, B0, za, zb, lk, 0.0, A1, B1)             # outside
            P.wall(ctx, ib0, ia0, za, zb, lk, 0.0, ib1, ia1)         # inside, facing in
            if ctx.full:
                P.wall(ctx, ia0, A0, za, zb, lk, 0.0, ia1, A1)       # its two edges
                P.wall(ctx, B0, ib0, za, zb, lk, 0.0, B1, ib1)
        A1, B1 = _ring_at([a, b], c, ks[-1])
        zt = ctx.base + top
        ia1, ib1 = (A1[0] - nn[0] * t, A1[1] - nn[1] * t), (B1[0] - nn[0] * t, B1[1] - nn[1] * t)
        ctx.s.quad((A1[0], A1[1], zt), (B1[0], B1[1], zt), (ib1[0], ib1[1], zt), (ia1[0], ia1[1], zt),
                   _UV0, (0.0, 0.1), (1.0, 0.1), (1.0, 0.0), lk)
    if not ctx.full:
        return
    bh = float(cr.get("beam_h", 0.7))
    blk = ctx.look(cr.get("beam_mat", "metal"), cr.get("beam_color", [0.55, 0.57, 0.6]))
    for zb_ in cr.get("beams", []):
        zb_ = float(zb_)
        k = _k(part, zb_)
        off = geom.offset(r, -float(cr.get("beam_in", 1.5)))
        ring = _ring_at(off if len(off) == n and geom._simple(off) else r, c, k)
        P.solid(ctx, ring, ctx.base + zb_ - bh, ctx.base + zb_, blk, top=False, under=True)
        m = len(ring)
        for j in range(m):
            P.wall(ctx, ring[(j + 1) % m], ring[j], ctx.base + zb_ - bh, ctx.base + zb_, blk)


def ptower_collide(ctx, part):
    r = P._clip_to_ring(ctx, P.region(ctx, part))
    P.coll_solid(ctx, r, ptower_top(part))


# ---------------------------------------------------------------------------------------------------- fins

def fins_top(part):
    return _f(part, "z1")


def fins_draw(ctx, part):
    r = P.region(ctx, part)
    n = len(r)
    step, dep, t = _f(part, "step", 3.0), _f(part, "depth", 0.6), _f(part, "t", 0.25)
    z0, z1 = ctx.z(_f(part, "z0")), ctx.base + _f(part, "z1")
    lk = ctx.look(part.get("mat", "metal"), part.get("color", "trim" if "trim" in ctx.colors else "wall"))
    only = part.get("edges")
    min_edge = _f(part, "min_edge", 0.0)
    k_top = _f(part, "k_top", 1.0)
    c = P._centroid(r)
    for j in range(n):
        a, b = r[j], r[(j + 1) % n]
        L, u, nn = geom.edge_frame(a, b)
        if (only is not None and j not in only) or L < max(min_edge, 1e-3) or L >= _f(part, "max_edge", 1e9):
            continue
        k = max(1, int(L // step))
        for i in range(k):
            f = (i + 0.5) / k
            p = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            ring = [(p[0] - u[0] * t / 2, p[1] - u[1] * t / 2), (p[0] + u[0] * t / 2, p[1] + u[1] * t / 2),
                    (p[0] + u[0] * t / 2 + nn[0] * dep, p[1] + u[1] * t / 2 + nn[1] * dep),
                    (p[0] - u[0] * t / 2 + nn[0] * dep, p[1] - u[1] * t / 2 + nn[1] * dep)]
            if geom.area(ring) < 0:
                ring = ring[::-1]
            top = _ring_at(ring, c, k_top) if abs(k_top - 1.0) > 1e-9 else None
            P.solid(ctx, ring, z0, z1, lk, rings=top)


def fins_collide(ctx, part):
    return None


# ---------------------------------------------------------------------------------------------------- mast

def mast_top(part):
    return _f(part, "z1")


def _point(ctx, part):
    fr = ctx.fr
    if part.get("at") == "centroid":
        return P._centroid(ctx.p)
    s = fr.anchor(part.get("anchor", "box")) + P._len(part.get("s"), fr.W, 0.0)
    d = P._len(part.get("d"), fr.D, fr.D / 2)
    return fr.xy(s, d)


def _poly_ring(c, r, sides, a0):
    return [(c[0] + r * math.cos(a0 + 2 * math.pi * j / sides), c[1] + r * math.sin(a0 + 2 * math.pi * j / sides))
            for j in range(sides)]


def mast_draw(ctx, part):
    c = _point(ctx, part)
    z0, z1 = _f(part, "z0"), _f(part, "z1")
    r0, r1 = _f(part, "r0", 1.0), _f(part, "r1", _f(part, "r0", 1.0))
    sides = int(part.get("sides", 4))
    if not ctx.full:
        sides = min(sides, int(part.get("lite_sides", 4)))
    a0 = ctx.fr.angle() + math.radians(_f(part, "rot", 45.0 if sides == 4 else 0.0))
    mat = part.get("mat", "metal")
    bands = part.get("stripes") or [part.get("color", "wall")]
    bh = _f(part, "stripe_h", z1 - z0)
    nb = max(1, int(math.ceil((z1 - z0) / max(bh, 0.1) - 1e-6)))
    if not ctx.full:
        nb = min(nb, int(part.get("lite_stripes", nb)))
        bh = (z1 - z0) / nb
    for i in range(nb):
        za, zb = z0 + i * bh, min(z1, z0 + (i + 1) * bh)
        ra = r0 + (r1 - r0) * (za - z0) / max(z1 - z0, 1e-6)
        rb = r0 + (r1 - r0) * (zb - z0) / max(z1 - z0, 1e-6)
        lk = ctx.look(mat, bands[i % len(bands)])
        lo, hi = _poly_ring(c, ra, sides, a0), _poly_ring(c, rb, sides, a0)
        P.solid(ctx, lo, ctx.z(za) if i == 0 else ctx.base + za, ctx.base + zb, lk, rings=hi, top=i == nb - 1)
    plk = ctx.look(part.get("platform_mat", "metal"), part.get("platform_color", [0.5, 0.5, 0.5]))
    for z, r in (part.get("platforms") or []) if ctx.full else []:
        z, r = float(z), float(r)
        P.solid(ctx, _poly_ring(c, r, sides, a0), ctx.base + z - 0.6, ctx.base + z, plk, under=True)
    for dish in (part.get("dishes") or []) if ctx.full else []:      # [z, r, bearing deg]: a drum antenna
        z, r, brg = (float(x) for x in dish)
        b = math.radians(brg)
        dx, dy = math.sin(b), math.cos(b)
        rr = r0 + (r1 - r0) * (z - z0) / max(z1 - z0, 1e-6)
        cc = (c[0] + dx * (rr + 0.4), c[1] + dy * (rr + 0.4))
        ring = [(cc[0] - dy * r, cc[1] + dx * r), (cc[0] + dy * r, cc[1] - dx * r),
                (cc[0] + dy * r + dx * 0.8, cc[1] - dx * r + dy * 0.8),
                (cc[0] - dy * r + dx * 0.8, cc[1] + dx * r + dy * 0.8)]
        if geom.area(ring) < 0:
            ring = ring[::-1]
        P.solid(ctx, ring, ctx.base + z - r, ctx.base + z + r, plk, under=True)


def mast_collide(ctx, part):
    c = _point(ctx, part)
    r = max(0.5, _f(part, "r0", 1.0))
    P.coll_solid(ctx, _poly_ring(c, r, 4, ctx.fr.angle() + math.pi / 4), mast_top(part))


# ---------------------------------------------------------------------------------------------------- figure

def figure_top(part):
    return max(float(z) for _, z in part["profile"])


def figure_draw(ctx, part):
    fr = ctx.fr
    q = dict(part)
    q.setdefault("clamp", False)
    q.setdefault("anchor", "box")
    if not ctx.full:            # (lite: every other ring of the profile, its top kept)
        prof = part["profile"]
        q["profile"] = prof[:-1:2] + [prof[-1]]
    P.revolve_draw(ctx, q)
    arms = part.get("arms")
    if not arms:
        return
    c, _ = P._revolve_centre(ctx, q)
    z, ln, drop = float(arms["z"]), float(arms.get("len", 3.0)), float(arms.get("drop", 1.0))
    t0, t1 = float(arms.get("t", 0.6)), float(arms.get("t_end", 0.4))
    sh = float(arms.get("shoulder", 1.0))
    spread = math.radians(float(arms.get("spread", 35.0)))     # from the sideways line towards the front
    lk = ctx.look(part.get("mat", "plaster"), part.get("color", "wall"))
    nx, ny = fr.n
    tx, ty = fr.t
    for sg in (-1.0, 1.0):
        dxy = (tx * sg * math.cos(spread) + nx * math.sin(spread), ty * sg * math.cos(spread) + ny * math.sin(spread))
        p0 = (c[0] + tx * sg * sh, c[1] + ty * sg * sh)
        p1 = (p0[0] + dxy[0] * ln, p0[1] + dxy[1] * ln)
        z0, z1 = ctx.base + z, ctx.base + z - drop
        px, py = -dxy[1], dxy[0]

        def sq(p, zz, t):
            return [(p[0] + (px * a + 0) * t / 2, p[1] + (py * a) * t / 2, zz + b * t / 2)
                    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        A, B = sq(p0, z0, t0), sq(p1, z1, t1)
        for k in range(4):
            pts = [A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]]
            mx = sum(p[0] for p in pts) / 4 - (p0[0] + p1[0]) / 2
            my = sum(p[1] for p in pts) / 4 - (p0[1] + p1[1]) / 2
            mz = sum(p[2] for p in pts) / 4 - (z0 + z1) / 2
            mb._face(ctx.s, pts, [_UV0, (0.3, 0.0), (0.3, 1.0), (0.0, 1.0)], lk, (mx, my, mz))
        mb._face(ctx.s, B[::-1], [_UV0] * 4, lk, dxy + (0.0,))


def figure_collide(ctx, part):
    q = dict(part)
    q.setdefault("clamp", False)
    q.setdefault("anchor", "box")
    c, _ = P._revolve_centre(ctx, q)
    r = max(0.5, max(float(x) for x, _ in part["profile"]))
    P.coll_solid(ctx, _poly_ring(c, r, 8, 0.0), figure_top(part))


# ---------------------------------------------------------------------------------------------------- belltower

def belltower_top(part):
    z = _f(part, "z1")
    for k in ("stage",):
        if part.get(k):
            z = max(z, float(part[k]["z1"]))
    zt = z
    if part.get("drum"):
        zt += float(part["drum"].get("h", 0.0))
    if part.get("dome"):
        zt += float(part["dome"]["rise"])
    if part.get("lantern"):
        zt += float(part["lantern"]["h"])
    if part.get("cross"):
        zt += float(part["cross"]["h"])
    return zt


def _sub(part, extra):
    q = {k: v for k, v in part.items() if k in ("anchor", "s", "d")}
    q.update(extra)
    return q


def belltower_draw(ctx, part):
    w = _f(part, "w", 6.0)
    shaft = _sub(part, {"w": w, "dep": w, "z1": _f(part, "z1"), "mat": part.get("mat", "plaster"),
                        "color": part.get("color", "wall"), "roof": "none"})
    if part.get("bands"):
        shaft.update(bands=part["bands"], floors=int(part.get("floors", 2)))
    P.box_draw(ctx, shaft)
    z = _f(part, "z1")
    dd = _f(part, "d", 0.0)
    if part.get("stage"):
        st = part["stage"]
        sw = float(st.get("w", w * 0.85))
        q = _sub(part, {"w": sw, "dep": sw, "d": dd + (w - sw) / 2, "z0": z, "z1": float(st["z1"]),
                        "mat": st.get("mat", part.get("mat", "plaster")), "color": st.get("color", part.get("color",
                                                                                                       "wall")),
                        "roof": "flat", "roof_mat": st.get("roof_mat", "roof_flat"),
                        "roof_color": st.get("roof_color", part.get("color", "wall"))})
        if st.get("bands"):
            q.update(bands=st["bands"], floors=1)
        P.box_draw(ctx, q)
        z = float(st["z1"])
    cd = dd + w / 2
    rev = _sub(part, {"d": cd, "clamp": False})
    if part.get("drum") and ctx.full:
        dr = part["drum"]
        h, r = float(dr.get("h", 1.5)), float(dr["r"])
        P.revolve_draw(ctx, dict(rev, segments=int(dr.get("sides", 8)), rot=22.5, mat=dr.get("mat", "plaster"),
                                 color=dr.get("color", part.get("color", "wall")), profile=[[r, z], [r, z + h]]))
        z += h
    if part.get("dome"):
        dm = part["dome"]
        r, rise = float(dm["r"]), float(dm["rise"])
        shape = {"dome": {"r": r, "z0": z, "rise": rise, "rings": int(dm.get("rings", 3))}}
        if dm.get("onion"):          # (a bulb: out past the drum, in to a point; lite: three rings)
            shape = {"profile": [[r, z], [r * 1.1, z + rise * 0.3], [r * 0.95, z + rise * 0.55],
                                 [r * 0.55, z + rise * 0.78], [r * 0.18, z + rise * 0.93], [0.0, z + rise]]}
            if not ctx.full:
                shape = {"profile": [[r, z], [r * 1.1, z + rise * 0.3], [r * 0.55, z + rise * 0.78],
                                     [0.0, z + rise]]}
        P.revolve_draw(ctx, dict(rev, segments=int(dm.get("sides", 8)), rot=22.5, mat=dm.get("mat", "roof_zinc"),
                                 color=dm.get("color", "roof"), **shape))
        z += float(dm["rise"])
    if part.get("lantern"):
        ln = part["lantern"]
        r, h = float(ln.get("r", 0.5)), float(ln["h"])
        P.revolve_draw(ctx, dict(rev, segments=int(ln.get("sides", 6)), mat=ln.get("mat", "plaster"),
                                 color=ln.get("color", part.get("color", "wall")),
                                 profile=[[r, z - 0.3], [r, z + h * 0.6], [r * 1.25, z + h * 0.7], [0.0, z + h]]))
        z += h
    if part.get("cross") and ctx.full:
        cs = part["cross"]
        h = float(cs["h"])
        lk = ctx.look(cs.get("mat", "metal"), cs.get("color", [0.25, 0.25, 0.25]))
        fr = ctx.fr
        s = fr.anchor(part.get("anchor", "facade")) + P._len(part.get("s"), fr.W, 0.0)
        t = 0.12
        P.solid(ctx, fr.rect(s - t, s + t, cd - t, cd + t), ctx.base + z - 0.2, ctx.base + z + h, lk)
        P.solid(ctx, fr.rect(s - h * 0.3, s + h * 0.3, cd - t, cd + t), ctx.base + z + h * 0.55,
                ctx.base + z + h * 0.55 + 2 * t, lk, under=True)


def belltower_collide(ctx, part):
    w = _f(part, "w", 6.0)
    s0, s1, d0, d1 = P.rect_of(ctx, _sub(part, {"w": w, "dep": w}))
    P.coll_solid(ctx, ctx.fr.rect(s0, s1, d0, d1), belltower_top(part))


PIECES = {
    "ptower": (ptower_draw, ptower_collide, ptower_top),
    "fins": (fins_draw, fins_collide, fins_top),
    "mast": (mast_draw, mast_collide, mast_top),
    "figure": (figure_draw, figure_collide, figure_top),
    "belltower": (belltower_draw, belltower_collide, belltower_top),
}
