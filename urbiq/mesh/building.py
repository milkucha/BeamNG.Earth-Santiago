"""One Santiago building (a Design on its footprint) into a Sink.

Walls are drawn floor by floor, one quad per wall per floor, each a band of a texture sheet over a whole number of
bays (packs/scl/sheets/); a tile material ("@name") is one quad over the floors it covers, a whole number of
repeats both ways. The upper floors of the facade walls take the design's upper variants, one per floor by hash
(urbiq.design.floor_variants: a floor takes the same variant on every facade wall, so it reads continuous round a
corner); side walls likewise with the side variants. Each banded wall starts at a hashed bay (BAY_OFFSET), the
same for every floor of the wall so the window columns stay aligned; the ground floor has its own. Detail comes
from the textures; geometry adds only cornices, balconies, parapets and a rooftop box (full lod). Conventions as
BeamNG.Earth's Mesh: quads counter-clockwise seen from outside, v up, metres, z up.
Every number is computed in plain Python floats in a fixed order: the same inputs give the same output.
"""
import math
from functools import lru_cache

from urbiq import atlas
from urbiq.design import floor_variants, h01
from urbiq.mesh import geom

LODS = ("full", "lite", "collision")
FRONT_COS = 0.5             # cos 60 deg: edges facing within this of the front edge's direction are facades
SETBACK_COS = 0.7           # a penthouse edge within ~45 deg of a facade edge's direction is a facade
SHORT_WALL_M = 1.5          # walls shorter than this are plain wall
BOX_FILL = 0.8              # a pitched roof needs a footprint filling this share of its oriented box
MIN_PITCHED_HW = 1.0        # m: half width under which a pitched roof is not drawn
EAVE_M = 0.35               # m the eaves (and gabled verges) overhang the walls
SOFFIT_DROP_M = 0.03        # m the eaves' underside sits under the roof plane
SETBACK_M = 2.5             # m the set-back top floor stands in from the walls
SETBACK_MIN_M2 = 16.0       # smaller insets: no setback
TERRACE_PARAPET_M = 1.1     # m: the parapet round a setback's terrace at most
PARAPET_T = 0.2             # m thickness of a parapet (its inner face and cap: full lod)
BALCONY_SLAB_M = 0.18       # m
BALCONY_FRONT_M = 0.25      # m the slab's front stands over its top (a low upstand)
BALCONY_CHEEK_M = 1.0       # m the side cheeks stand over the slab
BALCONY_MIN_WALL_M = 3.0    # m
ROOFTOP_MIN_FLOORS = 6
MAX_RISE_M = 4.0            # m: a pitched roof's ridge over its eaves at most
BAY_OFFSET = True           # each banded wall starts at a hashed bay (False: at bay 0, as layout v1 drew it). Only
                            # designs with variants (upper_bands, from urbiq.design) take it: landmarks draw as before

_UV0 = (0.0, 0.0)


@lru_cache(maxsize=None)
def _tile_m(material: str) -> tuple[float, float]:
    try:
        return atlas.tile(material).m
    except KeyError:
        return (3.0, 3.0)


@lru_cache(maxsize=None)
def _band(name: str):
    return atlas.band(name)


def variants(first: str | None, many) -> tuple[str, ...]:
    """The bands a Design asks for: `many` when it starts with `first`, else (first,) alone (a caller that set only
    the single-band field, or replaced it), () for no band."""
    if not first:
        return ()
    if many and many[0] == first:
        return tuple(many)
    return (first,)


def roof_tan(design, hw) -> float:
    """The slope of a pitched roof of half width hw: the design's pitch, lowered so the rise stays under MAX_RISE_M
    (a deep row-house lot's roof across its whole depth)."""
    t = math.tan(math.radians(max(1.0, min(60.0, float(design.pitch) or 20.0))))
    return min(t, MAX_RISE_M / max(hw, 0.1))


def _boxlike(p) -> bool:
    c, u, hl, hw = geom.oriented_box(p)
    return hw >= MIN_PITCHED_HW and geom.area(p) >= BOX_FILL * 4.0 * hl * hw


def drawn_roof(ring, design) -> str:
    """The roof draw() really draws on this ring: design.roof, or "flat" when a pitched roof is asked for on a
    footprint that is not box-like (or not drawable)."""
    if design.roof not in ("gabled", "hipped"):
        return "flat"
    p = geom.clean(ring)
    if p is None or not _boxlike(p):
        return "flat"
    return design.roof


def _face(sink, pts, uvs, look, out):
    """A planar convex face wound to face `out` (3-vector)."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = pts[0], pts[1], pts[2]
    ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
    if (uy * vz - uz * vy) * out[0] + (uz * vx - ux * vz) * out[1] + (ux * vy - uy * vx) * out[2] < 0:
        pts, uvs = pts[::-1], uvs[::-1]
    if len(pts) == 4:
        sink.quad(pts[0], pts[1], pts[2], pts[3], uvs[0], uvs[1], uvs[2], uvs[3], look)
    else:
        for j in range(1, len(pts) - 1):
            sink.tri(pts[0], pts[j], pts[j + 1], uvs[0], uvs[j], uvs[j + 1], look)


def _orig_edges(ring):
    """The passed ring's edges as (midpoint, outward normal) or None (zero length), its own winding read."""
    try:
        q = [(float(r[0]), float(r[1])) for r in ring]
    except (TypeError, ValueError, IndexError):
        return []
    n = len(q)
    if n < 2:
        return []
    ccw = geom.area(q) >= 0
    out = []
    for i in range(n):
        a, b = q[i], q[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if not (L > 1e-9) or not math.isfinite(L):
            out.append(None)
            continue
        nrm = (dy / L, -dx / L) if ccw else (-dy / L, dx / L)
        out.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, nrm))
    return out


class _Draw:
    def __init__(self, sink, design, base_z, bottom_z, lod):
        self.s = sink
        self.d = design
        self.lod = lod
        self.full = lod == "full"
        self.base = float(base_z)
        self.bottom = min(float(bottom_z), self.base)
        tint = design.extras.get("tint") if isinstance(design.extras, dict) else None
        self.tint = tuple(float(c) for c in (tint or design.wall[1]))
        self.wall = (design.wall[0], tuple(float(c) for c in design.wall[1]))
        self.wall_m = _tile_m(self.wall[0])
        self.floors = max(1, int(design.floors))
        self.gh = float(design.ground_h)
        self.fh = float(design.floor_h)
        self.ups = variants(design.upper_band, design.upper_bands)
        self.sides = variants(design.side_band, design.side_bands)
        self.up_of = floor_variants(design.seed, len(self.ups), self.floors, "floor", 1)
        self.side_of = floor_variants(design.seed, len(self.sides), self.floors, "side floor", 0)
        self.offset = BAY_OFFSET and bool(design.upper_bands)

    # ------------------------------------------------------------------ walls

    def plain(self, a, b, L, s0, z0, z1):
        if z1 - z0 < 1e-3:
            return
        mu, mv = self.wall_m
        vb, vt = (z0 - self.base) / mv, (z1 - self.base) / mv
        self.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
                    (s0 / mu, vb), ((s0 + L) / mu, vb), ((s0 + L) / mu, vt), (s0 / mu, vt), self.wall)

    def banded(self, a, b, L, z0, z1, name, h=0.0):
        """One quad of band `name` (a whole number of bays, from bay int(h * bays) on when the offset is on), or of
        tile material "@name" (whole repeats)."""
        if name.startswith("@"):
            mat = name[1:]
            mu, mv = _tile_m(mat)
            nu, nv = float(max(1, round(L / mu))), float(max(1, round((z1 - z0) / mv)))
            self.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
                        (0.0, 0.0), (nu, 0.0), (nu, nv), (0.0, nv), (mat, self.tint))
            return
        bd = _band(name)
        n = max(1, round(L / bd.bay_m))
        k = min(int(h * bd.bays), bd.bays - 1) if self.offset else 0
        u0, u1 = k / bd.bays, (k + n) / bd.bays
        vb, vt = bd.v
        self.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
                    (u0, vb), (u1, vb), (u1, vt), (u0, vt), (bd.material, self.tint))

    def wall_edge(self, a, b, L, s0, kind, levels, z_lo, z_top, z_par, edge=(0,)):
        """levels: [(z0, z1, role, floor)], role ground / upper / top; edge: the wall's key in the bay offset hash."""
        if kind == "plain":
            self.plain(a, b, L, s0, z_lo, z_par)
            return
        d = self.d
        sd = d.seed
        hb = h01(sd, "bay", *edge) if self.offset else 0.0
        if kind == "facade":
            ups, up_of = self.ups, self.up_of
            names = [d.ground_band if r == "ground" else ups[up_of[f]] if r == "upper" else
                     (d.top_band or ups[up_of[f]]) for _, _, r, f in levels]
            hs = [h01(sd, "bay ground", *edge) if r == "ground" and self.offset else hb for _, _, r, _ in levels]
        else:
            names = [self.sides[self.side_of[f]] for _, _, _, f in levels]
            hs = [hb] * len(levels)
        self.plain(a, b, L, s0, z_lo, levels[0][0])
        i = 0
        while i < len(levels):
            z0, z1, nm, h = levels[i][0], levels[i][1], names[i], hs[i]
            if nm.startswith("@"):          # a tile: one quad over the consecutive floors of it
                while i + 1 < len(levels) and names[i + 1] == nm:
                    i += 1
                    z1 = levels[i][1]
            self.banded(a, b, L, z0, z1, nm, h)
            i += 1
        self.plain(a, b, L, s0, z_top, z_par)

    def kinds(self, p, facade):
        d = self.d
        cont = bool(d.extras.get("continuous")) if isinstance(d.extras, dict) else False
        out = []
        n = len(p)
        for j in range(n):
            L = geom.edge_frame(p[j], p[(j + 1) % n])[0]
            if L < SHORT_WALL_M:
                out.append("plain")
            elif facade[j]:
                out.append("facade")
            elif cont or not self.sides:
                out.append("plain")
            else:
                out.append("side")
        return out

    def body(self, p, kinds, levels, z_lo, z_top, z_par, ring_key=()):
        n = len(p)
        s0 = 0.0
        for j in range(n):
            a, b = p[j], p[(j + 1) % n]
            L = geom.edge_frame(a, b)[0]
            self.wall_edge(a, b, L, s0, kinds[j], levels, z_lo, z_top, z_par, (*ring_key, j))
            s0 += L

    # ------------------------------------------------------------------ flat roofs

    def lid(self, p, z):
        mat = self.d.roof_look
        mu, mv = _tile_m(mat[0])
        look = (mat[0], tuple(float(c) for c in mat[1]))
        self.s.poly([(x, y, z) for x, y in p], [(x / mu, y / mv) for x, y in p], look)

    def parapet_inside(self, p, z0, z1):
        """The parapet's inner faces (PARAPET_T in from the walls) and its cap."""
        if z1 - z0 < 1e-3:
            return
        q = geom.offset(p, -PARAPET_T)
        mu, mv = self.wall_m
        n = len(p)
        vb, vt = (z0 - self.base) / mv, (z1 - self.base) / mv
        for j in range(n):
            a, b, ia, ib = p[j], p[(j + 1) % n], q[j], q[(j + 1) % n]
            L = geom.edge_frame(ia, ib)[0]
            if L < 1e-3:
                continue
            self.s.quad((ib[0], ib[1], z0), (ia[0], ia[1], z0), (ia[0], ia[1], z1), (ib[0], ib[1], z1),
                        (0.0, vb), (L / mu, vb), (L / mu, vt), (0.0, vt), self.wall)
            Lo = geom.edge_frame(a, b)[0]
            self.s.quad((ia[0], ia[1], z1), (a[0], a[1], z1), (b[0], b[1], z1), (ib[0], ib[1], z1),
                        (0.0, 0.0), (0.0, PARAPET_T / mv), (Lo / mu, PARAPET_T / mv), (L / mu, 0.0), self.wall)

    def rooftop_box(self, p, z):
        """A lift overrun / water tank on a tall flat roof: placed and sized by hash, kept inside the roof."""
        from shapely.geometry import Polygon
        sd = self.d.seed
        c, u, hl, hw = geom.oriented_box(p)
        v = (-u[1], u[0])
        hx = 1.1 + 0.8 * h01(sd, "rooftop hx")
        hy = 1.3 + 0.9 * h01(sd, "rooftop hy")
        hz = 2.3 + 1.2 * h01(sd, "rooftop h")
        fx, fy = (h01(sd, "rooftop x") - 0.5) * 0.8, (h01(sd, "rooftop y") - 0.5) * 0.8
        try:
            room = Polygon(p).buffer(-(PARAPET_T + 0.4), join_style="mitre")
        except Exception:           # (shapely on a bad ring: no box)
            return
        if room.is_empty:
            return
        for cx, cy in ((c[0] + u[0] * fx * hl + v[0] * fy * hw, c[1] + u[1] * fx * hl + v[1] * fy * hw), c):
            k = [(cx + u[0] * sx * hx + v[0] * sy * hy, cy + u[1] * sx * hx + v[1] * sy * hy)
                 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if room.contains(Polygon(k)):
                self.box(k, z - 0.05, z + hz, self.wall)
                return

    def box(self, k, z0, z1, look):
        """Four sides and a top on the counter-clockwise quad k."""
        mu, mv = _tile_m(look[0])
        for i in range(4):
            a, b = k[i], k[(i + 1) % 4]
            L = geom.edge_frame(a, b)[0]
            self.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
                        (0.0, 0.0), (L / mu, 0.0), (L / mu, (z1 - z0) / mv), (0.0, (z1 - z0) / mv), look)
        self.s.quad(*[(x, y, z1) for x, y in k], *[(x / mu, y / mv) for x, y in k], look)

    # ------------------------------------------------------------------ details

    def strip(self, p, facade, z0, z1, o, look):
        """A projecting moulding o m out along the facade edges from z0 to z1: front, top, underside, end caps."""
        n = len(p)
        mu = _tile_m(look[0])[0]
        normals = [geom.edge_frame(p[j], p[(j + 1) % n]) for j in range(n)]
        for j in range(n):
            if not facade[j]:
                continue
            L, dj, nj = normals[j]
            if L < 0.3:
                continue
            a, b = p[j], p[(j + 1) % n]
            jp, jn = (j - 1) % n, (j + 1) % n
            join_a = facade[jp] and normals[jp][0] >= 0.3
            join_b = facade[jn] and normals[jn][0] >= 0.3
            ma = geom.miter(normals[jp][2], nj) if join_a else nj
            mb = geom.miter(nj, normals[jn][2]) if join_b else nj
            A = (a[0] + ma[0] * o, a[1] + ma[1] * o)
            B = (b[0] + mb[0] * o, b[1] + mb[1] * o)
            Lf = math.hypot(B[0] - A[0], B[1] - A[1])
            ua, ub = 0.0, Lf / mu
            self.s.quad((A[0], A[1], z0), (B[0], B[1], z0), (B[0], B[1], z1), (A[0], A[1], z1),
                        (ua, 0.0), (ub, 0.0), (ub, 1.0), (ua, 1.0), look)
            self.s.quad((a[0], a[1], z1), (A[0], A[1], z1), (B[0], B[1], z1), (b[0], b[1], z1),
                        (ua, 0.9), (ua, 1.0), (ub, 1.0), (ub, 0.9), look)
            self.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (B[0], B[1], z0), (A[0], A[1], z0),
                        (ua, 0.0), (ub, 0.0), (ub, 0.1), (ua, 0.1), look)
            cap_uv = ((0.0, 0.0), (0.1, 0.0), (0.1, 1.0), (0.0, 1.0))
            if not join_a:
                _face(self.s, [(a[0], a[1], z0), (A[0], A[1], z0), (A[0], A[1], z1), (a[0], a[1], z1)], cap_uv,
                      look, (-dj[0], -dj[1], 0.0))
            if not join_b:
                _face(self.s, [(b[0], b[1], z0), (B[0], B[1], z0), (B[0], B[1], z1), (b[0], b[1], z1)], cap_uv,
                      look, (dj[0], dj[1], 0.0))

    def balconies(self, p, facade, zs):
        """A slab, a low front and two side cheeks per facade wall per floor level in zs."""
        D = float(self.d.balcony)
        n = len(p)
        fr = [geom.edge_frame(p[j], p[(j + 1) % n]) for j in range(n)]
        mu, mv = self.wall_m
        look = self.wall
        for j in range(n):
            L, dj, nj = fr[j]
            if not facade[j] or L < BALCONY_MIN_WALL_M:
                continue
            a = p[j]

            def inset(k_prev, k_next):      # concave corner at this end: keep clear of the other wall's balconies
                cr = k_prev[0] * k_next[1] - k_prev[1] * k_next[0]
                return 0.3 if cr > 0 else D + 0.3
            s0 = inset(fr[(j - 1) % n][1], dj)
            s1 = L - inset(dj, fr[(j + 1) % n][1])
            if s1 - s0 < 2.0:
                continue
            P0 = (a[0] + dj[0] * s0, a[1] + dj[1] * s0)
            P1 = (a[0] + dj[0] * s1, a[1] + dj[1] * s1)
            Q0 = (P0[0] + nj[0] * D, P0[1] + nj[1] * D)
            Q1 = (P1[0] + nj[0] * D, P1[1] + nj[1] * D)
            w = (s1 - s0) / mu
            for z in zs:
                zt, zb = z, z - BALCONY_SLAB_M
                zf, zc = zt + BALCONY_FRONT_M, zt + BALCONY_CHEEK_M
                self.s.quad((P0[0], P0[1], zt), (Q0[0], Q0[1], zt), (Q1[0], Q1[1], zt), (P1[0], P1[1], zt),
                            (0.0, 0.0), (0.0, D / mv), (w, D / mv), (w, 0.0), look)                  # top
                self.s.quad((P0[0], P0[1], zb), (P1[0], P1[1], zb), (Q1[0], Q1[1], zb), (Q0[0], Q0[1], zb),
                            (0.0, 0.0), (w, 0.0), (w, D / mv), (0.0, D / mv), look)                  # under
                self.s.quad((Q0[0], Q0[1], zb), (Q1[0], Q1[1], zb), (Q1[0], Q1[1], zf), (Q0[0], Q0[1], zf),
                            (0.0, 0.0), (w, 0.0), (w, (zf - zb) / mv), (0.0, (zf - zb) / mv), look)  # front
                cu = ((0.0, 0.0), (D / mu, 0.0), (D / mu, (zc - zb) / mv), (0.0, (zc - zb) / mv))
                for P, Q in ((P0, Q0), (P1, Q1)):                                          # cheeks, both sides
                    pts = [(P[0], P[1], zb), (Q[0], Q[1], zb), (Q[0], Q[1], zc), (P[0], P[1], zc)]
                    _face(self.s, pts, cu, look, (dj[0], dj[1], 0.0))
                    _face(self.s, pts, cu, look, (-dj[0], -dj[1], 0.0))

    # ------------------------------------------------------------------ pitched roofs

    def pitched(self, c, u, hl, hw, z_e, shape, verge=True):
        """A gabled or hipped roof on the box (ridge along u); verge: the gables overhang the end walls (not over
        a neighbour's roof: a continuous building's ends are party walls)."""
        d = self.d
        t = roof_tan(d, hw)
        cos = math.cos(math.atan(t))
        e = EAVE_M
        L, W = hl + (e if verge or shape == "hipped" else 0.0), hw + e
        zl, zr = z_e - e * t, z_e + hw * t
        v = (-u[1], u[0])
        rm = (d.roof_look[0], tuple(float(x) for x in d.roof_look[1]))
        mu, mv = _tile_m(rm[0])
        wu, wv = self.wall_m

        def P(s, tt, z, dz=0.0):
            return (c[0] + u[0] * s + v[0] * tt, c[1] + u[1] * s + v[1] * tt, z - dz)

        facets = []         # (stz list, uv list)
        if shape == "gabled":
            for sg in (-1.0, 1.0):
                stz = [(-L, sg * W, zl), (L, sg * W, zl), (L, 0.0, zr), (-L, 0.0, zr)]
                facets.append((stz, [(s / mu, (W - abs(tt)) / cos / mv) for s, tt, _ in stz]))
            for sg in (-1.0, 1.0):          # the gables, in the wall look
                pts = [P(sg * hl, -hw, z_e), P(sg * hl, hw, z_e), P(sg * hl, 0.0, zr)]
                uv = [(0.0, (z_e - self.base) / wv), (2 * hw / wu, (z_e - self.base) / wv),
                      (hw / wu, (zr - self.base) / wv)]
                _face(self.s, pts, uv, self.wall, (u[0] * sg, u[1] * sg, 0.0))
        else:
            r = max(L - W, 0.0)
            for sg in (-1.0, 1.0):
                stz = [(-L, sg * W, zl), (L, sg * W, zl), (r, 0.0, zr), (-r, 0.0, zr)]
                if r < 0.01:
                    stz = stz[:3]
                    stz[2] = (0.0, 0.0, zr)
                facets.append((stz, [(s / mu, (W - abs(tt)) / cos / mv) for s, tt, _ in stz]))
            for sg in (-1.0, 1.0):
                stz = [(sg * L, -W, zl), (sg * L, W, zl), (sg * r, 0.0, zr)]
                facets.append((stz, [(tt / mu, (L - abs(s)) / cos / mv) for s, tt, _ in stz]))
        for stz, uv in facets:
            _face(self.s, [P(*q) for q in stz], uv, rm, (0.0, 0.0, 1.0))
        if not self.full:
            return
        # the eaves' underside, facing down just under the roof: only the overhang outside the walls (the roof
        # planes' parts beyond them), so nothing faces into the house
        soffits = []
        for sg in (-1.0, 1.0):
            soffits.append([(-L, sg * W, zl), (L, sg * W, zl), (hl if shape == "hipped" else L, sg * hw, z_e),
                            (-hl if shape == "hipped" else -L, sg * hw, z_e)])
            if shape == "hipped":
                soffits.append([(sg * L, -W, zl), (sg * L, W, zl), (sg * hl, hw, z_e), (sg * hl, -hw, z_e)])
            elif L - hl > 1e-6:
                for tg in (-1.0, 1.0):
                    soffits.append([(sg * hl, tg * hw, z_e), (sg * L, tg * hw, z_e), (sg * L, 0.0, zr),
                                    (sg * hl, 0.0, zr)])
        for stz in soffits:
            pts = [P(*q, dz=SOFFIT_DROP_M) for q in stz]
            _face(self.s, pts, [(q[0] / wu, q[1] / wv) for q in stz], self.wall, (0.0, 0.0, -1.0))


def _facade_mask(ring_in, p, design, box: bool):
    """Which edges of p are facades, and the front (main entrance) edge."""
    n = len(p)
    fr = [geom.edge_frame(p[j], p[(j + 1) % n]) for j in range(n)]
    orig = _orig_edges(ring_in)

    def mapped(k):
        if k is None or isinstance(k, bool):
            return None
        try:
            k = int(k)
        except (TypeError, ValueError):
            return None
        if not 0 <= k < len(orig) or orig[k] is None:
            return None
        mx, my, nrm = orig[k]
        best, bj = None, None
        for j in range(n):
            dot = nrm[0] * fr[j][2][0] + nrm[1] * fr[j][2][1]
            score = -dot if box else geom.seg_dist((mx, my), p[j], p[(j + 1) % n]) + 2.0 * (1.0 - dot)
            if best is None or score < best - 1e-12:
                best, bj = score, j
        return bj

    ex = design.extras if isinstance(design.extras, dict) else {}
    fronts = ex.get("fronts")
    front = mapped(design.front)
    if fronts and isinstance(fronts, (tuple, list)):
        js = {m for m in (mapped(k) for k in fronts) if m is not None}
        if js:
            mask = [j in js for j in range(n)]
            if front is None or not mask[front]:
                front = max(sorted(js), key=lambda j: fr[j][0])
            return mask, front
    if front is None:
        front = max(range(n), key=lambda j: (fr[j][0], -j))
    fn = fr[front][2]
    return [fr[j][2][0] * fn[0] + fr[j][2][1] * fn[1] >= FRONT_COS for j in range(n)], front


def _setback_ring(p):
    from shapely.geometry import Polygon
    try:
        g = Polygon(p).buffer(-SETBACK_M, join_style="mitre", mitre_limit=3.0)
    except Exception:
        return None
    if g.is_empty or g.geom_type != "Polygon" or g.area < SETBACK_MIN_M2:
        return None
    return geom.clean(list(g.exterior.coords))


def draw(sink, ring, design, base_z, bottom_z, lod="full") -> None:
    """Draw one building into sink. ring: (n, 2) footprint, metres; base_z: the ground floor's level; bottom_z:
    where the walls start (lowest ground minus a skirt); lod: "full", "lite" (no small boxes) or "collision" (a
    quad per wall and a flat lid). A landmark or an undrawable ring draws nothing."""
    if lod not in LODS:
        raise ValueError(f"lod must be one of {LODS}, not {lod!r}")
    if design.landmark:
        return
    p = geom.clean(ring)
    if p is None:
        return
    g = _Draw(sink, design, base_z, bottom_z, lod)
    roof = design.roof if design.roof in ("gabled", "hipped") and _boxlike(p) else "flat"
    box = None
    if roof != "flat":
        box = geom.oriented_box(p)
        p = geom.box_ring(*box)
    z_roof = g.base + g.gh + (g.floors - 1) * g.fh

    if lod == "collision":
        n = len(p)
        for j in range(n):
            a, b = p[j], p[(j + 1) % n]
            sink.quad((a[0], a[1], g.bottom), (b[0], b[1], g.bottom), (b[0], b[1], z_roof), (a[0], a[1], z_roof),
                      _UV0, _UV0, _UV0, _UV0, g.wall)
        sink.poly([(x, y, z_roof) for x, y in p], [_UV0] * n, g.wall)
        return

    facade, front = _facade_mask(ring, p, design, box is not None)
    cont = bool(design.extras.get("continuous")) if isinstance(design.extras, dict) else False
    if box is not None and cont and front % 2 == 1:
        # a continuous row: the ridge along the street (eaves to the street, the gables on the party walls), not
        # along the lot's depth
        c, u, hl, hw = box
        box = (c, (-u[1], u[0]), hw, hl)
        p = geom.box_ring(*box)
        facade, front = _facade_mask(ring, p, design, True)
    kinds = g.kinds(p, facade)
    pent = _setback_ring(p) if design.setback_top and roof == "flat" and g.floors >= 2 else None
    nb = g.floors - (1 if pent else 0)
    levels = [(g.base, g.base + g.gh, "ground", 0)]
    for k in range(1, nb):
        z0 = g.base + g.gh + (k - 1) * g.fh
        levels.append((z0, z0 + g.fh, "top" if k == g.floors - 1 and design.top_band else "upper", k))
    z_main = levels[-1][1]
    parapet = max(0.0, float(design.parapet)) if roof == "flat" else 0.0
    rim = min(parapet, TERRACE_PARAPET_M) if pent else parapet
    g.body(p, kinds, levels, g.bottom, z_main, z_main + rim)

    if roof == "flat":
        g.lid(p, z_main)
        if g.full:
            g.parapet_inside(p, z_main, z_main + rim)
    else:
        g.pitched(box[0], box[1], box[2], box[3], z_main, roof, verge=not cont)

    top_ring, z_top = p, z_main
    if pent:
        n = len(p)
        fn = [geom.edge_frame(p[j], p[(j + 1) % n])[2] for j in range(n) if facade[j]]
        m = len(pent)
        pf = []
        for j in range(m):
            nj = geom.edge_frame(pent[j], pent[(j + 1) % m])[2]
            pf.append(any(nj[0] * f[0] + nj[1] * f[1] >= SETBACK_COS for f in fn))
        z1 = z_main + g.fh
        g.body(pent, g.kinds(pent, pf), [(z_main, z1, "top", g.floors - 1)], z_main, z1, z1 + parapet,
               ("setback",))
        g.lid(pent, z1)
        if g.full:
            g.parapet_inside(pent, z1, z1 + parapet)
        top_ring, z_top = pent, z1

    if not g.full:
        return
    sg = design.extras.get("signs") if isinstance(design.extras, dict) else None
    if sg:
        from urbiq.signs import sign as _sign
        _sign.draw(sink, p, facade, ring, sg, g.base, g.gh, design.extras.get("fascia"))
    trim = (design.trim[0], tuple(float(c) for c in design.trim[1]))
    if design.cornice > 0:
        o = float(design.cornice)
        h = max(0.2, min(0.5, o * 0.8))
        z1 = z_main
        if roof != "flat":          # under the eaves: clear of the roof plane over it
            z1 = z_main - o * roof_tan(design, box[3]) - 0.02
        g.strip(p, facade, z1 - h, z1, o, trim)
        if design.top_band and g.floors >= 2:
            zs = g.base + g.gh
            g.strip(p, facade, zs - 0.06, zs + 0.14, max(0.08, o * 0.35), trim)
    if design.balcony > 0 and nb >= 2:
        g.balconies(p, facade, [lv[0] for lv in levels[1:]])
    if roof == "flat" and g.floors >= ROOFTOP_MIN_FLOORS:
        g.rooftop_box(top_ring, z_top)
