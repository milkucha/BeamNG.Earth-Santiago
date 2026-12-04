"""Comuna entry signs off the carriageways (urbiq.entry_signs)."""
import numpy as np
import shapely

from urbiq import entry_signs
from urbiq.lint import carriageways


def _row(x, y, name="Providencia", g="entry"):
    return [g, x, y, 0.0, 90.0, 1.0, 2.1, 0.0, name]


# a dual carriageway: two 10 m wide roads along x, centres 20 m apart (a 10 m median); a side road far away
DUAL = [(np.array([[-200.0, 0], [200, 0]]), 5.0), (np.array([[-200.0, 20], [200, 20]]), 5.0)]


def test_signs_on_median_or_lane_move_to_a_clear_kerb_or_drop():
    rows = [_row(0, -3, "A"), _row(100, 10, "C"), _row(150, 30, "D"), _row(0, 40, "E")]
    out = {r[8]: r for r in entry_signs.relocate(rows, DUAL)}
    cw = carriageways(DUAL)
    assert "C" not in out                                   # on the median: no kerb within MAX_MOVE_M
    assert all(not cw.contains(shapely.Point(r[1], r[2])) for r in out.values())
    assert -5 - 2 < out["A"][2] < -5                        # in the outer lane: out to its kerb, a metre or so clear
    assert out["D"][1:3] == [150, 30] and out["E"][1:3] == [0, 40]      # already clear: untouched


def test_a_face_pair_moves_together_and_duplicates_go():
    rows = [_row(0, -3, "A", "entry"), _row(0, -3, "A", "exit"), _row(20, -3, "A", "entry"), _row(20, -3, "A", "exit"),
            _row(200, 40, "A", "entry")]
    out = entry_signs.relocate(rows, DUAL)
    assert [r[0] for r in out] == ["entry", "exit", "entry"]        # the second pair is within 50 m: dropped
    assert out[0][1:3] == out[1][1:3] and out[0][2] < -5
    assert out[2][1:3] == [200, 40]


def test_no_roads_changes_nothing():
    rows = [_row(1, 2), _row(3, 4, "B")]
    assert entry_signs.relocate(rows, []) == rows
