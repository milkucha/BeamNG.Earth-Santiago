import numpy as np

from urbiq.corridor import Corridor

# a straight 2 km axis running east along a parallel
C = Corridor([[-70.70, -33.45], [-70.6785, -33.45]], 600, {"A": 0.0, "B": 2000.0},
             heritage=[{"name": "h", "ring": [[-70.695, -33.451], [-70.690, -33.451], [-70.690, -33.449], [-70.695, -33.449]]}])


def test_chainage_and_side():
    s, off = C.locate(-33.449, -70.69)          # ~111 m north of the axis
    assert abs(off - 111.2) < 1.5 and 900 < s < 950
    s2, off2 = C.locate(-33.451, -70.69)
    assert off2 < 0 and abs(s - s2) < 1e-6


def test_outside_the_buffer_is_none():
    assert C.locate(-33.44, -70.69) is None     # ~1.1 km north
    assert C.locate(-33.45, -70.75) is None     # west of the west end
    assert abs(C.length - 1995) < 15


def test_heritage():
    assert C.heritage_at(-33.4501, -70.692) == "h" and C.heritage_at(-33.4501, -70.685) is None

