import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import budget_count as bc  # noqa: E402


def test_count_sink_counts_and_forwards():
    seen = []

    class Inner:
        def __getattr__(self, name):
            return lambda *a: seen.append(name)

    s = bc.CountSink(Inner())
    s.quad(*[None] * 8, ("m", (1, 1, 1)))
    s.tri(None, None, None, None, None, None, ("m", 0))
    s.poly([0] * 5, [], ("p", 0))
    assert s.tris == {"m": 3, "p": 3} and s.total == 6 and seen == ["quad", "tri", "poly"]


def test_count_calls():
    class Mod:
        @staticmethod
        def draw(sink, n):
            for _ in range(n):
                sink.quad(*[None] * 8, ("w", 0))
            return n
    c = {"x": 0}
    bc.count_calls(Mod, "draw", c, "x")
    assert Mod.draw(bc.CountSink(), 3) == 3 and c["x"] == 6


def test_tris_rows_headroom():
    parts = [(None, None, None, np.array([0, 0, 1]), ["a", "b"])]
    assert bc.tris_by_material(parts) == {"a": 2, "b": 1}
    assert bc.rows_by_group([[1], ["bench"], [1]], ["x", "tree"]) == {"tree": 2, "bench": 1}
    h = bc.headroom([1000, 13500, 5000])
    assert h["over"] == 1 and h["min"] == -500 and h["median"] == 8000
