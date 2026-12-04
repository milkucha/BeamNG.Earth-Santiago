"""Santiago de Chile buildings for BeamNG.Earth (BNE_URBIQ=off turns them off).

The glue between BeamNG.Earth's buildings.py and the `urbiq` generator, which knows nothing of BeamNG.Earth.
adapter/apply.py copies this file, the urbiq package and the pack (packs/scl/) into upstream/server/ and patches buildings.py to call
adapt() at the end of plan() and draw() from build() and collision_mesh(). Outside the area (urbiq/area.py) adapt() returns
the Spec untouched.
"""
import dataclasses
import json
import math
import os
from pathlib import Path

import numpy as np
import dnp

from urbiq import atlas, classify, frontwall, landmarks, mesh, openheights, switches
from urbiq.model import Building, Design

ON = os.environ.get("BNE_URBIQ", "on").lower() not in {"off", "false", "0"}
SCL_HASH = "dev"            # apply.py writes the hash of urbiq/ and the pack here: the tile caches see a change of it
RUST_HASH = "dev"           # apply.py writes the hash of native/tables and of the binary here (same reason: the tile cache key)
MATERIALS = atlas.materials()


_NATIVE = []


def native():
    """The Rust module (native/urbiq, built by tools/build_native.py) with BNE_URBIQ_RUST=on where it applies
    (urbiq.switches.rust), else None. Tables are read once. A missing binary raises: no silent fall back to Python."""
    if not switches.rust():
        return None
    if not _NATIVE:
        import urbiq_native
        here = Path(__file__).resolve().parent
        urbiq_native.load(str(here / "urbiq_tables"), str(here / "packs" / "scl"))
        _NATIVE.append(urbiq_native)
    return _NATIVE[0]


def _json(o):
    return o.tolist()                                          # (numpy scalars and arrays)


def _classify_rust(nat, b, landmark):
    """classify.classify + mesh.drawn_roof (adapt's two steps) in Rust: a Design, or None."""
    js = nat.classify(json.dumps({f.name: getattr(b, f.name) for f in dataclasses.fields(b)}, default=_json), landmark)
    if js is None:
        return None
    o = json.loads(js)
    for k in ("wall", "roof_look", "trim"):
        o[k] = (o[k][0], tuple(o[k][1]))
    o["upper_bands"] = tuple(o["upper_bands"])
    o["side_bands"] = None if o["side_bands"] is None else tuple(o["side_bands"])
    o["extras"] = {k: (tuple(v) if k in ("tint", "fronts") else v) for k, v in o["extras"].items() if v is not None}
    return Design(**o)


RUST_EXTRAS = ("tint", "continuous", "clean", "fascia", "fronts")      # the extras the Rust mesher reads


def _draw_rust(nat, m, mats, ring, d, base_z, bottom, lod):
    """mesh.draw in Rust: the same quad / tri / poly calls on m, replayed from the flat arrays it returns."""
    import buildings as b
    o = {f.name: getattr(d, f.name) for f in dataclasses.fields(d) if f.name != "extras"}
    o["extras"] = {k: d.extras[k] for k in RUST_EXTRAS if k in d.extras}
    looks, ops, P, UV = nat.draw(json.dumps(o, default=_json), np.asarray(ring, np.float64).ravel().tolist(),
                                 float(base_z), float(bottom), lod)
    tok = [mats[b.custom_look(name, (r, g, bl))] for name, r, g, bl in looks]
    i = 0
    for k in range(0, len(ops), 3):
        kind, n, lk = ops[k:k + 3]
        pts = [tuple(P[3 * j:3 * j + 3]) for j in range(i, i + n)]
        uv = [tuple(UV[2 * j:2 * j + 2]) for j in range(i, i + n)]
        if kind == 0:
            m.quad(*pts, *uv, tok[lk])
        elif kind == 1:
            m.tri(*pts, *uv, tok[lk])
        else:
            m.poly(pts, uv, tok[lk])
        i += n


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) and f > 0 else None


def in_corridor(lat, lon):
    """Inside the Santiago area (urbiq.area: the comunas, or the old corridor). The name is the patch's hook."""
    from urbiq import area
    return ON and bool(area.in_area(lat, lon))


_LM_XY = {}         # (frame type, origin) -> [(key, e, n)]: the landmarks' match points in that anchor frame


def landmark_of(frame, cx, cy, e=None, n=None):
    """The scl landmark (packs/scl/landmarks.yaml) whose footprint this is. (cx, cy): the mean of its outer ring's
    vertices in the anchor frame; e, n: that ring. A landmark's match point inside the ring is that landmark (the
    live map's outline of a building can differ from the one landmarks.yaml was written from: La Moneda's is half
    again as large and centred 30 m away), as long as the ring is not many times the landmark's own area (a whole
    campus or block mapped as one outline); without a ring, a centre within landmarks.MATCH_M of the point."""
    if not ON:
        return None
    fk = (type(frame).__name__, float(frame.lat0), float(frame.lon0), float(getattr(frame, "h0", 0.0)))
    pts = _LM_XY.get(fk)
    if pts is None:
        pl = landmarks.points()
        pe, pn, _ = frame.geodetic_to_enu(np.array([p[1] for p in pl], np.float64),
                                          np.array([p[2] for p in pl], np.float64), np.zeros(len(pl)))
        pts = _LM_XY[fk] = [(k, float(x), float(y)) for (k, _, _), x, y in
                            zip(pl, np.atleast_1d(np.asarray(pe, np.float64)), np.atleast_1d(np.asarray(pn, np.float64)))]
    r = landmarks.MATCH_M
    if e is None:
        for k, x, y in pts:
            if abs(cx - x) < r and abs(cy - y) < r and math.hypot(cx - x, cy - y) < r:
                return k
        return None
    e0, e1, n0, n1 = float(e.min()), float(e.max()), float(n.min()), float(n.max())
    best, bd = None, float("inf")
    for k, x, y in pts:
        if not (e0 <= x <= e1 and n0 <= y <= n1) or not _inside(e, n, x, y):
            continue
        area = abs(float(dnp.dot(e[:-1], n[1:]) - dnp.dot(e[1:], n[:-1]))) / 2.0     # (dnp: the same bits everywhere)
        if area > AREA_MAX * float(landmarks.entry(k)["area_m2"]):
            continue
        d = math.hypot(cx - x, cy - y)
        if d < bd:
            best, bd = k, d
    return best


AREA_MAX = 4.0              # a ring more than this many times a landmark's own area is not that landmark


def _inside(e, n, x, y):
    """(x, y) inside the closed ring (e, n): ray casting."""
    y0, y1, x0, x1 = n[:-1], n[1:], e[:-1], e[1:]
    cross = (y0 > y) != (y1 > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
    return bool(np.count_nonzero(cross & (x < xi)) % 2)


_SA_XY = {}         # frame -> [(key, e (k,), n (k,))]: the standalone landmarks' closed outlines in that frame


def standalone(frame, x0, y0, x1, y1, own=None, min_size=None):
    """[(ring, attrs)] of the landmarks the map has no footprint for (a landmark file with `standalone: true` and
    an `outline` of [lat, lon] points: Torre Entel, the San Cristobal summit) whose centre this tile owns, as
    tile_buildings takes its rows: the ring in the tile's frame, attrs carrying _scl_landmark. min_size: the
    skyline's (height, area) floor: only the ones at least that tall."""
    if not ON:
        return []
    import buildings as b
    fk = (type(frame).__name__, float(frame.lat0), float(frame.lon0), float(getattr(frame, "h0", 0.0)))
    outs = _SA_XY.get(fk)
    if outs is None:
        outs = []
        for k in landmarks.keys():
            en = landmarks.entry(k)
            if not en.get("standalone") or not en.get("outline"):
                continue
            ll = np.asarray(en["outline"], np.float64)
            if len(ll) < 3:
                continue
            if not np.array_equal(ll[0], ll[-1]):
                ll = np.vstack([ll, ll[:1]])
            e, n, _ = frame.geodetic_to_enu(ll[:, 0], ll[:, 1], np.zeros(len(ll)))
            outs.append((k, np.asarray(e, np.float64), np.asarray(n, np.float64)))
        _SA_XY[fk] = outs
    found = []
    for k, e, n in outs:
        cx, cy = float(e[:-1].mean()), float(n[:-1].mean())
        if not ((x0 <= cx < x1 and y0 <= cy < y1) if own is None else own.owns(cx, cy)):
            continue
        h = landmarks.height(k)
        if min_size is not None and h < min_size[0]:
            continue
        ring = b.clean_ring(np.stack([e - x0, n - y0], 1))
        if ring is not None:
            found.append((ring, {"class": "", "name": landmarks.entry(k).get("name", k), "height": h,
                                 "seed_id": "scl:" + k, "_scl_landmark": k}))
    return found


DECK_EDGE_M = 0.45          # m a deck's slab reaches past its road's edge (upstream roadmesh.PARAPET_W)


def on_bridge(spec, decks):
    """A bridge landmark (`bridge: true`: packs/scl/code/landmarks/pieces_lx.py) laid onto the road decks upstream built through
    its outline: its ring becomes the rectangle of those decks (its outline's length along its longest edge, the
    decks' slab edges across) and spec.scl.extras["deck_z"] their height at mid-span, the model's base (draw). decks:
    [(xy (k, 2), z (k,), width m)] in the ring's frame (buildings.tile_buildings'). A deck counts when its centre
    line passes within the outline's half width of its axis; none: the spec as it was (the banks' ground)."""
    d = spec.scl
    if d is None or not d.landmark or not decks or not landmarks.entry(d.landmark).get("bridge"):
        return
    ring = np.asarray(spec.ring, np.float64)[:, :2]
    if len(ring) != 4:
        return
    edges = [ring[(i + 1) % 4] - ring[i] for i in range(4)]
    i = max(range(4), key=lambda k: float(dnp.hypot(*edges[k])))
    u = edges[i] / float(dnp.hypot(*edges[i]))
    v = np.array([-u[1], u[0]])
    c = ring.mean(0)
    s_r, t_r = dnp.matmul(ring - c, u), dnp.matmul(ring - c, v)
    s0, s1, half = float(s_r.min()), float(s_r.max()), float(np.abs(t_r).max())
    lo, hi, zs = [], [], []
    for xy, z, w in decks:
        xy, z = np.asarray(xy, np.float64), np.asarray(z, np.float64)
        if len(xy) < 2:
            continue
        seg = dnp.hypot(*np.diff(xy, axis=0).T)
        at = np.r_[0.0, np.cumsum(seg)]
        q = np.linspace(0.0, at[-1], max(2, int(at[-1]) + 1))
        p = np.c_[dnp.interp(q, at, xy[:, 0]), dnp.interp(q, at, xy[:, 1])]
        zq = dnp.interp(q, at, z)
        ps, pt = dnp.matmul(p - c, u), dnp.matmul(p - c, v)
        inside = (ps >= s0) & (ps <= s1) & (np.abs(pt) <= half)
        if not inside.any():
            continue
        lo.append(float(pt[inside].min()) - float(w) / 2 - DECK_EDGE_M)
        hi.append(float(pt[inside].max()) + float(w) / 2 + DECK_EDGE_M)
        mid = inside & (np.abs(ps - (s0 + s1) / 2) <= (s1 - s0) / 4)
        zs.extend(zq[mid if mid.any() else inside].tolist())
    if not zs:
        return
    t0, t1 = min(lo), max(hi)
    spec.ring = np.array([c + u * s0 + v * t0, c + u * s1 + v * t0, c + u * s1 + v * t1, c + u * s0 + v * t1])
    d.extras["deck_z"] = float(np.mean(zs))


def _landmark(spec, attrs, loc, key):
    """spec drawn as landmark `key`'s own model (urbiq.landmarks) on its outline."""
    import buildings as b
    d = landmarks.design(key, Building(ring=np.asarray(spec.ring, np.float64)[:, :2], lat=loc[0], lon=loc[1],
                                       seed=float(spec.seed), name=str(attrs.get("name") or "")))
    h = landmarks.height(key)
    spec.scl = d
    # (one storey of its whole height: the collider box, the skyline's box and the far packs read height; floors 1
    # keeps a tower in the far packs' lite mesh, its model, rather than a sky box)
    spec.floors, spec.height, spec.floor_h = 1, h, h
    spec.roof, spec.pitch = "flat", 0.0
    spec.steeple = spec.deck = spec.ship = False     # (its tower is the model's; no parking deck, no ship)
    spec.facade = spec.wall = b.custom_look(*d.wall)
    spec.roof_mat = b.custom_look(*d.roof_look)
    spec.band, spec.plain, spec.porch, spec.stoop, spec.shop, spec.sign = None, True, False, None, False, None
    return spec


def adapt(spec, attrs, lat, lon):
    """spec with spec.scl set (a scl Design) when the building is ours, else spec as it was."""
    loc = attrs.get("_scl_location")
    if not ON or loc is None or attrs.get("_scl_part") or attrs.get("landmark"):
        return spec
    lmk = attrs.get("_scl_landmark")
    if lmk in landmarks.keys():
        return _landmark(spec, attrs, loc, lmk)
    if spec.steeple or spec.deck or spec.ship or spec.portal or spec.tank or (attrs.get("min_height") or 0) > 0.5:
        return spec
    import buildings as b
    lat, lon = loc
    year = b._year_of(attrs.get("_year") or attrs.get("_osm_year"))
    nat = native()
    use, material = classify.sourced(str(attrs.get("class") or ""), attrs.get("facade_material"))   # (open setup: the `use` / `material` rules)
    bld = Building(
        ring=np.asarray(spec.ring, np.float64)[:, :2], lat=lat, lon=lon, seed=float(spec.seed),
        cls=str(attrs.get("class") or "").lower(), name=str(attrs.get("name") or ""),
        floors=int(_num(attrs.get("num_floors"))
                   or (None if _num(attrs.get("height")) else openheights.at(lat, lon)) or 0) or None,   # (open setup: OSM / Overture floors or height, then the Open Buildings band)
        height=_num(attrs.get("height")), year=year, neighbours=int(attrs.get("_scl_neighbours") or 0),
        facade_rgb=b.parse_color(attrs.get("facade_color")),
        roof_shape=str(attrs.get("roof_shape") or "").lower(), use=use, material=material)
    d = _classify_rust(nat, bld, None) if nat else classify.classify(bld, landmark=None)
    if d is None:
        return spec
    if not nat:
        d.roof = mesh.drawn_roof(spec.ring, d)          # (a pitched roof only on a box-like footprint)
        if d.roof == "flat" and d.roof_look[0] == "bne_urbiq_scl_roof_tile":     # (tiles need a slope)
            d.roof_look = ("bne_urbiq_scl_roof_flat", (0.52, 0.52, 0.52))
    from urbiq.signs import sign
    d.extras["signs"] = sign.at(lat, lon)           # (the shop names on its shopfronts: urbiq/signs)
    spec.scl = d
    spec.floors, spec.height, spec.floor_h = d.floors, d.height, d.height / d.floors
    spec.roof, spec.pitch = d.roof, d.pitch if d.roof != "flat" else spec.pitch
    spec.facade = spec.wall = b.custom_look(*d.wall)
    spec.roof_mat = b.custom_look(*d.roof_look)
    spec.band, spec.plain, spec.porch, spec.stoop, spec.shop, spec.sign = None, True, False, None, False, None
    return spec


class _Sink:
    """urbiq's Sink over buildings.Mesh: a Look becomes the building's material token."""

    def __init__(self, m, mats):
        import buildings as b
        self.m, self.mats, self._look, self._tok = m, mats, b.custom_look, {}

    def _t(self, look):
        t = self._tok.get(look)
        if t is None:
            t = self._tok[look] = self.mats[self._look(*look)]
        return t

    def quad(self, a, b, c, d, uva, uvb, uvc, uvd, mat):
        self.m.quad(a, b, c, d, uva, uvb, uvc, uvd, self._t(mat))

    def tri(self, a, b, c, uva, uvb, uvc, mat):
        self.m.tri(a, b, c, uva, uvb, uvc, self._t(mat))

    def poly(self, pts3, uv, mat):
        self.m.poly(pts3, uv, self._t(mat))


def draw(m, spec, gmin, gmax, mats, lite=False, collision=False):
    import buildings as b
    d = spec.scl
    if spec.street:
        d.extras["fronts"] = tuple(int(e) for e in spec.street)
    if spec.door:
        d.front, d.extras["door"] = int(spec.door[0]), (int(spec.door[0]), float(spec.door[1]))
    elif spec.front is not None:
        d.front = int(spec.front)
    bottom = gmin - (b.FOUNDATION_M if collision else b.SKIRT_LITE_M if lite else b.SKIRT_M)
    lod = "collision" if collision else "lite" if lite else "full"
    ring = np.asarray(spec.ring, np.float64)[:, :2]
    nat = native()
    if nat and not d.landmark and not d.extras.get("signs"):    # (a landmark and the shop signs: Python, not ported)
        _draw_rust(nat, m, mats, ring, d, b.base_z(spec, gmin, gmax), bottom, lod)
    else:
        draw_ = landmarks.draw if d.landmark else mesh.draw     # (a landmark: its own model, urbiq/landmarks)
        draw_(_Sink(m, mats), ring, d, d.extras.get("deck_z", b.base_z(spec, gmin, gmax)), bottom, lod)
    if not (d.landmark or collision or lite):
        frontwall.draw(_Sink(m, mats), np.asarray(b.drawn_ring(spec), np.float64)[:, :2], d,
                       b.base_z(spec, gmin, gmax))
