"""The glyph atlas of the shop signs: one 1024 x 1024 coverage map (the material `bne_urbiq_scl_signs`).

A sign is a board quad plus one quad per letter, all of this one material. The atlas holds the coverage of every
glyph of both styles of urbiq.signs.font and one solid cell (the board). The material is alpha-tested on that map
(`opacityMap`, as upstream's `bne_sign_glyph` does for its road signs) and tinted by vertex colour, so the board
colour and the text colour are the quads' tints and the whole city's signs cost 1 MB of texture, not an atlas of
rendered signs (8 MB of colour map and as much again of normal map for every ~800 signs).

`layout()` says where each glyph sits (pixels), `coverage()` draws the map. Both are pure functions of the font.
"""
import unicodedata
from functools import lru_cache

import numpy as np

from urbiq.signs import font

MATERIAL = "bne_urbiq_scl_signs"
SIZE = 1024                 # px, square
CAP_PX = 52                 # capital height of the glyph cells
PAD = 3                     # px of empty coverage round every cell (mip-maps must not bleed)
SOLID = (SIZE - 48, SIZE - 48, 40, 40)      # x, y, w, h of the board's solid cell (bottom right)
ACCENTED = "ÁÉÍÓÚÜÑáéíóúüñÇç"
CHARS = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,-'!?/:+()&%" + ACCENTED)
STYLES = tuple(font.STYLES)


def fit(text: str) -> str:
    """text with what the atlas lacks reduced: an accent it has no glyph for dropped (ô to o), the rest as
    font.sanitize."""
    out = []
    for ch in font.sanitize(text):
        if ch == " " or ch in CHARS:
            out.append(ch)
            continue
        base = unicodedata.normalize("NFD", ch)[0]
        if base in CHARS:
            out.append(base)
    return " ".join("".join(out).split())


@lru_cache(maxsize=None)
def _glyph(style: str, ch: str):
    return font.render_line(ch, CAP_PX, style)


@lru_cache(maxsize=1)
def layout() -> dict:
    """{(style, char): (x, y, w, h, baseline_row, px per unit)}: the cell of each glyph in pixels (y down)."""
    out = {}
    x = y = PAD
    row_h = _glyph("sans", "A")[0].shape[0]
    sx, sy, sw, sh = SOLID
    for style in STYLES:
        for ch in CHARS:
            a, base, k = _glyph(style, ch)
            h, w = a.shape
            if x + w + PAD > SIZE:
                x, y = PAD, y + row_h + PAD
            if y + h + PAD > SIZE or (y + h > sy - PAD and x + w > sx - PAD):
                raise ValueError("sign atlas full: lower CAP_PX or drop glyphs")
            out[(style, ch)] = (x, y, w, h, base, k)
            x += w + PAD
    return out


@lru_cache(maxsize=1)
def coverage() -> np.ndarray:
    """(SIZE, SIZE) float32 0..1: the glyphs' coverage and the solid cell, rows top to bottom."""
    a = np.zeros((SIZE, SIZE), np.float32)
    for (style, ch), (x, y, w, h, _b, _k) in layout().items():
        a[y:y + h, x:x + w] = _glyph(style, ch)[0]
    sx, sy, sw, sh = SOLID
    a[sy - PAD:sy + sh + PAD, sx - PAD:sx + sw + PAD] = 1.0
    return a


def uv(cell) -> tuple:
    """(u0, v0, u1, v1) of a pixel rectangle (x, y, w, h), v up."""
    x, y, w, h = cell[:4]
    return x / SIZE, 1.0 - (y + h) / SIZE, (x + w) / SIZE, 1.0 - y / SIZE


def solid_uv() -> tuple:
    """(u, v) inside the solid cell."""
    x, y, w, h = SOLID
    return (x + w / 2) / SIZE, 1.0 - (y + h / 2) / SIZE
