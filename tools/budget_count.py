"""Counting helpers of the tile budget (tools/build_tiles.py, tools/budget_report.py). Pure numpy, no upstream imports."""
from collections import Counter

import numpy as np

CAP_TRIS = 13000


class CountSink:
    """A Sink that counts triangles per material name and passes every call on to `inner` (None: only counts)."""

    def __init__(self, inner=None):
        self.inner, self.tris = inner, Counter()

    def quad(self, a, b, c, d, uva, uvb, uvc, uvd, mat):
        self.tris[mat[0]] += 2
        if self.inner is not None:
            self.inner.quad(a, b, c, d, uva, uvb, uvc, uvd, mat)

    def tri(self, a, b, c, uva, uvb, uvc, mat):
        self.tris[mat[0]] += 1
        if self.inner is not None:
            self.inner.tri(a, b, c, uva, uvb, uvc, mat)

    def poly(self, pts3, uv, mat):
        self.tris[mat[0]] += max(len(pts3) - 2, 0)
        if self.inner is not None:
            self.inner.poly(pts3, uv, mat)

    @property
    def total(self) -> int:
        return sum(self.tris.values())


def count_calls(mod, name, counter, key):
    """Replace mod.<name>(sink, ...) by a version that counts the triangles drawn into counter[key]."""
    orig = getattr(mod, name)

    def wrapped(sink, *a, **k):
        cs = CountSink(sink)
        try:
            return orig(cs, *a, **k)
        finally:
            counter[key] += cs.total
    setattr(mod, name, wrapped)


def tris_by_material(parts) -> dict:
    """{material name: triangles} of build_parts' parts (P, UV, T, M, mats, ...)."""
    out = Counter()
    for p in parts:
        M, mats = np.asarray(p[3]), p[4]
        for mi, n in zip(*np.unique(M, return_counts=True)):
            out[str(mats[int(mi)])] += int(n)
    return dict(out)


def rows_by_group(rows, names) -> dict:
    """{group name: rows} of Forest rows [group, ...] where group is a name (str) or an index into names."""
    out = Counter()
    for r in rows:
        g = r[0]
        out[g if isinstance(g, str) else names[int(g)]] += 1
    return dict(out)


def headroom(tris, cap: int = CAP_TRIS) -> dict:
    """Free triangles under cap over the tiles: median, p90 (of the headroom), p10 (the tight tail), min, max."""
    h = cap - np.asarray(tris, np.float64)
    q = lambda p: int(round(float(np.percentile(h, p))))  # noqa: E731
    return {"median": q(50), "p90": q(90), "p10": q(10), "min": int(h.min()), "max": int(h.max()),
            "over": int((h < 0).sum()), "tiles": int(len(h))}
