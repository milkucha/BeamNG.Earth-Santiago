"""Sinks that collect what the mesher draws (urbiq.model.Sink), and writers to view it in Blender.

RecordingSink keeps everything (tests, previews); CountingSink only counts triangles (budgets). write_obj writes
Wavefront OBJ + MTL with the per-building tint as vertex colours ("v x y z r g b", read by Blender's OBJ importer);
write_glb writes binary glTF 2.0 (COLOR_0 holds the tint; glTF multiplies it into the base colour texture)."""
import json
import math
import os
import struct
from pathlib import Path

import numpy as np

from urbiq.mesh import geom


class RecordingSink:
    """Flat lists of numbers, one material per triangle (material names in first-use order)."""

    def __init__(self):
        self.P: list[float] = []        # x y z x y z ...
        self.UV: list[float] = []
        self.C: list[float] = []        # r g b per vertex (the Look's tint)
        self.T: list[int] = []          # i j k per triangle
        self.M: list[int] = []          # material index per triangle
        self.materials: list[str] = []
        self._mi: dict[str, int] = {}
        self.n = 0

    def _mat(self, mat) -> int:
        name = mat[0]
        i = self._mi.get(name)
        if i is None:
            i = self._mi[name] = len(self.materials)
            self.materials.append(name)
        return i

    def quad(self, a, b, c, d, uva, uvb, uvc, uvd, mat):
        i = self.n
        self.P += (a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2], d[0], d[1], d[2])
        self.UV += (uva[0], uva[1], uvb[0], uvb[1], uvc[0], uvc[1], uvd[0], uvd[1])
        self.C += tuple(mat[1]) * 4
        self.T += (i, i + 1, i + 2, i, i + 2, i + 3)
        k = self._mat(mat)
        self.M += (k, k)
        self.n += 4

    def tri(self, a, b, c, uva, uvb, uvc, mat):
        i = self.n
        self.P += (a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2])
        self.UV += (uva[0], uva[1], uvb[0], uvb[1], uvc[0], uvc[1])
        self.C += tuple(mat[1]) * 3
        self.T += (i, i + 1, i + 2)
        self.M.append(self._mat(mat))
        self.n += 3

    def poly(self, pts3, uv, mat):
        """Facing up when counter-clockwise seen from above, down when clockwise (as upstream's Mesh.poly)."""
        xy = [(float(p[0]), float(p[1])) for p in pts3]
        if geom.area(xy) < 0:
            k = len(xy)
            tris = [(k - 1 - c, k - 1 - b, k - 1 - a) for a, b, c in geom.triangulate(xy[::-1])]
        else:
            tris = geom.triangulate(xy)
        i = self.n
        for p in pts3:
            self.P += (float(p[0]), float(p[1]), float(p[2]))
        for t in uv:
            self.UV += (float(t[0]), float(t[1]))
        self.C += tuple(mat[1]) * len(pts3)
        k = self._mat(mat)
        for a, b, c in tris:
            self.T += (i + a, i + b, i + c)
            self.M.append(k)
        self.n += len(pts3)

    @property
    def tri_count(self) -> int:
        return len(self.M)

    def arrays(self):
        """(P (n, 3), UV (n, 2), C (n, 3), T (t, 3), M (t,), materials)."""
        return (np.array(self.P, np.float64).reshape(-1, 3), np.array(self.UV, np.float64).reshape(-1, 2),
                np.array(self.C, np.float64).reshape(-1, 3), np.array(self.T, np.int64).reshape(-1, 3),
                np.array(self.M, np.int64), tuple(self.materials))

    def tris_by_material(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for k in self.M:
            out[self.materials[k]] = out.get(self.materials[k], 0) + 1
        return out


class CountingSink:
    """Counts triangles (and per material) without keeping geometry."""

    def __init__(self):
        self.tri_count = 0
        self.by_material: dict[str, int] = {}

    def _add(self, mat, k):
        self.tri_count += k
        self.by_material[mat[0]] = self.by_material.get(mat[0], 0) + k

    def quad(self, a, b, c, d, uva, uvb, uvc, uvd, mat):
        self._add(mat, 2)

    def tri(self, a, b, c, uva, uvb, uvc, mat):
        self._add(mat, 1)

    def poly(self, pts3, uv, mat):
        xy = [(float(p[0]), float(p[1])) for p in pts3]
        self._add(mat, len(geom.triangulate(xy if geom.area(xy) >= 0 else xy[::-1])))


def _rel(target: Path, start: Path) -> str:
    try:
        return os.path.relpath(target, start).replace("\\", "/")
    except ValueError:              # (another drive)
        return str(target).replace("\\", "/")


def write_obj(sink: RecordingSink, path, texture_dir="out/textures") -> Path:
    """OBJ + MTL next to it: one material per name, map_Kd -> <texture_dir>/<material>.color.png (relative), the
    tint as vertex colours. Coordinates as drawn (z up: import with up axis Z, forward Y)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    mtl = path.with_suffix(".mtl")
    P, UV, C, T, M, mats = sink.arrays()
    lines = [f"# urbiq.mesh: {len(T)} triangles, z up\n", f"mtllib {mtl.name}\n"]
    lines += [f"v {p[0]:.4f} {p[1]:.4f} {p[2]:.4f} {c[0]:.4f} {c[1]:.4f} {c[2]:.4f}\n" for p, c in zip(P, C)]
    lines += [f"vt {t[0]:.5f} {t[1]:.5f}\n" for t in UV]
    order = np.argsort(M, kind="stable")
    cur = -1
    for ti in order:
        if M[ti] != cur:
            cur = M[ti]
            lines.append(f"usemtl {mats[cur]}\n")
        a, b, c = T[ti] + 1
        lines.append(f"f {a}/{a} {b}/{b} {c}/{c}\n")
    path.write_text("".join(lines), encoding="utf-8")
    tex = Path(texture_dir)
    m = []
    for name in mats:
        m += [f"newmtl {name}\n", "Kd 1 1 1\n", "Ka 0 0 0\n", "Ks 0 0 0\n", "d 1\n", "illum 1\n",
              f"map_Kd {_rel(tex / f'{name}.color.png', path.parent)}\n\n"]
    mtl.write_text("".join(m), encoding="utf-8")
    return path


def write_glb(sink: RecordingSink, path, texture_dir="out/textures") -> Path:
    """Binary glTF: one primitive per material, POSITION (y up: x, z, -y), TEXCOORD_0 (v flipped), COLOR_0 (tint);
    images by relative URI to <texture_dir>/<material>.color.png."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    P, UV, C, T, M, mats = sink.arrays()
    blob = bytearray()
    views, accessors, prims = [], [], []

    def add(arr: np.ndarray, target, comp, typ, minmax=False):
        while len(blob) % 4:
            blob.append(0)
        off = len(blob)
        blob.extend(arr.tobytes())
        views.append({"buffer": 0, "byteOffset": off, "byteLength": arr.nbytes, **({"target": target} if target else {})})
        acc = {"bufferView": len(views) - 1, "componentType": comp, "count": int(arr.shape[0]), "type": typ}
        if minmax:
            acc["min"] = [float(x) for x in arr.min(0)]
            acc["max"] = [float(x) for x in arr.max(0)]
        accessors.append(acc)
        return len(accessors) - 1

    for mi, name in enumerate(mats):
        tris = T[M == mi]
        if not len(tris):
            continue
        used, inv = np.unique(tris.reshape(-1), return_inverse=True)
        pos = P[used]
        pos = np.stack([pos[:, 0], pos[:, 2], -pos[:, 1]], 1).astype(np.float32)
        uv = UV[used].astype(np.float32).copy()
        uv[:, 1] = 1.0 - uv[:, 1]
        col = C[used].astype(np.float32)
        idx = inv.astype(np.uint32)
        prims.append({"attributes": {"POSITION": add(pos, 34962, 5126, "VEC3", True),
                                     "TEXCOORD_0": add(uv, 34962, 5126, "VEC2"),
                                     "COLOR_0": add(col, 34962, 5126, "VEC3")},
                      "indices": add(idx, 34963, 5125, "SCALAR"), "material": mi})
    tex = Path(texture_dir)
    doc = {"asset": {"version": "2.0", "generator": "urbiq.mesh"}, "scene": 0, "scenes": [{"nodes": [0]}],
           "nodes": [{"mesh": 0, "name": path.stem}], "meshes": [{"primitives": prims}],
           "materials": [{"name": n, "pbrMetallicRoughness": {"baseColorTexture": {"index": i}, "metallicFactor": 0.0,
                                                               "roughnessFactor": 0.9}} for i, n in enumerate(mats)],
           "textures": [{"source": i, "sampler": 0} for i in range(len(mats))],
           "samplers": [{"wrapS": 10497, "wrapT": 10497}],
           "images": [{"uri": _rel(tex / f"{n}.color.png", path.parent)} for n in mats],
           "buffers": [{"byteLength": 0}], "bufferViews": views, "accessors": accessors}
    while len(blob) % 4:
        blob.append(0)
    doc["buffers"][0]["byteLength"] = len(blob)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob))
    out += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob)
    path.write_bytes(out)
    return path


def signed_volume(sink: RecordingSink, origin=(0.0, 0.0, 0.0)) -> float:
    """Sum of the triangles' tetrahedra to origin: the enclosed volume when closed and outward wound (with origin on
    the plane of a missing bottom face, that face counts zero)."""
    P = sink.P
    ox, oy, oz = origin
    v = 0.0
    T = sink.T
    for k in range(0, len(T), 3):
        a, b, c = T[k] * 3, T[k + 1] * 3, T[k + 2] * 3
        ax, ay, az = P[a] - ox, P[a + 1] - oy, P[a + 2] - oz
        bx, by, bz = P[b] - ox, P[b + 1] - oy, P[b + 2] - oz
        cx, cy, cz = P[c] - ox, P[c + 1] - oy, P[c + 2] - oz
        v += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
    return v / 6.0


def tri_area(sink: RecordingSink, k: int) -> float:
    P, T = sink.P, sink.T
    a, b, c = T[3 * k] * 3, T[3 * k + 1] * 3, T[3 * k + 2] * 3
    ux, uy, uz = P[b] - P[a], P[b + 1] - P[a + 1], P[b + 2] - P[a + 2]
    vx, vy, vz = P[c] - P[a], P[c + 1] - P[a + 1], P[c + 2] - P[a + 2]
    return 0.5 * math.sqrt((uy * vz - uz * vy) ** 2 + (uz * vx - ux * vz) ** 2 + (ux * vy - uy * vx) ** 2)
