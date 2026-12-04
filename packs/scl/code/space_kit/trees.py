"""Santiago's plane and jacaranda trees as game shapes: EZ-Tree skeletons (tools/ez_skeleton.mjs; MIT, Daniel
Greenheck) meshed here into bark tubes and alpha-tested leaf cards, three LODs and a trunk collision mesh.

Spec: packs/scl/space/tree_models.yaml. Skeletons: tools/tree_skeletons/<variant>.json (made by
tools/build_trees.py --skeletons, needs Node; everything else is Python only and deterministic).
"""
from __future__ import annotations

import copy
import json
import math
import uuid
from pathlib import Path

import numpy as np
import yaml

from urbiq import pack

from . import tree_tex
from .mesh import Mesh, _basis, _unit

ROOT = pack.ROOT
SPEC = pack.root() / "space" / "tree_models.yaml"
SKELETONS = ROOT / "tools" / "tree_skeletons"
P = "bne_urbiq_scl_tree_"
LOD_SIZES = (1000, 600, 200)             # stock trees' LOD detail sizes (tree_oak_large_a: a1000, a600, a200)
VFS = "/levels/beamng_earth/art/shapes/beamngEarth/scl_kit"
# per LOD, richest first: (deepest branch level, sides per level, thinnest branch kept m, ring spacing m)
WOOD = [
    [(3, (8, 6, 4, 3), .01, 0.), (2, (8, 6, 4, 3), .012, 0.), (2, (8, 5, 3, 3), .02, 0.), (2, (8, 5, 3, 3), .04, 0.),
     (1, (8, 5, 3, 3), .05, 0.)],
    [(2, (6, 4, 3, 3), .03, .8), (1, (6, 4, 3, 3), .03, .8), (1, (6, 4, 3, 3), .06, .8), (0, (6, 4, 3, 3), 0., .8)],
    [(1, (5, 3, 3, 3), -9, 2.5), (1, (5, 3, 3, 3), -6, 2.5), (1, (5, 3, 3, 3), -4, 3.), (0, (5, 3, 3, 3), 0., 1.5)],
]       # a negative thinnest keeps that many of the thickest limbs (far LOD: the few that carry the silhouette)


def _merge(a: dict, b: dict) -> dict:
    out = copy.deepcopy(a)
    for k, v in b.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def spec() -> dict:
    """{variant name: its settings merged over its species'}, with 'ez' the EZ-Tree options incl. the seed."""
    doc = yaml.safe_load(SPEC.read_text(encoding="utf-8"))
    out = {}
    for name, v in doc["variants"].items():
        s = _merge(doc["species"][v["species"]], {k: x for k, x in v.items() if k != "species"})
        s["species"], s["ez"]["seed"] = v["species"], v["seed"]
        out[name] = s
    return out


def pollard_skeleton(seed: int, head_m: float = 4.6) -> dict:
    """A pollarded street plane in metres, z up: a clear trunk cut at head_m, 7 heavy knobby limbs, thin upright
    shoots (with leaves) sprouting from the knobs."""
    rng = np.random.default_rng(seed)
    br, lv = [], []
    trunk = [(.25 * math.sin(z * .5), .2 * math.sin(z * .37 + 1), z, .46 - .06 * z / head_m)
             for z in np.linspace(0, head_m, 9)]
    br.append({"level": 0, "rings": trunk + [(trunk[-1][0], trunk[-1][1], head_m + .35, .5)]})
    top = np.array(trunk[-1][:3]) + [0, 0, .2]
    for i in range(7):
        az = 2 * math.pi * (i + rng.uniform(-.2, .2)) / 7
        el = math.radians(rng.uniform(40, 68))
        d = np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
        ln = rng.uniform(1.8, 2.8)
        rings = []
        for k, u in enumerate(np.linspace(0, 1, 5)):
            p = top + d * ln * u + [0, 0, -.25 * u * u] + rng.normal(0, .06, 3) * u
            rings.append((*p, .2 - .06 * u + (.07 if k == 4 else 0)))          # the knob at the cut end
        br.append({"level": 1, "rings": rings})
        tip = np.array(rings[-1][:3])
        for _ in range(int(rng.integers(3, 5))):
            el2 = math.radians(rng.uniform(62, 88))
            az2 = az + rng.normal(0, .9)
            d2 = np.array([math.cos(az2) * math.cos(el2), math.sin(az2) * math.cos(el2), math.sin(el2)])
            ln2 = rng.uniform(1.4, 2.8)
            o = tip + rng.normal(0, .12, 3) + d * -.2 * rng.uniform(0, 1)
            sh = [(*(o + d2 * ln2 * u + [0, 0, 0] + [0, 0, 0]), .07 * (1 - .6 * u)) for u in np.linspace(0, 1, 5)]
            br.append({"level": 2, "rings": sh})
            for u in np.linspace(.3, 1, 4):
                p = o + d2 * ln2 * u
                for _ in range(2):
                    a = _unit(d2 + rng.normal(0, .55, 3) + [math.cos(az2) * .3, math.sin(az2) * .3, 0])
                    b = _unit(np.cross(a, rng.normal(0, 1, 3)))
                    lv.append([*p, *a, *b, rng.uniform(.8, 1.1)])
    return {"branches": br, "leaves": lv}


def skeleton(name: str) -> dict:
    sp = yaml.safe_load(SPEC.read_text(encoding="utf-8"))["variants"][name]
    if sp.get("pollard"):
        return pollard_skeleton(sp["seed"])
    return json.loads((SKELETONS / f"{sp.get('skeleton', name)}.json").read_text(encoding="utf-8"))


# --- mesh helpers -------------------------------------------------------------------------------------------------

def _vert(m: Mesh, p, n, uv) -> int:
    m.p.append(np.asarray(p, np.float64))
    m.n.append(np.asarray(n, np.float64))
    m.uv.append((float(uv[0]), float(uv[1])))
    return len(m.p) - 1


def _tube(m: Mesh, mat: str, rings, sides: int, vtile: float = 1.6, utile: float = 1.) -> None:
    """A tube through rings [(x, y, z, r)], open ends; bark uv: u round, v along in vtile metres."""
    pts = np.array([r[:3] for r in rings])
    base, v, ids = None, 0., []
    for i, (x, y, z, r) in enumerate(rings):
        d = _unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        u, w = _basis(d)
        if i:
            v += float(np.linalg.norm(pts[i] - pts[i - 1])) / vtile
        row = []
        for j in range(sides + 1):
            a = 2 * math.pi * j / sides
            nrm = u * math.cos(a) + w * math.sin(a)
            row.append(_vert(m, pts[i] + nrm * r, nrm, (utile * j / sides, v)))
        ids.append(row)
    t = m.tri.setdefault(mat, [])
    for a, b in zip(ids, ids[1:]):
        for j in range(sides):
            t += [(a[j], b[j], a[j + 1]), (a[j + 1], b[j], b[j + 1])]


def _thin(rings, step: float):
    if step <= 0 or len(rings) < 3:
        return rings
    keep = [rings[0]]
    for i in range(1, len(rings) - 1):
        if float(np.linalg.norm(np.array(rings[i][:3]) - np.array(keep[-1][:3]))) >= step:
            keep.append(rings[i])
    keep.append(rings[-1])
    return keep


def _wood(branches, cfg, mat: str) -> Mesh:
    maxlevel, sides, minr, step = cfg
    m = Mesh()
    keep = None
    if minr < 0:
        limbs = sorted(range(1, len(branches)), key=lambda i: -max(r[3] for r in branches[i]["rings"]))
        keep = {i for i in limbs if branches[i]["level"] <= maxlevel}
        keep = set(sorted(keep, key=lambda i: -max(r[3] for r in branches[i]["rings"]))[:int(-minr)]) | {0}
    for i, b in enumerate(branches):
        if b["level"] > maxlevel or (keep is not None and i not in keep) or (
                keep is None and max(r[3] for r in b["rings"]) < minr):
            continue
        rings = [r for r in _thin(b["rings"], step) if r[3] > 0.004] or []
        if len(rings) >= 2:
            _tube(m, mat, rings, sides[min(b["level"], 3)])
    return m


# --- leaf cards ---------------------------------------------------------------------------------------------------

def _reduce(leaves: np.ndarray, m: int) -> np.ndarray:
    """leaves (n, 10) merged by voxel into about m cards: mean position and axes, size grown to keep the cover."""
    n = len(leaves)
    if n <= m:
        return leaves
    lo, hi = 0.1, 12.
    for _ in range(24):
        c = (lo + hi) / 2
        key = np.floor(leaves[:, :3] / c).astype(np.int64)
        _, inv = np.unique(key, axis=0, return_inverse=True)
        if inv.max() + 1 > m:
            lo = c
        else:
            hi = c
    key = np.floor(leaves[:, :3] / hi).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    k = inv.max() + 1
    out = np.zeros((k, 10))
    cnt = np.bincount(inv, minlength=k)[:, None]
    for c in range(9):
        out[:, c] = np.bincount(inv, weights=leaves[:, c], minlength=k)
    out[:, :9] /= cnt
    out[:, 9] = np.bincount(inv, weights=leaves[:, 9], minlength=k) / cnt[:, 0] * math.sqrt(n / k) * .85
    a = out[:, 3:6]
    out[:, 3:6] = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)
    b = out[:, 6:9] - out[:, 3:6] * (out[:, 6:9] * out[:, 3:6]).sum(1, keepdims=True)
    out[:, 6:9] = b / np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
    return out


def _cards(m: Mesh, mat: str, leaves: np.ndarray, card: float, centre, radii, rng) -> None:
    """One quad per leaf at its position, growing along its axis; crown-radial normals (smooth foliage shading);
    uv: one of the atlas's four tiles."""
    t = m.tri.setdefault(mat, [])
    for o, a, b, size in zip(leaves[:, :3], leaves[:, 3:6], leaves[:, 6:9], leaves[:, 9]):
        h = size * card / 2
        c = o + a * h
        nrm = _unit(_unit((c - centre) / radii) * .8 + np.array([0., 0., .45]))
        col, row, flip = int(rng.integers(2)), int(rng.integers(2)), bool(rng.integers(2))
        corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ids = []
        for sx, sy in corners:
            s, tt = (sx + 1) / 2, (sy + 1) / 2
            s = 1 - s if flip else s
            ids.append(_vert(m, c + b * sx * h + a * sy * h, nrm,
                             ((col + .01 + .98 * s) / 2, 1 - (row + 1 - .01 - .98 * tt) / 2)))
        if float(np.dot(np.cross(b, a), nrm)) > 0:
            t += [(ids[0], ids[2], ids[1]), (ids[0], ids[3], ids[2])]
        else:
            t += [(ids[0], ids[1], ids[2]), (ids[0], ids[2], ids[3])]


# --- a variant ----------------------------------------------------------------------------------------------------

def _prepare(sk: dict, s: dict, scale: float):
    """Branches and leaves scaled to metres, leaned and thinned for lopsidedness."""
    height = s["height"]
    lean = math.tan(math.radians(s.get("lean", 0.)))

    def bend(p):
        p = np.array(p, np.float64) * scale
        p[0] += lean * p[2] * p[2] / height
        return p
    spread, limb = s.get("spread", 1.), s.get("limb", 1.)

    def wide(p):
        p = bend(p)
        p[:2] *= spread
        zc = s.get("fork", 0.) * height * .9
        if p[2] > zc:                                   # crown flattened over the clear trunk: broad, not a ball
            p[2] = zc + (p[2] - zc) * s.get("squash", 1.)
        return p
    branches = [{"level": b["level"], "rings": [(*wide(r[:3]), r[3] * scale * s["girth"] * (
        1 if b["level"] == 0 else limb if b["level"] == 1 else (1 + limb) / 2)) for r in b["rings"]]}
                for b in sk["branches"]]
    lv = np.array(sk["leaves"], np.float64).reshape(-1, 10)
    lv[:, :3] = [wide(p) for p in lv[:, :3]]
    lv[:, 9] *= scale
    if s.get("fork"):                                   # a long clear trunk: no limb forks below fork x height
        pts = np.array([r[:3] for b in branches for r in b["rings"]])
        owner = np.array([i for i, b in enumerate(branches) for _ in b["rings"]])
        dead = set()
        for i, b in enumerate(branches):                # parents first: EZ-Tree emits a limb before its children
            if b["level"] == 0:
                continue
            q = np.array(b["rings"][0][:3])
            ok = (owner != i) & np.array([branches[o]["level"] < b["level"] for o in owner])
            par = owner[ok][np.argmin(np.linalg.norm(pts[ok] - q, axis=1))]
            if par in dead or (b["level"] == 1 and q[2] < s["fork"] * height):
                dead.add(i)
        d2 = np.linalg.norm(lv[:, None, :3] - pts[None], axis=2)
        near = owner[np.argmin(d2, axis=1)]
        if any(branches[i]["level"] == 1 for i in range(len(branches)) if i not in dead):   # never cull every limb
            lv = lv[~np.isin(near, list(dead))]
        else:
            dead = set()
        branches = [b for i, b in enumerate(branches) if i not in dead]
    rng = np.random.default_rng(s["seed"])
    lv = lv[lv[:, 2] + np.minimum(lv[:, 5], 0) * lv[:, 9] * s["card"] > s["clear_m"]]     # limbed up: no cards low
    if s.get("irregular"):                               # a crown whose outline wanders: bays and bulges round it
        ph = rng.uniform(0, 6.28, 3)
        th = np.arctan2(lv[:, 1], lv[:, 0])
        rh = np.hypot(lv[:, 0], lv[:, 1])
        f = .5 + .5 * (.5 * np.sin(2 * th + ph[0]) + .3 * np.sin(3 * th + ph[1]) + .2 * np.sin(5 * th + ph[2]
                       + lv[:, 2] * .3))
        lv = lv[rh < np.percentile(rh, 96) * (1 - s["irregular"] * f)]
    if s.get("lopsided"):
        x = lv[:, 0] - lv[:, 0].mean()
        drop = rng.random(len(lv)) < s["lopsided"] * np.clip(x / max(np.abs(x).max() * .5, 1e-6), 0, 1.6)
        lv = lv[~drop]
    return branches, lv


def build_variant(name: str, s: dict, sk: dict):
    """(lods [(size, Mesh)] near first, collision Mesh, material names used)."""
    species = s["species"]
    bark = P + s["bark"]
    leaf = P + (s["leaf_green"] if s.get("green") else s["leaf"])
    scale = s["height"] / max(max(r[2] for b in sk["branches"] for r in b["rings"]), 1e-6)
    for _ in range(3):                                   # cards reach above the skeleton: rescale to the height
        branches, lv = _prepare(sk, s, scale)
        top = float((lv[:, 2] + (np.maximum(lv[:, 5], 0) + np.abs(lv[:, 8]) / 2) * lv[:, 9] * s["card"]).max())
        scale *= s["height"] / top
    branches, lv = _prepare(sk, s, scale)
    centre = lv[:, :3].mean(0)
    radii = np.maximum(lv[:, :3].std(0) * 2, 1e-3)
    lods = []
    for i, cap in enumerate(s["lods"]):
        for cfg in WOOD[i]:
            wood = _wood(branches, cfg, bark)
            if wood.triangles <= .42 * cap:
                break
        cards = Mesh()
        _cards(cards, leaf, _reduce(lv, max((cap - wood.triangles) // 2, 16)), s["card"], centre, radii,
               np.random.default_rng(s["seed"] + i))
        for k, v in cards.tri.items():
            wood.tri.setdefault(k, []).extend((a + len(wood.p), b + len(wood.p), c + len(wood.p)) for a, b, c in v)
        wood.p += cards.p
        wood.n += cards.n
        wood.uv += cards.uv
        lods.append((LOD_SIZES[i], wood))
    trunk = [r for r in branches[0]["rings"] if r[2] <= 4.5]
    col = Mesh()
    _tube(col, bark, trunk if len(trunk) >= 2 else branches[0]["rings"][:2], 8)
    return lods, col, {bark, leaf}


def materials(names) -> dict:
    """BeamNG v1.5 materials of the tree textures named in `names` (bark opaque, leaves alpha-tested)."""
    out = {}
    for tex in names:
        leafy = tree_tex.TEXTURES[tex][1]
        stage = {"baseColorMap": f"{VFS}/{tex}.color.png", "baseColorFactor": [1, 1, 1, 1],
                 "roughnessFactor": .9 if leafy else .95, "metallicFactor": 0}
        m = {"name": P + tex, "mapTo": P + tex, "class": "Material", "version": 1.5,
             "persistentId": str(uuid.uuid5(uuid.NAMESPACE_URL, "beamng-earth:" + P + tex)), "Stages": [stage],
             "translucent": False, "doubleSided": leafy}
        if leafy:
            stage["opacityMap"] = f"{VFS}/{tex}.data.png"
            m.update({"alphaTest": True, "alphaRef": 110, "translucentZWrite": True})
        out[P + tex] = m
    return out


def build(out: Path) -> dict:
    """Write every variant's DAE and the textures into out; returns {materials: {...}, groups: {group: [(name,
    height)]}} for main.materials.json and the catalog."""
    from .dae import write_dae
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    used, groups, report = set(), {}, {}
    for name, s in spec().items():
        lods, col, mats = build_variant(name, s, skeleton(name))
        write_dae(out / f"{name}.dae", f"{name}_a", lods, col, billboard=True)
        used |= {m[len(P):] for m in mats}
        groups.setdefault(f"scl_{s['species']}", []).append((name, s["height"]))
        report[name] = [m.triangles for _, m in lods]
    for tex in sorted(used):
        tree_tex.write(out, tex)
    return {"materials": materials(sorted(used)), "groups": groups, "triangles": report}


def write_obj(path: Path, m: Mesh) -> None:
    """One mesh as OBJ with uv (for Blender renders: tools/render/trees.py gives the materials their textures)."""
    lines = [f"v {q[0]:.4f} {q[1]:.4f} {q[2]:.4f}" for q in m.p] + [f"vt {u:.4f} {v:.4f}" for u, v in m.uv]
    lines += [f"vn {q[0]:.3f} {q[1]:.3f} {q[2]:.3f}" for q in m.n]
    for k, tris in m.tri.items():
        lines.append(f"usemtl {k}")
        lines += ["f " + " ".join(f"{i + 1}/{i + 1}/{i + 1}" for i in t) for t in tris]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
