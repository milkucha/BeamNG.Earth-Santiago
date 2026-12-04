"""Hashed integer noise: no global random state, the same bytes on every run.

Every function takes an explicit seed. Lattice noise is periodic over the array it fills, so a texture drawn with it
tiles; the caller picks the lattice size in metres per axis so features stay round on anisotropic pixels."""
import hashlib
import struct

import numpy as np

F = np.float32


def h01(*keys: object) -> float:
    """0 <= h < 1 from any keys (a scalar choice: a bay's variant, a sign colour)."""
    d = hashlib.blake2b(repr(keys).encode(), digest_size=8).digest()
    return struct.unpack("<Q", d)[0] / 2.0 ** 64


def seed_name(material: str) -> str:
    """A material's name as it was before the rename to bne_urbiq_scl_* (docs/decisions/023). Drawing seeds keep the old
    names, so the renamed textures are the same pixels and their encoded files only need renaming, not re-encoding."""
    return material.replace("bne_urbiq_scl_", "bne_scl_", 1)


def seed_of(*keys: object) -> int:
    return int(h01("seed", *keys) * 2 ** 31)


def hash_u32(ix, iy, seed: int) -> np.ndarray:
    """A uint32 hash of integer lattice coordinates (arrays broadcast)."""
    x = np.asarray(ix).astype(np.int64).astype(np.uint32)
    y = np.asarray(iy).astype(np.int64).astype(np.uint32)
    n = x * np.uint32(374761393) + y * np.uint32(668265263) + np.uint32((int(seed) * 2246822519) & 0xFFFFFFFF)
    n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177)
    n = n ^ (n >> np.uint32(16))
    n = n * np.uint32(2654435761)
    return n ^ (n >> np.uint32(15))


def hash01(ix, iy, seed: int) -> np.ndarray:
    return (hash_u32(ix, iy, seed) >> np.uint32(8)).astype(F) / F(2 ** 24)


def lattice(w: int, h: int, cx: int, cy: int, seed: int, smooth: bool = True) -> np.ndarray:
    """(h, w) value noise in [0, 1): a cx x cy lattice, periodic both ways, bilinear with a smoothstep."""
    cx, cy = max(1, int(cx)), max(1, int(cy))
    grid = hash01(np.arange(cx)[None, :], np.arange(cy)[:, None], seed)
    xs = (np.arange(w, dtype=np.float64) + 0.5) * cx / w - 0.5
    ys = (np.arange(h, dtype=np.float64) + 0.5) * cy / h - 0.5
    x0, y0 = np.floor(xs).astype(np.int64), np.floor(ys).astype(np.int64)
    fx, fy = (xs - x0).astype(F), (ys - y0).astype(F)
    if smooth:
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    xa, xb = x0 % cx, (x0 + 1) % cx
    ya, yb = y0 % cy, (y0 + 1) % cy
    top = grid[ya][:, xa] * (1 - fx) + grid[ya][:, xb] * fx
    bot = grid[yb][:, xa] * (1 - fx) + grid[yb][:, xb] * fx
    return (top * (1 - fy)[:, None] + bot * fy[:, None]).astype(F)


def fbm(w: int, h: int, cx: float, cy: float, seed: int, octaves: int = 4, gain: float = 0.5) -> np.ndarray:
    """(h, w) fractal value noise in about [-1, 1], periodic; octave k has a (cx * 2^k) x (cy * 2^k) lattice."""
    out = np.zeros((h, w), F)
    amp, total = 1.0, 0.0
    for k in range(octaves):
        mx, my = max(1, round(cx * 2 ** k)), max(1, round(cy * 2 ** k))
        if mx > w or my > h:
            break
        out += F(amp) * (lattice(w, h, mx, my, seed + 1013 * k) * 2 - 1)
        total += amp
        amp *= gain
    return out / F(max(total, 1e-6))


def grain(w: int, h: int, seed: int) -> np.ndarray:
    """(h, w) per-pixel white noise in [-1, 1]."""
    return hash01(np.arange(w)[None, :], np.arange(h)[:, None], seed) * 2 - 1


def at(X, Z, size_x: float, size_z: float, seed: int, period_x: float | None = None,
       period_z: float | None = None) -> np.ndarray:
    """Value noise in [0, 1) at metric coordinates (X (1, w), Z (h, 1) broadcast), lattice about size_x x size_z
    metres, periodic over period_x / period_z when given (the lattice is fitted to a whole number of cells)."""
    cx = max(1, round(period_x / size_x)) if period_x else 0
    cz = max(1, round(period_z / size_z)) if period_z else 0
    if cx:
        size_x = period_x / cx
    if cz:
        size_z = period_z / cz
    u = np.asarray(X, np.float64) / size_x
    v = np.asarray(Z, np.float64) / size_z
    i0, j0 = np.floor(u), np.floor(v)
    fu, fv = (u - i0).astype(F), (v - j0).astype(F)
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    i0, j0 = i0.astype(np.int64), j0.astype(np.int64)
    i1, j1 = i0 + 1, j0 + 1
    if cx:
        i0, i1 = i0 % cx, i1 % cx
    if cz:
        j0, j1 = j0 % cz, j1 % cz
    a = hash01(i0, j0, seed) * (1 - fu) + hash01(i1, j0, seed) * fu
    b = hash01(i0, j1, seed) * (1 - fu) + hash01(i1, j1, seed) * fu
    return (a * (1 - fv) + b * fv).astype(F)


def fbm_at(X, Z, size_x: float, size_z: float, seed: int, octaves: int = 3, period_x: float | None = None,
           period_z: float | None = None) -> np.ndarray:
    """fbm in about [-1, 1] at metric coordinates (see at)."""
    out, amp, total = 0.0, 1.0, 0.0
    for k in range(octaves):
        f = 2 ** k
        out = out + amp * (at(X, Z, size_x / f, size_z / f, seed + 977 * k, period_x, period_z) * 2 - 1)
        total += amp
        amp *= 0.5
    return (out / total).astype(F)
