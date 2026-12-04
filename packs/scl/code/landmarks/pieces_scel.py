"""Pieces of Santiago's airport (Arturo Merino Benitez, SCL: packs/scl/landmarks/scel_*.yaml).

Same contract as pieces.py (frame coordinates s along the facade, d into the building, heights z above the base).

  scel_roof  a roof of tilted strips over the footprint, clipped to it, with the glass that closes the gap between
             the roof and the eaves. z (eave height), amp (rise), axis s|d (the direction the profile runs along),
             lanes (n bands across it), and either `period` (m of one sine wave, adjacent lanes `alt` radians out of
             phase: the piers' wavy roofs) or none (one arch across the whole extent: the main hall's curved roof),
             `n` strips per wave or arch (default 6 / 10), mat + color (roof), glass + glass_color (the gaps).
  scel_jets  passenger boarding bridges: items [[s0, d0, s1, d1], ...], the root on the building (s from the
             footprint's left end, d as the frame's) and the cab at the aircraft; root_z, cab_z (tube bottom there),
             width, mat + color. Small details: left out of the lite lod.
"""
import math

from shapely.geometry import LineString, Polygon, box

from urbiq.landmarks import pieces as P
from urbiq.mesh import geom

EPS = 0.05


# ---------------------------------------------------------------------------------------------------- frame helpers

def _sd(fr, q):
    return (q[0] * fr.t[0] + q[1] * fr.t[1], fr.F - (q[0] * fr.n[0] + q[1] * fr.n[1]))


def _w(fr, s, d, z):
    x, y = fr.xy(s, d)
    return (x, y, z)


def _uvs(lk, s, d):
    mu, mv = P._tile_m(lk[0])
    return (s / mu, d / mv)


# ---------------------------------------------------------------------------------------------------- the roof

def _profile(part):
    """(zf(u, lane, u0, u1), the strip boundaries along u for the extent [u0, u1])."""
    z0, amp = float(part.get("z", 0.0)), float(part["amp"])
    per = part.get("period")
    alt = float(part.get("alt", math.pi))
    if per is None:
        n = max(2, int(part.get("n", 10)))

        def zf(u, k, u0, u1):
            return z0 + amp * math.sin(math.pi * min(1.0, max(0.0, (u - u0) / max(u1 - u0, 1e-6))))

        def cuts(u0, u1):
            return [u0 + (u1 - u0) * i / n for i in range(n + 1)]
        return zf, cuts
    per = float(per)
    n = max(3, int(part.get("n", 6)))

    def zf(u, k, u0, u1):
        return z0 + amp * 0.5 * (1.0 - math.cos(2.0 * math.pi * (u - u0) / per + k * alt))

    def cuts(u0, u1):
        m = max(1, math.ceil((u1 - u0) / (per / n) - 1e-9))
        return [u0 + (u1 - u0) * i / m for i in range(m + 1)]
    return zf, cuts


def _geometry(ctx, part):
    fr = ctx.fr
    sd = [_sd(fr, q) for q in ctx.p]
    axis = part.get("axis", "s")
    ia, ib = (0, 1) if axis == "s" else (1, 0)         # u: along the profile, v: across it (the lanes)
    us, vs = [p[ia] for p in sd], [p[ib] for p in sd]
    return sd, ia, ib, min(us), max(us), min(vs), max(vs)


def _frame_pt(fr, ia, u, v):
    return fr.xy(*((u, v) if ia == 0 else (v, u)))


def roof_draw(ctx, part):
    fr = ctx.fr
    z0 = float(part.get("z", 0.0))
    sd, ia, ib, u0, u1, v0, v1 = _geometry(ctx, part)
    poly = Polygon(sd).buffer(0)
    zf, cuts = _profile(part)
    ub = cuts(u0, u1)
    lanes = max(1, int(part.get("lanes", 1)))
    vb = [v0 + (v1 - v0) * i / lanes for i in range(lanes + 1)]
    if not ctx.full:                      # (lite: the roof as one flat lid)
        ub = [u0, u1]
    roof = ctx.look(part.get("mat", "lm_patina"), part.get("color", "roof"), (0.9, 0.9, 0.9))
    glass = ctx.look(part.get("glass", "lm_mirror"), part.get("glass_color", "wall"), (0.8, 0.85, 0.9))

    def lane_of(v):
        return min(lanes - 1, max(0, int((v - v0) / max((v1 - v0) / lanes, 1e-6))))

    def z_at(u, v, k=None):
        return zf(u, lane_of(v) if k is None else k, u0, u1)

    # the strips
    for k in range(lanes):
        for j in range(len(ub) - 1):
            cell = poly.intersection(box(*((ub[j], vb[k], ub[j + 1], vb[k + 1]) if ia == 0 else
                                           (vb[k], ub[j], vb[k + 1], ub[j + 1]))))
            for g in ([cell] if cell.geom_type == "Polygon" else [x for x in getattr(cell, "geoms", [])
                                                                    if x.geom_type == "Polygon"]):
                if g.area < 0.5:
                    continue
                pts, uv, xy = [], [], []
                for s, d in list(g.exterior.coords)[:-1]:
                    u, v = (s, d) if ia == 0 else (d, s)
                    x, y = fr.xy(s, d)
                    pts.append((x, y, ctx.base + z_at(u, v, k) if ctx.full else ctx.base + z0 + float(part["amp"]) * 0.5))
                    uv.append(_uvs(roof[0:1], s, d))
                    xy.append((x, y))
                if geom.area(xy) < 0:
                    pts, uv = pts[::-1], uv[::-1]
                ctx.s.poly(pts, uv, roof)
    if not ctx.full:
        return
    # the glass between the eaves and the roof, on every footprint edge
    n = len(sd)
    for i in range(n):
        a, b = sd[i], sd[(i + 1) % n]
        wa, wb = ctx.p[i], ctx.p[(i + 1) % n]
        ua, ub_ = a[ia], b[ia]
        ts = sorted({0.0, 1.0} | {(c - ua) / (ub_ - ua) for c in ub if abs(ub_ - ua) > 1e-9 and 0 < (c - ua) / (ub_ - ua) < 1})
        for t0, t1 in zip(ts, ts[1:]):
            p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            k = lane_of((p0[ib] + p1[ib]) / 2)
            za, zb = z_at(p0[ia], p0[ib], k), z_at(p1[ia], p1[ib], k)
            if max(za, zb) < z0 + EPS:
                continue
            x0, y0 = wa[0] + (wb[0] - wa[0]) * t0, wa[1] + (wb[1] - wa[1]) * t0
            x1, y1 = wa[0] + (wb[0] - wa[0]) * t1, wa[1] + (wb[1] - wa[1]) * t1
            L0 = math.hypot(x0 - wa[0], y0 - wa[1])
            L1 = math.hypot(x1 - wa[0], y1 - wa[1])
            mu, mv = P._tile_m(glass[0])
            ctx.s.quad((x0, y0, ctx.base + z0), (x1, y1, ctx.base + z0), (x1, y1, ctx.base + zb), (x0, y0, ctx.base + za),
                       (L0 / mu, z0 / mv), (L1 / mu, z0 / mv), (L1 / mu, zb / mv), (L0 / mu, za / mv), glass)
    # the glass between two lanes
    for k in range(1, lanes):
        v = vb[k]
        line = LineString([((u0 - 1, v) if ia == 0 else (v, u0 - 1)), ((u1 + 1, v) if ia == 0 else (v, u1 + 1))])
        cut = poly.intersection(line)
        for seg in ([cut] if cut.geom_type == "LineString" else [x for x in getattr(cut, "geoms", [])
                                                                   if x.geom_type == "LineString"]):
            cs = [(c[0] if ia == 0 else c[1]) for c in seg.coords]
            lo, hi = min(cs), max(cs)
            us = sorted({lo, hi} | {c for c in ub if lo < c < hi})
            for q0, q1 in zip(us, us[1:]):
                za0, za1 = zf(q0, k - 1, u0, u1), zf(q1, k - 1, u0, u1)
                zb0, zb1 = zf(q0, k, u0, u1), zf(q1, k, u0, u1)
                if max(abs(za0 - zb0), abs(za1 - zb1)) < EPS:
                    continue
                a3, b3 = _frame_pt(fr, ia, q0, v), _frame_pt(fr, ia, q1, v)
                mu, mv = P._tile_m(glass[0])
                for sg in (1, -1):         # (seen from both lanes)
                    pa = [(a3[0], a3[1], ctx.base + za0), (b3[0], b3[1], ctx.base + za1),
                          (b3[0], b3[1], ctx.base + zb1), (a3[0], a3[1], ctx.base + zb0)]
                    pa = pa if sg == 1 else pa[::-1]
                    ctx.s.quad(*pa, (0, 0), (1, 0), (1, 1), (0, 1), glass)


def roof_top(part):
    return float(part.get("z", 0.0)) + float(part["amp"])


# ---------------------------------------------------------------------------------------------------- boarding bridges

def _prism(ctx, ring, zb, zt, lk):
    """A box on the 4 corners of ring (ccw) with bottom heights zb and top heights zt per corner: 4 walls and a lid."""
    n = len(ring)
    mu, mv = P._tile_m(lk[0])
    u = 0.0
    for j in range(n):
        a, b = ring[j], ring[(j + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ctx.s.quad((a[0], a[1], zb[j]), (b[0], b[1], zb[(j + 1) % n]), (b[0], b[1], zt[(j + 1) % n]), (a[0], a[1], zt[j]),
                   (u / mu, zb[j] / mv), ((u + L) / mu, zb[(j + 1) % n] / mv),
                   ((u + L) / mu, zt[(j + 1) % n] / mv), (u / mu, zt[j] / mv), lk)
        u += L
    ctx.s.poly([(q[0], q[1], zt[j]) for j, q in enumerate(ring)], [(q[0] / mu, q[1] / mv) for q in ring], lk)


def jets_draw(ctx, part):
    fr = ctx.fr
    lk = ctx.look(part.get("mat", "lm_alu"), part.get("color", [0.80, 0.81, 0.82]))
    w = float(part.get("width", 2.4))
    zr, zc = float(part.get("root_z", 3.6)), float(part.get("cab_z", 2.6))
    h = float(part.get("height", 2.7))
    for s0, d0, s1, d1 in part["items"]:
        R = fr.xy(fr.smin + s0, d0)
        C = fr.xy(fr.smin + s1, d1)
        L = math.hypot(C[0] - R[0], C[1] - R[1])
        if L < 1.0:
            continue
        ux, uy = (C[0] - R[0]) / L, (C[1] - R[1]) / L
        px, py = -uy, ux
        b = ctx.base
        ring = [(R[0] - px * w / 2, R[1] - py * w / 2), (C[0] - px * w / 2, C[1] - py * w / 2),
                (C[0] + px * w / 2, C[1] + py * w / 2), (R[0] + px * w / 2, R[1] + py * w / 2)]
        _prism(ctx, ring, [b + zr, b + zc, b + zc, b + zr], [b + zr + h, b + zc + h, b + zc + h, b + zr + h], lk)
        cw, cl = 1.4 * w / 2 + 0.3, 1.7
        cab = [(C[0] + ux * cl - px * cw, C[1] + uy * cl - py * cw), (C[0] + ux * cl + px * cw, C[1] + uy * cl + py * cw),
               (C[0] - ux * cl + px * cw, C[1] - uy * cl + py * cw), (C[0] - ux * cl - px * cw, C[1] - uy * cl - py * cw)]
        cab = cab if geom.area(cab) > 0 else cab[::-1]
        _prism(ctx, cab, [b + zc - 0.2] * 4, [b + zc + h + 0.2] * 4, lk)
        leg = [(C[0] - ux * 0.3 - px * 0.3, C[1] - uy * 0.3 - py * 0.3), (C[0] - ux * 0.3 + px * 0.3, C[1] - uy * 0.3 + py * 0.3),
               (C[0] - ux * 0.9 + px * 0.3, C[1] - uy * 0.9 + py * 0.3), (C[0] - ux * 0.9 - px * 0.3, C[1] - uy * 0.9 - py * 0.3)]
        leg = leg if geom.area(leg) > 0 else leg[::-1]
        _prism(ctx, leg, [b] * 4, [b + zc - 0.2] * 4, lk)


def jets_top(part):
    return float(part.get("root_z", 3.6)) + float(part.get("height", 2.7))


def none_collide(ctx, part):
    return None


def roof_collide(ctx, part):
    """The roof's hull as a solid from the skirt to its crest, on the footprint's own ring (not simplified further, so a
    notch of the plan stays open); the eaves' glass and the wavy surface are not collided."""
    g = Polygon(P.region(ctx, dict(part, inset=0.0))).intersection(Polygon(ctx.p))
    polys = [g] if g.geom_type == "Polygon" else [x for x in getattr(g, "geoms", []) if x.geom_type == "Polygon"]
    if not polys:
        return
    ring = list(max(polys, key=lambda x: x.area).exterior.coords)[:-1]
    P.coll_solid(ctx, ring if geom.area(ring) > 0 else ring[::-1], roof_top(part))


PIECES = {
    "scel_roof": (roof_draw, roof_collide, roof_top),
    "scel_jets": (jets_draw, none_collide, jets_top),
}
