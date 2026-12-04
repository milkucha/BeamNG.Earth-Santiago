"""The paving tiles (packs/scl/code/bands/paving.py): sizes, seamless both ways, deterministic."""
import numpy as np
import pytest

from urbiq import atlas
from urbiq.textures import sheets

NAMES = ["bne_urbiq_scl_paving_" + n for n in ("paseo", "baldosa", "adoquin", "maicillo", "tactil")]
SCALE = 0.125


def test_sheet_is_registered():
    for n in NAMES:
        assert atlas.tile(n).m[0] > 0


@pytest.mark.parametrize("name", NAMES)
def test_tile_seamless_and_deterministic(name):
    rgb, hgt, rough = sheets.render_tile(name, SCALE)
    assert rgb.shape[:2] == (128, 128) and np.isfinite(rgb).all()
    for a in (rgb, hgt):
        for ax in (0, 1):
            seam = np.abs(np.take(a, 0, ax) - np.take(a, -1, ax)).mean()
            inner = np.abs(np.diff(a, axis=ax)).mean()      # typical step between neighbouring rows
            assert seam <= inner * 3 + 0.01, (name, ax, seam, inner)
    rgb2, hgt2, _ = sheets.render_tile(name, SCALE)
    assert (rgb == rgb2).all() and (hgt == hgt2).all()
