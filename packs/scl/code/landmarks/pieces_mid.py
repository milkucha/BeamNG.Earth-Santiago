"""Landmark pieces that map a landmark's own bands onto whole faces (task lm_mid: San Francisco, Biblioteca Nacional,
Castillo Hidalgo, Casa Central UC, GAM, Torre Telefónica, Divina Providencia).

Same contract as pieces.py (frame coordinates s / d, heights z above the base). A face takes a *skin*:

    "@material"                 a tile material, whole metres (packs/scl/sheets/tiles*.yaml)
    "band"                      a band stretched once over the face (its first bay to its last)
    {band, bay: k, n: 1, fit: whole|repeat|each, u: [g0, g1], v: [f0, f1], vrep: false, flip: false}
                                bays k .. k+n-1 of the band over the face (whole), as many consecutive bays as fit
                                (repeat, from bay k), or bay k alone repeated, one quad each (each); u / v: the
                                share of that range / of the band's height used; vrep: the band stacked in rows of
                                its own height up the face. Lite: `each` becomes one quad, vrep half the rows.

Skins are given per side of the front frame: {front, back, left, right, other} (a face is "front" when its
outward normal is within ~45 degrees of the frame's, and so on); `all` sets the default. Band skins are drawn in
their own colours, so their tint defaults to white; tile skins take `color`.

Piece types:
  shell     walls on a region (as pieces.region: ring, inset, on: rect) from z0 to z1 with skins by side, a lid
            (roof_mat / roof_color, `lid: false` for none), `under`: its underside (under_mat / under_color),
            `float`: its collision a closed slab from z0 to z1 (a roof over open plazas), not a solid to the ground
  crenels   battlements on the edges of a frame rectangle (clip: to the footprint): z, h, mw, gap, t
  extrude   a polygon of frame points `outline: [[s, d], ...]` (anchor for s), an edge may be bowed out by
            `bow: {edge: i, sag: m, n: segments}`; z0 to z1, skins by side (a bowed edge is one face for its skin),
            a lid, its top shrunk towards `top_inset` (m) for a batter (walls leaning in)
  stage     a square / rectangular tower stage centred at (anchor, s, d): w, dep (default w), z0, z1, skins (all
            four faces `skin` unless per side), cap {h, o, mat, color}: a cornice slab over it; `ngon: n` for a
            polygonal drum of circumradius w / 2 (skin on every side)
  gable     a gable roof on a frame rectangle (anchor, s, d, w, dep) with its eaves at z, rise, ridge width|depth,
            overhang, roof_mat / roof_color; ends: {lo: skin, hi: skin} for the two gable triangles (lo: the end at
            the low s or low d), each mapped from the eave line up (a band's lower `v` share is under the eave)
  decal     one quad of a band laid on a face plane, 4 cm proud: side front|back|left|right, at (the plane's d for
            front / back, s for left / right), c (its centre along the face: s for front / back, d for the sides),
            w, z0, z1, skin. Full lod only, no collision.
  slab      a horizontal slab over open ground (a canopy, a covered plaza's roof): a frame rectangle or region from
            z0 to z1 with its underside; tile `mat`; no collision unless `collide: true` (then a solid to the ground)
"""
import math

from urbiq import atlas
from urbiq.landmarks import pieces as P
from urbiq.mesh import building as mb
from urbiq.mesh import geom

PROUD_M = 0.04          # a decal stands this far in front of its face
_UV0 = (0.0, 0.0)
SIDES = ("front", "right", "back", "left")


# ---------------------------------------------------------------------------------------------------- skins

def _side_of(ctx, a, b):
    """front / right / back / left: the frame side the outward normal of wall a-b (ccw ring) faces."""
    L, _, nn = geom.edge_frame(a, b)
    n, t = ctx.fr.n, ctx.fr.t
    dn = nn[0] * n[0] + nn[1] * n[1]
    dt = nn[0] * t[0] + nn[1] * t[1]
    if abs(dn) >= abs(dt):
        return "front" if dn > 0 else "back"
    return "right" if dt > 0 else "left"


def skin_for(part, side):
    sk = part.get("skins") or {}
    if side in sk:
        return sk[side]
    if "other" in sk and side != "front":
        return sk["other"]
    return sk.get("all", part.get("skin", "@plaster"))


def _norm(spec):
    """A skin as a dict: {tile} or {band, bay, n, fit, v, flip}."""
    if isinstance(spec, str):
        if spec.startswith("@"):
            return {"tile": P.material(spec[1:])}
        return {"band": spec}
    q = dict(spec)
    if "tile" in q:
        q["tile"] = P.material(q["tile"].lstrip("@"))
    return q


def _tint(ctx, part, sp):
    if "color" in sp:
        return ctx.color(sp["color"])
    if "band" in sp:
        return ctx.color(part.get("band_color", [1.0, 1.0, 1.0]))
    return ctx.color(part.get("color", "wall"))


def face(ctx, part, pts, length, z0, z1, spec, u_at=None):
    """Walls along the polyline pts (ccw, outward on the right of travel... as the ring's own edges) from z0 to z1
    (absolute) in skin spec; u runs over the whole polyline (length m) so a bowed face takes one band."""
    sp = _norm(spec)
    tint = _tint(ctx, part, sp)
    if "tile" in sp:
        mu, mv = P._tile_m(sp["tile"])
        lk = (sp["tile"], tint)
        u = 0.0 if u_at is None else u_at
        vb, vt = (z0 - ctx.base) / mv, (z1 - ctx.base) / mv
        for a, b in zip(pts[:-1], pts[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 1e-6:
                continue
            ctx.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
                       (u / mu, vb), ((u + L) / mu, vb), ((u + L) / mu, vt), (u / mu, vt), lk)
            u += L
        return
    bd = atlas.band(sp["band"])
    if sp.get("vrep"):          # the band stacked: as many rows as its height fits in z0..z1 (lite: half as many)
        m = max(1, round((z1 - z0) / bd.h_m))
        if not ctx.full:
            m = max(1, round(m / 2))
        q = dict(sp, vrep=False)
        for i in range(m):
            face(ctx, part, pts, length, z0 + (z1 - z0) * i / m, z0 + (z1 - z0) * (i + 1) / m, q)
        return
    k = int(sp.get("bay", 0))
    fit = sp.get("fit", "whole")
    if fit == "each" and not ctx.full:      # lite: one quad (a one-bay band repeated, else bay k stretched)
        fit = "repeat" if bd.bays == 1 else "whole"
        sp = dict(sp, n=1)
    if fit == "each":           # bay k alone, repeated: one quad per repeat
        n = max(1, round(length / bd.bay_m))
        q = dict(sp, fit="whole", n=1)
        a, b = pts[0], pts[-1]
        if len(pts) == 2:
            for i in range(n):
                pa = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                pb = (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n)
                face(ctx, part, [pa, pb], length / n, z0, z1, q)
            return
        sp = q
        fit = "whole"
    if fit == "repeat":
        n = max(1, round(length / bd.bay_m))
    else:
        n = int(sp.get("n", 1)) if "n" in sp else (bd.bays if "bay" not in sp else 1)
    u0, u1 = k / bd.bays, (k + n) / bd.bays
    if "u" in sp:               # a share of that range
        g0, g1 = (float(x) for x in sp["u"])
        u0, u1 = u0 + (u1 - u0) * g0, u0 + (u1 - u0) * g1
    if sp.get("flip"):
        u0, u1 = u1, u0
    v0, v1 = bd.v
    f0, f1 = (float(x) for x in sp.get("v", (0.0, 1.0)))
    vb, vt = v0 + (v1 - v0) * f0, v0 + (v1 - v0) * f1
    lk = (bd.material, tint)
    s = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1e-6:
            continue
        ua, ub = u0 + (u1 - u0) * s / length, u0 + (u1 - u0) * (s + L) / length
        ctx.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
                   (ua, vb), (ub, vb), (ub, vt), (ua, vt), lk)
        s += L


def _roof_look(ctx, part):
    return ctx.look(part.get("roof_mat", "roof_flat"), part.get("roof_color", "roof" if "roof" in ctx.colors else None),
                    (0.55, 0.55, 0.55))


def walls(ctx, part, ring, z0, z1, groups=None):
    """Walls of ring (ccw) with skins by side. groups: [(first edge, edge count)] faces drawn as one (a bowed edge)."""
    n = len(ring)
    if groups is None:
        groups = [(j, 1) for j in range(n)]
    for j, c in groups:
        pts = [ring[(j + i) % n] for i in range(c + 1)]
        length = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:]))
        if length < 1e-6:
            continue
        mid = c // 2
        side = _side_of(ctx, pts[mid], pts[mid + 1])
        face(ctx, part, pts, length, z0, z1, skin_for(part, side))


# ---------------------------------------------------------------------------------------------------- shell

def shell_top(part):
    return float(part["z1"])


def shell_draw(ctx, part):
    r = P.region(ctx, part)
    z0, z1 = ctx.z(float(part.get("z0", 0.0))), ctx.base + float(part["z1"])
    walls(ctx, part, r, z0, z1)
    if part.get("lid", True):
        P.lid(ctx, r, z1, _roof_look(ctx, part))
    if part.get("under"):           # its underside (a roof over open ground)
        P.lid(ctx, r, z0, ctx.look(part.get("under_mat", "concrete"), part.get("under_color", "wall")), down=True)


def coll_float(ctx, ring, z0, z1):
    """A closed collision solid from z0 to z1 (absolute) with its bottom: a roof over open ground."""
    n = len(ring)
    lk = ("bne_urbiq_scl_plaster", (0.5, 0.5, 0.5))
    for j in range(n):
        a, b = ring[j], ring[(j + 1) % n]
        ctx.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1), _UV0, _UV0, _UV0, _UV0, lk)
    ctx.s.poly([(x, y, z1) for x, y in ring], [_UV0] * n, lk)
    ctx.s.poly([(x, y, z0) for x, y in ring[::-1]], [_UV0] * n, lk)


def shell_collide(ctx, part):
    r = P._clip_to_ring(ctx, P.region(ctx, part))
    if part.get("float"):
        coll_float(ctx, r, ctx.base + float(part.get("z0", 0.0)), ctx.base + float(part["z1"]))
        return
    P.coll_solid(ctx, r, shell_top(part))


# ---------------------------------------------------------------------------------------------------- extrude

def _outline(ctx, part):
    """(ring ccw, groups) of an extrude part in world metres."""
    fr = ctx.fr
    s0 = fr.anchor(part.get("anchor", "facade"))
    pts = [(s0 + float(s), float(d)) for s, d in part["outline"]]
    bow = part.get("bow")
    out, groups = [], []
    m = len(pts)
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % m]
        start = len(out)
        out.append(a)
        if bow and int(bow["edge"]) == i:
            k = max(2, int(bow.get("n", 8)) if ctx.full else max(2, int(bow.get("n", 8)) // 2))
            sag = float(bow["sag"])
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            # (the circle through a, b and the point sag m off the chord's middle)
            R = (L * L / 4 + sag * sag) / (2 * abs(sag))
            # outward of edge a->b in (s, d) space: rings are ccw in world; work in world after converting
            for q in range(1, k):
                f = q / k
                x = (f - 0.5) * L
                h = math.sqrt(max(R * R - x * x, 0.0)) - (R - abs(sag))
                out.append(("bow", a, b, f, math.copysign(h, sag)))
            groups.append((start, k))
        else:
            groups.append((start, 1))
    world = []
    for p in out:
        if p[0] == "bow":
            _, a, b, f, h = p
            wa, wb = fr.xy(*a), fr.xy(*b)
            L = math.hypot(wb[0] - wa[0], wb[1] - wa[1])
            ux, uy = (wb[0] - wa[0]) / L, (wb[1] - wa[1]) / L
            world.append((wa[0] + ux * f * L, wa[1] + uy * f * L, ux, uy, h))
        else:
            world.append(fr.xy(*p))
    ccw = geom.area([w[:2] for w in world]) > 0
    ring = []
    for w in world:
        if len(w) == 5:
            x, y, ux, uy, h = w
            nx, ny = (uy, -ux) if ccw else (-uy, ux)       # outward of the edge
            ring.append((x + nx * h, y + ny * h))
        else:
            ring.append(w)
    if not ccw:
        n = len(ring)
        ring = ring[::-1]
        groups = [((n - 1 - j - c) % n, c) for j, c in groups]
    return ring, groups


def extrude_top(part):
    return float(part["z1"])


def extrude_draw(ctx, part):
    ring, groups = _outline(ctx, part)
    z0, z1 = ctx.z(float(part.get("z0", 0.0))), ctx.base + float(part["z1"])
    ti = float(part.get("top_inset", 0.0))
    if ti > 0:
        top = P._inset_same(ring, ti)
        if top is not None:
            n = len(ring)
            for j in range(n):          # (a batter: tile skins only, the sides lean in)
                a, b = ring[j], ring[(j + 1) % n]
                sp = _norm(skin_for(part, _side_of(ctx, a, b)))
                lk = (sp.get("tile", "bne_urbiq_scl_plaster"), _tint(ctx, part, sp))
                P.wall(ctx, a, b, z0, z1, lk, 0.0, top[j], top[(j + 1) % n])
            if part.get("lid", True):
                P.lid(ctx, top, z1, _roof_look(ctx, part))
            return
    walls(ctx, part, ring, z0, z1, groups)
    if part.get("lid", True):
        P.lid(ctx, ring, z1, _roof_look(ctx, part))


def extrude_collide(ctx, part):
    ring, _ = _outline(ctx, part)
    P.coll_solid(ctx, ring, extrude_top(part))


# ---------------------------------------------------------------------------------------------------- stage

def _stage_ring(ctx, part, grow=0.0):
    fr = ctx.fr
    s = fr.anchor(part.get("anchor", "facade")) + P._len(part.get("s"), fr.W, 0.0)
    d = P._len(part.get("d"), fr.D, 0.0)
    w = float(part["w"]) + 2 * grow
    dep = float(part.get("dep", part["w"])) + 2 * grow
    if part.get("ngon"):
        n = int(part["ngon"])
        r = w / 2 / math.cos(math.pi / n) if part.get("flat_r") else w / 2
        c = fr.xy(s, d)
        a0 = fr.angle() + math.pi / n
        ring = [(c[0] + r * math.cos(a0 + 2 * math.pi * j / n), c[1] + r * math.sin(a0 + 2 * math.pi * j / n))
                for j in range(n)]
        return ring
    return fr.rect(s - w / 2, s + w / 2, d - dep / 2, d + dep / 2)


def stage_top(part):
    cap = part.get("cap") or {}
    return float(part["z1"]) + float(cap.get("h", 0.0))


def stage_draw(ctx, part):
    ring = _stage_ring(ctx, part)
    z0, z1 = ctx.z(float(part.get("z0", 0.0))), ctx.base + float(part["z1"])
    walls(ctx, part, ring, z0, z1)
    cap = part.get("cap")
    if cap and ctx.full:
        o = float(cap.get("o", 0.3))
        r2 = _stage_ring(ctx, part, o)
        lk = ctx.look(cap.get("mat", "trim"), cap.get("color", "trim" if "trim" in ctx.colors else None))
        P.solid(ctx, r2, z1, z1 + float(cap.get("h", 0.4)), lk, _roof_look(ctx, part) if cap.get("roof") else lk,
                under=True)
    elif cap:
        P.lid(ctx, ring, z1 + float(cap.get("h", 0.0)), _roof_look(ctx, part))
        walls(ctx, part, ring, z1, z1 + float(cap.get("h", 0.0)))
    elif part.get("lid", True):
        P.lid(ctx, ring, z1, _roof_look(ctx, part))


def stage_collide(ctx, part):
    P.coll_solid(ctx, _stage_ring(ctx, part), stage_top(part))


# ---------------------------------------------------------------------------------------------------- gable

def gable_top(part):
    return float(part["z"]) + float(part.get("rise", 2.0))


def gable_draw(ctx, part):
    s0, s1, d0, d1 = P.rect_of(ctx, part)
    fr = ctx.fr
    c, u, hl, hw = P._box_frame(ctx, s0, s1, d0, d1, part.get("ridge"))
    v = (-u[1], u[0])
    z_e = ctx.base + float(part["z"])
    rise = max(0.1, float(part.get("rise", 2.0)))
    e = float(part.get("overhang", 0.4))
    roof_lk = ctx.look(part.get("roof_mat", "roof_tile"), part.get("roof_color", "roof" if "roof" in ctx.colors
                                                                      else None), (0.6, 0.4, 0.3))
    mu, mv = P._tile_m(roof_lk[0])
    tan = rise / max(hw, 0.1)
    cos = math.cos(math.atan(tan))
    L, W = hl + e, hw + e
    zl, zr = z_e - e * tan, z_e + rise

    def Pt(s, t, z):
        return (c[0] + u[0] * s + v[0] * t, c[1] + u[1] * s + v[1] * t, z)
    for sg in (-1.0, 1.0):
        stz = [(-L, sg * W, zl), (L, sg * W, zl), (L, 0.0, zr), (-L, 0.0, zr)]
        uv = [(s / mu, (W - abs(t)) / cos / mv) for s, t, _ in stz]
        mb._face(ctx.s, [Pt(*q) for q in stz], uv, roof_lk, (0.0, 0.0, 1.0))
        if ctx.full and e > 0.05:       # the eave's underside
            q = [(-L, sg * hw, z_e - 0.02), (L, sg * hw, z_e - 0.02), (L, sg * W, zl - 0.02), (-L, sg * W, zl - 0.02)]
            mb._face(ctx.s, [Pt(*x) for x in q], [_UV0] * 4, roof_lk, (0.0, 0.0, -1.0))
    ends = part.get("ends") or {}
    # which end is "lo": the one at the lower s (ridge along s) or lower d (ridge along d)
    along_s = abs(u[0] * fr.t[0] + u[1] * fr.t[1]) > 0.5
    sgn_lo = -1.0 if (u[0] * fr.t[0] + u[1] * fr.t[1] > 0 if along_s else u[0] * -fr.n[0] + u[1] * -fr.n[1] > 0) else 1.0
    for sg in (-1.0, 1.0):
        spec = ends.get("lo" if sg == sgn_lo else "hi", part.get("end", "@plaster"))
        sp = _norm(spec)
        out = (u[0] * sg, u[1] * sg, 0.0)
        # the triangle, seen from outside: left eave corner, right eave corner, apex
        t_l, t_r = (hw, -hw) if sg > 0 else (-hw, hw)
        pts = [Pt(sg * hl, t_l, z_e), Pt(sg * hl, t_r, z_e), Pt(sg * hl, 0.0, zr)]
        tint = _tint(ctx, part, sp)
        if "tile" in sp:
            wu, wv = P._tile_m(sp["tile"])
            uv = [(0.0, (z_e - ctx.base) / wv), (2 * hw / wu, (z_e - ctx.base) / wv), (hw / wu, (zr - ctx.base) / wv)]
            mb._face(ctx.s, pts, uv, (sp["tile"], tint), out)
        else:
            bd = atlas.band(sp["band"])
            k = int(sp.get("bay", 0))
            n = int(sp.get("n", 1)) if "bay" in sp else bd.bays
            u0, u1 = k / bd.bays, (k + n) / bd.bays
            v0, v1 = bd.v
            f0, f1 = (float(x) for x in sp.get("v", (0.0, 1.0)))
            vb, vt = v0 + (v1 - v0) * f0, v0 + (v1 - v0) * f1
            uv = [(u0, vb), (u1, vb), ((u0 + u1) / 2, vt)]
            mb._face(ctx.s, pts, uv, (bd.material, tint), out)


def gable_collide(ctx, part):
    s0, s1, d0, d1 = P.rect_of(ctx, part)
    P.coll_solid(ctx, P._clip_to_ring(ctx, ctx.fr.rect(s0, s1, d0, d1)), gable_top(part))


# ---------------------------------------------------------------------------------------------------- decal

def decal_top(part):
    return float(part["z1"])


def decal_draw(ctx, part):
    if not ctx.full:
        return
    fr = ctx.fr
    side = part.get("side", "front")
    at = float(part.get("at", 0.0))
    c = float(part.get("c", 0.0))
    w = float(part["w"])
    if side in ("front", "back"):
        c += fr.anchor(part.get("anchor", "facade"))
    else:
        at += fr.anchor(part.get("anchor", "facade"))
    z0, z1 = ctx.base + float(part.get("z0", 0.0)), ctx.base + float(part["z1"])
    if side == "front":
        a, b = fr.xy(c - w / 2, at - PROUD_M), fr.xy(c + w / 2, at - PROUD_M)
    elif side == "back":
        a, b = fr.xy(c + w / 2, at + PROUD_M), fr.xy(c - w / 2, at + PROUD_M)
    elif side == "right":
        a, b = fr.xy(at + PROUD_M, c - w / 2), fr.xy(at + PROUD_M, c + w / 2)
    else:
        a, b = fr.xy(at - PROUD_M, c + w / 2), fr.xy(at - PROUD_M, c - w / 2)
    face(ctx, part, [a, b], w, z0, z1, part.get("skin"))


def _none(ctx, part):
    return None


# ---------------------------------------------------------------------------------------------------- slab

def slab_top(part):
    return float(part["z1"])


def _slab_ring(ctx, part):
    if part.get("on", "rect") == "rect":
        s0, s1, d0, d1 = P.rect_of(ctx, part)
        return ctx.fr.rect(s0, s1, d0, d1)
    return P.region(ctx, part)


def slab_draw(ctx, part):
    r = _slab_ring(ctx, part)
    lk = ctx.look(part.get("mat", "concrete"), part.get("color", "wall"))
    P.solid(ctx, r, ctx.base + float(part["z0"]), ctx.base + float(part["z1"]), lk, _roof_look(ctx, part),
            under=True)


def slab_collide(ctx, part):
    if part.get("collide_solid"):
        P.coll_solid(ctx, P._clip_to_ring(ctx, _slab_ring(ctx, part)), slab_top(part))


# ---------------------------------------------------------------------------------------------------- crenels

def crenels_top(part):
    return float(part["z"]) + float(part.get("h", 1.0))


def crenels_draw(ctx, part):
    """Battlements along the edges of a frame rectangle (clipped to the footprint when `clip`): mw wide, gap
    apart, t thick, h tall from z (the merlons piece's, on a rectangle)."""
    s0, s1, d0, d1 = P.rect_of(ctx, part)
    r = ctx.fr.rect(s0, s1, d0, d1)
    if part.get("clip"):
        r = P._clip_to_ring(ctx, r)
    z0 = ctx.base + float(part["z"])
    z1 = z0 + float(part.get("h", 1.0))
    mw, gap, t = float(part.get("mw", 1.0)), float(part.get("gap", 0.8)), float(part.get("t", 0.5))
    lk = ctx.look(part.get("mat", "brick"), part.get("color", "wall"))
    n = len(r)
    for j in range(n):
        a, b = r[j], r[(j + 1) % n]
        L, u, nn = geom.edge_frame(a, b)
        k = int((L - t * 2 + gap) // (mw + gap))
        if k < 1:
            continue
        free = L - k * mw - (k - 1) * gap
        for i in range(k):
            o = free / 2 + i * (mw + gap)
            p0 = (a[0] + u[0] * o, a[1] + u[1] * o)
            p1 = (p0[0] + u[0] * mw, p0[1] + u[1] * mw)
            ring = [p0, p1, (p1[0] - nn[0] * t, p1[1] - nn[1] * t), (p0[0] - nn[0] * t, p0[1] - nn[1] * t)]
            P.solid(ctx, ring, z0, z1, lk)


PIECES = {
    "crenels": (crenels_draw, _none, crenels_top),
    "shell": (shell_draw, shell_collide, shell_top),
    "extrude": (extrude_draw, extrude_collide, extrude_top),
    "stage": (stage_draw, stage_collide, stage_top),
    "gable": (gable_draw, gable_collide, gable_top),
    "decal": (decal_draw, _none, decal_top),
    "slab": (slab_draw, slab_collide, slab_top),
}
