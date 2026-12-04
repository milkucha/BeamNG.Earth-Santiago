"""Low front walls, gates and rejas in front of houses with a setback (the pw_* bands of bne_urbiq_scl_low_d).

    edge_gaps(mids, edges, nearest, dist, half) -> list     what the adapter's hook stores in design.extras["road_gap"]
    plan(ring, design) -> list[Run]                          the wall runs (pure geometry, no sink)
    draw(sink, ring, design, base_z, lod="full") -> None     one textured quad per wall run and side

The road is not known to the mesher, so the hook in BeamNG.Earth's doors() puts, per ring edge, the metres between
that edge and the road's edge in `design.extras["road_gap"]` (None: the edge faces away from the road, or the road
is not square to it). The wall stands one sidewalk's width from the road's edge, so it lies between facade and
street. Runs: every such edge whose setback is within [min, max]; at a corner the two runs meet at one point (the
wall wraps). One gate on the main frontage, at the door side. Every choice is a hash of the design's seed.
"""
import math
from functools import lru_cache

import numpy as np
import yaml

from urbiq import atlas
from urbiq.design import h01
from urbiq.mesh import geom
from urbiq.model import Design

MIN_RUN_M = 2.5         # m: a shorter frontage gets no wall
EXT_M = 2.0             # m a free end of a run reaches past the facade's corner (a lot is wider than its house)
SQUARE_COS = 0.7        # the nearest road point must lie within 45 degrees of the edge's normal
SKIRT_M = 0.15          # m the wall goes below base_z
REJAS = ("pw_reja_low", "pw_reja_full", "pw_reja_mixed", "pw_reja_top")      # bne_urbiq_scl_rejas: see-through, alpha-tested
GATE_BANDS = {"pw_brick_hedge": "pw_gates", **{b: "pw_reja_gates" for b in REJAS}}   # style -> gate band; the other
                                                 # styles carry a gate bay of their own
GATE_BAY = {"pw_solid": 2, "pw_security": 2, "pw_wood": 2}     # which bay of those bands holds their gate
GATE_KINDS = {"pw_gates": (0, 2), "pw_reja_gates": (0, 1, 2)}   # the bays a gate band offers a house: 0 a pedestrian
                                                 # gate, 1 a sliding gate (bars only in the reja band), 2 swing leaves
TINTED = ("pw_solid", "pw_security")             # rendered walls take the house's colour, lightened

# block planning (link_tile)
ANGLE_SIN = 0.17        # sin of the angle (10 degrees) within which two frontages are one line
LATERAL_M = 5.0         # m: wall lines further apart than this are not one block's sidewalk
ALONG_M = 25.0          # m: a gap along the line wider than this ends the block's run of lots
OUTLIER_M = 3.0         # m: a frontage whose own wall line is further than this from the block's median keeps its own
LOT_GAP_M = 8.0         # m: neighbours closer than this share one lot boundary at the middle of the gap
FREE_EXT_M = 4.0        # m a wall reaches along a wider gap
STEP_M = 0.4            # m: spacing of the clearance tests along a run
CLEAR_M = 0.25          # m kept off a building's walls
ROAD_CLEAR_M = 0.3      # m kept off a carriageway's edge
MAX_CORNER_M = 15.0     # m: a corner's two lines meet within this of the facade's corner


@lru_cache(maxsize=1)
def rules() -> dict:
    r = yaml.safe_load((atlas.ASSETS / "frontwalls.yaml").read_text(encoding="utf-8"))
    for fams in r["styles"].values():
        for row in fams.values():
            for band in row["mix"]:
                atlas.band(band)            # KeyError on a band that does not exist
    return r


def edge_gaps(mids, edges, nearest, dist, half, minor=None) -> list:
    """Per ring edge: metres from the edge to the nearest road's edge along the edge's normal, or None. mids (n, 2):
    the edges' midpoints; edges (n, 2): their vectors; nearest (n, 2): the nearest point of a road's centre line to
    each midpoint; dist (n,): that distance; half (n,): that road's half width; minor (n,) optional: that road is an
    alley / service road / path, whose side or back an edge may face: no wall there. Rings are counter-clockwise,
    so the outward normal of an edge e is (e_y, -e_x) / |e|."""
    out = []
    for i in range(len(mids)):
        L = math.hypot(edges[i][0], edges[i][1])
        d = float(dist[i])
        if L < 1e-9 or d < 1e-9 or (minor is not None and bool(minor[i])):
            out.append(None)
            continue
        nx, ny = edges[i][1] / L, -edges[i][0] / L
        along = (nearest[i][0] - mids[i][0]) * nx + (nearest[i][1] - mids[i][1]) * ny
        out.append(round(float(along) - float(half[i]), 3) if along > 0 and along / d >= SQUARE_COS else None)
    return out


class Run:
    """One wall run from a to b: the style band, the gate's bay in it (None: no gate) and the gate band (None: the
    style's own bay 2), the ring edge it stands before."""
    __slots__ = ("a", "b", "band", "gate", "gate_band", "edge")

    def __init__(self, a, b, band, gate, gate_band, edge):
        self.a, self.b, self.band, self.gate, self.gate_band, self.edge = a, b, band, gate, gate_band, edge

    @property
    def length(self) -> float:
        return math.hypot(self.b[0] - self.a[0], self.b[1] - self.a[1])


def style_of(design: Design):
    """The wall band the building takes, or None (no wall)."""
    r = rules()
    fams = r["styles"].get(design.archetype)
    if not fams or design.floors > r["max_floors"] or design.landmark:
        return None
    row = fams.get(design.extras.get("fw_family", design.family)) or fams.get("*")    # (fw_family: BNE_URBIQ_TEX=v1)
    if row is None or h01(design.seed, "fw share") >= row["share"]:
        return None
    t, acc, last = h01(design.seed, "fw style") * sum(row["mix"].values()), 0.0, None
    for band, w in row["mix"].items():
        acc, last = acc + w, band
        if t < acc:
            return band
    return last


def _meet(p0, d0, p1, d1):
    """Where line p0 + s d0 meets line p1 + t d1, or None when they are nearly parallel."""
    den = d0[0] * d1[1] - d0[1] * d1[0]
    if abs(den) < 0.3:
        return None
    s = ((p1[0] - p0[0]) * d1[1] - (p1[1] - p0[1]) * d1[0]) / den
    return (p0[0] + s * d0[0], p0[1] + s * d0[1])


def plan(ring, design: Design) -> list:
    gaps = design.extras.get("road_gap") if isinstance(design.extras, dict) else None
    if not gaps or len(gaps) != len(ring):
        return []
    band = style_of(design)
    if band is None:
        return []
    r = rules()
    n = len(ring)
    lines = {}                      # edge -> (a, b, d): the edge moved out to the wall's line
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        L, d, nrm = geom.edge_frame(a, b)
        s = None if gaps[i] is None else float(gaps[i]) - r["sidewalk_m"]
        if s is not None and r["min_setback_m"] <= s <= r["max_setback_m"] and L >= MIN_RUN_M:
            lines[i] = ((a[0] + nrm[0] * s, a[1] + nrm[1] * s), (b[0] + nrm[0] * s, b[1] + nrm[1] * s), d)
    if not lines:
        return []
    cont = bool(design.extras.get("continuous"))
    ext = 0.0 if cont else EXT_M
    pts = {}
    for i, (a, b, d) in lines.items():
        a2, b2 = (a[0] - d[0] * ext, a[1] - d[1] * ext), (b[0] + d[0] * ext, b[1] + d[1] * ext)
        prev, nxt = (i - 1) % n, (i + 1) % n
        if prev in lines and prev != i:
            a2 = _meet(lines[prev][0], lines[prev][2], a, d) or lines[prev][1]
        if nxt in lines and nxt != i:
            b2 = _meet(a, d, lines[nxt][0], lines[nxt][2]) or lines[nxt][0]
        pts[i] = (a2, b2)
    main = max(pts, key=lambda i: (math.dist(*pts[i]), -i))     # the frontage with the gate: the longest run
    door = design.extras.get("door")
    runs = []
    for i in sorted(pts):
        run = Run(pts[i][0], pts[i][1], band, None, None, i)
        if i == main:
            n_bays = max(1, round(run.length / atlas.band(band).bay_m))
            if door and door[0] == i:       # (the door's distance along the edge; the run starts `ext` before it)
                at = (float(door[1]) + ext) / max(run.length, 1e-6)
            else:
                at = 0.2 + 0.6 * h01(design.seed, "fw gate")
            run.gate = min(n_bays - 1, max(0, int(at * n_bays)))
            run.gate_band = GATE_BANDS.get(band)
        runs.append(run)
    return runs


def _inside_or_near(P, ring, clear):
    """Per point of P (m, 2): inside the ring, or within `clear` m of one of its walls."""
    x0, y0 = ring[:, 0], ring[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    x, y = P[:, :1], P[:, 1:]
    cond = ((y0 <= y) & (y1 > y)) | ((y1 <= y) & (y0 > y))
    xi = x0 + (y - y0) * (x1 - x0) / np.where(y1 == y0, 1.0, y1 - y0)
    inside = (cond & (x < xi)).sum(1) % 2 == 1
    ex, ey = x1 - x0, y1 - y0
    t = np.clip(((x - x0) * ex + (y - y0) * ey) / np.maximum(ex * ex + ey * ey, 1e-12), 0, 1)
    return inside | (np.hypot(x - (x0 + t * ex), y - (y0 + t * ey)) < clear).any(1)


def _free_stretch(a, b, rings, rmin, rmax, segs, smin, smax, halves):
    """The longest part of the run a-b (steps of STEP_M) that is off every ring and every carriageway: (a2, b2) or
    None when under MIN_RUN_M. rmin / rmax: the rings' bounding boxes; smin / smax: the road segments'."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    m = max(2, int(math.dist(a, b) / STEP_M) + 1)
    t = np.linspace(0.0, 1.0, m)
    P = a + (b - a) * t[:, None]
    lo, hi = P.min(0) - 1.0, P.max(0) + 1.0
    bad = np.zeros(m, bool)
    for j in np.nonzero((rmin <= hi).all(1) & (rmax >= lo).all(1))[0]:
        bad |= _inside_or_near(P, rings[j], CLEAR_M)
    if len(segs):
        near = np.nonzero((smin <= hi).all(1) & (smax >= lo).all(1))[0]
        if len(near):
            A, D = segs[near, :2], segs[near, 2:] - segs[near, :2]
            u = np.clip(((P[:, None, :] - A) * D).sum(-1) / np.maximum((D * D).sum(-1), 1e-12), 0, 1)
            d = np.linalg.norm(P[:, None, :] - (A + u[..., None] * D), axis=-1)
            bad |= (d < halves[near] + ROAD_CLEAR_M).any(1)
    best, i = (0, 0, -1), 0
    while i < m:
        if bad[i]:
            i += 1
            continue
        j = i
        while j + 1 < m and not bad[j + 1]:
            j += 1
        if j - i > best[2] - best[1]:
            best = (0, i, j)
        i = j + 1
    i0, i1 = best[1], best[2]
    if i1 < 0 or (i1 - i0) * math.dist(a, b) / (m - 1) < MIN_RUN_M:
        return None
    return tuple(a + (b - a) * t[i0]), tuple(a + (b - a) * t[i1])


def link_tile(entries, segs, halves, obstacles=(), origin=(0.0, 0.0)) -> None:
    """Plan the front walls of a whole tile at once, so that they follow the block: store in each design's
    extras["fw_runs"] its Runs (in the ring's own frame: `origin` taken off), which draw() then uses.

    entries: [(design, ring (n, 2) in the tile's frame)] of the Santiago buildings, each design with extras["road_gap"]
    (edge_gaps); segs (S, 4) / halves (S,): the tile's road segments and their half widths; obstacles: every
    footprint's ring of the tile (ours and upstream's).

    Frontages (edges with a road gap) of neighbouring lots that are parallel, on one side of the street and near
    one another form a block's front; its wall line is the median of their sidewalk lines (a frontage more than
    OUTLIER_M off it keeps its own). Along it each lot's wall reaches the middle of the gap to its neighbours (they
    join where houses are attached). A corner wraps. Every run is then cut so that it never touches a footprint or a
    carriageway, and where two lots' runs cross the one with the larger hash gives way. Nothing depends on the area."""
    r = rules()
    side, smin_m, smax_m = float(r["sidewalk_m"]), float(r["min_setback_m"]), float(r["max_setback_m"])
    for des, _ring in entries:
        des.extras["fw_runs"] = []
    bands = [style_of(des) for des, _ in entries]
    fr = []                                         # the frontages
    for bi, (des, ring) in enumerate(entries):
        gaps = des.extras.get("road_gap")
        ring = np.asarray(ring, np.float64)
        if not gaps or len(gaps) != len(ring):
            continue
        for i in range(len(ring)):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            L, d, nrm = geom.edge_frame(a, b)
            if gaps[i] is None or L < MIN_RUN_M or gaps[i] > smax_m + side:
                continue
            s = float(gaps[i]) - side
            fr.append({"b": bi, "i": i, "a": a, "e": b, "L": L, "d": d, "n": nrm,
                       "p": (a[0] + nrm[0] * s + d[0] * L / 2, a[1] + nrm[1] * s + d[1] * L / 2)})
    K = len(fr)
    if not K:
        return
    P = np.array([f["p"] for f in fr])
    D = np.array([f["d"] for f in fr])
    N = np.array([f["n"] for f in fr])
    Ls = np.array([f["L"] for f in fr])
    diff = P[None, :, :] - P[:, None, :]            # [i, j]: from frontage i's wall line to j's
    adj = ((np.abs(D[:, None, 0] * D[None, :, 1] - D[:, None, 1] * D[None, :, 0]) < ANGLE_SIN)
           & ((N @ N.T) > 0.9) & (np.abs((diff * N[:, None, :]).sum(-1)) < LATERAL_M)
           & (np.abs((diff * D[:, None, :]).sum(-1)) < (Ls[:, None] + Ls[None, :]) / 2 + ALONG_M))
    parent = list(range(K))

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    for i, j in np.argwhere(np.triu(adj, 1)):
        parent[find(int(j))] = find(int(i))
    comps = {}
    for k in range(K):
        comps.setdefault(find(k), []).append(k)
    for f in fr:                                    # the own line: direction, normal, position along the normal
        f["line"] = (f["d"], f["n"], f["n"][0] * f["p"][0] + f["n"][1] * f["p"][1])
        f["ext"] = [0.0 if entries[f["b"]][0].extras.get("continuous") else EXT_M] * 2
        f["shared"] = False
    for members in comps.values():
        if len(members) < 2:
            continue
        ref = max(members, key=lambda k: (fr[k]["L"], -k))
        dr, nr = fr[ref]["d"], fr[ref]["n"]
        lat = {k: nr[0] * fr[k]["p"][0] + nr[1] * fr[k]["p"][1] for k in members}
        med = float(np.median(list(lat.values())))
        keep = [k for k in members if abs(lat[k] - med) <= OUTLIER_M and abs(dr[0] * fr[k]["d"][1] - dr[1] * fr[k]["d"][0]) <= 0.21]
        if len(keep) < 2:
            continue
        for k in keep:
            fr[k]["line"], fr[k]["shared"] = (dr, nr, med), True
        span = {k: sorted((dr[0] * fr[k]["a"][0] + dr[1] * fr[k]["a"][1], dr[0] * fr[k]["e"][0] + dr[1] * fr[k]["e"][1]))
                for k in keep}
        order = sorted(keep, key=lambda k: (span[k][0], k))
        for i, j in zip(order, order[1:]):
            g = span[j][0] - span[i][1]
            e = g / 2 if g < LOT_GAP_M else FREE_EXT_M
            fr[i]["ext"][1] = fr[j]["ext"][0] = e

    def at(line, t):
        d, n, c = line
        return (d[0] * t + n[0] * c, d[1] * t + n[1] * c)

    runs = []                                       # (building, edge, a, b, direction)
    for k, f in enumerate(fr):
        if bands[f["b"]] is None:
            continue
        own = ((f["d"], f["n"], f["n"][0] * f["p"][0] + f["n"][1] * f["p"][1]),
               [0.0 if entries[f["b"]][0].extras.get("continuous") else EXT_M] * 2)
        for line, ext in [(f["line"], f["ext"])] + ([own] if f["shared"] else []):      # (the block's line, else its own)
            d, n, c = line
            sb = (c - (f["n"][0] * f["a"][0] + f["n"][1] * f["a"][1])) / max(n[0] * f["n"][0] + n[1] * f["n"][1], 1e-6)
            if not smin_m <= sb <= smax_m:
                continue
            t0, t1 = sorted((d[0] * f["a"][0] + d[1] * f["a"][1], d[0] * f["e"][0] + d[1] * f["e"][1]))
            runs.append((f["b"], f["i"], at(line, t0 - ext[0]), at(line, t1 + ext[1]), d))
            break
    byedge = {(b, i): n for n, (b, i, *_rest) in enumerate(runs)}
    for bi, (des, ring) in enumerate(entries):     # a corner: the two lines meet
        ring = np.asarray(ring, np.float64)
        for i in range(len(ring)):
            j = (i + 1) % len(ring)
            if (bi, i) in byedge and (bi, j) in byedge and i != j:
                p, q = byedge[bi, i], byedge[bi, j]
                m = _meet(runs[p][2], runs[p][4], runs[q][2], runs[q][4])
                if m is not None and math.dist(m, ring[j]) <= MAX_CORNER_M:
                    runs[p] = (*runs[p][:3], m, runs[p][4])
                    runs[q] = (runs[q][0], runs[q][1], m, *runs[q][3:])
    rings = [np.asarray(o, np.float64) for o in obstacles]
    rmin = np.array([o.min(0) for o in rings]).reshape(-1, 2)
    rmax = np.array([o.max(0) for o in rings]).reshape(-1, 2)
    segs, halves = np.asarray(segs, np.float64).reshape(-1, 4), np.asarray(halves, np.float64).reshape(-1)
    pad = (halves + ROAD_CLEAR_M + 1.0)[:, None]
    smin = np.minimum(segs[:, :2], segs[:, 2:]) - pad
    smax = np.maximum(segs[:, :2], segs[:, 2:]) + pad
    kept = []
    for bi, i, a, b, d in runs:
        cut = _free_stretch(a, b, rings, rmin, rmax, segs, smin, smax, halves)
        if cut is not None:
            kept.append([bi, i, cut[0], cut[1], d])
    _yield_crossings(kept, entries)
    final = {}
    for bi, i, a, b, d in kept:
        if math.dist(a, b) >= MIN_RUN_M:
            final.setdefault(bi, []).append((i, a, b))
    for bi, lst in final.items():
        des, ring = entries[bi]
        ring = np.asarray(ring, np.float64)
        main = max(lst, key=lambda e: (math.dist(e[1], e[2]), -e[0]))
        out = []
        for i, a, b in sorted(lst):
            run = Run((a[0] - origin[0], a[1] - origin[1]), (b[0] - origin[0], b[1] - origin[1]), bands[bi], None, None, i)
            if (i, a, b) == main:
                bd = atlas.band(bands[bi])
                n_bays = max(1, round(run.length / bd.bay_m))
                door = des.extras.get("door")
                if door and door[0] == i:
                    e = ring[(i + 1) % len(ring)] - ring[i]
                    pt = ring[i] + e / max(math.hypot(*e), 1e-9) * float(door[1])
                    at_ = ((pt[0] - a[0]) * (b[0] - a[0]) + (pt[1] - a[1]) * (b[1] - a[1])) / max(run.length, 1e-6) ** 2
                else:
                    at_ = 0.2 + 0.6 * h01(des.seed, "fw gate")
                run.gate = min(n_bays - 1, max(0, int(at_ * n_bays)))
                run.gate_band = GATE_BANDS.get(bands[bi])
            out.append(run)
        des.extras["fw_runs"] = out


def _yield_crossings(kept, entries) -> None:
    """Where two lots' runs cross, the run of the larger hash is cut there and keeps its longer part (in place)."""
    n = len(kept)
    if n < 2:
        return
    A = np.array([k[2] for k in kept])
    V = np.array([k[3] for k in kept]) - A
    cuts = {}
    for p in range(n - 1):
        q = np.arange(p + 1, n)
        den = V[p, 0] * V[q, 1] - V[p, 1] * V[q, 0]
        w = A[q] - A[p]
        ok = np.abs(den) > 1e-6
        den = np.where(ok, den, 1.0)
        t = (w[:, 0] * V[q, 1] - w[:, 1] * V[q, 0]) / den          # along p
        u = (w[:, 0] * V[p, 1] - w[:, 1] * V[p, 0]) / den          # along q
        for j in np.nonzero(ok & (t > 0.02) & (t < 0.98) & (u > 0.02) & (u < 0.98))[0]:
            qq = int(q[j])
            if kept[p][0] == kept[qq][0]:
                continue
            hp = h01(entries[kept[p][0]][0].seed, "fw cut", kept[p][1])
            hq = h01(entries[kept[qq][0]][0].seed, "fw cut", kept[qq][1])
            lose, par = (p, float(t[j])) if (hp, kept[p][0]) > (hq, kept[qq][0]) else (qq, float(u[j]))
            cuts.setdefault(lose, []).append(par)
    for k, ts in cuts.items():
        a, b = np.array(kept[k][2]), np.array(kept[k][3])
        edges = [0.0] + sorted(ts) + [1.0]
        L = float(np.linalg.norm(b - a))
        lo, hi = max(zip(edges, edges[1:]), key=lambda e: e[1] - e[0])
        lo, hi = lo + (0.0 if lo == 0.0 else 0.15 / L), hi - (0.0 if hi == 1.0 else 0.15 / L)
        kept[k][2], kept[k][3] = tuple(a + (b - a) * lo), tuple(a + (b - a) * hi)


def _quad(sink, a, b, z0, z1, band, u0, u1, look):
    """Both faces of the wall from a to b: the one to the road's side (counter-clockwise seen from there), then the back."""
    vb, vt = band.v
    A0, B0, B1, A1 = (a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)
    sink.quad(A0, B0, B1, A1, (u0, vb), (u1, vb), (u1, vt), (u0, vt), look)
    sink.quad(B0, A0, A1, B1, (u1, vb), (u0, vb), (u0, vt), (u1, vt), look)


def draw(sink, ring, design: Design, base_z: float, lod: str = "full") -> None:
    if lod != "full":
        return
    h = float(rules()["height_m"])
    z0, z1 = base_z - SKIRT_M, base_z - SKIRT_M + h
    runs = design.extras.get("fw_runs") if isinstance(design.extras, dict) else None     # (link_tile: the block-aware runs)
    for run in (plan(ring, design) if runs is None else runs):
        bd = atlas.band(run.band)
        n = max(1, round(run.length / bd.bay_m))
        gb = GATE_BAY.get(run.band)
        k0 = int(h01(design.seed, "fw bay", run.edge) * bd.bays)
        if gb is not None and run.gate is not None:
            k0 = (gb - run.gate) % bd.bays          # the run's gate bay lands on the band's own gate bay
        tint = tuple(0.55 + 0.45 * float(c) for c in design.wall[1]) if run.band in TINTED else (1.0, 1.0, 1.0)
        look = (bd.material, tint)
        a, b = run.a, run.b
        step = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)

        def at(j):
            return (a[0] + step[0] * j, a[1] + step[1] * j)
        if run.gate_band is None or run.gate is None:
            _quad(sink, a, b, z0, z1, bd, k0 / bd.bays, (k0 + n) / bd.bays, look)
            continue
        gd, g = atlas.band(run.gate_band), run.gate
        if g > 0:
            _quad(sink, a, at(g), z0, z1, bd, k0 / bd.bays, (k0 + g) / bd.bays, look)
        kinds = GATE_KINDS.get(run.gate_band, (0,))
        kg = kinds[int(h01(design.seed, "fw gate kind") * len(kinds))]
        _quad(sink, at(g), at(g + 1), z0, z1, gd, kg / gd.bays, (kg + 1) / gd.bays, (gd.material, (1.0, 1.0, 1.0)), )
        if g < n - 1:
            _quad(sink, at(g + 1), b, z0, z1, bd, (k0 + g + 1) / bd.bays, (k0 + n) / bd.bays, look)
