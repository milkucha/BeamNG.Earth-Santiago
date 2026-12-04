"""The parametric pieces a landmark's model is composed of (packs/scl/landmarks.yaml, `parts`).

Every piece is drawn in the landmark's front frame (frame.Frame: s along the facade, d into the building) at heights
z above the landmark's base (its ground floor's level). A piece reaching down to z <= 0 starts at bottom_z (the
skirt under the ground). Walls are counter-clockwise seen from outside, as the mesher's (urbiq.mesh). Each piece type
has: draw(ctx, part) for the "full" and "lite" lods, collide(ctx, part) for "collision" (a closed solid from bottom_z
up to the piece's top, or nothing for small details), top(part) (its top above the base, independent of the ring).

Piece types (fields in metres; colours a name of the landmark's `colors` or [r, g, b]; materials a name of
packs/scl/sheets/ with or without its "bne_urbiq_scl_" prefix):
  body      the mesher's banded block (urbiq.mesh.draw) on a region: floors, ground_h, floor_h, bands {ground, upper,
            top, side}, facades front|all, cornice, parapet, wall, color, roof_mat, roof_color, trim
  prism     walls of one tile material on a region from z0 to z1, its top scaled (top_scale) or inset (top_inset),
            in `segments` steps; a lid (roof_mat, roof_color); `under`: its underside too (a slab over open ground)
  box       a rectangle of the frame (anchor, s, d, w, dep) from z0 to z1: banded walls (bands + floors) or a tile
            (mat); roof flat|gable|hip|vault (rise, ridge depth|width, overhang, ends)
  roof      a pitched roof only, on a rectangle of the frame at eave height z
  revolve   a solid of revolution at a frame point: profile [[r, z], ...] or dome {r, z0, rise, rings}; segments, rot
  pediment  a triangular gable on a facade plane: s, d (its front), w, z (its foot), h, t (depth)
  columns   n square columns in a row along s: s, d (the row's front), w (the row's length), c (size), z0, z1,
            entablature (m, a beam over them)
  merlons   battlements along every edge of a region at z: h, w, gap, t
  lattice   an open crown of vertical slats round the region scaled by `scale` (to `scale_top`): z0, z1, step,
            slat [w, depth], beams [z, ...]
  clock     a dial on a facade plane: s, d, z, r
Rectangles: anchor facade|box|left|right (see frame.Frame.anchor), s their centre from it, d their front, w / dep
in metres, "NN%" of the frame's width / depth, "box" (the whole extent) or "facade" (the facade run's width).
Lods: a part with `lite: false` is left out of the lite lod, `collide: false` out of the collision lod.
"""
import math
from functools import lru_cache

from urbiq import atlas
from urbiq.mesh import building as mb
from urbiq.mesh import draw as mesh_draw
from urbiq.landmarks.frame import facing_edge
from urbiq.mesh import geom
from urbiq.model import Design

DETAIL_LITE = {"columns", "merlons", "clock", "pediment"}       # left out of the lite lod by default
NO_COLLIDE = {"columns", "clock"}
MAX_MESHER_FLOORS = 5          # (from 6 floors the mesher puts a rooftop box on a flat roof)
_UV0 = (0.0, 0.0)


@lru_cache(maxsize=None)
def material(name: str) -> str:
    mats = atlas.materials()
    if name in mats:
        return name
    if "bne_urbiq_scl_" + name in mats:
        return "bne_urbiq_scl_" + name
    raise KeyError(f"landmarks: unknown material {name!r}")


def _tile_m(mat):
    return mb._tile_m(mat)


class Ctx:
    def __init__(self, sink, lod, base, bottom, frame, ring, colors):
        self.s = sink
        self.lod = lod
        self.full = lod == "full"
        self.base = float(base)
        self.bottom = min(float(bottom), self.base)
        self.fr = frame
        self.p = ring
        self.colors = colors

    def color(self, c, default=(0.8, 0.8, 0.8)):
        if c is None:
            return tuple(float(x) for x in default)
        if isinstance(c, str):
            c = self.colors[c]
        return (float(c[0]), float(c[1]), float(c[2]))

    def look(self, mat, col, default=(0.8, 0.8, 0.8)):
        return (material(mat), self.color(col, default))

    def z(self, z):
        """A height above the base; z <= 0 is the skirt's bottom."""
        return self.bottom if z <= 1e-6 else self.base + float(z)


# ---------------------------------------------------------------------------------------------------- sizes, regions

def _len(v, ref: float, default: float, facade: float = None) -> float:
    if v is None:
        return default
    if isinstance(v, str):
        if v == "box":
            return ref
        if v == "facade":
            return facade if facade is not None else ref
        if v.endswith("%"):
            return ref * float(v[:-1]) / 100.0
        return float(v)
    return float(v)


def rect_of(ctx, part):
    """(s0, s1, d0, d1) of a part's rectangle, kept within the footprint's extent (sizes clamped on small rings)."""
    fr = ctx.fr
    w = _len(part.get("w"), fr.W, fr.W, fr.front_w)
    w = max(0.5, min(w, fr.W))
    s = fr.anchor(part.get("anchor", "facade")) + _len(part.get("s"), fr.W, 0.0)
    s = min(max(s, fr.smin + w / 2), fr.smax - w / 2)
    d0 = _len(part.get("d"), fr.D, 0.0)
    d0 = max(d0, -4.0)
    room = max(1.0, fr.D - max(d0, 0.0))
    dep = _len(part.get("dep"), fr.D, fr.D - d0)
    dep = max(0.5, min(dep, room + max(0.0, -d0)))
    if d0 > 0 and d0 + dep > fr.D:
        d0 = max(0.0, fr.D - dep)
    return s - w / 2, s + w / 2, d0, d0 + dep


def _largest(g):
    polys = [g] if g.geom_type == "Polygon" else [x for x in getattr(g, "geoms", []) if x.geom_type == "Polygon"]
    if not polys:
        return None
    g = max(polys, key=lambda x: x.area)
    return geom.clean(list(g.exterior.coords)[:-1])


def region(ctx, part):
    """The ring a body / prism / merlons / lattice part stands on: the footprint ("ring", default), inset by `inset`
    m (negative: grown), or a rectangle of the frame (on: rect), clipped to the footprint when `clip`."""
    on = part.get("on", "ring")
    if on == "rect":
        s0, s1, d0, d1 = rect_of(ctx, part)
        r = ctx.fr.rect(s0, s1, d0, d1)
        if not part.get("clip"):
            return r
        from shapely.geometry import Polygon
        try:
            return _largest(Polygon(r).intersection(Polygon(ctx.p))) or r
        except Exception:
            return r
    inset = float(part.get("inset", 0.0))
    if abs(inset) < 1e-6:
        return ctx.p
    from shapely.geometry import Polygon
    try:
        q = _largest(Polygon(ctx.p).buffer(-inset, join_style=2, mitre_limit=3.0))
    except Exception:
        q = None
    return q or ctx.p


def _clip_to_ring(ctx, r):
    from shapely.geometry import Polygon
    try:
        return _largest(Polygon(r).intersection(Polygon(ctx.p))) or ctx.p
    except Exception:
        return ctx.p


# ---------------------------------------------------------------------------------------------------- primitives

def wall(ctx, a, b, z0, z1, lk, u0=0.0, A=None, B=None):
    """One wall quad of a tile look from a-b at z0 to A-B (default a-b) at z1, whole metres of the tile."""
    mu, mv = _tile_m(lk[0])
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 1e-6 or z1 - z0 < 1e-6:
        return
    A, B = A or a, B or b
    vb, vt = (z0 - ctx.base) / mv, (z1 - ctx.base) / mv
    ctx.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (B[0], B[1], z1), (A[0], A[1], z1),
               (u0 / mu, vb), ((u0 + L) / mu, vb), ((u0 + L) / mu, vt), (u0 / mu, vt), lk)


def lid(ctx, ring, z, lk, down=False):
    mu, mv = _tile_m(lk[0])
    pts = [(x, y, z) for x, y in ring]
    uv = [(x / mu, y / mv) for x, y in ring]
    if down:
        pts, uv = pts[::-1], uv[::-1]
    ctx.s.poly(pts, uv, lk)


def solid(ctx, ring, z0, z1, wall_lk, top_lk=None, top=True, rings=None, under=False):
    """Walls on ring from z0 to z1 (absolute), the top ring `rings` (same vertices) if tapered, a lid, an underside."""
    n = len(ring)
    tr = rings or ring
    u = 0.0
    for j in range(n):
        a, b = ring[j], ring[(j + 1) % n]
        wall(ctx, a, b, z0, z1, wall_lk, u, tr[j], tr[(j + 1) % n])
        u += math.hypot(b[0] - a[0], b[1] - a[1])
    if top:
        lid(ctx, tr, z1, top_lk or wall_lk)
    if under:
        lid(ctx, ring, z0, wall_lk, down=True)


def coll_solid(ctx, ring, top_z):
    """A closed collision solid (open only at bottom_z): walls from the skirt and a lid."""
    n = len(ring)
    z0, z1 = ctx.bottom, ctx.base + float(top_z)
    lk = ("bne_urbiq_scl_plaster", (0.5, 0.5, 0.5))
    for j in range(n):
        a, b = ring[j], ring[(j + 1) % n]
        ctx.s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1), _UV0, _UV0, _UV0, _UV0, lk)
    ctx.s.poly([(x, y, z1) for x, y in ring], [_UV0] * n, lk)


def _scaled(ring, c, k):
    return [(c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k) for x, y in ring]


def _inset_same(ring, d):
    """ring offset d m inward vertex for vertex (a mansard's top), or None where that folds or leaves it."""
    q = geom.offset(ring, -d)
    if len(q) != len(ring) or geom.area(q) <= 1.0 or not geom._simple(q):
        return None
    n = len(ring)
    for j in range(n):
        a, b, A, B = ring[j], ring[(j + 1) % n], q[j], q[(j + 1) % n]
        if (b[0] - a[0]) * (B[0] - A[0]) + (b[1] - a[1]) * (B[1] - A[1]) <= 0:
            return None
    from shapely.geometry import Polygon
    try:
        if not Polygon(ring).buffer(1e-6).contains(Polygon(q)):
            return None
    except Exception:
        return None
    return q


# ---------------------------------------------------------------------------------------------------- body

def _mesher(ctx, ring, part, z0, floors, gh, fh, lod):
    bands = part.get("bands") or {}
    mode = part.get("facades", "front")
    tint = ctx.color(part.get("color", "wall"))
    wall_mat = material(part.get("wall", "plaster"))
    trim = ctx.color(part.get("trim", "trim" if "trim" in ctx.colors else None),
                     tuple(min(1.0, c * 1.06) for c in tint))
    roof = ctx.look(part.get("roof_mat", "roof_flat"), part.get("roof_color", "roof" if "roof" in ctx.colors else None),
                    (0.55, 0.55, 0.55))
    front = facing_edge(ring, ctx.fr.n)
    ex = {"tint": tint, "continuous": False}
    if mode == "all":
        ex["fronts"] = tuple(range(len(ring)))
    upper = bands.get("upper", bands.get("ground", "@bne_urbiq_scl_plaster"))
    d = Design(archetype="landmark", seed=0.5, floors=int(floors), floor_h=float(fh), ground_h=float(gh), roof="flat",
               pitch=0.0, wall=(wall_mat, tint), roof_look=roof, trim=("bne_urbiq_scl_trim", trim),
               ground_band=bands.get("ground", upper), upper_band=upper, top_band=bands.get("top"),
               side_band=bands.get("side"), front=front,
               cornice=float(part.get("cornice", 0.0)), parapet=float(part.get("parapet", 0.0)), extras=ex)
    base = ctx.base + z0
    mesh_draw(ctx.s, ring, d, base, ctx.bottom if z0 <= 1e-6 else base, lod)


def _body_dims(part):
    floors = int(part.get("floors", 1))
    gh = float(part.get("ground_h", part.get("floor_h", 4.0)))
    fh = float(part.get("floor_h", gh))
    return floors, gh, fh


def body_top(part):
    floors, gh, fh = _body_dims(part)
    return float(part.get("z0", 0.0)) + gh + (floors - 1) * fh + float(part.get("parapet", 0.0))


def body_draw(ctx, part):
    floors, gh, fh = _body_dims(part)
    _mesher(ctx, region(ctx, part), part, float(part.get("z0", 0.0)), floors, gh, fh, ctx.lod)


def body_collide(ctx, part):
    floors, gh, fh = _body_dims(part)
    coll_solid(ctx, _clip_to_ring(ctx, region(ctx, part)), body_top(part))


# ---------------------------------------------------------------------------------------------------- prism

def prism_top(part):
    return float(part["z1"])


def prism_draw(ctx, part):
    r = region(ctx, part)
    z0, z1 = float(part.get("z0", 0.0)), float(part["z1"])
    wl = ctx.look(part.get("mat", "plaster"), part.get("color", "wall"))
    rl = ctx.look(part.get("roof_mat", "roof_flat"), part.get("roof_color", "roof" if "roof" in ctx.colors else None),
                  (0.55, 0.55, 0.55))
    k_top = float(part.get("top_scale", 1.0))
    inset = float(part.get("top_inset", 0.0))
    segs = max(1, int(part.get("segments", 1)))
    if not ctx.full:
        segs = 1
    if inset > 0:
        top = None
        for dd in (inset, inset / 2, inset / 4):
            top = _inset_same(r, dd)
            if top is not None:
                break
        solid(ctx, r, ctx.z(z0), ctx.base + z1, wl, rl, rings=top, under=bool(part.get("under")))
        return
    if abs(k_top - 1.0) < 1e-9:
        solid(ctx, r, ctx.z(z0), ctx.base + z1, wl, rl, under=bool(part.get("under")))
        return
    c = _centroid(r)
    prev, zp = r, ctx.z(z0)
    for i in range(1, segs + 1):
        f = i / segs
        k = 1.0 + (k_top - 1.0) * f
        cur = _scaled(r, c, k)
        zc = ctx.base + z0 + (z1 - z0) * f
        solid(ctx, prev, zp, zc, wl, rl, rings=cur, top=i == segs, under=bool(part.get("under")) and i == 1)
        prev, zp = cur, zc


def _centroid(r):
    from shapely.geometry import Polygon
    try:
        c = Polygon(r).centroid
        return (float(c.x), float(c.y))
    except Exception:
        return (sum(q[0] for q in r) / len(r), sum(q[1] for q in r) / len(r))


def prism_collide(ctx, part):
    coll_solid(ctx, _clip_to_ring(ctx, region(ctx, part)), prism_top(part))


# ---------------------------------------------------------------------------------------------------- box and roofs

def _box_frame(ctx, s0, s1, d0, d1, ridge):
    """(centre, u along the ridge, half length, half width) of a frame rectangle."""
    fr = ctx.fr
    c = fr.xy((s0 + s1) / 2, (d0 + d1) / 2)
    along_d = (-fr.n[0], -fr.n[1])
    if ridge == "width" or (ridge is None and s1 - s0 >= d1 - d0):
        return c, fr.t, (s1 - s0) / 2, (d1 - d0) / 2
    return c, along_d, (d1 - d0) / 2, (s1 - s0) / 2


def pitched(ctx, c, u, hl, hw, z_e, shape, rise, e, roof_lk, end_lk, segs=8):
    """A gable, hip or vault roof (ridge along u) with its eave at z_e (absolute), `rise` m over it, overhang e."""
    v = (-u[1], u[0])
    rise = max(0.1, float(rise))
    mu, mv = _tile_m(roof_lk[0])
    wu, wv = _tile_m(end_lk[0])

    def P(s, t, z):
        return (c[0] + u[0] * s + v[0] * t, c[1] + u[1] * s + v[1] * t, z)

    if shape == "vault":
        L = hl + e
        R = (hw * hw + rise * rise) / (2.0 * rise)
        zc = z_e + rise - R
        ts = [-hw + 2.0 * hw * k / segs for k in range(segs + 1)]
        zs = [zc + math.sqrt(max(R * R - t * t, 0.0)) for t in ts]
        arc = 0.0
        for k in range(segs):
            t0, t1, z0, z1 = ts[k], ts[k + 1], zs[k], zs[k + 1]
            seg = math.hypot(t1 - t0, z1 - z0)
            pts = [P(-L, t0, z0), P(L, t0, z0), P(L, t1, z1), P(-L, t1, z1)]
            uv = [(-L / mu, arc / mv), (L / mu, arc / mv), (L / mu, (arc + seg) / mv), (-L / mu, (arc + seg) / mv)]
            tm = (t0 + t1) / 2
            nz = math.sqrt(max(R * R - tm * tm, 0.0))
            mb._face(ctx.s, pts, uv, roof_lk, (v[0] * tm, v[1] * tm, nz))
            arc += seg
        for sg in (-1.0, 1.0):
            pts = [P(sg * hl, t, z) for t, z in zip(ts, zs)]
            uv = [((t + hw) / wu, (z - ctx.base) / wv) for t, z in zip(ts, zs)]
            mb._face(ctx.s, pts, uv, end_lk, (u[0] * sg, u[1] * sg, 0.0))
        return
    tan = rise / max(hw, 0.1)
    cos = math.cos(math.atan(tan))
    L, W = hl + e, hw + e
    zl, zr = z_e - e * tan, z_e + rise
    facets = []
    if shape == "gable":
        for sg in (-1.0, 1.0):
            stz = [(-L, sg * W, zl), (L, sg * W, zl), (L, 0.0, zr), (-L, 0.0, zr)]
            facets.append((stz, [(s / mu, (W - abs(t)) / cos / mv) for s, t, _ in stz]))
        for sg in (-1.0, 1.0):
            pts = [P(sg * hl, -hw, z_e), P(sg * hl, hw, z_e), P(sg * hl, 0.0, zr)]
            uv = [(0.0, (z_e - ctx.base) / wv), (2 * hw / wu, (z_e - ctx.base) / wv), (hw / wu, (zr - ctx.base) / wv)]
            mb._face(ctx.s, pts, uv, end_lk, (u[0] * sg, u[1] * sg, 0.0))
    else:
        r = max(L - W, 0.0)
        for sg in (-1.0, 1.0):
            stz = [(-L, sg * W, zl), (L, sg * W, zl), (r, 0.0, zr), (-r, 0.0, zr)]
            if r < 0.01:
                stz = [stz[0], stz[1], (0.0, 0.0, zr)]
            facets.append((stz, [(s / mu, (W - abs(t)) / cos / mv) for s, t, _ in stz]))
        for sg in (-1.0, 1.0):
            stz = [(sg * L, -W, zl), (sg * L, W, zl), (sg * r, 0.0, zr)]
            facets.append((stz, [(t / mu, (L - abs(s)) / cos / mv) for s, t, _ in stz]))
    for stz, uv in facets:
        mb._face(ctx.s, [P(*q) for q in stz], uv, roof_lk, (0.0, 0.0, 1.0))


def _roof_looks(ctx, part):
    roof_lk = ctx.look(part.get("roof_mat", "roof_zinc"), part.get("roof_color", "roof" if "roof" in ctx.colors
                                                                    else None), (0.55, 0.55, 0.55))
    ends = part.get("ends") or {}
    end_lk = ctx.look(ends.get("mat", part.get("mat", "plaster")), ends.get("color", part.get("color", "wall")))
    return roof_lk, end_lk


def box_top(part):
    roof = part.get("roof", "flat")
    return float(part["z1"]) + (float(part.get("rise", 0.0)) if roof in ("gable", "hip", "vault") else 0.0)


def box_draw(ctx, part):
    s0, s1, d0, d1 = rect_of(ctx, part)
    r = ctx.fr.rect(s0, s1, d0, d1)
    z0, z1 = float(part.get("z0", 0.0)), float(part["z1"])
    roof = part.get("roof", "flat")
    if part.get("bands"):
        floors = max(1, min(MAX_MESHER_FLOORS, int(part.get("floors", 1))))
        fh = (z1 - z0) / floors
        q = dict(part)
        q.setdefault("facades", "all")
        if roof != "flat":
            q["parapet"] = 0.0
        _mesher(ctx, r, q, z0, floors, fh, fh, ctx.lod)
    else:
        wl = ctx.look(part.get("mat", "plaster"), part.get("color", "wall"))
        rl = ctx.look(part.get("roof_mat", "roof_flat"), part.get("roof_color", "roof" if "roof" in ctx.colors
                                                                    else None), (0.55, 0.55, 0.55))
        solid(ctx, r, ctx.z(z0), ctx.base + z1, wl, rl, top=roof == "flat" or roof == "none")
    if roof in ("gable", "hip", "vault"):
        c, u, hl, hw = _box_frame(ctx, s0, s1, d0, d1, part.get("ridge"))
        roof_lk, end_lk = _roof_looks(ctx, part)
        segs = int(part.get("segments", 8)) if ctx.full else max(3, int(part.get("segments", 8)) // 2)
        pitched(ctx, c, u, hl, hw, ctx.base + z1, roof, float(part.get("rise", 2.0)),
                float(part.get("overhang", 0.3)), roof_lk, end_lk, segs)


def box_collide(ctx, part):
    s0, s1, d0, d1 = rect_of(ctx, part)
    coll_solid(ctx, ctx.fr.rect(s0, s1, d0, d1), box_top(part))


def roof_top(part):
    return float(part["z"]) + float(part.get("rise", 2.0))


def roof_draw(ctx, part):
    s0, s1, d0, d1 = rect_of(ctx, part)
    c, u, hl, hw = _box_frame(ctx, s0, s1, d0, d1, part.get("ridge"))
    roof_lk, end_lk = _roof_looks(ctx, part)
    segs = int(part.get("segments", 8)) if ctx.full else max(3, int(part.get("segments", 8)) // 2)
    pitched(ctx, c, u, hl, hw, ctx.base + float(part["z"]), part.get("shape", "gable"), float(part.get("rise", 2.0)),
            float(part.get("overhang", 0.3)), roof_lk, end_lk, segs)


def roof_collide(ctx, part):
    s0, s1, d0, d1 = rect_of(ctx, part)
    coll_solid(ctx, _clip_to_ring(ctx, ctx.fr.rect(s0, s1, d0, d1)), roof_top(part))


# ---------------------------------------------------------------------------------------------------- revolve

def profile_of(part):
    if "profile" in part:
        return [(float(r), float(z)) for r, z in part["profile"]]
    dm = part["dome"]
    r, z0, rise = float(dm["r"]), float(dm["z0"]), float(dm["rise"])
    k = max(2, int(dm.get("rings", 4)))
    out = [(r * math.cos(math.pi / 2 * i / k), z0 + rise * math.sin(math.pi / 2 * i / k)) for i in range(k + 1)]
    out[-1] = (0.0, z0 + rise)
    return out


def revolve_top(part):
    return max(z for _, z in profile_of(part))


def _revolve_centre(ctx, part):
    fr = ctx.fr
    if part.get("at") == "centroid":
        return fr.centroid, 0.5 * min(fr.W, fr.D)
    s = fr.anchor(part.get("anchor", "facade")) + _len(part.get("s"), fr.W, 0.0)
    d = _len(part.get("d"), fr.D, fr.D / 2)
    rmax = max(r for r, _ in profile_of(part))
    lim_s = max(0.25, min(s - fr.smin, fr.smax - s))
    lim_d = max(0.25, min(d - min(fr.dmin, 0.0), fr.D - d))
    return fr.xy(s, d), min(lim_s, lim_d, rmax) if part.get("clamp", True) else rmax


def revolve_draw(ctx, part):
    prof = profile_of(part)
    c, rlim = _revolve_centre(ctx, part)
    rmax = max(r for r, _ in prof)
    k = min(1.0, rlim / rmax) if rmax > 0 else 1.0
    n = int(part.get("segments", 12))
    if not ctx.full:
        n = max(4, n // 2) if n > 4 else n
    a0 = ctx.fr.angle() + math.radians(float(part.get("rot", 0.0)))
    lk = ctx.look(part.get("mat", "plaster"), part.get("color", "wall"))
    mu, mv = _tile_m(lk[0])
    cs = [(math.cos(a0 + 2 * math.pi * j / n), math.sin(a0 + 2 * math.pi * j / n)) for j in range(n + 1)]
    rings = []
    for r, z in prof:
        zz = ctx.z(z)
        rings.append([(c[0] + r * k * x, c[1] + r * k * y, zz) for x, y in cs])
    du = 2 * math.pi * rmax * k / n / mu
    v = 0.0
    for i in range(len(prof) - 1):
        r0, r1 = prof[i][0] * k, prof[i + 1][0] * k
        seg = math.hypot(r1 - r0, rings[i + 1][0][2] - rings[i][0][2])
        v0, v1 = v / mv, (v + seg) / mv
        for j in range(n):
            a, b, cc, d = rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j]
            if r1 < 1e-6 and r0 < 1e-6:
                continue
            if r1 < 1e-6:
                ctx.s.tri(a, b, d, (j * du, v0), ((j + 1) * du, v0), ((j + 0.5) * du, v1), lk)
            elif r0 < 1e-6:
                ctx.s.tri(a, cc, d, ((j + 0.5) * du, v0), ((j + 1) * du, v1), (j * du, v1), lk)
            else:
                ctx.s.quad(a, b, cc, d, (j * du, v0), ((j + 1) * du, v0), ((j + 1) * du, v1), (j * du, v1), lk)
        v += seg
    if prof[-1][0] > 1e-6:
        top = rings[-1][:n]
        ctx.s.poly(top, [(p[0] / mu, p[1] / mv) for p in top], lk)


def revolve_collide(ctx, part):
    c, rlim = _revolve_centre(ctx, part)
    rmax = max(r for r, _ in profile_of(part))
    r = min(rlim, rmax) if rmax > 0 else 0.5
    ring = [(c[0] + r * math.cos(2 * math.pi * j / 8), c[1] + r * math.sin(2 * math.pi * j / 8)) for j in range(8)]
    coll_solid(ctx, ring, revolve_top(part))


# ---------------------------------------------------------------------------------------------------- details

def pediment_top(part):
    return float(part["z"]) + float(part["h"])


def pediment_draw(ctx, part):
    fr = ctx.fr
    q = dict(part)
    q.setdefault("dep", float(part.get("t", 1.5)))
    s0, s1, d0, d1 = rect_of(ctx, q)
    z, h = ctx.base + float(part["z"]), float(part["h"])
    sm = (s0 + s1) / 2
    hw = (s1 - s0) / 2
    lk = ctx.look(part.get("mat", "plaster"), part.get("color", "trim" if "trim" in ctx.colors else "wall"))
    rl = ctx.look(part.get("roof_mat", "roof_zinc"), part.get("roof_color", "roof" if "roof" in ctx.colors else None),
                  (0.55, 0.55, 0.55))
    mu, mv = _tile_m(lk[0])

    def P(s, d, zz):
        x, y = fr.xy(s, d)
        return (x, y, zz)
    n, t = fr.n, fr.t
    for d, out in ((d0, (n[0], n[1], 0.0)), (d1, (-n[0], -n[1], 0.0))):
        pts = [P(s0, d, z), P(s1, d, z), P(sm, d, z + h)]
        mb._face(ctx.s, pts, [(0.0, 0.0), (2 * hw / mu, 0.0), (hw / mu, h / mv)], lk, out)
    for sg in (-1.0, 1.0):
        se = sm + sg * hw
        pts = [P(se, d0, z), P(sm, d0, z + h), P(sm, d1, z + h), P(se, d1, z)]
        out = (t[0] * sg * h, t[1] * sg * h, hw)
        mb._face(ctx.s, pts, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], rl, out)


def pediment_collide(ctx, part):
    q = dict(part)
    q.setdefault("dep", float(part.get("t", 1.5)))
    s0, s1, d0, d1 = rect_of(ctx, q)
    coll_solid(ctx, ctx.fr.rect(s0, s1, d0, d1), pediment_top(part))


def columns_top(part):
    return float(part["z1"]) + float(part.get("entablature", 0.0))


def columns_draw(ctx, part):
    fr = ctx.fr
    q = dict(part)
    c = float(part.get("c", 1.0))
    q["dep"] = c
    s0, s1, d0, _ = rect_of(ctx, q)
    n = max(2, int(part.get("n", 6)))
    z0, z1 = ctx.z(float(part.get("z0", 0.0))), ctx.base + float(part["z1"])
    lk = ctx.look(part.get("mat", "plaster"), part.get("color", "trim" if "trim" in ctx.colors else "wall"))
    for i in range(n):
        sc = s0 + c / 2 + (s1 - s0 - c) * i / (n - 1)
        r = fr.rect(sc - c / 2, sc + c / 2, d0, d0 + c)
        solid(ctx, r, z0, z1, lk, top=False)
    e = float(part.get("entablature", 0.0))
    if e > 0:
        dep = float(part.get("entablature_dep", c + 0.6))
        r = fr.rect(s0 - 0.3, s1 + 0.3, d0 - 0.3, d0 - 0.3 + dep)
        solid(ctx, r, z1, z1 + e, lk, under=True)


def merlons_top(part):
    return float(part["z"]) + float(part.get("h", 1.2))


def merlons_draw(ctx, part):
    r = region(ctx, part)
    z0 = ctx.base + float(part["z"])
    z1 = z0 + float(part.get("h", 1.2))
    w, gap, t = float(part.get("w", 1.4)), float(part.get("gap", 1.2)), float(part.get("t", 0.7))
    lk = ctx.look(part.get("mat", "plaster"), part.get("color", "wall"))
    n = len(r)
    for j in range(n):
        a, b = r[j], r[(j + 1) % n]
        L, u, nn = geom.edge_frame(a, b)
        k = int((L - t * 2 + gap) // (w + gap))
        if k < 1:
            continue
        free = L - k * w - (k - 1) * gap
        for i in range(k):
            s0 = free / 2 + i * (w + gap)
            p0 = (a[0] + u[0] * s0, a[1] + u[1] * s0)
            p1 = (p0[0] + u[0] * w, p0[1] + u[1] * w)
            ring = [p0, p1, (p1[0] - nn[0] * t, p1[1] - nn[1] * t), (p0[0] - nn[0] * t, p0[1] - nn[1] * t)]
            solid(ctx, ring, z0, z1, lk)


def merlons_collide(ctx, part):
    coll_solid(ctx, _clip_to_ring(ctx, region(ctx, part)), merlons_top(part))


def lattice_top(part):
    return float(part["z1"])


def lattice_draw(ctx, part):
    r0 = region(ctx, part)
    c = _centroid(r0)
    k0 = float(part.get("scale", 1.0))
    k1 = float(part.get("scale_top", k0))
    z0, z1 = ctx.base + float(part["z0"]), ctx.base + float(part["z1"])
    rb, rt = _scaled(r0, c, k0), _scaled(r0, c, k1)
    lk = ctx.look(part.get("mat", "glass"), part.get("color", "wall"))
    step = float(part.get("step", 4.0)) * (1.0 if ctx.full else 3.0)
    sw, sd = (float(x) for x in part.get("slat", [0.6, 1.2]))
    n = len(rb)
    for j in range(n):
        a, b, A, B = rb[j], rb[(j + 1) % n], rt[j], rt[(j + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(L // step))
        for i in range(k):
            f = (i + 0.5) / k
            pb = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            pt = (A[0] + (B[0] - A[0]) * f, A[1] + (B[1] - A[1]) * f)
            _slat(ctx, pb, pt, z0, z1, a, b, sw, sd, lk)
    beams = list(part.get("beams", []))
    for zb in (beams if ctx.full else beams[-1:]):       # (lite: the top beam only)
        zb = ctx.base + float(zb)
        f = (zb - z0) / max(z1 - z0, 1e-6)
        k = k0 + (k1 - k0) * f
        rr = _scaled(r0, c, k)
        bh = float(part.get("beam_h", 0.8))
        solid(ctx, rr, zb - bh, zb, lk, top=False)
        inner = _scaled(r0, c, k * 0.97)
        m = len(inner)
        for j in range(m):         # its inside face, facing in
            a, b = inner[(j + 1) % m], inner[j]
            wall(ctx, a, b, zb - bh, zb, lk)
        for j in range(m):         # its top, between the faces
            a, b, ia, ib = rr[j], rr[(j + 1) % m], inner[j], inner[(j + 1) % m]
            ctx.s.quad((ia[0], ia[1], zb), (a[0], a[1], zb), (b[0], b[1], zb), (ib[0], ib[1], zb),
                       _UV0, (0.0, 0.1), (1.0, 0.1), (1.0, 0.0), lk)


def _slat(ctx, pb, pt, z0, z1, a, b, sw, sd, lk):
    L, u, nn = geom.edge_frame(a, b)
    hw = sw / 2

    def ring(p):
        return [(p[0] - u[0] * hw, p[1] - u[1] * hw), (p[0] + u[0] * hw, p[1] + u[1] * hw),
                (p[0] + u[0] * hw - nn[0] * sd, p[1] + u[1] * hw - nn[1] * sd),
                (p[0] - u[0] * hw - nn[0] * sd, p[1] - u[1] * hw - nn[1] * sd)]
    solid(ctx, ring(pb), z0, z1, lk, rings=ring(pt))


def lattice_collide(ctx, part):
    r0 = _clip_to_ring(ctx, region(ctx, part))
    coll_solid(ctx, _scaled(r0, _centroid(r0), float(part.get("scale", 1.0))), lattice_top(part))


def clock_top(part):
    return float(part["z"]) + float(part.get("r", 1.5))


def clock_draw(ctx, part):
    fr = ctx.fr
    s = fr.anchor(part.get("anchor", "facade")) + _len(part.get("s"), fr.W, 0.0)
    d = _len(part.get("d"), fr.D, 0.0)
    z, r = ctx.base + float(part["z"]), float(part.get("r", 1.5))
    n = 12
    for rr, dd, col in ((r, d - 0.06, part.get("rim", [0.15, 0.15, 0.15])),
                        (r * 0.82, d - 0.12, part.get("face", [0.95, 0.94, 0.88]))):
        lk = ctx.look("plaster", col)
        x, y = fr.xy(s, dd)
        pts = [(x + fr.t[0] * rr * math.cos(2 * math.pi * j / n), y + fr.t[1] * rr * math.cos(2 * math.pi * j / n),
                z + rr * math.sin(2 * math.pi * j / n)) for j in range(n)]
        mb._face(ctx.s, pts, [(0.0, 0.0)] * n, lk, (fr.n[0], fr.n[1], 0.0))


def _none(ctx, part):
    return None


PIECES = {
    "body": (body_draw, body_collide, body_top),
    "prism": (prism_draw, prism_collide, prism_top),
    "box": (box_draw, box_collide, box_top),
    "roof": (roof_draw, roof_collide, roof_top),
    "revolve": (revolve_draw, revolve_collide, revolve_top),
    "pediment": (pediment_draw, pediment_collide, pediment_top),
    "columns": (columns_draw, _none, columns_top),
    "merlons": (merlons_draw, merlons_collide, merlons_top),
    "lattice": (lattice_draw, lattice_collide, lattice_top),
    "clock": (clock_draw, _none, clock_top),
}
