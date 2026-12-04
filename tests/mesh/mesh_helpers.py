"""Shared fixtures of the mesh tests: footprints, designs, a sink that also logs its quads."""
import math
from dataclasses import replace

import numpy as np

from urbiq import design
from urbiq.mesh import RecordingSink
from urbiq.model import Building


def rect(w, d, x=0.0, y=0.0):
    return np.array([[x, y], [x + w, y], [x + w, y + d], [x, y + d]], float)


def ring_l():
    return np.array([[0, 0], [24, 0], [24, 10], [10, 10], [10, 22], [0, 22]], float)


SHAPES = {
    "rect": rect(14.0, 22.0),
    "wide": rect(30.0, 12.0),
    "L": ring_l(),
    "U": np.array([[0, 0], [30, 0], [30, 20], [20, 20], [20, 8], [10, 8], [10, 20], [0, 20]], float),
    "triangle": np.array([[0, 0], [20, 0], [6, 15]], float),
    "clockwise": rect(14.0, 22.0)[::-1].copy(),
    "closed": np.vstack([rect(10, 10), [[0, 0]]]),
    "dupes": np.array([[0, 0], [0, 0], [12, 0], [12, 0.001], [12, 9], [6, 9], [0, 9], [0, 9]], float),
    "circle": np.array([[20 * math.cos(t), 20 * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 120)[:-1]]),
    "skew": np.array([[0, 0], [18, 3], [16, 19], [-2, 14]], float),
}
DEGENERATE = {
    "empty": np.zeros((0, 2)),
    "one": np.array([[1.0, 2.0]]),
    "two": np.array([[0, 0], [5, 0]], float),
    "collinear": np.array([[0, 0], [5, 0], [10, 0]], float),
    "tiny": rect(0.5, 0.5),
    "nan": np.array([[0, 0], [np.nan, 0], [5, 5], [0, 5]], float),
    "bowtie": np.array([[0, 0], [10, 10], [10, 0], [0, 10]], float),
    "spike": np.array([[0, 0], [10, 0], [10, 10], [5, 10], [5, 30], [5.0, 10.0], [0, 10]], float),
}
SEEDS = (0.13, 0.52, 0.91)


def make(name, ring, seed=0.37, **kw):
    over = {k: kw.pop(k) for k in list(kw) if k in ("roof", "parapet", "setback_top", "front", "floors_d")}
    b = Building(ring=np.asarray(ring), lat=-33.44, lon=-70.65, seed=seed, **kw)
    d = design.make(name, b)
    if "floors_d" in over:
        d = replace(d, floors=over.pop("floors_d"))
    return replace(d, **over) if over else d


class QuadSink(RecordingSink):
    def __init__(self):
        super().__init__()
        self.quads = []

    def quad(self, a, b, c, d, uva, uvb, uvc, uvd, mat):
        self.quads.append(((a, b, c, d), (uva, uvb, uvc, uvd), mat[0]))
        super().quad(a, b, c, d, uva, uvb, uvc, uvd, mat)


def tri_normal(P, t):
    a, b, c = P[t[0]], P[t[1]], P[t[2]]
    return np.cross(b - a, c - a)
