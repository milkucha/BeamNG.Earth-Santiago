"""A small triangle mesh for the street-furniture kit: per-material triangle lists, z up, metres.

Same layout as BeamNG.Earth's prop meshes (tools/build_rail_crossing_props.py: points, normals, uvs and
triangles per material) so the COLLADA writer in `dae.py` follows the French-fences pattern, but no code is
imported from upstream.
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

import numpy as np

Vec = Sequence[float]


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v


def _basis(axis: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Two unit vectors u, v with u x v = axis."""
    ref = np.array([0., 0., 1.]) if abs(axis[2]) < .9 else np.array([1., 0., 0.])
    u = _unit(np.cross(ref, axis))
    return u, np.cross(axis, u)


class Mesh:
    def __init__(self) -> None:
        self.p: list[np.ndarray] = []
        self.n: list[np.ndarray] = []
        self.uv: list[tuple[float, float]] = []
        self.tri: dict[str, list[tuple[int, int, int]]] = {}

    @property
    def triangles(self) -> int:
        return sum(len(t) for t in self.tri.values())

    def face(self, mat: str, pts: Iterable[Vec], normals: Sequence[np.ndarray] | None = None) -> None:
        """A planar convex polygon, counter-clockwise seen from its front, fanned."""
        pts = [np.asarray(q, np.float64) for q in pts]
        flat = _unit(np.cross(pts[1] - pts[0], pts[2] - pts[0]))
        if float(np.linalg.norm(flat)) < 1e-9 and len(pts) > 3:
            flat = _unit(np.cross(pts[2] - pts[0], pts[3] - pts[0]))
        k = len(self.p)
        for i, q in enumerate(pts):
            self.p.append(q)
            self.n.append(normals[i] if normals is not None else flat)
            self.uv.append((float(q[0] + q[1]), float(q[2])))
        t = self.tri.setdefault(mat, [])
        for i in range(1, len(pts) - 1):
            t.append((k, k + i, k + i + 1))

    def box(self, mat: str, c: Vec, half: Vec, axes: Sequence[Vec] | None = None,
            skip: str = "") -> None:
        """A box at c, half sizes along axes (default the world's). skip: faces left out, of "xXyYzZ"
        (lower case the - side)."""
        ax = np.eye(3) if axes is None else np.asarray(axes, np.float64)
        c, h = np.asarray(c, np.float64), np.asarray(half, np.float64)
        v = lambda sx, sy, sz: c + ax[0] * sx * h[0] + ax[1] * sy * h[1] + ax[2] * sz * h[2]
        for key, quad in (("x", ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1))),
                          ("X", ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1))),
                          ("y", ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1))),
                          ("Y", ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1))),
                          ("z", ((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1))),
                          ("Z", ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)))):
            if key not in skip:
                self.face(mat, [v(*q) for q in quad])

    def bar(self, mat: str, a: Vec, b: Vec, half_w: float, half_d: float, side: Vec = (1., 0., 0.),
            skip: str = "") -> None:
        """A box from a to b; half_w along `side` (made square to a-b), half_d across both."""
        a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
        along = b - a
        length = float(np.linalg.norm(along))
        along /= length
        s = _unit(np.asarray(side, np.float64) - along * float(np.dot(side, along)))
        self.box(mat, (a + b) / 2, (half_w, half_d, length / 2), (s, np.cross(along, s), along), skip)

    def lathe(self, mat: str, profile: Sequence[tuple[float, float]], segs: int, origin: Vec = (0., 0., 0.),
              axis: Vec = (0., 0., 1.), smooth: bool = True, phase: float = 0., scale: Vec = (1., 1.)) -> None:
        """Revolve a profile of (radius, height along axis) points around the axis. Outward faces: a profile
        that rises on the outside, runs inward over a top, falls on an inside. scale stretches the two radial
        directions (an oval section)."""
        o, ax = np.asarray(origin, np.float64), _unit(np.asarray(axis, np.float64))
        u, v = _basis(ax)
        angles = [phase + 2 * math.pi * i / segs for i in range(segs + 1)]
        ring = [u * math.cos(a) * scale[0] + v * math.sin(a) * scale[1] for a in angles]
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            dr, dz = r1 - r0, z1 - z0
            for i in range(segs):
                q = [o + ax * z0 + ring[i] * r0, o + ax * z0 + ring[i + 1] * r0,
                     o + ax * z1 + ring[i + 1] * r1, o + ax * z1 + ring[i] * r1]
                normals = None
                if smooth:
                    nrm = [_unit(ring[j] * dz - ax * dr * math.hypot(*scale) / math.sqrt(2)) for j in (i, i + 1)]
                    normals = [nrm[0], nrm[1], nrm[1], nrm[0]]
                if r0 < 1e-9:
                    self.face(mat, q[1:], normals and normals[1:])
                elif r1 < 1e-9:
                    self.face(mat, q[:3], normals and normals[:3])
                else:
                    self.face(mat, q, normals)

    def tube(self, mat: str, a: Vec, b: Vec, r0: float, r1: float | None = None, sides: int = 6,
             caps: bool = True, phase: float = 0.) -> None:
        """A (tapered) prism from a to b."""
        a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
        r1 = r0 if r1 is None else r1
        length = float(np.linalg.norm(b - a))
        prof = [(r0, 0.), (r1, length)]
        if caps:
            prof = [(0., 0.), *prof, (0., length)]
        self.lathe(mat, prof, sides, a, b - a, smooth=sides > 5, phase=phase)

    def blob(self, mat: str, c: Vec, radii: Vec, axis: Vec = (0., 0., 1.), segs: int = 8, rings: int = 4) -> None:
        """An ellipsoid: radii (along axis, the two across)."""
        c, ax = np.asarray(c, np.float64), _unit(np.asarray(axis, np.float64))
        ra = radii[0]
        prof = [(math.sin(math.pi * i / rings), -ra * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
        self.lathe(mat, [(1e-10 if r < 1e-6 else r, z) for r, z in prof], segs, c, ax,
                   scale=(radii[1], radii[2]))

    def moved(self, dx: float, dy: float, dz: float = 0.) -> "Mesh":
        m = Mesh()
        d = np.array([dx, dy, dz])
        m.p = [q + d for q in self.p]
        m.n, m.uv = list(self.n), list(self.uv)
        m.tri = {k: list(v) for k, v in self.tri.items()}
        return m

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        a = np.array(self.p)
        return a.min(axis=0), a.max(axis=0)
