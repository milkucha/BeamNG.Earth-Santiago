"""A landmark's footprint and its front frame.

The ring is the real footprint (any shape). It is cleaned and simplified (urbiq.mesh.geom), then one edge is taken as
the main facade: the edge facing the YAML's compass bearing (refined by the map's fronts when they agree with it).
The front frame puts every part of a landmark's model in facade coordinates:

    s  metres along the facade, positive to the right as seen from the street
    d  metres into the building from the facade's plane (negative: in front of it)

Anchors of s: "facade" (the middle of the facade run: the ring's vertices within FRONT_TOL_M of the front edge's
line), "box" (the middle of the footprint's extent along s), "left" / "right" (its ends).
"""
import math

from urbiq.mesh import geom
from urbiq.mesh.building import _orig_edges

FRONT_TOL_M = 3.0           # m: vertices this close to the front edge's line are on the facade
MAP_FRONT_COS = math.cos(math.radians(45.0))   # the map's front is taken when it faces within this of the bearing
MIN_EDGE_M = 3.0


def prepare(ring, simplify_m: float = 0.0, max_verts: int = 64):
    """The ring cleaned (counter-clockwise, simple), simplified by simplify_m and to at most max_verts vertices;
    None if nothing drawable is left."""
    p = geom.clean(ring)
    if p is None:
        return None
    if simplify_m <= 0 and len(p) <= max_verts:
        return p
    from shapely.geometry import Polygon
    g = Polygon(p)
    tol = float(simplify_m) if simplify_m > 0 else 0.25
    for _ in range(10):
        s = g.simplify(tol, preserve_topology=True)
        if s.geom_type == "Polygon" and not s.is_empty and s.area >= 0.85 * g.area:
            q = geom.clean(list(s.exterior.coords)[:-1])
            if q is not None:
                p = q
        if len(p) <= max_verts:
            break
        tol *= 2.0
    return p


def _frames(p):
    n = len(p)
    return [geom.edge_frame(p[j], p[(j + 1) % n]) for j in range(n)]


def _proud(p, fr, j) -> float:
    """How far the outermost vertex of p stands in front of edge j's line (0: the edge is on the envelope)."""
    nx, ny = fr[j][2]
    a = p[j]
    base = a[0] * nx + a[1] * ny
    return max(q[0] * nx + q[1] * ny for q in p) - base


def facing_edge(p, nrm) -> int:
    """The edge of p facing direction nrm (unit), long and on the envelope."""
    fr = _frames(p)
    lmax = max(f[0] for f in fr)

    def score(j):
        L, _, nn = fr[j]
        return nn[0] * nrm[0] + nn[1] * nrm[1] - 0.03 * _proud(p, fr, j) + 0.15 * min(L / max(20.0, 0.3 * lmax), 1.0)
    return max(range(len(p)), key=lambda j: (score(j), -j))


def _mapped(ring_in, p, k):
    """Edge k of the passed ring as an edge of p (nearest with the same facing), or None."""
    if k is None or isinstance(k, bool):
        return None
    try:
        k = int(k)
    except (TypeError, ValueError):
        return None
    orig = _orig_edges(ring_in)
    if not 0 <= k < len(orig) or orig[k] is None:
        return None
    mx, my, nrm = orig[k]
    fr = _frames(p)
    n = len(p)
    best, bj = None, None
    for j in range(n):
        dot = nrm[0] * fr[j][2][0] + nrm[1] * fr[j][2][1]
        sc = geom.seg_dist((mx, my), p[j], p[(j + 1) % n]) + 2.0 * (1.0 - dot)
        if best is None or sc < best - 1e-12:
            best, bj = sc, j
    return bj


def bearing_normal(bearing: float):
    b = math.radians(float(bearing))
    return (math.sin(b), math.cos(b))


def front_edge(ring_in, p, design, bearing) -> int:
    """The main facade's edge of p: the map's front (design.front, then design.extras["fronts"]) when it faces within
    45 degrees of the YAML bearing and lies on the envelope; else the edge facing the bearing; without a bearing, the
    map's front, else the longest edge."""
    fr = _frames(p)
    mapped = []
    ex = design.extras if isinstance(getattr(design, "extras", None), dict) else {}
    for k in [getattr(design, "front", None)] + sorted(int(x) for x in (ex.get("fronts") or ())
                                                        if isinstance(x, (int, float)) and not isinstance(x, bool)):
        m = _mapped(ring_in, p, k)
        if m is not None and m not in mapped:
            mapped.append(m)
    if bearing is None:
        if mapped:
            return mapped[0]
        return max(range(len(p)), key=lambda j: (fr[j][0], -j))
    nb = bearing_normal(bearing)
    for m in mapped:
        nn = fr[m][2]
        if nn[0] * nb[0] + nn[1] * nb[1] >= MAP_FRONT_COS and fr[m][0] >= MIN_EDGE_M and _proud(p, fr, m) < FRONT_TOL_M:
            return m
    return facing_edge(p, nb)


class Frame:
    """Facade coordinates on ring p with front edge f (see the module's doc)."""

    def __init__(self, p, f: int):
        n = len(p)
        a, b = p[f], p[(f + 1) % n]
        _, _, nrm = geom.edge_frame(a, b)
        self.f = f
        self.n = nrm                                    # outward: towards the street
        self.t = (-nrm[1], nrm[0])                      # to the right, seen from the street
        self.F = (a[0] + b[0]) / 2 * nrm[0] + (a[1] + b[1]) / 2 * nrm[1]
        ss = [q[0] * self.t[0] + q[1] * self.t[1] for q in p]
        dd = [self.F - (q[0] * nrm[0] + q[1] * nrm[1]) for q in p]
        self.smin, self.smax = min(ss), max(ss)
        self.dmin, self.D = min(dd), max(dd)
        fac = [s for s, d in zip(ss, dd) if abs(d) <= FRONT_TOL_M]
        self.fs0, self.fs1 = min(fac), max(fac)
        self.W = self.smax - self.smin
        self.front_w = self.fs1 - self.fs0
        cx = sum(q[0] for q in p) / n
        cy = sum(q[1] for q in p) / n
        self.centroid = (cx, cy)

    def anchor(self, name) -> float:
        if name == "box":
            return (self.smin + self.smax) / 2
        if name == "left":
            return self.smin
        if name == "right":
            return self.smax
        return (self.fs0 + self.fs1) / 2

    def xy(self, s, d):
        k = self.F - d
        return (self.t[0] * s + self.n[0] * k, self.t[1] * s + self.n[1] * k)

    def angle(self) -> float:
        """The world angle (radians, counter-clockwise from +x) of +s."""
        return math.atan2(self.t[1], self.t[0])

    def rect(self, s0, s1, d0, d1):
        """The counter-clockwise ring of s in [s0, s1], d in [d0, d1]."""
        pts = [self.xy(s0, d0), self.xy(s1, d0), self.xy(s1, d1), self.xy(s0, d1)]
        return pts if geom.area(pts) > 0 else pts[::-1]
