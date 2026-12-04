"""Santiago's road bridges (installed as server/sclbridges.py; settings: packs/scl/bridges.yaml).

Inside the area the parapets upstream draws on an ordinary road deck (roadmesh.parapet_runs: New Jersey barriers) give
way to a Mapocho railing: a low concrete plinth, see-through iron bars (a bne_urbiq_scl_rejas band) and square pillars. The
drivable deck, its slab, girders and piers stay upstream's. Two calls round roadmesh.deck (blockworker, earthd):

    keep, ours = sclbridges.split(frame, parapets, chunks, md)      # deck(..., parapets=keep)
    dmesh = sclbridges.dress(dmesh, ours, origin)

Outside the area (or BNE_URBIQ=off) split returns the very list it got and dress the very mesh: upstream's output is
unchanged. Ways in skip_ways (landmark bridges) and decks of keep_classes keep upstream's parapets."""
from functools import lru_cache

import numpy as np
import yaml

import dnp
import santiago
from urbiq import atlas

DECK_SIDE = "bne_bridge_concrete"   # (roadmesh.DECK_SIDE: the plinth and pillars in the deck's own concrete)
UV_M = 0.25                         # (roadmesh.UV_M: the concrete's repeat)
REACH_M = 60.0                      # m round the parapets the map cells are read for their ways' tags


@lru_cache(maxsize=1)
def config() -> dict:
    c = yaml.safe_load((atlas.ASSETS / "bridges.yaml").read_text(encoding="utf-8"))
    c["skip_ways"] = {int(w) for w in c.get("skip_ways") or ()}
    c["keep_classes"] = set(c.get("keep_classes") or ())
    return c


def _in_area(lat, lon):
    import sclspace         # (the area test the paving and kit use)
    return sclspace.in_corridor(lat, lon)


def _way(src):
    """OSM way id of an Overture src_record ("w123@5"), else None."""
    s = str(src)
    return int(s[1:].split("@")[0]) if s.startswith("w") and s[1:].split("@")[0].isdigit() else None


def _ways(frame, md, fids, xy):
    """{fid: (class, OSM way id)} of the deck features fids, from the map's road cells round the points xy (k, 2)."""
    if md is None or not fids:
        return {}
    import mapcells
    la, lo, _ = frame.enu_to_geodetic(np.r_[xy[:, 0].min() - REACH_M, xy[:, 0].max() + REACH_M],
                                      np.r_[xy[:, 1].min() - REACH_M, xy[:, 1].max() + REACH_M], np.zeros(2))
    out = {}
    try:
        for key in mapcells.cells_for_bbox(float(min(la)), float(min(lo)), float(max(la)), float(max(lo))):
            f = md.cell(key, layers=("roads",), kind="demand").layers.get("roads")
            if f is None:
                continue
            for fid in fids:
                k = f.index(fid)
                if k < 0 and "~" in fid:            # (a lane section's id: its way's)
                    k = f.index(fid.split("~")[0])
                if k >= 0 and fid not in out:
                    out[fid] = (str(f.attrs["class"][k]) if "class" in f.attrs else "",
                                _way(f.attrs["src_record"][k]) if "src_record" in f.attrs else None)
    except Exception:       # (a cell not at hand: no tags, the railing stays; skip lists then miss: logged by none)
        pass
    return out


def split(frame, parapets, chunks, md=None, in_area=None, ways=None):
    """(the parapets upstream keeps drawing, the runs we draw instead). in_area(lat, lon) and ways(frame, md, fids, xy)
    stand in for the area test and the map's tags in tests."""
    if not santiago.ON or not parapets:
        return parapets, []
    in_area = in_area or _in_area
    mid = np.array([np.asarray(p["edge"], np.float64)[len(p["edge"]) // 2] for p in parapets])
    la, lo, _ = frame.enu_to_geodetic(mid[:, 0], mid[:, 1], np.zeros(len(mid)))
    inside = np.asarray(in_area(np.asarray(la), np.asarray(lo)), bool)
    if not inside.any():
        return parapets, []
    decks = [(c["fid"], np.asarray(c["n"], np.float64)[:, :2]) for c in chunks
             if c.get("deck") and not c.get("tunnel") and c.get("fid") is not None and len(c.get("n") or ()) >= 2]
    if not decks:
        return parapets, []
    owner = {}
    for i in np.flatnonzero(inside):
        q = np.asarray(parapets[i]["mid"], np.float64)[:, :2]
        d = [float(np.min(dnp.hypot(*(q[:, None, :] - line[None, :, :]).transpose(2, 0, 1)))) for _, line in decks]
        owner[i] = decks[int(np.argmin(d))][0]
    tags = (ways or _ways)(frame, md, sorted(set(owner.values())), mid[inside])
    c = config()
    keep, ours = [], []
    for i, p in enumerate(parapets):
        cls, way = tags.get(owner.get(i), ("", None))
        if i in owner and way not in c["skip_ways"] and cls not in c["keep_classes"]:
            ours.append(p)
        else:
            keep.append(p)
    return (parapets, []) if not ours else (keep, ours)


def _box(P, T, UV, edge, inward, z, x0, x1, z0, z1):
    """A closed box swept along edge (k, 2): x0..x1 m in toward `inward`, z0..z1 m over z (k,); every face looks out."""
    k = len(edge)
    sec = ((x0, z0), (x0, z1), (x1, z1), (x1, z0))
    R = np.stack([np.c_[edge + inward * x, z + h] for x, h in sec], 1)         # (k, 4, 3)
    s = np.r_[0.0, np.cumsum(dnp.hypot(*np.diff(edge, axis=0).T))]
    cen = R.mean(1)
    i = np.arange(k - 1)
    for e in range(4):
        f = (e + 1) % 4
        nv = sum(len(a) for a in P)
        P.append(np.concatenate([R[:, e], R[:, f]]))
        across = dnp.hypot(sec[f][0] - sec[e][0], sec[f][1] - sec[e][1])
        UV.append(np.c_[np.r_[s, s] * UV_M, np.r_[np.zeros(k), np.full(k, across)] * UV_M])
        tri = np.concatenate([np.stack([i, k + i, k + i + 1], 1), np.stack([i, k + i + 1, i + 1], 1)])
        out = np.tile((R[:-1, e] + R[1:, e] + R[:-1, f] + R[1:, f]) / 4 - (cen[:-1] + cen[1:]) / 2, (2, 1))
        T.append(_facing(P[-1], tri, out) + nv)
    for st, away in ((0, edge[0] - edge[1]), (k - 1, edge[-1] - edge[-2])):
        nv = sum(len(a) for a in P)
        P.append(R[st])
        UV.append(np.array(sec, np.float64) * UV_M)
        tri = np.array([[0, 1, 2], [0, 2, 3]])
        T.append(_facing(R[st], tri, np.tile(np.r_[away, 0.0], (2, 1))) + nv)


def _facing(P, tri, out):
    nrm = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    tri = tri.copy()
    flip = (nrm * out).sum(1) < 0
    tri[flip] = tri[flip][:, ::-1]
    return tri


def railing(runs, origin):
    """The railing of the runs (parapet_runs dicts: edge, out, z) as (P, T, UV, M) with M 0 = concrete, 1 = bars;
    positions relative to origin. Pure."""
    c = config()
    band = atlas.band(c["band"])
    vb, vt = band.v
    u_per_m = 1.0 / (band.w_m * c["band_scale"])
    z0r, z1r = c["rail_bottom_m"], c["rail_bottom_m"] + band.h_m * c["band_scale"]
    pw, ph, pm = c["plinth_w_m"], c["plinth_h_m"], c["pillar_m"]
    o = np.asarray(origin, np.float64)
    conc = ([], [], [])
    bars = ([], [], [])
    for r in runs:
        edge = np.asarray(r["edge"], np.float64)[:, :2]
        inward = -np.asarray(r["out"], np.float64)[:, :2]
        inward = inward / np.maximum(dnp.hypot(inward[:, 0], inward[:, 1]), 1e-9)[:, None]
        z = np.asarray(r["z"], np.float64)
        if len(edge) < 2:
            continue
        _box(*conc, edge - o[:2], inward, z - o[2], 0.0, pw, 0.0, ph)
        # the bars: one quad strip over the plinth's middle, both faces (alpha-tested, one-sided material)
        mid = edge - o[:2] + inward * (pw / 2)
        s = np.r_[0.0, np.cumsum(dnp.hypot(*np.diff(edge, axis=0).T))]
        k = len(edge)
        A, B = np.c_[mid, z - o[2] + z0r], np.c_[mid, z - o[2] + z1r]
        i = np.arange(k - 1)
        for flip in (False, True):
            nv = sum(len(a) for a in bars[0])
            bars[0].append(np.concatenate([A, B]))
            bars[2].append(np.c_[np.r_[s, s] * u_per_m, np.r_[np.full(k, vb), np.full(k, vt)]])
            tri = np.concatenate([np.stack([i, i + 1, k + i + 1], 1), np.stack([i, k + i + 1, k + i], 1)])
            bars[1].append((tri[:, ::-1] if flip else tri) + nv)
        # pillars at both ends and every pillar_every_m between
        n = max(1, int(round(s[-1] / c["pillar_every_m"])))
        for at in np.linspace(0.0, s[-1], n + 1):
            j = min(int(np.searchsorted(s, at, side="right")) - 1, k - 2)
            t = (edge[j + 1] - edge[j]) / max(float(dnp.hypot(*(edge[j + 1] - edge[j]))), 1e-9)
            a0, a1 = max(at - pm / 2, 0.0), min(at + pm / 2, s[-1])
            if a0 == 0.0:
                a1 = min(pm, s[-1])
            if a1 == s[-1]:
                a0 = max(s[-1] - pm, 0.0)
            f = (at - s[j]) / max(s[j + 1] - s[j], 1e-9)
            p = edge[j] + (edge[j + 1] - edge[j]) * f
            zz = z[j] + (z[j + 1] - z[j]) * f
            seg = np.stack([p + t * (a0 - at), p + t * (a1 - at)]) - o[:2]
            _box(*conc, seg, np.tile(inward[j], (2, 1)), np.full(2, zz - o[2]), -0.05, pm - 0.05, 0.0,
                 c["pillar_h_m"])
    out = []
    for m, (P, T, UV) in enumerate((conc, bars)):
        if P:
            out.append((np.concatenate(P), np.concatenate(T), np.concatenate(UV), m))
    return out


def dress(dmesh, ours, origin):
    """roadmesh.deck's mesh (positions, tris, uvs, materials, tri material) with the railing of `ours` added."""
    if not ours:
        return dmesh
    parts = railing(ours, origin)
    if not parts:
        return dmesh
    if dmesh is None:
        P, T, UV, mats, M = np.zeros((0, 3)), np.zeros((0, 3), np.int64), np.zeros((0, 2)), [], np.zeros(0, np.int64)
    else:
        P, T, UV, mats, M = dmesh[:5]
    mats = list(mats)
    names = (DECK_SIDE, atlas.band(config()["band"]).material)
    for name in names:
        if name not in mats:
            mats.append(name)
    Ps, Ts, UVs, Ms, nv = [np.asarray(P)], [np.asarray(T)], [np.asarray(UV)], [np.asarray(M)], len(P)
    for p, t, uv, m in parts:
        Ps.append(p), Ts.append(t + nv), UVs.append(uv), Ms.append(np.full(len(t), mats.index(names[m])))
        nv += len(p)
    return (np.concatenate(Ps), np.concatenate(Ts).astype(np.int64), np.concatenate(UVs), mats,
            np.concatenate(Ms).astype(np.int64))
