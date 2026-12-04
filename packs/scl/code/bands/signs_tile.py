"""The shop signs' glyph atlas (packs/scl/sheets/tiles_signs.yaml): flat white colour, flat normal, and the
glyphs' coverage in the data map (the material reads it as its opacity, alpha-tested; urbiq/signs/atlas.py)."""
import numpy as np

from urbiq.signs import atlas
from urbiq.textures import tiles as T
from urbiq.textures.canvas import Canvas, F

T.LIGHT["bne_urbiq_scl_signs"] = False        # (no baked light on a flat atlas)


@T.tile
def signs(c: Canvas):
    cov = atlas.coverage()
    rows = np.minimum((np.arange(c.H) * cov.shape[0]) // c.H, cov.shape[0] - 1)
    cols = np.minimum((np.arange(c.W) * cov.shape[1]) // c.W, cov.shape[1] - 1)
    c.rgb[:] = 1.0
    c.hgt[:] = 0.0
    c.rough[:] = cov[np.ix_(rows, cols)].astype(F)
