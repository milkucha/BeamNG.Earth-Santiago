import numpy as np

from urbiq import atlas
from urbiq.textures import night, sheets

BAND = "col_cont_win"
_cache = {}


def _band():
    if not _cache:
        b = atlas.band(BAND)
        rgb, _h, rough = sheets.render_band(BAND, 0.25, 1)
        _cache.update(b=b, rgb=rgb, rough=rough, out=night.band_maps(b, rgb, rough))
    return _cache


def test_mask_sits_on_window_cells():
    d = _band()
    cs = night.cells(d["rough"], d["b"])
    assert len(cs) >= 4                                   # bays of windows, not one blob
    lit_any = np.maximum.reduce([o.max(2) for o in d["out"][0]]) > 0.02
    assert lit_any.any()
    glass = d["rough"] < 0.2
    assert not (lit_any & ~night._grow(glass, 1)).any()   # nothing lit outside a window


def test_deterministic_and_nested_steps():
    d = _band()
    again, _ = night.band_maps(d["b"], d["rgb"], d["rough"])
    outs = d["out"][0]
    assert all((a == b).all() for a, b in zip(outs, again))
    on = [o.max(2) > 0.02 for o in outs]
    assert not (on[1] & ~on[0]).any() and not (on[2] & ~on[1]).any()


def test_lit_share_in_range():
    n, lit = 0, 0
    for k in range(4000):
        u, level, tint = night.cell_look("bne_urbiq_scl_old_c", "x", (k * 0.37, k * 0.11), "flat")
        n += 1
        lit += u < night.SHARE["flat"][0]
        assert 0 < level <= 1 and max(tint) <= 1
    assert abs(lit / n - night.SHARE["flat"][0]) < 0.03
    assert night.SHARE["office"][2] < night.SHARE["flat"][2] < night.SHARE["shop"][2]
