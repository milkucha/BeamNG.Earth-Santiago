"""Industrial sheds, warehouses, big boxes (bne_urbiq_scl_facade_low)."""
import math

import numpy as np

from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures.bands import low_kit as K
from urbiq.textures.bands._base import _seed, band, bays
from urbiq.textures.canvas import Canvas, F, sd_arch, sd_circle


@band(period=2)
def galpon(c: Canvas, b, var):
    s0 = _seed(c, "gal")
    P.plaster(c, s0)
    P.corrugated(c, 0, 1.0, c.w_m, c.h_m, 0.076, P.GALV, s0, 0.02, True, 0.5, rust=0.35)
    P.block_plinth(c, 0, 0, c.w_m, 1.0, s0 + 1)
    c.rect(0, 0.95, c.w_m, 1.05, color=(0.55, 0.56, 0.57), height=0.05)
    c.rect(0, c.h_m - 0.15, c.w_m, c.h_m, color=(0.70, 0.71, 0.72), height=0.06)      # flashing
    for k, x, w in bays(c, b.bays):
        s = _seed(c, "gd", k)
        if k % 2 == 0:           # the big roller door
            dx0, dx1 = x + 1.0, x + 5.0
            c.rect(dx0 - 0.15, 0, dx1 + 0.15, 4.75, color=(0.32, 0.33, 0.34), height=0.06)
            P.roller_shutter(c, dx0, 0.0, dx1, 4.6, down=1.0, color=(0.74, 0.75, 0.74), seed=s, slat=0.11,
                             box=0.45)
            P.streaks(c, dx0, dx1, 4.15, 1.5, 0.08, s)
        else:                    # a personnel door and a band of translucent sheets
            P.metal_gate(c, x + 1.0, 0.0, x + 2.0, 2.1, (0.30, 0.40, 0.55), s, style="plain")
            c.rect(x, 4.6, x + w, 5.3, color=lambda X, Z: np.asarray((0.82, 0.84, 0.78), np.float32) *
                   (0.9 + 0.1 * np.cos((X % 0.076) / 0.076 * 2 * math.pi))[..., None], height=0.02, rough=0.3)
        for px in (x + 0.02, x + w / 2):
            c.rect(px - 0.02, 1.0, px + 0.02, c.h_m, mul=0.85)     # sheet laps
    P.streaks(c, 0, c.w_m, c.h_m - 0.15, 2.0, 0.12, s0 + 5)
    K.graffiti(c, 0, c.w_m, 0.1, 2.4, s0 + 6, n=5, scale_m=0.7)
