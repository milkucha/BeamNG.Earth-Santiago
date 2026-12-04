"""A stroke font drawn by script: no font file from the host. Two styles, "sans" (a plain grotesque) and "cond" (a
bold condensed one, the shop-sign workhorse).

Glyphs are polylines on a grid 6 units high (baseline 0, x-height 4, capitals and ascenders 6, descenders -2);
`stroke(ch)` gives (strokes, width) in those units. Accents are composed from marks over the base letter (NFD), so
every Spanish accent, the ñ and the ü exist, and `sanitize()` maps what the font lacks to something it has.
`render_line` rasterises one line of text with round-capped strokes, supersampled, into a float 0..1 coverage mask.
"""
import math
import unicodedata

import numpy as np
from PIL import Image, ImageDraw

CAP = 6.0
GAP = 1.15                  # units between letters (sans)


def arc(cx, cy, rx, ry, a0, a1, n=14):
    """Points of an ellipse arc from angle a0 to a1 (degrees, counter-clockwise from +x; a1 < a0 runs clockwise)."""
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def ell(cx, cy, rx, ry):
    return arc(cx, cy, rx, ry, 90, 450, 24)


def dot(x, y):
    return [(x, y), (x, y + 0.02)]


def _six():
    return [arc(3.6, 3.0, 3.6, 3.0, 82, 180, 10) + [(0.0, 2.0)], ell(2.0, 2.0, 2.0, 2.0)]


def _flip(strokes, w=4.0, h=6.0):
    return [[(w - x, h - y) for x, y in s] for s in strokes]


G = {}      # char -> (strokes, advance width in units)


def _g(ch, w, *strokes):
    G[ch] = ([list(s) for s in strokes], float(w))


# capitals
_g("A", 4, [(0, 0), (2, 6), (4, 0)], [(0.75, 2.1), (3.25, 2.1)])
_g("B", 3.9, [(0, 0), (0, 6)], [(0, 6), (2.4, 6)] + arc(2.4, 4.5, 1.4, 1.5, 90, -90) + [(0, 3)],
   [(0, 3), (2.6, 3)] + arc(2.6, 1.5, 1.4, 1.5, 90, -90) + [(0, 0)])
_g("C", 4, arc(2, 3, 2, 3, 38, 322, 22))
_g("D", 4, [(0, 0), (0, 6), (1.5, 6)] + arc(1.5, 3, 2.5, 3, 90, -90) + [(0, 0)])
_g("E", 3.6, [(3.6, 6), (0, 6), (0, 0), (3.6, 0)], [(0, 3), (2.8, 3)])
_g("F", 3.4, [(3.4, 6), (0, 6), (0, 0)], [(0, 3), (2.7, 3)])
_g("G", 4, arc(2, 3, 2, 3, 38, 360, 24) + [(2.2, 3)])
_g("H", 4, [(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)])
_g("I", 0.3, [(0, 0), (0, 6)])
_g("J", 3.4, [(3.4, 6), (3.4, 2)] + arc(1.7, 2, 1.7, 2, 0, -160, 10))
_g("K", 4, [(0, 0), (0, 6)], [(4, 6), (0, 2.3)], [(1.2, 3.5), (4, 0)])
_g("L", 3.4, [(0, 6), (0, 0), (3.4, 0)])
_g("M", 4.8, [(0, 0), (0, 6), (2.4, 1.8), (4.8, 6), (4.8, 0)])
_g("N", 4, [(0, 0), (0, 6), (4, 0), (4, 6)])
_g("O", 4.2, ell(2.1, 3, 2.1, 3))
_g("P", 3.8, [(0, 0), (0, 6), (2.2, 6)] + arc(2.2, 4.4, 1.6, 1.6, 90, -90) + [(0, 2.8)])
_g("Q", 4.2, ell(2.1, 3, 2.1, 3), [(2.5, 1.5), (4.2, -0.5)])
_g("R", 4, [(0, 0), (0, 6), (2.2, 6)] + arc(2.2, 4.4, 1.6, 1.6, 90, -90) + [(0, 2.8)], [(1.9, 2.8), (4, 0)])
_g("S", 3.9, arc(2, 4.5, 1.9, 1.5, 25, 270, 16) + arc(2, 1.5, 2, 1.5, 90, -158, 16)[1:])
_g("T", 4, [(0, 6), (4, 6)], [(2, 6), (2, 0)])
_g("U", 4, [(0, 6), (0, 2)] + arc(2, 2, 2, 2, 180, 360, 14) + [(4, 6)])
_g("V", 4, [(0, 6), (2, 0), (4, 6)])
_g("W", 6, [(0, 6), (1.5, 0), (3, 5), (4.5, 0), (6, 6)])
_g("X", 4, [(0, 0), (4, 6)], [(0, 6), (4, 0)])
_g("Y", 4, [(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)])
_g("Z", 3.8, [(0, 6), (3.8, 6), (0, 0), (3.8, 0)])
# digits
_g("0", 4, ell(2, 3, 2, 3))
_g("1", 2.4, [(0, 4.8), (1.7, 6), (1.7, 0)])
_g("2", 4, arc(2, 4.4, 1.9, 1.6, 160, -35, 14) + [(0, 0), (4, 0)])
_g("3", 4, arc(2, 4.5, 1.8, 1.5, 150, -90, 14) + arc(2, 1.5, 2, 1.5, 90, -150, 14))
_g("4", 4.2, [(3.2, 0), (3.2, 6), (0, 1.8), (4.2, 1.8)])
_g("5", 4, [(3.6, 6), (0.5, 6), (0.4, 3.3)] + arc(1.9, 2.0, 2.0, 2.0, 125, -150, 16))
_six_g = _six()
_g("6", 4, *_six_g)
_g("7", 4, [(0, 6), (4, 6), (1.4, 0)])
_g("8", 4, ell(2, 4.5, 1.7, 1.5), ell(2, 1.5, 2, 1.5))
_g("9", 4, *_flip(_six_g))
# lowercase
_g("a", 3.6, ell(1.8, 2, 1.8, 2), [(3.6, 4), (3.6, 0)])
_g("b", 3.7, [(0, 6), (0, 0)], ell(1.9, 2, 1.8, 2))
_g("c", 3.7, arc(2, 2, 1.9, 2, 45, 315, 16))
_g("d", 3.7, [(3.7, 6), (3.7, 0)], ell(1.8, 2, 1.8, 2))
_g("e", 3.8, [(0.1, 2), (3.8, 2)] + arc(1.95, 2, 1.85, 2, 0, 322, 20))
_g("f", 2.6, [(1.1, 0), (1.1, 4.8)] + arc(2.1, 4.8, 1.0, 1.2, 180, 40, 8), [(0, 4), (2.6, 4)])
_g("g", 3.6, ell(1.8, 2, 1.8, 2), [(3.6, 4), (3.6, -0.6)] + arc(1.9, -0.6, 1.7, 1.3, 0, -160, 10))
_g("h", 3.6, [(0, 6), (0, 0)], arc(1.8, 2.6, 1.8, 1.4, 180, 0, 12) + [(3.6, 0)])
_g("i", 0.4, [(0.2, 0), (0.2, 4)], dot(0.2, 5.4))
_g("j", 1.4, [(1.4, 4), (1.4, -0.6)] + arc(0.4, -0.6, 1.0, 1.2, 0, -150, 8), dot(1.4, 5.4))
_g("k", 3.6, [(0, 6), (0, 0)], [(3.4, 4), (0, 1.7)], [(1.1, 2.6), (3.6, 0)])
_g("l", 1.4, [(0.2, 6), (0.2, 1)] + arc(1.2, 1, 1.0, 1.0, 180, 270, 6))
_g("m", 5.6, [(0, 0), (0, 4)], arc(1.4, 2.7, 1.4, 1.3, 180, 0, 10) + [(2.8, 0)],
   [(2.8, 2.7)] + arc(4.2, 2.7, 1.4, 1.3, 180, 0, 10) + [(5.6, 0)])
_g("n", 3.6, [(0, 0), (0, 4)], [(0, 2.7)] + arc(1.8, 2.7, 1.8, 1.3, 180, 0, 12) + [(3.6, 0)])
_g("o", 3.8, ell(1.9, 2, 1.9, 2))
_g("p", 3.7, [(0, 4), (0, -2)], ell(1.9, 2, 1.8, 2))
_g("q", 3.7, [(3.7, 4), (3.7, -2)], ell(1.8, 2, 1.8, 2))
_g("r", 2.6, [(0, 0), (0, 4)], [(0, 2.4)] + arc(1.8, 2.4, 1.8, 1.6, 180, 60, 8))
_g("s", 3.5, arc(1.8, 3.0, 1.6, 1.0, 30, 270, 12) + arc(1.8, 1.0, 1.8, 1.0, 90, -150, 12)[1:])
_g("t", 2.6, [(1.1, 5.4), (1.1, 0.9)] + arc(2.0, 0.9, 0.9, 0.9, 180, 270, 6) + [(2.6, 0)], [(0, 4), (2.6, 4)])
_g("u", 3.6, [(0, 4), (0, 1.6)] + arc(1.8, 1.6, 1.8, 1.6, 180, 360, 12), [(3.6, 4), (3.6, 0)])
_g("v", 3.6, [(0, 4), (1.8, 0), (3.6, 4)])
_g("w", 5.6, [(0, 4), (1.4, 0), (2.8, 3.2), (4.2, 0), (5.6, 4)])
_g("x", 3.6, [(0, 0), (3.6, 4)], [(0, 4), (3.6, 0)])
_g("y", 3.6, [(0, 4), (1.8, 0)], [(3.6, 4), (0.9, -2)])
_g("z", 3.4, [(0, 4), (3.4, 4), (0, 0), (3.4, 0)])
# punctuation
_g(" ", 2.2)
_g(".", 0.4, dot(0.2, 0.2))
_g(",", 0.6, [(0.4, 0.6), (0.05, -0.9)])
_g("-", 2.4, [(0, 2.8), (2.4, 2.8)])
_g("'", 0.4, [(0.2, 6), (0.2, 4.6)])
_g("!", 0.4, [(0.2, 6), (0.2, 1.8)], dot(0.2, 0.2))
_g("?", 3.4, arc(1.7, 4.5, 1.7, 1.5, 165, -60, 14) + [(1.7, 2.9), (1.7, 2.0)], dot(1.7, 0.2))
_g("/", 2.6, [(0, 0), (2.6, 6)])
_g(":", 0.4, dot(0.2, 0.2), dot(0.2, 3.4))
_g("+", 3, [(0, 3), (3, 3)], [(1.5, 1.5), (1.5, 4.5)])
_g("(", 1.4, arc(2.6, 2, 2.6, 4.2, 140, 220, 10))
_g(")", 1.4, arc(-1.2, 2, 2.6, 4.2, 40, -40, 10))
_g("&", 4.2, [(4.0, 0), (0.6, 3.7)] + arc(1.8, 4.6, 1.2, 1.4, 215, -40, 12) + [(0.3, 1.7)] +
   arc(1.95, 1.3, 1.7, 1.3, 190, 370, 12)[:11])
_g("%", 5, ell(1.0, 4.9, 1.0, 1.1), ell(4.0, 1.1, 1.0, 1.1), [(0.4, 0), (4.6, 6)])
_g("_", 3.6, [(0, -0.9), (3.6, -0.9)])
_g("*", 2.4, [(1.2, 5.6), (1.2, 3.2)], [(0, 4.9), (2.4, 3.9)], [(0, 3.9), (2.4, 4.9)])
_g("#", 4, [(1.2, 0), (1.6, 6)], [(2.6, 0), (3.0, 6)], [(0, 1.8), (4, 1.8)], [(0, 4.2), (4, 4.2)])

# accent marks over capitals / lowercase: (strokes relative to the letter's centre x, height of the letter)
_MARKS = {
    "́": lambda cx, top: [[(cx - 0.5, top + 0.7), (cx + 0.7, top + 1.7)]],                    # acute
    "̀": lambda cx, top: [[(cx - 0.7, top + 1.7), (cx + 0.5, top + 0.7)]],                    # grave
    "̂": lambda cx, top: [[(cx - 0.9, top + 0.7), (cx, top + 1.7), (cx + 0.9, top + 0.7)]],   # circumflex
    "̈": lambda cx, top: [dot(cx - 0.75, top + 1.0), dot(cx + 0.75, top + 1.0)],              # diaeresis
    "̃": lambda cx, top: [[(cx - 1.0, top + 0.9), (cx - 0.5, top + 1.5), (cx + 0.5, top + 1.1), (cx + 1.0, top + 1.7)]],  # tilde
    "̌": lambda cx, top: [[(cx - 0.9, top + 1.7), (cx, top + 0.7), (cx + 0.9, top + 1.7)]],   # caron
    "̊": lambda cx, top: [ell(cx, top + 1.2, 0.5, 0.5)],                                      # ring
    "̧": lambda cx, top: [[(cx, -0.1), (cx + 0.2, -1.0), (cx - 0.5, -1.2)]],                  # cedilla
}
_CAPS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
_TALL = set("bdfhklt")                  # lowercase whose stem reaches the ascender
_SWAP = {"’": "'", "‘": "'", "´": "'", "`": "'", "–": "-", "—": "-", "·": "-",
         " ": " ", "_": "-", "“": "'", "”": "'", '"': "'", "|": "-", "@": "a", "ß": "ss",
         "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ø": "o", "Ø": "O",
         "…": "..", "º": "o", "ª": "a", "°": "o", "™": "", "®": "", "©": "",
         "[": "(", "]": ")", "{": "(", "}": ")", "¿": "?", "¡": "!", ";": ",", "=": "-", "<": "-", ">": "-",
         "×": "x", "~": "-", "^": "'", "$": "S", "€": "E"}


def _compose(ch):
    """(base, [marks]) of a character the table has no glyph for, or None."""
    d = unicodedata.normalize("NFD", ch)
    base, marks = d[0], d[1:]
    if base in G and all(m in _MARKS for m in marks):
        return base, list(marks)
    return None


def has(ch: str) -> bool:
    return ch in G or _compose(ch) is not None


def sanitize(text: str) -> str:
    """Text the font can draw: NFC, whitespace folded, look-alikes swapped (’ to ', – to -), what cannot be drawn
    dropped."""
    out = []
    for ch in unicodedata.normalize("NFC", " ".join(str(text).split())):
        ch = _SWAP.get(ch, ch)
        for c in unicodedata.normalize("NFC", ch):
            if has(c):
                out.append(c)
    return " ".join("".join(out).split())


def glyph(ch: str):
    """(strokes, advance) of one character, accents composed; its marks are strokes too."""
    if ch in G:
        return G[ch]
    base, marks = _compose(ch)
    strokes, w = G[base]
    strokes = [list(s) for s in strokes]
    if base == "i":
        strokes = [strokes[0]]                      # no dot under an accent
    top = CAP if base in _CAPS else CAP if base in _TALL else 4.0
    cx = w / 2 if base != "i" else 0.2
    if base in "tf":
        cx = 1.3
    for m in marks:
        if m == "̧":
            strokes += _MARKS[m](cx, top)
        else:
            # (an accent over a capital sits a little lower so a two-line sign still fits)
            strokes += _MARKS[m](cx, top if base in _CAPS else top if base != "i" else 4.0)
    return strokes, w


# style: (x scale, stroke width in units, gap in units)
STYLES = {"sans": (1.0, 0.72, 1.9), "cond": (0.78, 1.0, 1.85)}


def text_width(text: str, style: str = "sans") -> float:
    """Width of one line in units (cap height 6)."""
    sx, sw, gap = STYLES[style]
    return sum(glyph(c)[1] * sx + gap for c in text) - (gap if text else 0.0) + sw


def render_line(text: str, height_px: float, style: str = "sans", ss: int = 4):
    """Coverage 0..1 (float32, rows top to bottom) of one line, capitals `height_px` high; the array's height
    holds ascenders and descenders and its width the text's. Returns (mask, baseline row of the array, px per unit)."""
    sx, sw, gap = STYLES[style]
    k = height_px / CAP
    pad = sw / 2
    top_u, bot_u = CAP + 2.2, -2.4                  # room for accents above and descenders below
    W = max(1, math.ceil(text_width(text, style) * k)) + 2
    H = math.ceil((top_u - bot_u) * k) + 2
    im = Image.new("L", (W * ss, H * ss), 0)
    dr = ImageDraw.Draw(im)
    lw = max(1, round(sw * k * ss))
    x = pad
    for ch in text:
        strokes, adv = glyph(ch)
        for s in strokes:
            pts = [((x + px * sx) * k * ss + ss, (top_u - py) * k * ss + ss) for px, py in s]
            dr.line(pts, fill=255, width=lw, joint="curve")
            r = lw / 2
            for (cx, cy) in (pts[0], pts[-1]):
                dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
        x += adv * sx + gap
    a = np.asarray(im.resize((W, H), Image.BOX), np.float32) / 255.0
    return a, (top_u * k + 1), k
