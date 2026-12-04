"""Shop signs on the facade: a board quad above the shop door and one quad per letter (urbiq/signs/atlas.py).

`text_layout()` sizes a name to a board (sans, then condensed bold, then smaller, then two lines, then truncated);
`place()` finds each sign's facade edge on the ring the mesher draws and where along it; `draw()` emits the quads.
Everything is a pure function of the inputs (hashes of the name), so a sign looks the same from any tile.

The runtime file `packs/scl/signs/signs.json` is written by pipeline/shop_names.py: per building (keyed by its
centre as the other grid lookups) the signs' text, the facade edge's middle and outward normal relative to that centre, and
where the shop's point lies. `at(lat, lon)` finds a building's signs.
"""
import json
import math
from functools import lru_cache

from urbiq.atlas import ASSETS
from urbiq import brands
from urbiq.design import h01
from urbiq.mesh import geom
from urbiq.signs import atlas, font

SIGNS_JSON = ASSETS / "signs" / "signs.json"
CELL = 1.0 / 5000.0         # degrees (as openheights.py)
REACH_M = 8.0

BOARD_OFF = 0.045           # m the board stands off the wall
TEXT_OFF = 0.058            # m the letters stand off the wall
MARGIN_M = 0.3              # m of board round the text, and the clear space at the ends of a facade edge
MIN_BOARD_W = 2.0
MAX_BOARD_W = 7.5
CAP_FRAC = 0.55             # the capitals' share of the board's height (one line)
MIN_CAP_FRAC = 0.40         # ... smallest one-line size before a second line or truncation
TWO_LINE_CAP_FRAC = 0.34
MIN_CAP_M = 0.17            # below this a letter is unreadable even close up: truncate instead
MAX_REACH_M = 5.0           # a stored edge this far from every facade edge of the ring is not drawn
NORMAL_COS = 0.8
MAX_CHARS = 30

# (board rgb, text rgb): painted boards of an ordinary shop; a chain without an entry in assets/brands.yaml gets one of
# the neutral three; one with an entry shows its parody name on its brand-adjacent board (urbiq/brands.py)
PALETTES = (
    ((0.10, 0.27, 0.19), (0.95, 0.92, 0.80)), ((0.10, 0.16, 0.32), (0.95, 0.95, 0.90)),
    ((0.38, 0.10, 0.14), (0.96, 0.90, 0.80)), ((0.11, 0.11, 0.12), (0.96, 0.80, 0.32)),
    ((0.82, 0.62, 0.14), (0.12, 0.10, 0.08)), ((0.93, 0.88, 0.76), (0.30, 0.12, 0.10)),
    ((0.10, 0.40, 0.42), (0.97, 0.97, 0.95)), ((0.70, 0.30, 0.15), (0.98, 0.95, 0.90)),
    ((0.95, 0.95, 0.93), (0.10, 0.20, 0.40)),
)
NEUTRAL = (((0.20, 0.21, 0.23), (0.94, 0.94, 0.94)), ((0.90, 0.89, 0.85), (0.15, 0.15, 0.17)),
           ((0.30, 0.36, 0.42), (0.95, 0.96, 0.97)))


# ---------------------------------------------------------------------------------------------------- the data

@lru_cache(maxsize=1)
def _grid() -> dict:
    grid: dict = {}
    if SIGNS_JSON.exists():
        by: dict = {}
        for r in json.loads(SIGNS_JSON.read_text(encoding="utf-8"))["signs"]:
            by.setdefault((r["lat"], r["lon"]), []).append(r)
        for (la, lo), rs in by.items():
            grid.setdefault((math.floor(la / CELL), math.floor(lo / CELL)), []).append((la, lo, tuple(rs)))
    return grid


def at(lat: float, lon: float) -> tuple:
    """The signs of the building whose centre is nearest (lat, lon) within REACH_M, or ()."""
    g = _grid()
    if not g:
        return ()
    i, j = math.floor(lat / CELL), math.floor(lon / CELL)
    kx = 111320.0 * math.cos(math.radians(lat))
    best, best_d = (), REACH_M
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            for la, lo, rs in g.get((i + di, j + dj), ()):
                d = math.hypot((lo - lon) * kx, (la - lat) * 111320.0)
                if d < best_d:
                    best, best_d = rs, d
    return best


# ---------------------------------------------------------------------------------------------------- the text

def _name_seed(name: str) -> float:
    return h01(0.0, "sign", name)


def text_layout(name: str, board_w: float, board_h: float, seed: float | None = None):
    """[(text, style, cap_m)] lines (one or two) of `name` on a board_w x board_h m board: capitals if the name's
    hash says so; sans when it fits at full size and the hash prefers it, else condensed bold; shrunk to
    MIN_CAP_FRAC; then two lines; then truncated with a full stop. [] when nothing readable fits."""
    seed = _name_seed(name) if seed is None else seed
    text = atlas.fit(name)
    if not text:
        return []
    if h01(seed, "case") < 0.75:
        text = atlas.fit(text.upper())
    avail = board_w - 2 * MARGIN_M

    def width(t, style, cap):
        return font.text_width(t, style) * cap / font.CAP

    cap = CAP_FRAC * board_h
    prefer = "sans" if h01(seed, "style") < 0.35 else "cond"
    for style in dict.fromkeys((prefer, "cond")):
        if width(text, style, cap) <= avail:
            return [(text, style, cap)]
    cap1 = max(MIN_CAP_FRAC * board_h, MIN_CAP_M)
    if width(text, "cond", cap1) <= avail:
        return [(text, "cond", cap * avail / width(text, "cond", cap))]      # (the largest cap that fits)
    words = text.split(" ")
    if len(words) > 1:
        best = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
        l1, l2 = " ".join(words[:best]), " ".join(words[best:])
        cap2 = TWO_LINE_CAP_FRAC * board_h
        wide = max(width(l1, "cond", cap2), width(l2, "cond", cap2))
        if wide > avail:
            cap2 = cap2 * avail / wide
        if cap2 >= MIN_CAP_M:
            return [(l1, "cond", cap2), (l2, "cond", cap2)]
    t = text
    while len(t) > 3 and width(t + ".", "cond", cap1) > avail:
        t = t[:-1].rstrip()
    if width(t + ".", "cond", cap1) <= avail and len(t) >= 3:
        return [(t + ".", "cond", cap1)]
    return []


def palette(name: str, chain: bool):
    seed = _name_seed(name)
    pal = NEUTRAL if chain else PALETTES
    return pal[int(h01(seed, "palette") * len(pal)) % len(pal)]


# ---------------------------------------------------------------------------------------------------- the ring

def _centre(ring):
    n = len(ring)
    return sum(float(q[0]) for q in ring) / n, sum(float(q[1]) for q in ring) / n


def place(ring, p, facade, signs, ground_h: float):
    """[(j, s_centre, board_w, board_h, record)] for the facade edges of the cleaned ring p. ring: the ring as the
    server has it (its vertex mean is the building's centre the records are relative to); facade: which edges of p
    are facades; ground_h: m of the ground floor."""
    if not signs or ground_h < 2.9:
        return []
    cx, cy = _centre(ring)
    n = len(p)
    fr = [geom.edge_frame(p[j], p[(j + 1) % n]) for j in range(n)]
    per: dict[int, list] = {}
    for r in signs:
        ax, ay = cx + r["dx"], cy + r["dy"]
        best, bj = MAX_REACH_M, None
        for j in range(n):
            L, d, nm = fr[j]
            if not facade[j] or L < MIN_BOARD_W + 2 * MARGIN_M or nm[0] * r["nx"] + nm[1] * r["ny"] < NORMAL_COS:
                continue
            a = p[j]
            t = max(0.0, min(L, (ax - a[0]) * d[0] + (ay - a[1]) * d[1]))
            dist = math.hypot(ax - (a[0] + d[0] * t), ay - (a[1] + d[1] * t))
            if dist < best:
                best, bj = dist, j
        if bj is None:
            continue
        L, d, _ = fr[bj]
        a = p[bj]
        s = (cx + r.get("px", r["dx"]) - a[0]) * d[0] + (cy + r.get("py", r["dy"]) - a[1]) * d[1]
        per.setdefault(bj, []).append((max(0.0, min(L, s)), r))
    out = []
    bh = max(0.5, min(0.9, ground_h - 2.6))
    for j, items in sorted(per.items()):
        L = fr[j][0]
        items.sort(key=lambda t: (t[0], t[1]["name"]))
        items = items[:2]
        edges = [MARGIN_M]
        edges += [(items[i][0] + items[i + 1][0]) / 2 for i in range(len(items) - 1)]
        edges.append(L - MARGIN_M)
        for i, (s, r) in enumerate(items):
            lo, hi = edges[i], edges[i + 1]
            if hi - lo < MIN_BOARD_W:
                continue
            nat = font.text_width(atlas.fit(r["name"]), "cond") * CAP_FRAC * bh / font.CAP + 2 * MARGIN_M
            w = max(MIN_BOARD_W, min(MAX_BOARD_W, hi - lo, nat))
            c = max(lo + w / 2, min(hi - w / 2, s))
            out.append((j, c, w, bh, r))
    return out


# ---------------------------------------------------------------------------------------------------- the quads

def _on_fascia(f: dict, L: float, s: float, name: str):
    """(centre along the edge, board width, board height, top z above the base) of a chain store's sign set on the
    fascia of its front band (urbiq/supermarkets.FASCIA): in the repeat of the band that holds s."""
    n = max(1, round(L / f["w_m"]))
    rep = L / n
    c = (min(n - 1, int(s // rep)) + 0.5) * rep
    h = f["z1"] - f["z0"] - 0.24
    nat = font.text_width(atlas.fit(name), "cond") * CAP_FRAC * h / font.CAP + 2 * MARGIN_M
    fw = f["w"] * rep / f["w_m"]
    return c, min(fw - 0.4, max(nat + 1.0, 0.6 * fw)), h, f["z1"] - 0.12


def draw(sink, p, facade, ring, signs, base_z: float, ground_h: float, fascia: dict | None = None) -> int:
    """Draw the signs of one building into sink (full lod); returns how many were drawn. A chain's name is its parody
    on its brand's board (urbiq/brands.py). fascia: a chain store's fascia (urbiq/supermarkets.FASCIA and its `store`):
    the sign of that store goes on it instead of at the top of the wall."""
    n = len(p)
    drawn = 0
    top = base_z + ground_h - 0.2
    for j, c, w, bh, r in place(ring, p, facade, tuple(brands.dress(r) for r in signs), ground_h):
        a, b = p[j], p[(j + 1) % n]
        L, d, nm = geom.edge_frame(a, b)
        z1 = top
        if fascia and r.get("store") == fascia["store"]:
            c, w, bh, z1 = _on_fascia(fascia, L, c, r["name"])
            z1 += base_z
        lines = text_layout(r["name"], w, bh)
        if not lines:
            continue
        board, ink = (r["board"], r["ink"]) if "board" in r else palette(r["name"], bool(r.get("chain")))
        z0 = z1 - bh

        def pt(s, z, o):
            return (a[0] + d[0] * s + nm[0] * o, a[1] + d[1] * s + nm[1] * o, z)
        su, sv = atlas.solid_uv()
        uv = (su, sv)
        sink.quad(pt(c - w / 2, z0, BOARD_OFF), pt(c + w / 2, z0, BOARD_OFF), pt(c + w / 2, z1, BOARD_OFF),
                  pt(c - w / 2, z1, BOARD_OFF), uv, uv, uv, uv, (atlas.MATERIAL, board))
        if r.get("accent"):                            # the brand's third colour: a bar along the board's foot
            zb2 = z0 + 0.16 * bh
            sink.quad(pt(c - w / 2, z0, TEXT_OFF), pt(c + w / 2, z0, TEXT_OFF), pt(c + w / 2, zb2, TEXT_OFF),
                      pt(c - w / 2, zb2, TEXT_OFF), uv, uv, uv, uv, (atlas.MATERIAL, r["accent"]))
        zc = (z0 + z1) / 2
        k = len(lines)
        for li, (text, style, cap) in enumerate(lines):
            m = cap / font.CAP                          # m per glyph unit
            zb = zc - cap / 2 + ((k - 1) / 2 - li) * cap * 1.45 if k > 1 else zc - cap / 2
            sx, sw, gap = font.STYLES[style]
            cur = c - font.text_width(text, style) * m / 2 + sw / 2 * m
            lay = atlas.layout()
            for ch in text:
                adv = font.glyph(ch)[1]
                if ch != " ":
                    x, y, gw, gh, base, kpx = lay[(style, ch)]
                    u0, v0, u1, v1 = atlas.uv((x, y, gw, gh))
                    left = cur - (sw / 2 + 1.0 / kpx) * m
                    q0, q1 = left, left + gw / kpx * m
                    zt, zbot = zb + base / kpx * m, zb - (gh - base) / kpx * m
                    sink.quad(pt(q0, zbot, TEXT_OFF), pt(q1, zbot, TEXT_OFF), pt(q1, zt, TEXT_OFF),
                              pt(q0, zt, TEXT_OFF), (u0, v0), (u1, v0), (u1, v1), (u0, v1), (atlas.MATERIAL, ink))
                cur += (adv * sx + gap) * m
        drawn += 1
    return drawn
