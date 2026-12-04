"""A drawing surface in metres: colour, height (relief out of the wall, m) and roughness, drawn supersampled.

x runs left to right over the band's or tile's width, z bottom to top over its height (metres, z up). Pixels may be
anisotropic (a band is 12 m across 2048 px but 2.6-6 m up 512 px): every shape is given in metres and covered
exactly (box coverage for rectangles, a signed distance for the rest), so it comes out the right size and
anti-aliased. x always wraps (every sheet tiles horizontally); z wraps for tile sheets.

`finish()` box-filters down to the output size and bakes the light: ambient occlusion and a soft shadow from the
height field (light from the upper left), so recesses, sills, cornices and balconies read in the colour map too."""
import math
from dataclasses import dataclass
from typing import Callable

import numpy as np

from urbiq.textures import noise

F = np.float32
Paint = tuple | float | Callable | np.ndarray | None


@dataclass
class Region:
    rows: np.ndarray        # array indices (wrapped)
    cols: np.ndarray
    X: np.ndarray           # (1, w) metres of the pixel centres, not wrapped (continuous across the seam)
    Z: np.ndarray           # (h, 1)
    cov: np.ndarray         # (h, w) box coverage of the requested rectangle

    @property
    def ix(self):
        return np.ix_(self.rows, self.cols)


class Canvas:
    def __init__(self, w_m: float, h_m: float, px_w: int, px_h: int, ss: int = 2, wrap_y: bool = False,
                 seed: int = 0):
        self.w_m, self.h_m, self.ss, self.wrap_y, self.seed = float(w_m), float(h_m), int(ss), wrap_y, seed
        self.out_w, self.out_h = int(px_w), int(px_h)
        self.W, self.H = self.out_w * self.ss, self.out_h * self.ss
        self.sx, self.sz = self.W / self.w_m, self.H / self.h_m        # px per metre
        self.s = math.sqrt(self.sx * self.sz)
        self.rgb = np.ones((self.H, self.W, 3), F)
        self.hgt = np.zeros((self.H, self.W), F)
        self.rough = np.full((self.H, self.W), 0.9, F)

    # --- noise in metres ----------------------------------------------------------------------------------------
    def noise(self, size_x: float, seed: int, size_z: float | None = None, octaves: int = 3) -> np.ndarray:
        """(H, W) fbm in about [-1, 1] with features about size_x (x size_z) metres, periodic over the canvas."""
        size_z = size_x if size_z is None else size_z
        return noise.fbm(self.W, self.H, self.w_m / size_x, self.h_m / size_z, self.seed * 7919 + seed, octaves)

    def grain(self, seed: int) -> np.ndarray:
        return noise.grain(self.W, self.H, self.seed * 7919 + seed)

    # --- regions ------------------------------------------------------------------------------------------------
    @staticmethod
    def _span(p0: float, p1: float, n: int, wrap: bool):
        i0, i1 = int(math.floor(p0)), int(math.ceil(p1))
        if not wrap:
            i0, i1 = max(i0, 0), min(i1, n)
        i1 = min(i1, i0 + n)
        if i1 <= i0:
            return None
        idx = np.arange(i0, i1)
        cov = np.clip(np.minimum(idx + 1, p1) - np.maximum(idx, p0), 0, 1).astype(F)
        return (idx % n if wrap else idx), idx, cov

    def region(self, x0: float, z0: float, x1: float, z1: float) -> Region | None:
        cx = self._span(x0 * self.sx, x1 * self.sx, self.W, True)
        rz = self._span((self.h_m - z1) * self.sz, (self.h_m - z0) * self.sz, self.H, self.wrap_y)
        if cx is None or rz is None:
            return None
        X = ((cx[1] + 0.5) / self.sx).astype(F)[None, :]
        Z = (self.h_m - (rz[1] + 0.5) / self.sz).astype(F)[:, None]
        return Region(rz[0], cx[0], X, Z, rz[2][:, None] * cx[2][None, :])

    # --- painting -----------------------------------------------------------------------------------------------
    @staticmethod
    def _val(v, reg: Region, shape):
        if callable(v):
            v = v(reg.X, reg.Z)
        return np.broadcast_to(np.asarray(v, F), shape)

    def apply(self, reg: Region, a: np.ndarray, color: Paint = None, height: Paint = None, hmode: str = "set",
              rough: Paint = None, mul: Paint = None, opacity: float = 1.0):
        """Blend into the region with coverage a: color (rgb), mul (multiplies the colour), height (set / add / max /
        min), rough."""
        if rough is None and color is not None:
            rough = 0.7                 # a solid paint (wood, metal, stone) unless told otherwise; glass says so
        if opacity != 1.0:
            a = a * F(opacity)
        ix = reg.ix
        h, w = a.shape
        if color is not None:
            c = self._val(color, reg, (h, w, 3))
            cur = self.rgb[ix]
            self.rgb[ix] = cur + (c - cur) * a[..., None]
        if mul is not None:
            m = np.asarray(mul(reg.X, reg.Z) if callable(mul) else mul, F)
            if m.ndim < 3 or m.shape[-1] != 3:
                m = m[..., None] if m.ndim >= 2 else m
            cur = self.rgb[ix]
            self.rgb[ix] = cur * (1 + (np.broadcast_to(m, (h, w, 3)) - 1) * a[..., None])
        if height is not None:
            v = self._val(height, reg, (h, w))
            cur = self.hgt[ix]
            if hmode == "set":
                new = v
            elif hmode == "add":
                new = cur + v
            elif hmode == "max":
                new = np.maximum(cur, v)
            else:
                new = np.minimum(cur, v)
            self.hgt[ix] = cur + (new - cur) * a
        if rough is not None:
            v = self._val(rough, reg, (h, w))
            cur = self.rough[ix]
            self.rough[ix] = cur + (v - cur) * a

    def rect(self, x0, z0, x1, z1, **kw):
        if x1 < x0:
            x0, x1 = x1, x0
        if z1 < z0:
            z0, z1 = z1, z0
        reg = self.region(x0, z0, x1, z1)
        if reg is not None:
            self.apply(reg, reg.cov, **kw)

    def shape(self, sdf: Callable, x0, z0, x1, z1, **kw):
        """Fill where sdf(X, Z) < 0 (metres), inside the box (x0, z0, x1, z1), anti-aliased over one pixel."""
        e = 1.5 / self.s
        reg = self.region(x0 - e, z0 - e, x1 + e, z1 + e)
        if reg is None:
            return
        a = np.clip(0.5 - sdf(reg.X, reg.Z) * F(self.s), 0, 1).astype(F)
        self.apply(reg, a, **kw)

    def full(self, **kw):
        reg = self.region(0, 0, self.w_m, self.h_m)
        self.apply(reg, reg.cov, **kw)

    # --- output -------------------------------------------------------------------------------------------------
    def finish(self, light: dict | None = None):
        """(rgb, height, rough) at the output size, the light baked into rgb."""
        s = self.ss

        def down(a):
            if s == 1:
                return a.copy()
            sh = (self.out_h, s, self.out_w, s) + a.shape[2:]
            return a.reshape(sh).mean(axis=(1, 3), dtype=np.float64).astype(F)
        rgb, hgt, rough = down(self.rgb), down(self.hgt), down(self.rough)
        if light is not False:
            rgb = bake_light(rgb, hgt, self.w_m / self.out_w, self.h_m / self.out_h, self.wrap_y, **(light or {}))
        return np.clip(rgb, 0, 1), hgt, np.clip(rough, 0, 1)


# --- sdf helpers (metres) ---------------------------------------------------------------------------------------
def sd_box(X, Z, cx, cz, hw, hh):
    dx, dz = np.abs(X - cx) - hw, np.abs(Z - cz) - hh
    return np.hypot(np.maximum(dx, 0), np.maximum(dz, 0)) + np.minimum(np.maximum(dx, dz), 0)


def sd_circle(X, Z, cx, cz, r):
    return np.hypot(X - cx, Z - cz) - r


def sd_segment(X, Z, x0, z0, x1, z1, r):
    px, pz, bx, bz = X - x0, Z - z0, x1 - x0, z1 - z0
    t = np.clip((px * bx + pz * bz) / max(bx * bx + bz * bz, 1e-12), 0, 1)
    return np.hypot(px - bx * t, pz - bz * t) - r


def sd_poly(X, Z, pts):
    """Convex polygon (counter-clockwise): the max of the edges' signed distances (exact inside, close outside)."""
    d = None
    n = len(pts)
    for i in range(n):
        (ax, az), (bx, bz) = pts[i], pts[(i + 1) % n]
        ex, ez = bx - ax, bz - az
        L = math.hypot(ex, ez)
        e = ((X - ax) * ez - (Z - az) * ex) / L        # > 0 right of the edge = outside for ccw
        d = e if d is None else np.maximum(d, e)
    return d


def sd_arch(X, Z, x0, x1, z0, zs):
    """An opening x0..x1 from z0 up to a semicircular head springing at zs."""
    r = (x1 - x0) / 2
    cx = (x0 + x1) / 2
    box = sd_box(X, Z, cx, (z0 + zs) / 2, r, (zs - z0) / 2)
    return np.minimum(box, np.where(Z >= zs, sd_circle(X, Z, cx, zs, r), box + 1))


# --- light ------------------------------------------------------------------------------------------------------
def _shift(a, rows, cols, wrap_y):
    """a moved down by rows and right by cols (the value at p comes from p - (rows, cols)); x wraps."""
    if cols:
        a = np.roll(a, cols, axis=1)
    if rows:
        if wrap_y:
            a = np.roll(a, rows, axis=0)
        else:
            a = np.concatenate([np.repeat(a[:1], rows, axis=0), a[:-rows]], axis=0)
    return a


def box_blur(a, rx: int, rz: int, wrap_y: bool):
    """Separable box blur, radius in px per axis; x wraps, z wraps or clamps."""
    out = a.astype(np.float64)
    if rx > 0:
        k = 2 * rx + 1
        p = np.concatenate([out[:, -rx:], out, out[:, :rx]], axis=1)
        c = np.cumsum(np.pad(p, ((0, 0), (1, 0))), axis=1)
        out = (c[:, k:] - c[:, :-k]) / k
    if rz > 0:
        k = 2 * rz + 1
        if wrap_y:
            p = np.concatenate([out[-rz:], out, out[:rz]], axis=0)
        else:
            p = np.concatenate([np.repeat(out[:1], rz, 0), out, np.repeat(out[-1:], rz, 0)], axis=0)
        c = np.cumsum(np.pad(p, ((1, 0), (0, 0))), axis=0)
        out = (c[k:] - c[:-k]) / k
    return out.astype(F)


def bake_light(rgb, hgt, px_x: float, px_z: float, wrap_y: bool, slope: float = 1.15, lean: float = 0.3,
               shadow: float = 0.42, ao: float = 0.55, relief: float = 0.22, max_reach: float = 1.3,
               clamp: float = 0.6):
    """rgb with a soft cast shadow (light from above, leaning `lean` to the left, rising `slope` m out of the wall
    per m along it), ambient occlusion of recesses and inside corners, and a little relief shading. Relief is
    clamped to +-clamp m for the shadow, so the search (max_reach) always covers the longest shadow."""
    h = np.clip(hgt.astype(F), -clamp, clamp)
    span = float(h.max() - h.min())
    occl = np.zeros_like(h)
    if span > 1e-4:
        steps = int(min(math.ceil(span / (slope * px_z)), math.ceil(max_reach / px_z)))
        dxs = lean * px_z / px_x
        dist_per = px_z * math.hypot(1.0, lean)
        for s in range(1, steps + 1):
            d = s * dist_per
            q = _shift(h, s, int(round(s * dxs)), wrap_y)
            occl = np.maximum(occl, (q - h - F(d * slope)) / F(0.012 + 0.12 * d))
        occl = np.clip(occl, 0, 1)
        occl = box_blur(occl, max(1, round(0.01 / px_x)), max(1, round(0.01 / px_z)), wrap_y)
    cav = np.zeros_like(h)
    for r_m, w in ((0.035, 0.45), (0.18, 0.55)):
        b = box_blur(h, max(1, round(r_m / px_x)), max(1, round(r_m / px_z)), wrap_y)
        cav += F(w) * np.clip((b - h) / F(r_m * 0.9), 0, 1)
    # relief: Lambert of the height field's normal against the light, relative to a flat wall
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / F(2 * px_x)
    if wrap_y:
        gz = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / F(2 * px_z)
    else:
        up = np.concatenate([h[:1], h[:-1]], 0)
        dn = np.concatenate([h[1:], h[-1:]], 0)
        gz = (up - dn) / F(2 * px_z)
    gx, gz = np.clip(gx, -3, 3), np.clip(gz, -3, 3)
    L = np.array([-lean, 1.0, slope], F)
    L /= np.linalg.norm(L)
    nrm = np.sqrt(gx * gx + gz * gz + 1)
    lam = (-gx * L[0] - gz * L[1] + L[2]) / nrm
    lam = np.clip(lam, 0, 1) / F(L[2]) - 1           # 0 on a flat wall, + facing up, - facing down
    k = (1 - F(shadow) * occl) * (1 - F(ao) * np.clip(cav, 0, 1)) * (1 + F(relief) * np.clip(lam, -1, 0.6))
    return rgb * k[..., None]
