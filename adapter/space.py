"""Santiago's public space for BeamNG.Earth (installed as server/sclspace.py; BNE_URBIQ=off turns it off with the rest).

The hooks adapter/apply.py patches into upstream call these; outside the corridor (or off) each returns its input
untouched, the same object, so upstream's output stays byte-identical. Data: packs/scl/space/ (formats:
docs/scope/space_interface.md).

- ground_under / ground_over (surface.paint_lots): parks, the Alameda median and pedestrian streets on the terrain
  layers (LAWN, PAVERS), before and after upstream's squares.
- trees (vegetation.tile_items / geo_tile_items): the corridor's canopy trees regrouped into Santiago's mix.
- veg_groups (vegetation.write_tile): the tile's group names, ours appended when a row uses one.
- rows (road tiles' props): the street kit; upstream's lamp lenses in the area renamed SCL_LENS (a dimmer light).
- with_paving (the road mesh): paving.json's paths and areas, cut by the carriageways.
- level (blockworker._level_yards_of, the ground's shaping): the mapped plazas levelled (BNE_URBIQ_FLAT=off: not).

BNE_URBIQ_KIT=generic (urbiq.switches.kit, the "basic" A/B setup): the same placement in stock models and materials only
(packs/scl/space/generic.yaml): trees, kit rows and paving take generic.yaml's stock groups and materials, and the
lamp lenses are not dimmed.
"""
import json
import os
import math
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml

import dmath
import dnp
import santiago
from urbiq import area, corridor, pack, parkfill, parks, switches

SPACE = pack.root() / "space"
# our tree groups (santiagoAssets.lua), numbered after vegetation.GROUPS in a tile that uses them
TREE_GROUPS = ("scl_plane", "scl_cypress", "scl_jacaranda", "scl_street", "scl_native")   # append only


def _json(name):
    p = SPACE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _generic_on():
    return switches.kit() == "generic"


@lru_cache(maxsize=1)
def _generic():
    """generic.yaml: {trees: {our group: stock group}, kit: {kit.json group: {group, height_m, ...} or None},
    materials: {paving.json material: [stock material, m per repeat]}}."""
    return yaml.safe_load((SPACE / "generic.yaml").read_text(encoding="utf-8")) or {}


# m a layer's paint is kept inside its polygons: the pedestrian streets' 1 m squares stay under the paving mesh drawn
# on the same polygons (with_paving), whose edge is smooth; painted to the edge they stood out of it as steps
INSET_M = {"pavers": 1.0}


def _inset(rings, d):
    """The polygon rings (lon/lat) shrunk by d m: a list of rings lists (it may split, or vanish)."""
    import shapely
    o = rings[0]
    lat0 = float(o[:, 1].mean())
    k = np.array([dmath.cos(math.radians(lat0)) * 111320.0, 111320.0])
    c = o[0].copy()
    g = shapely.Polygon((o - c) * k, [(h - c) * k for h in rings[1:] if len(h) >= 4]).buffer(-d)
    return [[np.asarray(p.exterior.coords) / k + c] + [np.asarray(i.coords) / k + c for i in p.interiors]
            for p in shapely.get_parts(g) if p.geom_type == "Polygon" and not p.is_empty]


@lru_cache(maxsize=1)
def _dry_parks():
    """Parks whose satellite pixels are mostly not green (assets/space/parks.yaml `grass`): the rings to paint GRASS."""
    g = yaml.safe_load((SPACE / "parks.yaml").read_text(encoding="utf-8"))["grass"]
    return parks.dry(g["max_green"], g["min_m2"])


@lru_cache(maxsize=None)
def _polys(key):
    """[(bbox (lon0, lat0, lon1, lat1), rings)] of ground.json's list `key` (zones: [(bbox, rings, zone)]), shrunk by
    INSET_M[key]."""
    out = []
    for item in (_dry_parks() if key == "park_dry" else _json("ground.json").get(key, ())):
        zone, rings = item if key == "zones" else (None, item)
        rings = [np.asarray(r, np.float64) for r in rings]
        for rings in (_inset(rings, INSET_M[key]) if key in INSET_M else [rings]):
            o = rings[0]
            bb = (float(o[:, 0].min()), float(o[:, 1].min()), float(o[:, 0].max()), float(o[:, 1].max()))
            out.append((bb, rings) if zone is None else (bb, rings, zone))
    return out


def _near(items, lon0, lat0, lon1, lat1):
    return [p for p in items if p[0][0] <= lon1 and p[0][2] >= lon0 and p[0][1] <= lat1 and p[0][3] >= lat0]


# --- the ground --------------------------------------------------------------------------------------------------
def _paint(idx, lat, lon, key, mat, keep):
    """idx with the polygons of ground.json's `key` painted `mat`, but on samples whose layer is in keep."""
    lat, lon = np.asarray(lat), np.asarray(lon)
    polys = _near(_polys(key), float(lon.min()), float(lat.min()), float(lon.max()), float(lat.max()))
    if not polys:
        return idx
    from PIL import Image, ImageDraw
    import surface
    h, w = idx.shape
    to_px = surface.grid_affine(lat, lon)
    im = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(im)
    for _, rings in polys:
        for k, r in enumerate(rings):
            c, rr = to_px(r[:, 0], r[:, 1])
            draw.polygon(list(zip(c.tolist(), rr.tolist())), fill=0 if k else 1)
    m = (np.asarray(im) > 0) & ~np.isin(idx, keep)
    if not m.any():
        return idx
    out = idx.copy()
    out[m] = mat
    return out


UNDER_ROADS = True          # ground_under is called before upstream's road paint (tools/lint_tiles.py follows it)


def ground_under(idx, lat, lon):
    """Before upstream's road paint and squares: parks and the median LAWN, pedestrian streets PAVERS (every road,
    paved or not, is painted over them)."""
    if not santiago.ON:
        return idx
    import surface as s
    idx = _paint(idx, lat, lon, "lawn_under", s.LAWN, (s.ASPHALT, s.COBBLE, s.PAVERS, s.BRICK))
    idx = _paint(idx, lat, lon, "park_dry", s.GRASS, (s.ASPHALT, s.COBBLE, s.PAVERS, s.BRICK))   # (surface.photo_lawns would make these LAWN bare DIRT)
    return _paint(idx, lat, lon, "pavers", s.PAVERS, (s.ASPHALT, s.COBBLE))


def ground_over(idx, lat, lon):
    """After upstream's squares: mapped grass, gardens and flower beds LAWN, also inside a square."""
    if not santiago.ON:
        return idx
    import surface as s
    idx = _paint(idx, lat, lon, "lawn_over", s.LAWN, (s.ASPHALT, s.COBBLE))
    return _paint(idx, lat, lon, "park_dry", s.GRASS, tuple(i for i in range(256) if i != s.LAWN))   # (the mapped grass inside them)


# --- the trees ---------------------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _tree_rules():
    import vegetation as v
    doc = yaml.safe_load((SPACE / "trees.yaml").read_text(encoding="utf-8"))
    names = list(v.GROUPS) + list(TREE_GROUPS)
    taxa = {k.lower(): names.index(g) for k, g in doc["taxa"].items()}
    mix = {z: (np.array([names.index(g) for g in m]), np.cumsum(list(m.values())) / sum(m.values()))
           for z, m in doc["mix"].items()}
    pts = _json("trees.json").get("points", [])
    mapped = np.array([[p[0], p[1], taxa.get(str(p[3]).split(" ")[0].lower(), -1)] for p in pts if len(p) > 3],
                      np.float64).reshape(-1, 3)
    mapped = mapped[mapped[:, 2] >= 0]
    return float(doc["match_m"]), mapped, mix, float(doc["clear_m"])


@lru_cache(maxsize=1)
def _tree_rules_generic():
    """(match_m, mapped (lon, lat, group index) of trees.json's points in stock groups: trees.yaml's taxa, our
    groups replaced by generic.yaml's)."""
    import vegetation as v
    doc = yaml.safe_load((SPACE / "trees.yaml").read_text(encoding="utf-8"))
    stock = _generic().get("trees", {})
    names = list(v.GROUPS)
    taxa = {k.lower(): names.index(stock.get(g, g)) for k, g in doc["taxa"].items()}
    pts = _json("trees.json").get("points", [])
    mapped = np.array([[p[0], p[1], taxa.get(str(p[3]).split(" ")[0].lower(), -1)] for p in pts if len(p) > 3],
                      np.float64).reshape(-1, 3)
    return float(doc["match_m"]), mapped[mapped[:, 2] >= 0]


def in_corridor(lat, lon):
    """Per point: inside the Santiago area (urbiq.area), vectorized; corridor mode: the axis + buffer_m as before."""
    if area.config()["area"] != "corridor":
        return area.in_area(lat, lon)
    c = corridor.load()
    lat, lon = np.asarray(lat, np.float64), np.asarray(lon, np.float64)
    b = c.bbox
    out = (lat >= b[0]) & (lat <= b[2]) & (lon >= b[1]) & (lon <= b[3])
    if not out.any():
        return out
    p = c._to_xy(lat[out], lon[out])
    a, d = c.xy[:-1], np.diff(c.xy, axis=0)
    lo, hi = p.min(0) - c.buffer_m, p.max(0) + c.buffer_m
    seg = (np.maximum(a, a + d) >= lo).all(1) & (np.minimum(a, a + d) <= hi).all(1)
    if not seg.any():
        out[out] = False
        return out
    a, d, ln = a[seg], d[seg], c._len[seg]
    t = np.clip(((p[:, None, :] - a) * d).sum(2) / np.maximum(dnp.sq(ln), 1e-9), 0.0, 1.0)
    dist = dnp.hypot(*(p[:, None, :] - (a + d * t[..., None])).transpose(2, 0, 1)).min(1)
    out[out] = dist <= c.buffer_m
    return out


def _inside(ring, x, y):
    """Per point (x, y arrays): inside the closed ring (n, 2)."""
    x0, y0, x1, y1 = ring[:-1, 0], ring[:-1, 1], ring[1:, 0], ring[1:, 1]
    cross = (y0 > y[:, None]) != (y1 > y[:, None])
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = x0 + (y[:, None] - y0) * (x1 - x0) / (y1 - y0)
    return (np.count_nonzero(cross & (x[:, None] < xi), 1) % 2).astype(bool)


def _u(lat, lon, salt):
    """A hashed [0, 1) of a position (1e-6 degrees): the tree's own, from any tile."""
    a = np.round(np.asarray(lat) * 1e6).astype(np.int64).astype(np.uint64)
    b = np.round(np.asarray(lon) * 1e6).astype(np.int64).astype(np.uint64)
    x = a * np.uint64(0x9E3779B97F4A7C15) ^ (b + np.uint64(salt)) * np.uint64(0xC2B2AE3D27D4EB4F)
    x ^= x >> np.uint64(31)
    x *= np.uint64(0xBF58476D1CE4E5B9)
    x ^= x >> np.uint64(29)
    return (x >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def comunas_at(lat, lon):
    """Per point: its comuna (the first area zone with a `comuna` holding it, urbiq.area), None where none does."""
    import shapely
    props, tree = area.zones(switches.open_data())
    out = np.full(len(lat), None, object)
    ip, iz = tree.query(shapely.points(lon, lat), predicate="intersects")
    named = np.array([p.get("comuna") is not None for p in props], bool)
    k = named[iz] if len(iz) else np.zeros(0, bool)
    ip, iz = ip[k], iz[k]
    o = np.lexsort((-iz, ip))                   # per point, the lowest zone index last: it wins the assignment
    for i, z in zip(ip[o].tolist(), iz[o].tolist()):
        out[i] = props[z]["comuna"]
    return out


def tree_groups(lat, lon):
    """Per point: its group index (vegetation.GROUPS + TREE_GROUPS) by trees.yaml (mapped taxon, else zone mix)."""
    match_m, mapped, mix, _ = _tree_rules()
    lat, lon = np.asarray(lat, np.float64), np.asarray(lon, np.float64)
    zone = np.full(len(lat), "default", object)
    for bb, rings, z in _near(_polys("zones"), lon.min(), lat.min(), lon.max(), lat.max()):
        inn = _inside(rings[0], lon, lat)
        for h in rings[1:]:
            inn &= ~_inside(h, lon, lat)
        zone[inn & (zone == "default")] = z
    rest = np.flatnonzero(zone == "default")
    if len(rest):                           # (outside squares and cerros: the comuna's mix, where trees.yaml has one)
        com = comunas_at(lat[rest], lon[rest])
        zone[rest] = [c if c in mix else "default" for c in com]
    u = _u(lat, lon, 7151)
    g = np.zeros(len(lat), np.int64)
    for z, (gs, cum) in mix.items():
        sel = zone == z
        g[sel] = gs[np.minimum(np.searchsorted(cum, u[sel], side="right"), len(gs) - 1)]
    hit, mg = _mapped_at(lat, lon, mapped, match_m)
    g[hit] = mg
    return g


def _mapped_at(lat, lon, mapped, match_m):
    """(per point: a mapped tree within match_m, the group indices of those points' nearest mapped trees)."""
    hit, mg = np.zeros(len(lat), bool), np.zeros(0, np.int64)
    if len(mapped):
        kx = dmath.cos(math.radians(float(lat.mean()))) * 111320.0
        m = 1e-4
        near = mapped[(mapped[:, 1] >= lat.min() - m) & (mapped[:, 1] <= lat.max() + m)
                      & (mapped[:, 0] >= lon.min() - m) & (mapped[:, 0] <= lon.max() + m)]
        if len(near):
            d2 = dnp.sq((lon[:, None] - near[:, 0]) * kx) + dnp.sq((lat[:, None] - near[:, 1]) * 111320.0)
            j = d2.argmin(1)
            hit = d2[np.arange(len(lat)), j] <= match_m * match_m
            mg = near[j[hit], 2].astype(np.int64)
    return hit, mg


def tree_groups_generic(lat, lon, group):
    """Per point: its group (vegetation.GROUPS only): the stock group of a mapped tree's taxon within match_m
    (generic.yaml), else group (upstream's own)."""
    match_m, mapped = _tree_rules_generic()
    lat, lon = np.asarray(lat, np.float64), np.asarray(lon, np.float64)
    g = np.asarray(group).astype(np.int64)
    hit, mg = _mapped_at(lat, lon, mapped, match_m)
    g[hit] = mg
    return g


def trees(it):
    """vegetation Items it with its corridor canopy trees (not bushes, rocks or far clumps) in Santiago's groups."""
    if not santiago.ON or not len(it):
        return it
    import vegetation as v
    sel = (it.kind == v.KIND_TREE) & ~np.isin(it.group, v.CLUMP_GROUPS)
    if sel.any():
        k = np.flatnonzero(sel)
        sel[k] = in_corridor(it.lat[k], it.lon[k])
    if not sel.any():
        return it
    g = it.group.astype(np.uint8).copy()
    if _generic_on():           # (BNE_URBIQ_KIT=generic: upstream's groups; a mapped tree's taxon in a stock one)
        g[sel] = tree_groups_generic(it.lat[sel], it.lon[sel], g[sel])
        return v.Items(it.lon, it.lat, it.height, it.radius, it.kind, g, it.rank, it.yaw, it.scale)
    g[sel] = tree_groups(it.lat[sel], it.lon[sel])
    return v.Items(it.lon, it.lat, it.height, it.radius, it.kind, g, it.rank, it.yaw, it.scale)


def veg_groups(rows):
    """write_tile's group names: upstream's own list (vegetation.groups_list), with TREE_GROUPS after all of
    vegetation.GROUPS when a row uses one (our indices start there, whether or not upstream's natural groups are on)."""
    import vegetation as v
    if not santiago.ON:
        return tuple(v.groups_list())
    n = len(v.GROUPS)
    if isinstance(rows, str):
        ours = re.search(r"(?:^\[\[|\],\[)(%s)," % "|".join(str(n + i) for i in range(len(TREE_GROUPS))), rows) is not None
    else:
        ours = any(r and int(r[0]) >= n for r in rows)
    return tuple(v.GROUPS) + TREE_GROUPS if ours else tuple(v.groups_list())


# --- mapped trees missing from the canopy model (trees.json) -----------------------------------------------------
TREE_H_M = 9.0              # a mapped tree with no height: a Santiago street tree's
_CELLS = {}                 # (cell key, its size) -> Items with our mapped trees added (a few dozen kept)


@lru_cache(maxsize=1)
def _mapped_trees():
    """(lon, lat, height) of trees.json's points inside the corridor."""
    pts = np.array([p[:3] for p in _json("trees.json").get("points", [])], np.float64).reshape(-1, 3)
    return pts[in_corridor(pts[:, 1], pts[:, 0])] if len(pts) else pts


def cell(veg, key):
    """veg.cell(key) with the corridor's mapped trees with no canopy tree within clear_m added (a street tree
    the canopy model missed, a young row on the Alameda median); trees() then gives them their taxon's group."""
    items = veg.cell(key)
    if not santiago.ON:
        return items
    k = (tuple(key), len(items))
    got = _CELLS.get(k)
    if got is not None:
        return got
    import vegetation as v
    pts = _mapped_trees()
    lon0, lat0, lon1, lat1 = key.bounds()
    pts = pts[(pts[:, 0] >= lon0) & (pts[:, 0] < lon1) & (pts[:, 1] >= lat0) & (pts[:, 1] < lat1)]
    t = np.flatnonzero(items.kind == v.KIND_TREE) if len(items) else np.zeros(0, np.int64)
    if len(pts) and len(t):
        clear_m = _tree_rules()[3]
        kx = dmath.cos(math.radians(float(pts[:, 1].mean()))) * 111320.0
        keep = np.ones(len(pts), bool)
        for i in range(0, len(pts), 64):            # (blocks: a cell holds thousands of canopy trees)
            p = pts[i:i + 64]
            d2 = dnp.sq((p[:, None, 0] - items.lon[t]) * kx) + dnp.sq((p[:, None, 1] - items.lat[t]) * 111320.0)
            keep[i:i + 64] = ~(d2 <= clear_m * clear_m).any(1)
        pts = pts[keep]
    f = ("lon", "lat", "height", "radius", "kind", "group", "rank", "yaw", "scale")
    if len(pts):
        n, u = len(pts), _u(pts[:, 1], pts[:, 0], 911)
        add = v.Items(pts[:, 0], pts[:, 1], np.where(pts[:, 2] > 0, pts[:, 2], TREE_H_M), np.full(n, 3.0),
                      np.full(n, v.KIND_TREE), np.full(n, v.G_DECIDUOUS), 0.6 * u, (u * 7919.0) % 360.0, np.ones(n))
        items = v.Items(*(np.concatenate([getattr(items, a), getattr(add, a).astype(getattr(items, a).dtype)])
                          for a in f))
    t = np.flatnonzero(items.kind == v.KIND_TREE) if len(items) else np.zeros(0, np.int64)
    fill = parkfill.sites(lon0, lat0, lon1, lat1, items.lon[t], items.lat[t])      # (park lawns the canopy left bare)
    if fill:
        lo, la, h, u = (np.array(c, np.float64) for c in zip(*fill))
        r0, r1 = parkfill.RANK
        add = v.Items(lo, la, h, np.full(len(lo), 3.0), np.full(len(lo), v.KIND_TREE), np.full(len(lo), v.G_DECIDUOUS),
                      r0 + (r1 - r0) * u, (u * 7919.0) % 360.0, 0.85 + 0.3 * parkfill.hash01(
                          np.round(lo * 1e6), np.round(la * 1e6), 106))
        items = v.Items(*(np.concatenate([getattr(items, a), getattr(add, a).astype(getattr(items, a).dtype)])
                          for a in f))
    if len(_CELLS) > 64:
        _CELLS.clear()
    _CELLS[k] = items
    return items


# --- the street kit (kit.json): Forest rows of a road tile -----------------------------------------------------------
# heights of the stock groups kit.json may name (trees.lua CATALOG)
STOCK_H = {"bench": 0.9, "bin": 1.1, "streetlight": 9.0, "polelamp": 1.1, "hydrant": 1.5, "palm": 10.0}
SAME_M = 1.5                # one of ours this near an upstream row of its kind is left out (both mapped) ...
REPLACE = ("bench",)        # ... but upstream's of these kinds are left out for ours instead (no lens, glow or sign on them)


@lru_cache(maxsize=1)
def _kit_groups():
    """{group: {height_m, length_m, spacing_m}} of packs/scl/space_kit/kit.yaml, with the stock ones."""
    p = SPACE.parent / "space_kit" / "kit.yaml"
    got = (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("groups", {}) if p.exists() else {}
    out = {g: {"height_m": h} for g, h in STOCK_H.items()}
    out.update({g: dict(k) for g, k in got.items()})
    return out


@lru_cache(maxsize=1)
def _aliases():
    p = SPACE / "kit_aliases.yaml"
    return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.exists() else {}


def _resolve(g, fid, groups):
    """kit.json's group g of item fid as a group of ours (kit_aliases.yaml, one of a list by a hash of fid), else g
    itself; None when neither is a known group."""
    import zlib
    one = _aliases().get("items", {}).get(str(fid))        # (a named piece for one mapped item: Valdivia on his horse)
    if one in groups:
        return one
    alias = [a for a in _aliases().get("groups", {}).get(g, ()) if a in groups]
    if alias:
        return alias[zlib.crc32(str(fid).encode()) % len(alias)]
    return g if g in groups else None


@lru_cache(maxsize=1)
def _kit():
    """(groups, lon, lat, yaw deg, rank, kit.json's own group names) arrays of kit.json's items inside the corridor,
    its lines laid out in pieces (a panel every length_m from the line's start, or a post every spacing_m), or None."""
    groups = _kit_groups()
    return _kit_of(lambda src, fid: _resolve(src, fid, groups), groups)


@lru_cache(maxsize=1)
def _generic_groups():
    """{stock group: {height_m, length_m, spacing_m, centred, yaw_add}} of generic.yaml's kit, with STOCK_H's."""
    out = {g: {"height_m": h} for g, h in STOCK_H.items()}
    for k in _generic().get("kit", {}).values():
        if k:
            out[k["group"]] = dict(k)
    return out


@lru_cache(maxsize=1)
def _kit_generic():
    """_kit() in stock groups (BNE_URBIQ_KIT=generic): kit.json's group through generic.yaml's kit (a kind it maps to
    null is left out; one it does not name is kept only if it is a stock group), its yaw_add added, a centred
    panel's origin in its middle."""
    table, groups = _generic().get("kit", {}), _generic_groups()

    def resolve(src, fid):
        if src in table:
            return table[src] and table[src]["group"]
        return src if src in STOCK_H else None
    return _kit_of(resolve, groups, generic=True)


def _kit_of(resolve, groups, generic=False):
    """_kit's arrays with resolve(kit.json group, id) -> a group of groups (or None: not drawn). generic: groups'
    yaw_add and centred apply."""
    doc = _json("kit.json")
    out = []
    for src, lon, lat, yaw, fid in (p[:5] for p in doc.get("points", [])):
        g = resolve(src, fid)
        if g:
            if generic:
                yaw = float(yaw) + float(groups[g].get("yaw_add", 0.0))
            out.append((g, float(lon), float(lat), float(yaw), src))
    for src, line, fid in (ln[:3] for ln in doc.get("lines", [])):
        g = resolve(src, fid)
        k = groups.get(g)
        step = k and (k.get("length_m") or k.get("spacing_m"))
        if not step or len(line) < 2:
            continue
        ll = np.asarray(line, np.float64)
        kx = dmath.cos(math.radians(float(ll[:, 1].mean()))) * 111320.0
        xy = np.c_[(ll[:, 0] - ll[0, 0]) * kx, (ll[:, 1] - ll[0, 1]) * 111320.0]
        seg = dnp.hypot(*np.diff(xy, axis=0).T)
        s0 = np.concatenate([[0.0], np.cumsum(seg)])
        panel = bool(k.get("length_m"))          # (a panel from s to s + length; a post at s)
        mid = step / 2 if generic and k.get("centred") else 0.0     # (a centred panel's origin: its middle)
        for j, s in enumerate(np.arange(0.0, s0[-1] - (step if panel else 0.0) + 1e-6, step)):
            if mid:
                s = s + mid
            i = min(max(int(np.searchsorted(s0, s, side="right")) - 1, 0), len(seg) - 1)
            p = xy[i] + (s - s0[i]) / max(seg[i], 1e-9) * (xy[i + 1] - xy[i])
            yaw = math.degrees(dmath.atan2(xy[i + 1, 1] - xy[i, 1], xy[i + 1, 0] - xy[i, 0]))
            out.append((g, ll[0, 0] + p[0] / kx, ll[0, 1] + p[1] / 111320.0, yaw, src))
    if not out:
        return None
    lon = np.array([o[1] for o in out])
    lat = np.array([o[2] for o in out])
    keep = in_corridor(lat, lon)
    rank = 0.3 * _u(lat, lon, 5)
    return (np.array([o[0] for o in out], object)[keep], lon[keep], lat[keep], np.array([o[3] for o in out])[keep],
            rank[keep], np.array([o[4] for o in out], object)[keep])


def rows(frame, box, elev, props=(), md=None):
    """Forest rows [group, x, y, z, yaw, scale, height, rank] of the street kit in road tile box (x0, y0, x1, y1) of
    the anchor frame, ground z from elev(lat, lon). props: the tile's rows so far, where an item both mapped is
    drawn once (SAME_M, REPLACE: upstream's benches there are taken out of props). md (the map): no item stands on a
    carriageway (road_lines; a panel by its ends and middle): park railings mapped along a park's edge stood on the
    asphalt."""
    generic = _generic_on()     # (BNE_URBIQ_KIT=generic: stock groups, upstream's lenses left at their stock light)
    if santiago.ON and isinstance(props, list) and not generic:
        dim_lenses(frame, props)
    kit = (_kit_generic() if generic else _kit()) if santiago.ON else None
    if kit is None:
        return []
    g, lon, lat, yaw, rank, src = kit
    x0, y0, x1, y1 = (float(b) for b in tuple(box)[:4])
    la, lo, _ = frame.enu_to_geodetic(np.array([x0, x1, x0, x1]), np.array([y0, y0, y1, y1]), np.zeros(4))
    m = 1e-4
    sel = np.flatnonzero((lat >= la.min() - m) & (lat <= la.max() + m) & (lon >= lo.min() - m) & (lon <= lo.max() + m))
    if not len(sel):
        return []
    e, n, _ = frame.geodetic_to_enu(lat[sel], lon[sel], np.zeros(len(sel)))
    e, n = np.atleast_1d(np.asarray(e, np.float64)), np.atleast_1d(np.asarray(n, np.float64))
    inn = (e >= x0) & (e < x1) & (n >= y0) & (n < y1)
    sel, e, n = sel[inn], e[inn], n[inn]
    if md is not None and len(sel):
        import shapely
        from urbiq import lint
        groups = _generic_groups() if generic else _kit_groups()
        half = np.array([float(groups[g[i]].get("length_m") or 0.0) / 2 for i in sel])
        a = np.radians(yaw[sel])
        cw = lint.carriageways(road_lines(frame, (x0, y0, x1, y1), md))
        c, s = dnp.cos(a) * half, dnp.sin(a) * half
        if generic:             # (a centred panel: its ends at -half and +half)
            k0 = np.array([-1.0 if groups[g[i]].get("centred") else 0.0 for i in sel])
            off = ~np.any([shapely.contains_xy(cw, e + c * (k0 + k), n + s * (k0 + k)) for k in (0, 1, 2)], axis=0)
        else:
            off = ~np.any([shapely.contains_xy(cw, e + c * k, n + s * k) for k in (0, 1, 2)], axis=0)
        sel, e, n = sel[off], e[off], n[off]
    if not len(sel):
        return []
    _, _, z = frame.geodetic_to_enu(lat[sel], lon[sel], np.asarray(elev(lat[sel], lon[sel]), np.float64))
    theirs = [(j, r[0], float(r[1]), float(r[2])) for j, r in enumerate(props)
              if isinstance(r, (list, tuple)) and r and isinstance(r[0], str)]
    groups = _generic_groups() if generic else _kit_groups()
    out, drop = [], set()
    for i, x, y, zz in zip(sel.tolist(), e.tolist(), n.tolist(), np.atleast_1d(z).tolist()):
        same = [j for j, tg, a, b in theirs if (tg == g[i] or tg.startswith(src[i]))
                and (x - a) * (x - a) + (y - b) * (y - b) < SAME_M * SAME_M]
        if same and src[i] not in REPLACE:
            continue
        drop.update(same)
        out.append([str(g[i]), round(x, 2), round(y, 2), round(zz, 2), round(float(yaw[i]) % 360.0, 1), 1.0,
                    float(groups[g[i]]["height_m"]), round(float(rank[i]), 4)])
    if drop and isinstance(props, list):
        props[:] = [r for j, r in enumerate(props) if j not in drop]
    return out


# --- street lights -----------------------------------------------------------------------------------------------
# (nightlights.lua gives SCL_LENS rows a dimmer light, M.SCL_LIGHT: adapter/apply.py)
LENS, SCL_LENS = "lamplens", "scl_lamplens"


def dim_lenses(frame, props):
    """props (a road tile's rows [group, x, y, ...] in frame) with upstream's lamp lenses inside the area renamed
    SCL_LENS, in place (the same lens shape, santiagoAssets.lua; nightlights.lua gives it SCL_LIGHT)."""
    k = [j for j, r in enumerate(props) if isinstance(r, list) and r and r[0] == LENS]
    if not k:
        return
    x = np.array([float(props[j][1]) for j in k])
    y = np.array([float(props[j][2]) for j in k])
    la, lo, _ = frame.enu_to_geodetic(x, y, np.zeros(len(k)))
    for j, inn in zip(k, in_corridor(np.atleast_1d(la), np.atleast_1d(lo)).tolist()):
        if inn:
            props[j] = [SCL_LENS] + props[j][1:]


# --- level plazas: the mapped plazas' ground on a plane (the DEM is Copernicus GLO-30, a 30 m surface model) -----
FLAT = os.environ.get("BNE_URBIQ_FLAT", "on").lower() not in {"off", "false", "0"}
FLAT_SLOPE = 0.03           # a plaza's plane falls at most this (busyard's yards'). Real ones fall ~0.5-1 %, but the
                            # streets round them keep the DEM's fall (median 5 % over the corridor's plazas): a flatter
                            # plane would meet them in a step
FLAT_RAMP = 0.1             # inside its edge the ground leaves the terrain's by at most this a metre from the edge
                            # (1:10), until it is on the plane; outside nothing moves (the streets and their grading stay). A
                            # fixed 10 m blend made 29 % ramps where the DEM's bumps (its trees) sat on the edge
FLAT_STEP_M = 4.0           # the plane is fitted on the DEM every this inside the plaza
FLAT_ZOOM_M = 4.0           # the DEM pixel it is fitted on (busyard's yards')
FLAT_HILL_M = 4.0           # a plaza whose ground departs more than this from its plane (p95) is a hill: left alone
_FLAT = {}                  # plaza id -> its plan (or None: not levelled)


@lru_cache(maxsize=1)
def _flat_items():
    """[(bbox, outer ring lon/lat (k, 2), id)] of paving.json's areas (plazas, pedestrian areas) inside the area."""
    out = []
    for _mat, rings, fid in (a[:3] for a in _json("paving.json").get("areas", [])):
        o = np.asarray(rings[0], np.float64)
        if len(o) >= 4 and in_corridor(o[:, 1], o[:, 0]).any():
            out.append(((float(o[:, 0].min()), float(o[:, 1].min()), float(o[:, 0].max()), float(o[:, 1].max())),
                        o, str(fid)))
    return out


def _flat_plan(dem, ring):
    """(lat0, lon0, kx, ring xy, plane (mx, my, z0, gx, gy)) of a plaza's ring lon/lat: a plane fitted on the DEM
    inside it (outliers out once, its slope clamped to FLAT_SLOPE), or None (too small, a hill)."""
    import dem as demmod
    import polygon
    lat0, lon0 = float(ring[:, 1].mean()), float(ring[:, 0].mean())
    kx = dmath.cos(math.radians(lat0)) * 111320.0
    xy = np.c_[(ring[:, 0] - lon0) * kx, (ring[:, 1] - lat0) * 111320.0]
    lo_, hi_ = xy.min(0), xy.max(0)
    step = FLAT_STEP_M
    while (hi_[0] - lo_[0]) * (hi_[1] - lo_[1]) / (step * step) > 3000:
        step *= 1.5
    gx, gy = np.meshgrid(np.arange(lo_[0], hi_[0], step), np.arange(lo_[1], hi_[1], step))
    pts = np.c_[gx.ravel(), gy.ravel()]
    pts = pts[polygon.contains_points(xy, pts)]
    if len(pts) < 6:
        return None
    z = np.asarray(dem.sample(lat0 + pts[:, 1] / 111320.0, lon0 + pts[:, 0] / kx,
                              demmod.zoom_for(lat0, FLAT_ZOOM_M)), np.float64).ravel()
    m = pts.mean(0)
    A = np.c_[pts - m, np.ones(len(pts))]
    coef = dnp.lstsq(A, z, rcond=None)[0]
    res = z - dnp.matmul(A, coef)
    keep = np.abs(res) <= max(2.0 * float(res.std()), 0.05)        # (a tree, a wall in the DEM: left out once)
    if keep.sum() >= 3:
        coef = dnp.lstsq(A[keep], z[keep], rcond=None)[0]
        res = z - dnp.matmul(A, coef)
    if float(np.percentile(np.abs(res), 95)) > FLAT_HILL_M:
        return None
    g = np.asarray(coef[:2], np.float64)
    s = float(dnp.hypot(*g))
    if s > FLAT_SLOPE:
        g *= FLAT_SLOPE / s
    z0 = float(np.mean(z[keep] - dnp.matmul(pts[keep] - m, g)))
    return lat0, lon0, kx, xy, (float(m[0]), float(m[1]), z0, float(g[0]), float(g[1]))


def level(dem, z, la, lo):
    """z (the ground's heights at la, lo: any shape, or a scalar) with the mapped plazas inside the area levelled: on
    their plane, ramped in from their edge at FLAT_RAMP. z itself when none is near (or off, or no dem)."""
    if not (santiago.ON and FLAT) or dem is None:
        return z
    la, lo = np.asarray(la, np.float64), np.asarray(lo, np.float64)
    if la.size == 0:
        return z
    items = _near(_flat_items(), float(lo.min()), float(la.min()), float(lo.max()), float(la.max()))
    if not items:
        return z
    import busyard
    import polygon
    shape = np.broadcast(la, lo).shape
    la1, lo1 = np.broadcast_to(la, shape).ravel(), np.broadcast_to(lo, shape).ravel()
    out = None
    for _bb, ring, fid in items:
        if fid not in _FLAT:
            _FLAT[fid] = _flat_plan(dem, ring)
        p = _FLAT[fid]
        if p is None:
            continue
        lat0, lon0, kx, xy, (mx, my, z0, gx, gy) = p
        x, y = (lo1 - lon0) * kx, (la1 - lat0) * 111320.0
        lo_, hi_ = xy.min(0), xy.max(0)
        idx = np.flatnonzero((x >= lo_[0]) & (x <= hi_[0]) & (y >= lo_[1]) & (y <= hi_[1]))
        if not len(idx):
            continue
        pts = np.c_[x[idx], y[idx]]
        ins = polygon.contains_points(xy, pts)
        if not ins.any():
            continue
        idx, pts = idx[ins], pts[ins]
        if out is None:
            out = np.array(np.broadcast_to(np.asarray(z, np.float64), shape), np.float64).ravel()
        dz = z0 + (pts[:, 0] - mx) * gx + (pts[:, 1] - my) * gy - out[idx]
        out[idx] += np.sign(dz) * np.minimum(np.abs(dz), busyard._ring_dist(xy, pts) * FLAT_RAMP)
    if out is None:
        return z
    res = out.reshape(shape)
    return float(res) if res.ndim == 0 else res


# --- paving: a mesh over the terrain with our materials (paving.json) ----------------------------------------------
LIFT_M = 0.04               # over the graded ground (upstream's squares' LIFT_M; the roads' detail lift is 0.05)
CELL_M = 8.0                # the grid (it follows the ground at its corners): whole squares as two triangles, the
                            # squares on the outline cut to it
CUT_M = 1.0                 # m past a carriageway's edge the paving stops: the asphalt's paint reaches 0.5 m past it
                            # (surface.ROAD_EDGE_M) and the gutter lies along it; the carriageway is the terrain's
                            # asphalt, not the road mesh (lines, gutters), so the mesh does not tell where it is
# where two materials overlap the first wins (a pedestrian street over a plaza's edge, a plaza over a footway in it)
PRIORITY = ("bne_urbiq_scl_paving_paseo", "bne_urbiq_scl_paving_adoquin", "bne_urbiq_scl_paving_maicillo")
PAVERS_MAT = "bne_urbiq_scl_paving_paseo"     # ground.json's pavers (the pedestrian streets' paint) are drawn as it too


@lru_cache(maxsize=1)
def _paving():
    """[(bbox, rings or [line] lon/lat, material, repeat (u, v) m, path width m or None)] of paving.json's areas and
    paths inside the corridor, with a tile material of packs/scl/sheets (others are left out), and ground.json's
    pavers as PAVERS_MAT areas (the mesh covers the paint, whose 1 m squares made the edges jagged)."""
    from urbiq import atlas

    def material(mat):
        mat = _aliases().get("materials", {}).get(mat, mat)
        try:
            return mat, atlas.tile(mat).m
        except KeyError:
            return None
    return _paving_of(material)


@lru_cache(maxsize=1)
def _paving_generic():
    """_paving() in stock materials (BNE_URBIQ_KIT=generic): paving.json's material through generic.yaml's materials
    (one it does not name is left out)."""
    table = _generic().get("materials", {})

    def material(mat):
        m = table.get(mat)
        return (str(m[0]), (float(m[1]), float(m[1]))) if m else None
    return _paving_of(material)


def generic_priority():
    """PRIORITY in generic.yaml's materials (the first of each kept)."""
    table, out = _generic().get("materials", {}), []
    for ours in ("bne_urbiq_scl_paving_baldosa", "bne_urbiq_scl_paving_paseo", "bne_urbiq_scl_paving_granite", "bne_urbiq_scl_paving_maicillo"):
        m = table.get(ours)
        if m and m[0] not in out:
            out.append(str(m[0]))
    return tuple(out)


def _paving_of(material):
    """_paving's list with material(paving.json material) -> (material, repeat (u, v) m), None: left out."""
    doc = _json("paving.json")
    out = []

    def add(mat, rings, w=None):
        got = material(mat)
        if got is None:
            return
        mat, rep = got
        rings = [np.asarray(r, np.float64) for r in rings]
        o = rings[0] if rings else np.zeros((0, 2))
        if len(o) < (2 if w else 4) or not in_corridor(o[:, 1], o[:, 0]).any():
            return
        m = (w or 0.0) / 111320.0 * 2
        out.append(((o[:, 0].min() - m, o[:, 1].min() - m, o[:, 0].max() + m, o[:, 1].max() + m), rings, mat, rep, w))
    for mat, rings, _fid in (a[:3] for a in doc.get("areas", [])):
        add(mat, rings)
    for mat, w, line, _fid in (p[:4] for p in doc.get("paths", [])):
        add(mat, [line], float(w))
    for item in _json("ground.json").get("pavers", ()):
        add(PAVERS_MAT, item)
    return out


def road_lines(frame, box, md):
    """[(xy (k, 2) in frame, half width m)] of the carriageways near box (x0, y0, x1, y1): the roads surface.paint_roads
    paints as asphalt (roads.road_specs widths, their ground parts), from md's (mapdata) road cells."""
    if md is None:
        return []
    import mapcells
    import surface
    x0, y0, x1, y1 = box
    p = 40.0
    la, lo, _ = frame.enu_to_geodetic(np.array([x0 - p, x1 + p, x0 - p, x1 + p]),
                                      np.array([y0 - p, y0 - p, y1 + p, y1 + p]), np.zeros(4))
    feats = []
    for key in mapcells.cells_for_bbox(float(la.min()), float(lo.min()), float(la.max()), float(lo.max())):
        f = md.cell(key, layers=("roads",), kind="demand").layers.get("roads")
        if f is not None and len(f):
            feats.append(f)
    return [(xyz[:, :2], float(sp.width) / 2) for _fid, sp, xyz, _lon in
            surface._roads_list_enu(frame, feats, None, None, bounds=box) if getattr(sp, "width", 0)]


def _tris(poly, cell):
    """(points (k, 2), tris (m, 3) ccw) of the shapely polygon on a cell grid: whole cells as two triangles, the cells
    on its outline cut to it exactly (constrained Delaunay)."""
    import shapely
    if poly.is_empty:
        return np.zeros((0, 2)), np.zeros((0, 3), np.int64)
    x0, y0, x1, y1 = poly.bounds
    gx, gy = np.meshgrid(np.arange(np.floor(x0 / cell), np.ceil(x1 / cell)) * cell,
                         np.arange(np.floor(y0 / cell), np.ceil(y1 / cell)) * cell)
    gx, gy = gx.ravel(), gy.ravel()
    boxes = shapely.box(gx, gy, gx + cell, gy + cell)
    shapely.prepare(poly)
    whole = shapely.contains_properly(poly, boxes)
    part = ~whole & shapely.intersects(poly, boxes)
    Ps, Ts, n = [], [], 0
    if whole.any():
        bx, by = gx[whole], gy[whole]
        q = np.stack([np.c_[bx, by], np.c_[bx + cell, by], np.c_[bx + cell, by + cell], np.c_[bx, by + cell]], 1)
        Ps.append(q.reshape(-1, 2))
        k = np.arange(len(bx))[:, None] * 4
        Ts.append(np.concatenate([k + [0, 1, 2], k + [0, 2, 3]]))
        n = 4 * len(bx)
    pieces = shapely.get_parts(shapely.intersection(boxes[part], poly))
    pieces = pieces[shapely.get_type_id(pieces) == 3]
    pieces = pieces[shapely.area(pieces) > 0.01]
    if len(pieces):
        tri = shapely.get_parts(shapely.constrained_delaunay_triangles(pieces))
        c = shapely.get_coordinates(shapely.get_exterior_ring(tri)).reshape(-1, 4, 2)[:, :3]
        u, v = c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]
        a = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        c = c[np.abs(a) > 1e-6]
        a = a[np.abs(a) > 1e-6]
        c[a < 0] = c[a < 0][:, ::-1]
        P, inv = np.unique(c.reshape(-1, 2).round(4), axis=0, return_inverse=True)
        Ps.append(P)
        Ts.append(inv.reshape(-1, 3) + n)
    if not Ps:
        return np.zeros((0, 2)), np.zeros((0, 3), np.int64)
    return np.concatenate(Ps), np.concatenate(Ts).astype(np.int64)


def with_paving(mesh, frame, box, elev, origin, quad=None, md=None):
    """The road tile's mesh (positions relative to origin, tris, uvs, materials, tri material index) with paving.json's
    areas and paths over box (x0, y0, x1, y1) of frame merged in: per material their union (paths buffered by half
    their width, round ends) cut exactly to the box, without the carriageways (md: the map, road_lines; + CUT_M) and
    the materials before it in PRIORITY, on a grid. quad: a geotile skin's (cut to it as its road mesh:
    blockworker._clip_mesh)."""
    if not santiago.ON:
        return mesh
    x0, y0, x1, y1 = (float(b) for b in tuple(box)[:4])
    la, lo, _ = frame.enu_to_geodetic(np.array([x0, x1, x0, x1]), np.array([y0, y0, y1, y1]), np.zeros(4))
    generic = _generic_on()     # (BNE_URBIQ_KIT=generic: stock materials)
    items = _near(_paving_generic() if generic else _paving(), float(lo.min()), float(la.min()), float(lo.max()),
                  float(la.max()))
    if not items:
        return mesh
    import shapely
    from urbiq import lint
    tile = shapely.box(x0, y0, x1, y1)
    reach = tile.buffer(2.0, join_style="mitre")
    by, reps = {}, {}
    for _, rings, mat, rep, w in items:
        xy = []
        for r in rings:
            e, n, _ = frame.geodetic_to_enu(r[:, 1], r[:, 0], np.zeros(len(r)))
            xy.append(np.c_[np.asarray(e), np.asarray(n)])
        if w:
            g = shapely.LineString(xy[0]).buffer(w / 2, quad_segs=4)
        else:
            g = shapely.make_valid(shapely.Polygon(xy[0], [h for h in xy[1:] if len(h) >= 4]))
        if g.intersects(reach):
            by.setdefault(mat, []).append(g.intersection(reach))
            reps[mat] = rep
    if not by:
        return mesh
    cut = lint.carriageways(road_lines(frame, (x0, y0, x1, y1), md), CUT_M)
    prio = generic_priority() if generic else PRIORITY
    order = sorted(by, key=lambda m: (prio.index(m) if m in prio else len(prio), m))
    Ps, Ts, UVs, Is, mats, n0 = [], [], [], [], [], 0
    for mat in order:
        g = shapely.union_all(by[mat]).intersection(tile).difference(cut)
        cut = cut.union(g)
        g = shapely.simplify(g, 0.05)
        P, T = _tris(g, CELL_M)
        if not len(T):
            continue
        mats.append(mat)
        Ps.append(P)
        Ts.append(T + n0)
        UVs.append(P / np.asarray(reps[mat], np.float64))
        Is.append(np.full(len(T), len(mats) - 1, np.int64))
        n0 += len(P)
    if not Ps:
        return mesh
    import plazas
    P = np.concatenate(Ps)
    lat, lon, _ = frame.enu_to_geodetic(P[:, 0], P[:, 1], np.zeros(len(P)))
    _, _, z = frame.geodetic_to_enu(lat, lon, np.asarray(elev(lat, lon), np.float64))
    pm = (np.c_[P, np.asarray(z) + LIFT_M] - np.asarray(origin, np.float64), np.concatenate(Ts),
          np.concatenate(UVs), mats, np.concatenate(Is))
    if quad is not None:
        import blockworker
        pm = blockworker._clip_mesh(pm, origin, quad)
    return plazas.merge(mesh, pm)


# --- comuna entry signs and rivers -------------------------------------------------------------------------------
def town_rows(rows, roads, frame):
    """townentry.town_signs' rows with those in the area moved off the carriageways (urbiq.entry_signs); the others, and
    all of them with BNE_URBIQ=off, are returned untouched (the same list). roads: (fid, spec, centreline, lon) near."""
    if not santiago.ON or not rows:
        return rows
    la, lo, _ = frame.enu_to_geodetic(np.array([r[1] for r in rows], np.float64),
                                      np.array([r[2] for r in rows], np.float64), np.zeros(len(rows)))
    ins = np.atleast_1d(area.in_area(la, lo))
    if not ins.any():
        return rows
    from urbiq import entry_signs
    lines = [(np.asarray(xy)[:, :2], float(sp.width) / 2) for _f, sp, xy, _l in roads
             if getattr(sp, "width", 0) and len(xy) >= 2]
    return [r for r, i in zip(rows, ins) if not i] + entry_signs.relocate([r for r, i in zip(rows, ins) if i], lines)


def river_msg(river, frame):
    """river.to_msg() plus a 1 when it runs through the area (sea.lua gives it the muddy look); else unchanged."""
    m = river.to_msg()
    if santiago.ON:
        n = np.array(river.nodes, np.float64)
        la, lo, _ = frame.enu_to_geodetic(n[:, 0], n[:, 1], np.zeros(len(n)))
        if np.any(area.in_area(la, lo)):
            m.append(1)
    return m
