"""2D helpers of the mesher on plain Python floats (numpy on 4-10 points costs more than it saves: see upstream's
francehouse_mesh.face). Points are (x, y) tuples; rings counter-clockwise, not closed."""
import math

DUP_M = 0.05            # m: vertices closer than this are one
COLLINEAR_M = 0.05      # m: a vertex this close to the line of its neighbours is dropped
MIN_AREA_M2 = 2.0       # footprints smaller than this are not drawn
MAX_VERTS = 64          # more than this: simplified


def area(p) -> float:
    """Signed area, counter-clockwise positive."""
    s = 0.0
    n = len(p)
    for i in range(n):
        x0, y0 = p[i]
        x1, y1 = p[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return s / 2.0


def _dist_to_line(p, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 1e-12:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    return abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / L


def _spike(a, q, b) -> bool:
    """q the tip of a needle: its neighbours coincide or the angle at q is under ~3 degrees."""
    ax, ay, bx, by = a[0] - q[0], a[1] - q[1], b[0] - q[0], b[1] - q[1]
    la, lb = math.hypot(ax, ay), math.hypot(bx, by)
    if math.hypot(a[0] - b[0], a[1] - b[1]) < DUP_M:
        return True
    return la > 0 and lb > 0 and (ax * bx + ay * by) / (la * lb) > 0.9986


def _simplify(p: list) -> list:
    """Drop duplicate and nearly collinear vertices (spikes included) until none is left."""
    changed = True
    while changed and len(p) >= 3:
        changed = False
        out = []
        for q in p:
            if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) >= DUP_M:
                out.append(q)
        while len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < DUP_M:
            out.pop()
        if len(out) != len(p):
            changed = True
        p = out
        n = len(p)
        if n < 3:
            break
        for i in range(n):
            a, q, b = p[i - 1], p[i], p[(i + 1) % n]
            if _dist_to_line(q, a, b) < COLLINEAR_M or _spike(a, q, b):
                del p[i]
                changed = True
                break
    return p


def clean(ring):
    """The ring as a counter-clockwise list of (x, y) floats without closing point, duplicate or collinear vertices,
    simple (not self-intersecting) and with at most MAX_VERTS vertices; None if nothing drawable is left."""
    try:
        pts = [(float(q[0]), float(q[1])) for q in ring]
    except (TypeError, ValueError, IndexError):
        return None
    if len(pts) < 3 or not all(math.isfinite(q[0]) and math.isfinite(q[1]) for q in pts):
        return None
    p = _simplify(pts)
    if len(p) < 3:
        return None
    if area(p) < 0:
        p = p[::-1]
    if len(p) > MAX_VERTS or not _simple(p):
        p = _repair(p)
        if p is None:
            return None
    if len(p) < 3 or area(p) < MIN_AREA_M2:
        return None
    return p


def _repair(p):
    """A self-intersecting or too detailed ring through shapely: its largest valid part, simplified."""
    from shapely.geometry import Polygon
    from shapely.validation import make_valid
    g = make_valid(Polygon(p))
    polys = [g] if g.geom_type == "Polygon" else [x for x in getattr(g, "geoms", []) if x.geom_type == "Polygon"]
    if not polys:
        return None
    g = max(polys, key=lambda x: x.area)
    tol = 0.0
    while len(g.exterior.coords) - 1 > MAX_VERTS and tol < 5.0:
        tol = tol * 2 if tol else 0.25
        g = g.simplify(tol, preserve_topology=True)
    q = _simplify([(float(x), float(y)) for x, y in list(g.exterior.coords)[:-1]])
    if len(q) < 3:
        return None
    if area(q) < 0:
        q = q[::-1]
    return q if _simple(q) else None


def _cross_segments(a, b, c, d) -> bool:
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    d1, d2 = orient(c, d, a), orient(c, d, b)
    d3, d4 = orient(a, b, c), orient(a, b, d)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and d1 != 0 and d2 != 0 and d3 != 0 and d4 != 0


def _simple(p) -> bool:
    n = len(p)
    if n <= 3:
        return True
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _cross_segments(a, b, p[j], p[(j + 1) % n]):
                return False
    return True


def edge_frame(a, b):
    """(length, unit direction, outward unit normal) of edge a -> b of a counter-clockwise ring."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 1e-12:
        return 0.0, (1.0, 0.0), (0.0, -1.0)
    return L, (dx / L, dy / L), (dy / L, -dx / L)


def oriented_box(p):
    """Minimum-area rectangle along one of the ring's edges: (centre, u along the long side, half length, half width).
    u points +x (or +y when along y), so the same footprint always gives the same box."""
    best = None
    n = len(p)
    for i in range(n):
        L, (ux, uy), _ = edge_frame(p[i], p[(i + 1) % n])
        if L < 1e-9:
            continue
        vx, vy = -uy, ux
        amin = bmin = math.inf
        amax = bmax = -math.inf
        for x, y in p:
            s, t = x * ux + y * uy, x * vx + y * vy
            amin, amax = min(amin, s), max(amax, s)
            bmin, bmax = min(bmin, t), max(bmax, t)
        ar = (amax - amin) * (bmax - bmin)
        if best is None or ar < best[0] - 1e-9:
            best = (ar, ux, uy, vx, vy, amin, amax, bmin, bmax)
    _, ux, uy, vx, vy, amin, amax, bmin, bmax = best
    sa, sb = (amin + amax) / 2, (bmin + bmax) / 2
    c = (ux * sa + vx * sb, uy * sa + vy * sb)
    hl, hw = (amax - amin) / 2, (bmax - bmin) / 2
    u = (ux, uy)
    if hw > hl:
        u, hl, hw = (vx, vy), hw, hl
    if u[0] < -1e-9 or (abs(u[0]) <= 1e-9 and u[1] < 0):
        u = (-u[0], -u[1])
    return c, u, hl, hw


def box_ring(c, u, hl, hw):
    """The box as a counter-clockwise ring: edge 0 and 2 along u (the long sides), 1 and 3 the ends."""
    vx, vy = -u[1], u[0]
    return [(c[0] - u[0] * hl - vx * hw, c[1] - u[1] * hl - vy * hw),
            (c[0] + u[0] * hl - vx * hw, c[1] + u[1] * hl - vy * hw),
            (c[0] + u[0] * hl + vx * hw, c[1] + u[1] * hl + vy * hw),
            (c[0] - u[0] * hl + vx * hw, c[1] - u[1] * hl + vy * hw)]


def miter(n0, n1, limit=2.5):
    """The offset of a corner between edges of outward normals n0, n1 for a unit offset of both edges."""
    s = 1.0 + n0[0] * n1[0] + n0[1] * n1[1]
    mx, my = n0[0] + n1[0], n0[1] + n1[1]
    if s < 1e-6:
        return n1
    mx, my = mx / s, my / s
    k = math.hypot(mx, my)
    if k > limit:
        mx, my = mx / k * limit, my / k * limit
    return (mx, my)


def offset(p, d):
    """The ring moved d m outward (inward when d < 0), mitred corners (limited on sharp ones)."""
    n = len(p)
    normals = [edge_frame(p[i], p[(i + 1) % n])[2] for i in range(n)]
    out = []
    for i in range(n):
        m = miter(normals[i - 1], normals[i])
        out.append((p[i][0] + m[0] * d, p[i][1] + m[1] * d))
    return out


def seg_dist(p, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-18 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dy * t)


def triangulate(p):
    """Ear clipping of a simple counter-clockwise ring: index triples (counter-clockwise). On a ring that is not simple
    the remainder is fanned (never raises)."""
    n = len(p)
    if n < 3:
        return []
    idx = list(range(n))
    tris = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    guard = 0
    while len(idx) > 3 and guard < 4 * n * n:
        guard += 1
        m = len(idx)
        found = False
        for k in range(m):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % m]
            a, b, c = p[i0], p[i1], p[i2]
            cr = cross(a, b, c)
            if cr <= 1e-12:
                if abs(cr) <= 1e-12:           # a flat corner: dropped without a triangle
                    del idx[k]
                    found = True
                    break
                continue
            ok = True
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                q = p[j]
                if cross(a, b, q) >= -1e-12 and cross(b, c, q) >= -1e-12 and cross(c, a, q) >= -1e-12:
                    ok = False
                    break
            if ok:
                tris.append((i0, i1, i2))
                del idx[k]
                found = True
                break
        if not found:
            break
    if len(idx) >= 3:
        for k in range(1, len(idx) - 1):
            a, b, c = p[idx[0]], p[idx[k]], p[idx[k + 1]]
            if abs(cross(a, b, c)) > 1e-12:
                tris.append((idx[0], idx[k], idx[k + 1]) if cross(a, b, c) > 0 else (idx[0], idx[k + 1], idx[k]))
    return tris
