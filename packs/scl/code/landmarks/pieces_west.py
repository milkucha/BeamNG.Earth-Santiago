"""Pieces of the western landmarks (Estacion Central, La Moneda, the Centro's palaces, Torre Entel, the Catedral),
drawn with their own bands (packs/scl/sheets/bne_urbiq_scl_lm_west_*.yaml). Type names start with w_ so they cannot clash
with other modules' pieces. Same contract as pieces.py: draw(ctx, part) for full / lite, collide(ctx, part) a closed
solid (or nothing), top(part). `back: true` on a part measures its d from the back of the footprint (resolve()).
YAML note: write the key `on` quoted ("on": rect): unquoted, YAML reads it as the boolean true.

  w_walls       banded walls on a region, storey by storey, each side of the frame (front / back / left / right) with
              its own bands: storeys [h, ...], faces {front|back|left|right|sides|all: [band per storey, ...]}
              ("@tile" for a tile), plain (the tile of short edges and the skirt), cornice {h, o, mat, color},
              parapet (m of plain wall over the storeys), lid (true: a flat roof), roof_mat, roof_color
  w_shed        an iron train shed on a rectangle of the frame: a gable roof (eave, ridge, overhang) over open ends,
              its top (roof_mat) and underside (under_mat) tiles, a lattice gable at each end (gable_band: the whole
              elevation as one band, bays 1) with an arched opening (arch {spring, crown}), the same lattice as
              trusses every `bay` m, iron columns (column {c, mat, color}) under the eaves
  w_slab        a flat shape standing on a facade plane: outline [[s, z], ...] (s from the part's s), d its front,
              t its thickness; its front and back faces one band (bays 1: the band's whole width over the outline's
              width) or a tile (mat)
  w_drum        an upright prism of `segments` sides (a cylinder, a frustum with r_top) at a frame point or the
              footprint's centroid; walls a band round it (whole bays) or a tile; lid / under faces
  w_balustrade  a low wall along edges of a region (front, back, left, right, sides or all) at z: h, t, band
  w_colonnade   n round columns (sides-gons) in a row along s: base and capital blocks, an entablature
Sizes and anchors as pieces.py's rectangles (anchor, s, d, w, dep; "NN%", "box", "facade").
"""
import math

from urbiq import atlas
from urbiq.landmarks import pieces as pc
from urbiq.mesh import building as mb
from urbiq.mesh import geom

_UV0 = (0.0, 0.0)
SIDES = ("front", "back", "left", "right")


# ---------------------------------------------------------------------------------------------------- helpers

def _band(name):
    return atlas.band(name)


def side_of(fr, nrm) -> str:
    """front / back / left / right of an outward edge normal in frame fr."""
    c = nrm[0] * fr.n[0] + nrm[1] * fr.n[1]
    if c > 0.7:
        return "front"
    if c < -0.7:
        return "back"
    return "right" if nrm[0] * fr.t[0] + nrm[1] * fr.t[1] > 0 else "left"


def _bands_for(part, side):
    b = part.get("faces") or {}
    for k in (side, "sides" if side in ("left", "right") else None, "all"):
        if k and k in b:
            v = b[k]
            return [v] if isinstance(v, str) else list(v)
    return None


def band_quad(ctx, a, b, z0, z1, name, tint, plain_tint=None, u_off=0.0):
    """One wall quad a-b from z0 to z1 (absolute) of band `name` over a whole number of its bays (from bay u_off
    on), or of tile "@name" in whole repeats."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 1e-6 or z1 - z0 < 1e-6:
        return
    if name.startswith("@"):
        mat = pc.material(name[1:])
        mu, mv = pc._tile_m(mat)
        nu, nv = float(max(1, round(L / mu))), float(max(1, round((z1 - z0) / mv)))
        ctx.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
                   (0.0, 0.0), (nu, 0.0), (nu, nv), (0.0, nv), (mat, plain_tint or tint))
        return
    bd = _band(name)
    n = max(1, round(L / bd.bay_m))
    u0 = u_off / bd.bays
    u1 = u0 + n / bd.bays
    vb, vt = bd.v
    ctx.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
               (u0, vb), (u1, vb), (u1, vt), (u0, vt), (bd.material, tint))


def face_sz(ctx, d, pts, look, out, band=None, box=None):
    """A planar polygon in the frame's plane at depth d: pts [(s, z abs), ...] (any simple shape), facing the street
    (out=+1) or into the building (out=-1). UV: the band's slot over box (s0, z0, s1, z1) (default the polygon's
    bounds), or the tile's metres."""
    fr = ctx.fr
    if geom.area(pts) < 0:
        pts = pts[::-1]
    tris = geom.triangulate(pts)
    if not tris:
        return
    if band is not None:
        bd = _band(band)
        s0, z0, s1, z1 = box or (min(p[0] for p in pts), min(p[1] for p in pts),
                                 max(p[0] for p in pts), max(p[1] for p in pts))
        vb, vt = bd.v
        e = 0.6 / 512.0

        def uv(p):
            fu = (p[0] - s0) / max(s1 - s0, 1e-6)
            fv = min(max((p[1] - z0) / max(z1 - z0, 1e-6), 0.0), 1.0)
            return (fu, vb + e + (vt - vb - 2 * e) * fv)
        lk = (bd.material, look[1])
    else:
        mu, mv = pc._tile_m(look[0])

        def uv(p):
            return (p[0] / mu, (p[1] - ctx.base) / mv)
        lk = look
    P = [(*fr.xy(s, d), z) for s, z in pts]
    U = [uv(p) for p in pts]
    # (s, z) counter-clockwise faces -d (towards the street) when t x up = n... check with the frame's handedness
    flip = out < 0
    for i, j, k in tris:
        if flip:
            ctx.s.tri(P[i], P[k], P[j], U[i], U[k], U[j], lk)
        else:
            ctx.s.tri(P[i], P[j], P[k], U[i], U[j], U[k], lk)


def resolve(ctx, part):
    """part with `back: true` turned round: its d (and dep) measured from the back of the footprint's extent, so a
    block on the rear front (La Moneda's north) is written like one on the main front."""
    if not part.get("back"):
        return part
    fr = ctx.fr
    q = dict(part)
    d = pc._len(part.get("d"), fr.D, 0.0)
    dep = pc._len(part.get("dep"), fr.D, float(part.get("t", 1.0)))
    q["d"] = fr.D - d - dep
    q["dep"] = dep
    q.pop("back")
    return q


def _ring_edges(ring):
    n = len(ring)
    return [(ring[j], ring[(j + 1) % n], geom.edge_frame(ring[j], ring[(j + 1) % n])) for j in range(n)]


# ---------------------------------------------------------------------------------------------------- walls

def _storeys(part):
    return [float(h) for h in part.get("storeys", [4.0])]


def walls_top(part):
    return float(part.get("z0", 0.0)) + sum(_storeys(part)) + float(part.get("parapet", 0.0))


def walls_draw(ctx, part):
    part = resolve(ctx, part)
    r = pc.region(ctx, part)
    if r is None or len(r) < 3:
        return
    z0 = float(part.get("z0", 0.0))
    hs = _storeys(part)
    tint = ctx.color(part.get("color", "wall"))
    ptint = ctx.color(part.get("plain_color", part.get("color", "wall")))
    plain = ctx.look(part.get("plain", "plaster"), part.get("plain_color", part.get("color", "wall")))
    min_edge = float(part.get("min_edge", 2.5))
    zs = [ctx.base + z0]
    for h in hs:
        zs.append(zs[-1] + h)
    z_top = zs[-1]
    par = float(part.get("parapet", 0.0))
    lite = not ctx.full
    for a, b, (L, _u, nrm) in _ring_edges(r):
        if L < 1e-6:
            continue
        names = _bands_for(part, side_of(ctx.fr, nrm)) if L >= min_edge else None
        bottom = ctx.z(z0)
        if bottom < zs[0] - 1e-6:
            pc.wall(ctx, a, b, bottom, zs[0], plain)
        if not names:
            pc.wall(ctx, a, b, zs[0], z_top + par, plain)
            continue
        if lite and part.get("lite_merge", True) and len(hs) > 2:
            # (lite: the first storey, then one quad of the upper band over the rest)
            band_quad(ctx, a, b, zs[0], zs[1], names[0], tint, ptint)
            band_quad(ctx, a, b, zs[1], z_top, names[min(1, len(names) - 1)], tint, ptint)
        else:
            for i in range(len(hs)):
                band_quad(ctx, a, b, zs[i], zs[i + 1], names[min(i, len(names) - 1)], tint, ptint)
        if par > 0:
            pc.wall(ctx, a, b, z_top, z_top + par, plain)
    co = part.get("cornice")
    if co and (ctx.full or co.get("lite", True)):
        h, o = float(co.get("h", 0.6)), float(co.get("o", 0.4))
        zc = z_top
        q = geom.offset(r, o)
        if len(q) == len(r) and geom._simple(q):
            lk = ctx.look(co.get("mat", "trim"), co.get("color", "trim" if "trim" in ctx.colors else "wall"))
            pc.solid(ctx, q, zc - h, zc, lk, under=True)
    if part.get("lid", True):
        rl = ctx.look(part.get("roof_mat", "roof_flat"), part.get("roof_color", "roof" if "roof" in ctx.colors
                                                                    else None), (0.55, 0.55, 0.55))
        pc.lid(ctx, r, z_top + par, rl)


def walls_collide(ctx, part):
    r = pc._clip_to_ring(ctx, pc.region(ctx, resolve(ctx, part)))
    pc.coll_solid(ctx, r, walls_top(part))


# ---------------------------------------------------------------------------------------------------- shed

def _shed_dims(ctx, part):
    s0, s1, d0, d1 = pc.rect_of(ctx, part)
    eave, ridge = float(part["eave"]), float(part["ridge"])
    e = float(part.get("overhang", 0.6))
    return s0, s1, d0, d1, eave, ridge, e


def shed_top(part):
    return float(part["ridge"])


def _arch(part, eave):
    a = part.get("arch") or {}
    cd, ed = float(a.get("crown_d", 2.4)), float(a.get("eave_d", 3.0))
    hwid, drop = float(a.get("haunch_w", 3.0)), float(a.get("drop", 1.4))
    return cd, ed, hwid, drop, eave - ed - drop


def gable_bottom(x, hw, eave, ridge, cd, ed, hwid, drop):
    """The lattice gable's lower edge at x m from its middle (packs/scl/code/bands/lm_west_ec.py draws the same
    curve): the roof line less a depth growing from cd at the apex to ed at the eaves, dropping `drop` more over the
    last hwid m into the column heads."""
    ax = min(abs(x), hw)
    tan = (ridge - eave) / max(hw, 0.1)
    z = ridge - tan * ax - cd - (ed - cd) * (ax / hw) ** 2
    h = min(max((ax - (hw - hwid)) / max(hwid, 1e-6), 0.0), 1.0)
    return z - drop * (1 - math.sqrt(max(1 - h * h, 0.0)))


def _gable_profile(part, sm, hw, e, eave, ridge, base, k):
    """Stations [(s, z_top, z_bottom)] across a gable / truss (denser towards the haunches)."""
    tan = (ridge - eave) / max(hw, 0.1)
    cd, ed, hwid, drop, spring = _arch(part, eave)
    xs = ([-(hw + e)] if e > 0.05 else []) + [-hw * math.cos(math.pi * i / k) for i in range(k + 1)] +         ([hw + e] if e > 0.05 else [])
    out = []
    for x in xs:
        zt = ridge - tan * abs(x)
        zb = gable_bottom(x, hw, eave, ridge, cd, ed, hwid, drop) if abs(x) <= hw + 1e-9 else spring
        out.append((sm + x, base + zt, base + min(zb, zt - 0.3)))
    return out


def _gable(ctx, part, prof, d, t, band, look, iron):
    """A lattice gable / truss: its front and back faces (the band over the whole elevation), the arch's soffit."""
    top = [(s, zt) for s, zt, _ in prof]
    bot = [(s, zb) for s, _, zb in prof]
    pts = bot + top[::-1]
    box = (prof[0][0], min(z for _, _, z in prof), prof[-1][0], max(z for _, z, _ in prof))
    face_sz(ctx, d, pts, look, +1, band=band, box=box)
    face_sz(ctx, d + t, pts, look, -1, band=band, box=box)
    fr = ctx.fr
    for (sa, za), (sb, zb) in zip(bot, bot[1:]):           # the soffit, facing down
        a0, b0 = fr.xy(sa, d), fr.xy(sb, d)
        a1, b1 = fr.xy(sa, d + t), fr.xy(sb, d + t)
        mb._face(ctx.s, [(*a0, za), (*b0, zb), (*b1, zb), (*a1, za)], [_UV0, (0.3, 0.0), (0.3, 0.1), (0.0, 0.1)],
                 iron, (-(zb - za) * fr.t[0], -(zb - za) * fr.t[1], -(sb - sa)))


def shed_draw(ctx, part):
    fr = ctx.fr
    s0, s1, d0, d1, eave, ridge, e = _shed_dims(ctx, part)
    sm, hw = (s0 + s1) / 2, (s1 - s0) / 2
    tan = (ridge - eave) / max(hw, 0.1)
    roof = ctx.look(part.get("roof_mat", "roof_zinc"), part.get("roof_color", "roof" if "roof" in ctx.colors
                                                                else None), (0.4, 0.4, 0.4))
    under = ctx.look(part.get("under_mat", part.get("roof_mat", "roof_zinc")), part.get("under_color", "iron"))
    iron = ctx.look(part.get("iron_mat", "metal"), part.get("iron_color", "iron"))
    th = float(part.get("thick", 0.35))
    base = ctx.base
    da, db = d0 - e, d1 + e
    W = hw + e
    zl = base + eave - e * tan
    zr = base + ridge
    mu, mv = pc._tile_m(roof[0])
    umu, umv = pc._tile_m(under[0])
    slope = math.hypot(W, zr - zl)
    for sg in (-1.0, 1.0):
        # the top (eave to ridge, up the slope = v up) and the underside, th below it
        P = lambda d, x, z: (*fr.xy(sm + sg * x, d), z)  # noqa: E731
        top = [P(da, W, zl), P(db, W, zl), P(db, 0.0, zr), P(da, 0.0, zr)]
        uvt = [(da / mu, 0.0), (db / mu, 0.0), (db / mu, slope / mv), (da / mu, slope / mv)]
        outn = (fr.t[0] * sg * (zr - zl), fr.t[1] * sg * (zr - zl), W)
        mb._face(ctx.s, top, uvt, roof, outn)
        bot = [(p[0], p[1], p[2] - th) for p in top]
        uvb = [(da / umu, 0.0), (db / umu, 0.0), (db / umu, slope / umv), (da / umu, slope / umv)]
        mb._face(ctx.s, bot, uvb, under, (-outn[0], -outn[1], -outn[2]))
        # the eave's edge
        a, b = fr.xy(sm + sg * W, da), fr.xy(sm + sg * W, db)
        mb._face(ctx.s, [(*a, zl - th), (*b, zl - th), (*b, zl), (*a, zl)], [_UV0, (1.0, 0.0), (1.0, 0.1), (0.0, 0.1)],
                 iron, (fr.t[0] * sg, fr.t[1] * sg, 0.0))
    k = int(part.get("arch_segments", 10)) if ctx.full else max(4, int(part.get("arch_segments", 10)) // 2)
    band = part.get("gable_band")
    gl = ctx.look(part.get("gable_mat", "metal"), part.get("gable_color", "iron"))
    gt = float(part.get("gable_t", 0.8))
    prof = _gable_profile(part, sm, hw, e, eave, ridge, base, k)
    ends = part.get("ends", ["front", "back"])
    if "front" in ends:
        _gable(ctx, part, prof, da, gt, band, gl, iron)
    if "back" in ends:
        _gable(ctx, part, [(2 * sm - s, a, b) for s, a, b in prof[::-1]], db - gt, gt, band, gl, iron)
    # columns under the eaves and the trusses between them (full lod)
    col = part.get("column") or {}
    c = float(col.get("c", 0.6))
    bay = float(part.get("bay", 10.0))
    n = max(1, round((d1 - d0) / bay))
    z_col = base + _arch(part, eave)[4]
    cl = ctx.look(col.get("mat", part.get("iron_mat", "metal")), col.get("color", part.get("iron_color", "iron")))
    tr = part.get("truss") or {}
    kt = max(4, k - 2)
    tprof = _gable_profile(part, sm, hw, -0.0, eave, ridge, base, kt)
    tprof = [(s, zt - th, zb) for s, zt, zb in tprof]
    tt = float(tr.get("t", 0.35))
    tl = ctx.look(part.get("gable_mat", "metal"), tr.get("color", part.get("gable_color", "iron")))
    for i in range(n + 1):
        d = d0 + (d1 - d0) * i / n
        for sg in (-1.0, 1.0):
            if not ctx.full and 0 < i < n:
                continue
            x = sm + sg * (hw - c / 2 - float(col.get("inset", 0.3)))
            octo(ctx, fr.xy(x, d), c / 2, ctx.bottom, z_col, cl, 8 if ctx.full else 4)
        if ctx.full and tr.get("band", band) and 0 < i < n and tr.get("every", 1) and i % int(tr.get("every", 1)) == 0:
            _gable(ctx, part, tprof, d - tt / 2, tt, tr.get("band", band), tl, iron)


def octo(ctx, c, r, z0, z1, lk, n=8):
    """An upright n-gon prism (no lid): a column."""
    mu, mv = pc._tile_m(lk[0])
    pts = [(c[0] + r * math.cos(2 * math.pi * (j + 0.5) / n), c[1] + r * math.sin(2 * math.pi * (j + 0.5) / n))
           for j in range(n)]
    u = 0.0
    for j in range(n):
        a, b = pts[j], pts[(j + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ctx.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
                   (u / mu, (z0 - ctx.base) / mv), ((u + L) / mu, (z0 - ctx.base) / mv),
                   ((u + L) / mu, (z1 - ctx.base) / mv), (u / mu, (z1 - ctx.base) / mv), lk)
        u += L


def shed_collide(ctx, part):
    s0, s1, d0, d1, eave, ridge, e = _shed_dims(ctx, part)
    r = pc._clip_to_ring(ctx, ctx.fr.rect(s0, s1, d0, d1))
    pc.coll_solid(ctx, r, eave)
    # (the roof: a gable prism over the eave; closed but for its bottom, which the box below closes)
    fr = ctx.fr
    sm, hw = (s0 + s1) / 2, (s1 - s0) / 2
    lk = ("bne_urbiq_scl_plaster", (0.5, 0.5, 0.5))
    z0, z1 = ctx.base + eave, ctx.base + ridge
    A, B = fr.xy(sm - hw, d0), fr.xy(sm + hw, d0)
    C, D = fr.xy(sm + hw, d1), fr.xy(sm - hw, d1)
    M0, M1 = fr.xy(sm, d0), fr.xy(sm, d1)
    mb._face(ctx.s, [(*A, z0), (*B, z0), (*M0, z1)], [_UV0] * 3, lk, (fr.n[0], fr.n[1], 0.0))
    mb._face(ctx.s, [(*D, z0), (*C, z0), (*M1, z1)], [_UV0] * 3, lk, (-fr.n[0], -fr.n[1], 0.0))
    for P0, P1, sg in ((A, D, -1.0), (B, C, 1.0)):
        Q0, Q1 = (M0, M1)
        mb._face(ctx.s, [(*P0, z0), (*P1, z0), (*Q1, z1), (*Q0, z1)], [_UV0] * 4, lk,
                 (fr.t[0] * sg, fr.t[1] * sg, 1.0))
    mb._face(ctx.s, [(*A, z0), (*B, z0), (*C, z0), (*D, z0)], [_UV0] * 4, lk, (0.0, 0.0, -1.0))


# ---------------------------------------------------------------------------------------------------- slab

def _slab_pts(ctx, part):
    fr = ctx.fr
    s = fr.anchor(part.get("anchor", "facade")) + pc._len(part.get("s"), fr.W, 0.0)
    k = float(part.get("scale", 1.0))
    return [(s + float(x) * k, ctx.base + float(z)) for x, z in part["outline"]]


def slab_top(part):
    return max(float(z) for _, z in part["outline"])


def slab_draw(ctx, part):
    fr = ctx.fr
    pts = _slab_pts(ctx, part)
    if geom.area(pts) < 0:
        pts = pts[::-1]
    d = pc._len(part.get("d"), fr.D, 0.0)
    t = float(part.get("t", 0.4))
    band = part.get("band")
    lk = ctx.look(part.get("mat", "metal"), part.get("color", "wall"))
    face_sz(ctx, d, pts, lk, +1, band=band)
    if part.get("back", True):
        face_sz(ctx, d + t, pts, lk, -1, band=band)
    if ctx.full or part.get("edges_lite", False):
        el = ctx.look(part.get("edge_mat", part.get("mat", "metal")), part.get("edge_color", part.get("color", "wall")))
        n = len(pts)
        for j in range(n):            # the rim, facing out of the outline (ccw in (s, z))
            (sa, za), (sb, zb) = pts[j], pts[(j + 1) % n]
            if math.hypot(sb - sa, zb - za) < 1e-6:
                continue
            a0, b0, a1, b1 = fr.xy(sa, d), fr.xy(sb, d), fr.xy(sa, d + t), fr.xy(sb, d + t)
            out = ((zb - za) * fr.t[0], (zb - za) * fr.t[1], -(sb - sa))
            mb._face(ctx.s, [(*a0, za), (*b0, zb), (*b1, zb), (*a1, za)], [_UV0, (0.2, 0.0), (0.2, 0.2), (0.0, 0.2)],
                     el, out)


def slab_collide(ctx, part):
    if not part.get("solid", False):
        return
    pts = _slab_pts(ctx, part)
    s0, s1 = min(p[0] for p in pts), max(p[0] for p in pts)
    d = pc._len(part.get("d"), ctx.fr.D, 0.0)
    t = max(float(part.get("t", 0.4)), 0.5)
    pc.coll_solid(ctx, ctx.fr.rect(s0, s1, d, d + t), max(slab_top(part), float(part.get("collide_top", 0.0))))


# ---------------------------------------------------------------------------------------------------- drum

def _drum_centre(ctx, part):
    fr = ctx.fr
    if part.get("at") == "centroid":
        return pc._centroid(ctx.p)
    s = fr.anchor(part.get("anchor", "facade")) + pc._len(part.get("s"), fr.W, 0.0)
    d = pc._len(part.get("d"), fr.D, fr.D / 2)
    return fr.xy(s, d)


def drum_top(part):
    return float(part["z1"]) + abs(float(part.get("tilt", 0.0)))


def drum_ring(c, r, n, a0):
    return [(c[0] + r * math.cos(a0 + 2 * math.pi * j / n), c[1] + r * math.sin(a0 + 2 * math.pi * j / n))
            for j in range(n)]


def drum_draw(ctx, part):
    if part.get("collide_only"):
        return
    c = _drum_centre(ctx, part)
    r0 = float(part["r"])
    r1 = float(part.get("r_top", r0))
    n = int(part.get("segments", 16))
    if not ctx.full:
        n = max(int(part.get("lite_segments", 6)), n // 2)
    z0, z1 = ctx.z(float(part.get("z0", 0.0))), ctx.base + float(part["z1"])
    a0 = ctx.fr.angle() + math.radians(float(part.get("rot", 0.0))) + math.pi / n
    b = drum_ring(c, r0, n, a0)
    t = drum_ring(c, r1, n, a0)
    tint = ctx.color(part.get("color", "wall"))
    name = part.get("band")
    if name:
        bd = _band(name)
        circ = 2 * math.pi * max(r0, r1)
        nb = max(1, round(circ / bd.bay_m))
        vb, vt = bd.v
        zb = max(z0, ctx.base)
        if zb > z0 + 1e-6:
            lk0 = ctx.look(part.get("mat", "plaster"), part.get("color", "wall"))
            for j in range(n):
                pc.wall(ctx, b[j], b[(j + 1) % n], z0, zb, lk0)
        # (stack: the band repeated up the drum every `stack` m, as rows of quads)
        rows = max(1, round((z1 - zb) / float(part["stack"]))) if part.get("stack") else 1
        if not ctx.full:
            rows = max(1, rows // 3)
        for i in range(rows):
            fa, fb = i / rows, (i + 1) / rows
            ra = drum_ring(c, r0 + (r1 - r0) * fa, n, a0)
            rb = drum_ring(c, r0 + (r1 - r0) * fb, n, a0)
            za, zz = zb + (z1 - zb) * fa, zb + (z1 - zb) * fb
            for j in range(n):
                u0, u1 = nb * j / n / bd.bays, nb * (j + 1) / n / bd.bays
                A, B, C, D = ra[j], ra[(j + 1) % n], rb[(j + 1) % n], rb[j]
                ctx.s.quad((A[0], A[1], za), (B[0], B[1], za), (C[0], C[1], zz), (D[0], D[1], zz),
                           (u0, vb), (u1, vb), (u1, vt), (u0, vt), (bd.material, tint))
    else:
        lk = ctx.look(part.get("mat", "concrete"), part.get("color", "wall"))
        tilt = float(part.get("tilt", 0.0))
        fr = ctx.fr
        # (tilt: the top cut on a slope, `tilt` m higher at the front than the drum's middle)
        zt = [z1 + tilt * ((q[0] - c[0]) * fr.n[0] + (q[1] - c[1]) * fr.n[1]) / max(r1, 1e-6) for q in t]
        mu, mv = pc._tile_m(lk[0])
        u = 0.0
        for j in range(n):
            a, bb, A, B = b[j], b[(j + 1) % n], t[j], t[(j + 1) % n]
            za, zb_ = zt[j], zt[(j + 1) % n]
            L = math.hypot(bb[0] - a[0], bb[1] - a[1])
            ctx.s.quad((a[0], a[1], z0), (bb[0], bb[1], z0), (B[0], B[1], zb_), (A[0], A[1], za),
                       (u / mu, (z0 - ctx.base) / mv), ((u + L) / mu, (z0 - ctx.base) / mv),
                       ((u + L) / mu, (zb_ - ctx.base) / mv), (u / mu, (za - ctx.base) / mv), lk)
            u += L
    if part.get("lid", True):
        ll = ctx.look(part.get("lid_mat", part.get("mat", "concrete")), part.get("lid_color", part.get("color", "wall")))
        if not name and float(part.get("tilt", 0.0)):
            mu, mv = pc._tile_m(ll[0])
            pts = [(q[0], q[1], z) for q, z in zip(t, zt)]
            ctx.s.poly(pts, [(q[0] / mu, q[1] / mv) for q in t], ll)
        else:
            pc.lid(ctx, t, z1, ll)
    if part.get("under", False):
        ll = ctx.look(part.get("lid_mat", part.get("mat", "concrete")), part.get("lid_color", part.get("color", "wall")))
        pc.lid(ctx, b, z0, ll, down=True)


def drum_collide(ctx, part):
    if part.get("collide_solid", True) is False:
        return
    c = _drum_centre(ctx, part)
    r = max(float(part["r"]), float(part.get("r_top", part["r"])))
    pc.coll_solid(ctx, drum_ring(c, r, 8, 0.0), drum_top(part))


# ---------------------------------------------------------------------------------------------------- balustrade

def balustrade_top(part):
    return float(part["z"]) + float(part.get("h", 1.1))


def balustrade_draw(ctx, part):
    part = resolve(ctx, part)
    r = pc.region(ctx, part)
    if r is None or len(r) < 3:
        return
    z0 = ctx.base + float(part["z"])
    z1 = z0 + float(part.get("h", 1.1))
    t = float(part.get("t", 0.35))
    o = float(part.get("o", 0.0))                     # m out of the region's edge
    want = part.get("edges", "all")
    want = {want} if isinstance(want, str) else set(want)
    tint = ctx.color(part.get("color", "trim" if "trim" in ctx.colors else "wall"))
    cap = ctx.look(part.get("cap_mat", "trim"), part.get("color", "trim" if "trim" in ctx.colors else "wall"))
    name = part.get("band")
    for a, b, (L, u, nrm) in _ring_edges(r):
        if L < float(part.get("min_edge", 2.0)):
            continue
        sd = side_of(ctx.fr, nrm)
        if not ({"all", sd} & want or ("sides" in want and sd in ("left", "right"))):
            continue
        A = (a[0] + nrm[0] * o, a[1] + nrm[1] * o)
        B = (b[0] + nrm[0] * o, b[1] + nrm[1] * o)
        Ai, Bi = (A[0] - nrm[0] * t, A[1] - nrm[1] * t), (B[0] - nrm[0] * t, B[1] - nrm[1] * t)
        band_quad(ctx, A, B, z0, z1, name, tint)
        if ctx.full:
            band_quad(ctx, Bi, Ai, z0, z1, name, tint)
            for P, Q, sg in ((A, Ai, -1.0), (B, Bi, 1.0)):
                mb._face(ctx.s, [(*P, z0), (*Q, z0), (*Q, z1), (*P, z1)], [_UV0, (0.1, 0.0), (0.1, 0.1), (0.0, 0.1)],
                         cap, (u[0] * sg, u[1] * sg, 0.0))
        mb._face(ctx.s, [(*A, z1), (*B, z1), (*Bi, z1), (*Ai, z1)], [_UV0, (1.0, 0.0), (1.0, 0.1), (0.0, 0.1)], cap,
                 (0.0, 0.0, 1.0))
        fi = part.get("finials")
        if fi and ctx.full and sd in set(fi.get("edges", ["front", "back"])):
            every, fh, fw = float(fi.get("every", 5.0)), float(fi.get("h", 1.3)), float(fi.get("w", 0.4))
            k = max(1, int(L // every))
            for i in range(k + 1):
                f = (L - k * every) / 2 + i * every
                c = (A[0] + u[0] * f - nrm[0] * t / 2, A[1] + u[1] * f - nrm[1] * t / 2)
                finial(ctx, c, u, z1, fw, fh, cap)


def finial(ctx, c, u, z, w, h, lk):
    """An urn finial reduced to a block and a four-sided spike."""
    v = (-u[1], u[0])
    hw = w / 2
    sq = [(c[0] + u[0] * a * hw + v[0] * b * hw, c[1] + u[1] * a * hw + v[1] * b * hw)
          for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if geom.area(sq) < 0:
        sq = sq[::-1]
    zb = z + 0.35 * h
    pc.solid(ctx, sq, z, zb, lk, top=False)
    for j in range(4):
        a, b = sq[j], sq[(j + 1) % 4]
        mb._face(ctx.s, [(*a, zb), (*b, zb), (c[0], c[1], z + h)], [_UV0, (0.1, 0.0), (0.05, 0.1)], lk,
                 ((a[0] + b[0]) / 2 - c[0], (a[1] + b[1]) / 2 - c[1], 0.2))


def _pediment_draw(ctx, part):
    pc.pediment_draw(ctx, resolve(ctx, dict(part, dep=part.get("dep", part.get("t", 1.5)))))


def _pediment_collide(ctx, part):
    pc.pediment_collide(ctx, resolve(ctx, dict(part, dep=part.get("dep", part.get("t", 1.5)))))


# ---------------------------------------------------------------------------------------------------- colonnade

def colonnade_top(part):
    return float(part["z1"]) + float(part.get("entablature", 0.0))


def colonnade_draw(ctx, part):
    part = resolve(ctx, part)
    fr = ctx.fr
    q = dict(part)
    r = float(part.get("r", 0.5))
    q["dep"] = 2 * r
    s0, s1, d0, _ = pc.rect_of(ctx, q)
    n = max(1, int(part.get("n", 6)))
    z0, z1 = ctx.z(float(part.get("z0", 0.0))), ctx.base + float(part["z1"])
    lk = ctx.look(part.get("mat", "plaster"), part.get("color", "trim" if "trim" in ctx.colors else "wall"))
    sides = int(part.get("sides", 8)) if ctx.full else 4
    bh = float(part.get("base", 0.0))
    ch = float(part.get("capital", 0.0))
    pairs = part.get("paired")
    xs = []
    for i in range(n):
        sc = s0 + r + (s1 - s0 - 2 * r) * (i / (n - 1) if n > 1 else 0.5)
        if pairs:
            xs += [sc - float(pairs) / 2, sc + float(pairs) / 2]
        else:
            xs.append(sc)
    for sc in xs:
        c = fr.xy(sc, d0 + r)
        octo(ctx, c, r, z0 + (bh if ctx.full and bh else 0.0), z1 - (ch if ctx.full and ch else 0.0), lk, sides)
        if ctx.full:
            for za, zb, k in ((z0, z0 + bh, 1.3), (z1 - ch, z1, 1.35)):
                if zb - za > 1e-3:
                    pc.solid(ctx, fr.rect(sc - r * k, sc + r * k, d0 + r - r * k, d0 + r + r * k), za, zb, lk)
    e = float(part.get("entablature", 0.0))
    if e > 0:
        dep = float(part.get("entablature_dep", 2 * r + 0.6))
        ov = float(part.get("entablature_over", 0.4))
        rr = fr.rect(s0 - ov, s1 + ov, d0 - 0.3, d0 - 0.3 + dep)
        name = part.get("entablature_band")
        if name:
            tint = ctx.color(part.get("color", "trim" if "trim" in ctx.colors else "wall"))
            n4 = len(rr)
            for j in range(n4):
                band_quad(ctx, rr[j], rr[(j + 1) % n4], z1, z1 + e, name, tint)
            pc.lid(ctx, rr, z1 + e, lk)
            pc.lid(ctx, rr, z1, lk, down=True)
        else:
            pc.solid(ctx, rr, z1, z1 + e, lk, under=True)


def _none(ctx, part):
    return None


PIECES = {
    "w_walls": (walls_draw, walls_collide, walls_top),
    "w_shed": (shed_draw, shed_collide, shed_top),
    "w_slab": (slab_draw, slab_collide, slab_top),
    "w_drum": (drum_draw, drum_collide, drum_top),
    "w_balustrade": (balustrade_draw, _none, balustrade_top),
    "w_colonnade": (colonnade_draw, _none, colonnade_top),
    "w_pediment": (_pediment_draw, _pediment_collide, pc.pediment_top),
}
