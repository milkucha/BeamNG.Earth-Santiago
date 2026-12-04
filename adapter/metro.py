"""Santiago Metro's elevated lines (packs/scl/metro.json: Line 5 on Vicuna Mackenna, Line 4 on Concha y Toro, OSM,
ODbL) for BeamNG.Earth. adapter/apply.py installs this file as server/sclmetro.py and merges with_metro()'s mesh into
the road tile's railway mesh (railways.tile_mesh's), which the game draws and collides with ("rail" / "railcol").

The model: a precast box-girder deck (DECK_W wide, two tracks, parapets) whose rail level runs RAIL_H over the
ground (the ground averaged over SMOOTH piers either side, so it rides no bumps); single central piers every SPAN_M
along the line, each slid along it up to PIER_SLIDE_M off any carriageway (urbiq.lint's carriageway geometry) or left
out; at an end of a line a solid abutment. Stations: a box STATION_L long and STATION_W wide around the deck, its
floor STATION_UNDER m under rail level (clear of lorries), a curved roof, and per end and side a covered walkway to a
stair tower on the first spot of pavement off the carriageways. Every piece is placed by arc length from the line's
start, so every tile places it the same; each piece is drawn by the tile holding its point (a deck slice: its middle).
Detail is the bne_urbiq_scl_metro sheet's bands (mt_*), one quad per face.
"""
import json
import math
from functools import lru_cache

import dnp
import numpy as np

import santiago
from urbiq import atlas, switches

DATA = atlas.ASSETS / "metro.json"
MAT = "bne_urbiq_scl_metro"
STEP_M = 8.0            # m: deck slices
SPAN_M = 36.0           # m between piers (Line 5's precast spans: ~30-40 m)
SMOOTH = 2              # piers either side whose ground is averaged for the rail level
RAIL_H = 9.0            # m: rail level over the ground
DECK_W = 4.3            # m: half the deck's width
BOX_W = 2.2             # m: half the box's bottom
EDGE_D = 0.6            # m: the edge beam under the deck top
DEPTH = 2.0             # m: deck top to the box's bottom
PARAPET = (0.25, 1.1)   # m: thickness, height
PIER = (0.9, 1.2)       # m: half the column along, across
CAP = (1.2, 2.3, 1.0)   # m: half the cap along, across; its depth
PIER_SLIDE_M = 12.0     # m along the line a pier may slide off a carriageway
PIER_CLEAR_M = 0.5      # m a pier keeps off a carriageway's edge
STATION_L, STATION_W = 120.0, 11.0      # m: length, half width
STATION_UNDER = 3.2     # m: rail level - its floor (its floor ~6 m over the road)
STATION_UP = (4.3, 3.0)  # m: its walls' top over rail level; the roof's rise
STAIR = (4.0, 2.5, 3.0)  # m: half a stair tower along, across; its height over the walkway's floor
WALK_W = 1.6            # m: half a walkway's width
STAIR_REACH = (13.0, 45.0)      # m from the centreline the stair tower may stand


@lru_cache(maxsize=1)
def _data():
    return json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"lines": [], "stations": []}


_LINES = {}             # frame key -> [(xy (k, 2), arc (k,))]


def _fk(frame):
    return (type(frame).__name__, float(frame.lat0), float(frame.lon0), float(getattr(frame, "h0", 0.0)))


def lines(frame):
    """[(xy (k, 2) in frame, arc (k,), [(station name, its arc)])] of the elevated lines."""
    k = _fk(frame)
    if k not in _LINES:
        out = []
        st = _data()["stations"]
        se = sn = None
        if st:
            se, sn, _ = frame.geodetic_to_enu(np.array([s["lonlat"][1] for s in st]),
                                              np.array([s["lonlat"][0] for s in st]), np.zeros(len(st)))
            se, sn = np.atleast_1d(np.asarray(se, np.float64)), np.atleast_1d(np.asarray(sn, np.float64))
        for ln in _data()["lines"]:
            ll = np.asarray(ln["lonlat"], np.float64)
            e, n, _ = frame.geodetic_to_enu(ll[:, 1], ll[:, 0], np.zeros(len(ll)))
            xy = np.c_[np.asarray(e, np.float64), np.asarray(n, np.float64)]
            arc = np.r_[0.0, np.cumsum(dnp.hypot(*np.diff(xy, axis=0).T))]
            mine = []
            for i, s in enumerate(st):
                a, d = _project(xy, arc, np.array([se[i], sn[i]]))
                if d < 60.0 and STATION_L / 2 < a < arc[-1] - STATION_L / 2:
                    mine.append((s["name"], a))
            out.append((xy, arc, mine))
        _LINES[k] = out
    return _LINES[k]


def _project(xy, arc, p):
    a, b = xy[:-1], xy[1:]
    d = b - a
    t = np.clip(((p - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
    q = a + d * t[:, None]
    dist = dnp.hypot(*(q - p).T)
    i = int(np.argmin(dist))
    return float(arc[i] + t[i] * (arc[i + 1] - arc[i])), float(dist[i])


def _at(xy, arc, s):
    """(point, unit tangent) at arc length s."""
    s = float(np.clip(s, 0.0, arc[-1]))
    i = int(np.clip(np.searchsorted(arc, s, side="right") - 1, 0, len(arc) - 2))
    d = xy[i + 1] - xy[i]
    L = max(float(arc[i + 1] - arc[i]), 1e-9)
    return xy[i] + d * (s - arc[i]) / L, d / L


class _Mesh:
    """Quads on the bne_urbiq_scl_metro sheet: positions relative to the tile's corner."""

    def __init__(self, origin):
        self.o = np.array([origin[0], origin[1], 0.0])
        self.P, self.UV = [], []

    def quad(self, a, b, c, d, u0, u1, band, z0, z1, out=None):
        """a b c d counter-clockwise seen from outside (a, b at v z0; c, d at z1); u in m along, v in band metres.
        out: a direction the face looks to: the corners are turned round if they face away from it."""
        if out is not None:
            a, b, c, d = (np.asarray(x, np.float64) for x in (a, b, c, d))
            if float(dnp.dot(np.cross(b - a, d - a), np.asarray(out, np.float64))) < 0:
                a, b, c, d, u0, u1 = b, a, d, c, u1, u0
        bd = atlas.band(band)
        vb, vt = bd.v
        v = lambda z: vb + (vt - vb) * (0.004 + 0.992 * float(np.clip(z / bd.h_m, 0.0, 1.0)))
        uu = (u0 / bd.w_m, u1 / bd.w_m)
        for p in (a, b, c, d):
            self.P.append(np.asarray(p, np.float64) - self.o)
        self.UV += [(uu[0], v(z0)), (uu[1], v(z0)), (uu[1], v(z1)), (uu[0], v(z1))]

    def box(self, c, t, hx, hy, z0, z1, band, top=True):
        """A box centred c, its long axis along unit t, sides of the band (v from its bottom), z0 to z1."""
        nrm = np.array([-t[1], t[0]])
        corners = [c + t * sx * hx + nrm * sy * hy for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        widths = (2 * hx, 2 * hy, 2 * hx, 2 * hy)
        u = 0.0
        for k in range(4):
            p, q = corners[k], corners[(k + 1) % 4]
            self.quad((*p, z0), (*q, z0), (*q, z1), (*p, z1), u, u + widths[k], band, 0.0, z1 - z0)
            u += widths[k]
        if top:
            self.quad(*[(*corners[k], z1) for k in range(4)], 0, 2 * hx, band, 0.0, 2 * hy)

    def result(self):
        if not self.P:
            return None
        P = np.asarray(self.P, np.float64)
        n = len(P) // 4
        T = (np.arange(n)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3)
        return P, T.astype(np.int64), np.asarray(self.UV, np.float64), [MAT], np.zeros(len(T), np.int64)


def _rail_level(xy, arc, ground):
    """rail level z(s): the ground at each pier station averaged over SMOOTH either side, + RAIL_H; linear between."""
    ks = np.arange(0.0, arc[-1] + SPAN_M, SPAN_M)
    pts = np.array([_at(xy, arc, s)[0] for s in ks])
    g = np.asarray(ground(pts), np.float64)
    pad = np.r_[np.full(SMOOTH, g[0]), g, np.full(SMOOTH, g[-1])]
    z = dnp.convolve(pad, np.ones(2 * SMOOTH + 1) / (2 * SMOOTH + 1), "valid") + RAIL_H
    return lambda s: float(dnp.interp(s, ks, z))


def _carriageways(frame, box, md):
    if md is None:
        return None
    import sclspace
    from urbiq import lint
    import shapely
    g = lint.carriageways(sclspace.road_lines(frame, box, md), PIER_CLEAR_M)
    shapely.prepare(g)
    return g


def _free(roads, c, t, hx, hy):
    """The footprint (centre c, along t) clear of the carriageways?"""
    if roads is None:
        return True
    import shapely
    nrm = np.array([-t[1], t[0]])
    poly = shapely.Polygon([c + t * sx * hx + nrm * sy * hy for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return not roads.intersects(poly)


def _deck(m, xy, arc, zr, s0, s1):
    """Deck slice s0 -> s1: parapets, deck top, edge beams, underside (wings and box bottom)."""
    (p0, t0), (p1, t1) = _at(xy, arc, s0), _at(xy, arc, s1)
    n0, n1 = np.array([-t0[1], t0[0]]), np.array([-t1[1], t1[0]])
    z0, z1 = zr(s0) - 0.2, zr(s1) - 0.2          # (the deck top under the rails)
    P = lambda side, w, dz: ((*(p0 + n0 * side * w), z0 + dz), (*(p1 + n1 * side * w), z1 + dz))
    th, ph = PARAPET
    for side in (1, -1):
        out_lo, out_hi = P(side, DECK_W, -EDGE_D), P(side, DECK_W, ph)
        in_hi, in_lo = P(side, DECK_W - th, ph), P(side, DECK_W - th, 0.0)
        wing_lo, box_lo = P(side, DECK_W, -EDGE_D), P(side, BOX_W, -DEPTH)
        o = np.r_[n0 * side, 0.0]
        m.quad(out_lo[0], out_lo[1], out_hi[1], out_hi[0], s0, s1, "mt_deck_side", 0.0, EDGE_D + ph, o)
        m.quad(in_hi[0], in_hi[1], out_hi[1], out_hi[0], s0, s1, "mt_deck_side", EDGE_D + ph - th, EDGE_D + ph,
               (0, 0, 1))
        m.quad(in_lo[0], in_lo[1], in_hi[1], in_hi[0], s0, s1, "mt_deck_side", EDGE_D, EDGE_D + ph, -o)
        m.quad(box_lo[0], box_lo[1], wing_lo[1], wing_lo[0], s0, s1, "mt_soffit", 0.0, 2.5, o - np.r_[0, 0, 1.0])
    l0, l1 = P(-1, DECK_W - th, 0.0), P(1, DECK_W - th, 0.0)
    m.quad(l0[0], l0[1], l1[1], l1[0], s0, s1, "mt_track", 0.0, 8.0, (0, 0, 1))
    b0, b1 = P(-1, BOX_W, -DEPTH), P(1, BOX_W, -DEPTH)
    m.quad(b0[0], b0[1], b1[1], b1[0], s0, s1, "mt_soffit", 2.5, 7.0, (0, 0, -1))


def _station(m, xy, arc, zr, s0, s1):
    """Station slice s0 -> s1: walls, curved roof, floor's underside."""
    (p0, t0), (p1, t1) = _at(xy, arc, s0), _at(xy, arc, s1)
    n0, n1 = np.array([-t0[1], t0[0]]), np.array([-t1[1], t1[0]])
    za, zb = zr(s0), zr(s1)
    lo, top = -STATION_UNDER, STATION_UP[0]
    P = lambda off, dz: ((*(p0 + n0 * off), za + dz), (*(p1 + n1 * off), zb + dz))
    for side in (1, -1):
        q0, q1 = P(side * STATION_W, lo), P(side * STATION_W, top)
        m.quad(q0[0], q0[1], q1[1], q1[0], s0, s1, "mt_station_wall", 0.0, top - lo, np.r_[n0 * side, 0.0])
    f0, f1 = P(-STATION_W, lo), P(STATION_W, lo)
    m.quad(f0[0], f0[1], f1[1], f1[0], s0, s1, "mt_soffit", 2.5, 7.0, (0, 0, -1))
    seg, rise = 6, STATION_UP[1]
    arcw = [0.0]
    pts = []
    for k in range(seg + 1):
        x = -STATION_W + 2 * STATION_W * k / seg
        pts.append((x, top + rise * (1 - (x / STATION_W) * (x / STATION_W))))
        if k:
            arcw.append(arcw[-1] + math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]))
    sc = 24.0 / arcw[-1]
    for k in range(seg):
        (xa, za_), (xb, zb_) = pts[k], pts[k + 1]
        A, B = P(xa, za_), P(xb, zb_)
        m.quad(A[0], A[1], B[1], B[0], s0, s1, "mt_station_roof", arcw[k] * sc, arcw[k + 1] * sc, (0, 0, 1))


def _station_end(m, xy, arc, zr, s, out):
    """The end wall at s (out: +1 facing increasing arc), with its gable to the roof."""
    p, t = _at(xy, arc, s)
    nrm = np.array([-t[1], t[0]]) * out
    z = zr(s)
    lo, top = -STATION_UNDER, STATION_UP[0]
    a, b = p - nrm * STATION_W, p + nrm * STATION_W
    o = np.r_[t * out, 0.0]
    m.quad((*a, z + lo), (*b, z + lo), (*b, z + top), (*a, z + top), 0.0, 2 * STATION_W, "mt_station_wall", 0.0,
           top - lo, o)
    m.quad((*a, z + top), (*b, z + top), (*p, z + top + STATION_UP[1]), (*p, z + top + STATION_UP[1]),
           0.0, 2 * STATION_W, "mt_pier", 0.0, STATION_UP[1], o)


def _stairs(frame, xy, arc, zr, s, ground, md, cache):
    """[(walkway centre, along, half length, tower centre, z floor)] of a station's stair towers: per end and side,
    the first spot from STAIR_REACH off the centreline clear of the carriageways."""
    key = round(s, 2)
    if key in cache:
        return cache[key]
    out = []
    for ds in (-STATION_L / 2 + 8.0, STATION_L / 2 - 8.0):
        p, t = _at(xy, arc, s + ds)
        nrm = np.array([-t[1], t[0]])
        box = (p[0] - 60, p[1] - 60, p[0] + 60, p[1] + 60)
        roads = _carriageways(frame, box, md)
        for side in (1, -1):
            for d in np.arange(*STAIR_REACH, 1.0):
                c = p + nrm * side * d
                if _free(roads, c, t, STAIR[0], STAIR[1]):
                    out.append((p, nrm * side, d, c, t, zr(s + ds) - STATION_UNDER))
                    break
    cache[key] = out
    return out


def with_metro(mesh, frame, tx, ty, ground, md=None):
    """The road tile's railway mesh (railways.tile_mesh's, or None) with the metro's pieces this tile owns merged in.
    ground(xy (n, 2)) -> z: the drawn ground in the frame (railways.point_ground)."""
    if not santiago.ON or not _data()["lines"] or switches.tier() == "simple":      # (the simple tier has no Metro)
        return mesh
    import roads as roadsmod
    import plazas
    x0, y0, x1, y1 = (float(v) for v in roadsmod.tile_bbox(tx, ty)[:4])
    own = lambda p: x0 <= p[0] < x1 and y0 <= p[1] < y1
    m = _Mesh((x0, y0))
    reach = 600.0
    for xy, arc, stations in lines(frame):
        if (xy[:, 0].max() < x0 - reach or xy[:, 0].min() > x1 + reach or xy[:, 1].max() < y0 - reach
                or xy[:, 1].min() > y1 + reach):
            continue
        # the slices near this tile (a slice is drawn by the tile holding its middle)
        ss = np.r_[np.arange(0.0, arc[-1], STEP_M), arc[-1]]
        mids = np.array([_at(xy, arc, (a + b) / 2)[0] for a, b in zip(ss[:-1], ss[1:])])
        mine = [(a, b) for (a, b), p in zip(zip(ss[:-1], ss[1:]), mids) if own(p)]
        ks = np.arange(0.0, arc[-1] + 1e-6, SPAN_M)
        kp = [(s, *_at(xy, arc, s)) for s in ks]
        near = [(s, p, t) for s, p, t in kp if x0 - PIER_SLIDE_M <= p[0] < x1 + PIER_SLIDE_M
                and y0 - PIER_SLIDE_M <= p[1] < y1 + PIER_SLIDE_M]
        st_near = [(nm, s) for nm, s in stations
                   if dnp.hypot(*(_at(xy, arc, s)[0] - np.array([(x0 + x1) / 2, (y0 + y1) / 2]))) < 300]
        if not mine and not near and not st_near:
            continue
        zr = _rail_level(xy, arc, ground)
        for a, b in mine:
            _deck(m, xy, arc, zr, a, b)
            for _nm, s in stations:
                lo, hi = s - STATION_L / 2, s + STATION_L / 2
                if b > lo and a < hi:
                    _station(m, xy, arc, zr, max(a, lo), min(b, hi))
        roads = _carriageways(frame, (x0 - 20, y0 - 20, x1 + 20, y1 + 20), md) if near else None
        for s, p, t in near:
            if s in (ks[0], ks[-1]) or s >= arc[-1] - 1e-6:
                continue
            spot = None
            for d in sorted(np.arange(-PIER_SLIDE_M, PIER_SLIDE_M + 0.1, 1.5), key=abs):
                q, tq = _at(xy, arc, s + d)
                if _free(roads, q, tq, PIER[0], PIER[1]):
                    spot = (q, tq, s + d)
                    break
            if spot is None or not own(spot[0]):
                continue
            q, tq, sq = spot
            z_top = zr(sq) - 0.2 - DEPTH
            if any(abs(sq - ss_) < STATION_L / 2 for _nm, ss_ in stations):
                z_top = zr(sq) - STATION_UNDER
            gz = float(np.min(ground(np.array([q + tq * a_ * PIER[0] for a_ in (-1, 1)]))))
            m.box(q, tq, PIER[0], PIER[1], gz - 1.0, z_top - CAP[2], "mt_pier", top=False)
            m.box(q, tq, CAP[0], CAP[1], z_top - CAP[2], z_top, "mt_pier")
        for s, out in ((0.0, -1), (float(arc[-1]), 1)):     # (an end of the line: a solid abutment to the ground)
            p, t = _at(xy, arc, s)
            if own(p):
                gz = float(ground(p[None])[0])
                m.box(p - t * out * 1.0, t, 1.0, DECK_W, gz - 1.0, zr(s) - 0.2, "mt_pier", top=False)
        cache = {}
        for nm, s in st_near:
            for e, out in ((s - STATION_L / 2, -1), (s + STATION_L / 2, 1)):
                if own(_at(xy, arc, e)[0]):
                    _station_end(m, xy, arc, zr, e, out)
            for p, nrm, d, c, t, zf in _stairs(frame, xy, arc, zr, s, ground, md, cache):
                wc = p + nrm * (STATION_W + d - STAIR[1]) / 2
                if own(wc):         # (the covered walkway: from the station's side to the tower)
                    half = max((d - STAIR[1] - STATION_W) / 2, 0.5)
                    m.box(wc, nrm, half, WALK_W, zf, zf + 3.0, "mt_station_wall")
                if own(c):
                    gz = float(np.min(ground(np.array([c + t * STAIR[0], c - t * STAIR[0]]))))
                    m.box(c, t, STAIR[0], STAIR[1], gz - 0.5, zf + STAIR[2], "mt_stair")
    return plazas.merge(mesh, m.result())
