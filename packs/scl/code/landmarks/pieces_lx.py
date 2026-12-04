"""Pieces of the Mapocho bridges (task landmarks_e): the visible structure of a bridge drawn round upstream's own deck.

A bridge landmark (`bridge: true`, standalone, a 4-corner outline round the bridge) is laid by the adapter
(adapter/santiago.py on_bridge) onto the road decks BeamNG.Earth built through its outline: its ring becomes the decks'
rectangle (s along the bridge, d across from the front edge, the deck's slab edges at d = 0 and D) and its base the
decks' height there, so z = 0 here is the road surface and negative z hangs under it. Without a deck (tools, far
lods) the base is the banks' ground. Same contract as pieces.py otherwise; none of these collide unless a part says
`collide: true` (only lx_deck: a footbridge's walkable slab), so nothing here can block a lane or the river.

  lx_line   a band or tile quad along s (s0..s1 from the box's ends, `ends` m in) at d, from z0 to z1, its outward
            face only or `both` faces (a railing seen from both sides), 3 cm proud of d outward (front: -d)
  lx_arch   a tied arch rib over the deck at each of `at: [d, ...]`: a parabola from z0 at the ends (`ends` m in) to
            `rise` at mid-span, rib w x t (across x deep), `posts` square posts c from the deck up to the rib, and
            `beams` [z, ...] cross beams between the first and last rib near the crown
  lx_truss  a pony / through truss at each `at` d: chords at z0 and z1, a panel every `panel` m with a vertical and an
            alternating diagonal; members as open boxes of `chord` / `web` [w, h]
  lx_lamps  lamp posts every `every` m along each `at` d (`ends` m in): a post r, h; `heads` lanterns on short arms
  lx_deck   a slab under a footbridge's deck from z0 to z1 over the whole box (collide: true for a floor of its own)
"""
import math

from urbiq.landmarks import pieces as P
from urbiq.landmarks import pieces_mid as M

_UV0 = (0.0, 0.0)


def _f(part, k, d=0.0):
    return float(part.get(k, d))


def _span(ctx, part):
    e = _f(part, "ends", 0.0)
    return ctx.fr.smin + e, ctx.fr.smax - e


def _d(ctx, v):
    """A depth across the deck: m from the front edge, a negative number m in from the back edge, or "box" (it)."""
    if isinstance(v, (int, float)) and v < 0:
        return ctx.fr.D + float(v)
    return P._len(v, ctx.fr.D, 0.0)


def _p3(ctx, s, d, z):
    x, y = ctx.fr.xy(s, d)
    return (x, y, ctx.base + z)


def _beam(ctx, a, b, w, h, lk, up=None):
    """An open box (4 long faces) from frame points a = (s, d, z) to b, w across (along d) and h in the plane of the
    s and z axes (perpendicular to the beam); uv in metres along it."""
    ds, dz = b[0] - a[0], b[2] - a[2]
    L = math.hypot(ds, dz)
    if L < 1e-6:
        return
    ns, nz = -dz / L * h / 2, ds / L * h / 2           # (the beam's normal in the s-z plane)
    corners = []
    for p in (a, b):
        corners.append([_p3(ctx, p[0] + es * ns, p[1] + ed, p[2] + es * nz)
                        for es, ed in ((-1, -w / 2), (1, -w / 2), (1, w / 2), (-1, w / 2))])
    A, B = corners
    for i in range(4):
        j = (i + 1) % 4
        ctx.s.quad(A[i], A[j], B[j], B[i], (0.0, 0.0), (w, 0.0), (w, L), (0.0, L), lk)


def _box(ctx, s0, s1, d0, d1, z0, z1, lk, under=True):
    ring = ctx.fr.rect(s0, s1, d0, d1)
    P.solid(ctx, ring, ctx.base + z0, ctx.base + z1, lk, under=under)


# ---------------------------------------------------------------------------------------------------- line

def line_top(part):
    return _f(part, "z1")


def line_draw(ctx, part):
    s0, s1 = _span(ctx, part)
    d = _d(ctx, part.get("d", 0.0))
    z0, z1 = ctx.base + _f(part, "z0"), ctx.base + _f(part, "z1")
    out = -0.03 if d <= ctx.fr.D / 2 else 0.03         # (proud of the edge, outward)
    a, b = ctx.fr.xy(s1, d + out), ctx.fr.xy(s0, d + out)
    if d > ctx.fr.D / 2:
        a, b = b, a
    spec = part["skin"]
    M.face(ctx, part, [a, b], s1 - s0, z0, z1, spec)
    if part.get("both"):
        M.face(ctx, part, [b, a], s1 - s0, z0, z1, dict(M._norm(spec), flip=True) if "band" in M._norm(spec) else spec)


# ---------------------------------------------------------------------------------------------------- arch

def arch_top(part):
    return _f(part, "rise") + _f(part, "t", 1.0) / 2


def _arch_z(part, u):
    """The rib's centre line at u in [0, 1] of the span."""
    z0, rise = _f(part, "z0"), _f(part, "rise")
    return z0 + (rise - z0) * 4 * u * (1 - u)


def arch_draw(ctx, part):
    s0, s1 = _span(ctx, part)
    lk = ctx.look(part.get("mat", "concrete"), part.get("color", "wall"))
    w, t = _f(part, "w", 1.2), _f(part, "t", 0.9)
    n = int(part.get("segments", 12)) if ctx.full else 6
    ds = [_d(ctx, v) for v in part["at"]]
    for d in ds:
        pts = [(s0 + (s1 - s0) * i / n, d, _arch_z(part, i / n)) for i in range(n + 1)]
        for a, b in zip(pts[:-1], pts[1:]):
            _beam(ctx, a, b, w, t, lk)
        k = int(part.get("posts", 0))
        c = _f(part, "c", 0.6)
        for i in range(1, k + 1) if ctx.full or part.get("lite_posts") else ():
            u = i / (k + 1)
            zt = _arch_z(part, u) - t / 2
            if zt > 0.3:
                s = s0 + (s1 - s0) * u
                _box(ctx, s - c / 2, s + c / 2, d - c / 2, d + c / 2, 0.0, zt, lk, under=False)
    if len(ds) > 1:
        for z in part.get("beams") or []:
            z = float(z)
            sm = (s0 + s1) / 2
            _box(ctx, sm - 0.35, sm + 0.35, min(ds), max(ds), z - 0.3, z + 0.3, lk)


# ---------------------------------------------------------------------------------------------------- truss

def truss_top(part):
    return _f(part, "z1") + float((part.get("chord") or [0.4, 0.4])[1]) / 2


def truss_draw(ctx, part):
    s0, s1 = _span(ctx, part)
    lk = ctx.look(part.get("mat", "metal"), part.get("color", "wall"))
    z0, z1 = _f(part, "z0"), _f(part, "z1")
    cw, ch = (float(x) for x in part.get("chord") or (0.4, 0.4))
    ww, wh = (float(x) for x in part.get("web") or (0.25, 0.25))
    n = max(1, round((s1 - s0) / _f(part, "panel", 3.5)))
    for d in (_d(ctx, v) for v in part["at"]):
        _beam(ctx, (s0, d, z0), (s1, d, z0), cw, ch, lk)
        _beam(ctx, (s0, d, z1), (s1, d, z1), cw, ch, lk)
        if not ctx.full:
            continue
        for i in range(n + 1):
            s = s0 + (s1 - s0) * i / n
            _beam(ctx, (s, d, z0), (s, d, z1), ww, wh, lk)
            if i < n:
                sb = s0 + (s1 - s0) * (i + 1) / n
                a, b = ((s, z0), (sb, z1)) if (i < n / 2) else ((s, z1), (sb, z0))
                _beam(ctx, (a[0], d, a[1]), (b[0], d, b[1]), ww, wh, lk)


# ---------------------------------------------------------------------------------------------------- lamps

def lamps_top(part):
    return _f(part, "h") + 0.4


def lamps_draw(ctx, part):
    if not ctx.full:
        return
    s0, s1 = _span(ctx, part)
    lk = ctx.look(part.get("mat", "metal"), part.get("color", "wall"))
    gl = ctx.look(part.get("glass_mat", "glass"), part.get("glass_color", [0.95, 0.9, 0.7]))
    h, r = _f(part, "h", 5.0), _f(part, "r", 0.12)
    n = max(1, round((s1 - s0) / _f(part, "every", 12.0)))
    heads = int(part.get("heads", 1))
    for d in (_d(ctx, v) for v in part["at"]):
        for i in range(n + 1):
            s = s0 + (s1 - s0) * i / n
            _box(ctx, s - 0.3, s + 0.3, d - 0.3, d + 0.3, 0.0, 0.9, lk, under=False)       # the base
            _box(ctx, s - r, s + r, d - r, d + r, 0.9, h, lk, under=False)
            for j in range(heads):
                a = 2 * math.pi * j / heads + math.pi / 4
                ls, ld = s + 0.55 * math.cos(a) * (heads > 1), d + 0.55 * math.sin(a) * (heads > 1)
                _box(ctx, ls - 0.17, ls + 0.17, ld - 0.17, ld + 0.17, h - 0.1, h + 0.4, gl, under=True)


# ---------------------------------------------------------------------------------------------------- deck

def deck_top(part):
    return _f(part, "z1")


def deck_draw(ctx, part):
    _box(ctx, ctx.fr.smin, ctx.fr.smax, 0.0, ctx.fr.D, _f(part, "z0"), _f(part, "z1"),
         ctx.look(part.get("mat", "concrete"), part.get("color", "wall")))


def deck_collide(ctx, part):
    """A closed slab of its own (not a solid to the ground: the river runs under it)."""
    deck_draw(ctx, part)


def _none(ctx, part):
    return None


PIECES = {
    "lx_line": (line_draw, _none, line_top),
    "lx_arch": (arch_draw, _none, arch_top),
    "lx_truss": (truss_draw, _none, truss_top),
    "lx_lamps": (lamps_draw, _none, lamps_top),
    "lx_deck": (deck_draw, deck_collide, deck_top),
}
