"""Draw every material of packs/scl/sheets into its PNGs: <material>.color.png, .normal.png and .data.png (roughness).

A bands sheet is 2048 x 4096 (band i in slot i of 512 px, from the top); a tile sheet 1024 x 1024 (scale shrinks
both, for the tests). Each band / tile is drawn `ss` times larger and box-filtered down; the light is baked from
the height field kept while drawing, and the same field makes the normal map (OpenGL convention: green up, as
upstream's fr_houses maps). Rows 0-3 and 508-511 of each slot repeat the band's own edge row (mip-map padding)."""
import os
from pathlib import Path

import numpy as np
from PIL import Image

from urbiq import atlas
from urbiq.textures import bands as B
from urbiq.textures import noise
from urbiq.textures import prims as P
from urbiq.textures import tiles as T
from urbiq.textures.canvas import Canvas, F, box_blur

PAD = 4                 # px at full scale


def band_names(material: str) -> list[str]:
    return list(atlas.sheets()[material].get("bands", {}))


def sizes(scale: float = 1.0):
    """(bands sheet (w, h), slot h, tile (w, h)) in px."""
    w, h = round(atlas.SHEET_PX[0] * scale), round(atlas.SHEET_PX[1] * scale)
    return (w, h), h // atlas.SLOTS, (round(atlas.TILE_PX[0] * scale), round(atlas.TILE_PX[1] * scale))


def _var(name: str, vary: bool):
    if vary:
        return lambda k, *keys: noise.h01(name, k, *keys)
    return lambda k, *keys: noise.h01(name, 0, *keys)


V1 = "v1_"          # the pre-photo bands (bands/v1_facades.py) on the bne_urbiq_scl_v1_facade_* sheets


def seed_names(material: str, name: str) -> tuple[str, str]:
    """(material, band) names a band's noise and hashes are seeded with: its own, but a v1_ band on a bne_urbiq_scl_v1_
    sheet takes its old names, so it is drawn exactly as it was before the photo passes. A clean twin
    (bands/upkeep.py) takes its original's, so the two differ only in the wear."""
    if name.endswith("_clean") and name[:-6] in atlas._bands():
        return seed_names(atlas.band(name[:-6]).material, name[:-6])
    if name.startswith(V1) and material.startswith("bne_urbiq_scl_" + V1):
        material, name = material.replace("bne_urbiq_scl_" + V1, "bne_urbiq_scl_", 1), name[len(V1):]
    return noise.seed_name(material), name


def render_band(name: str, scale: float = 1.0, ss: int = 2, vary: bool = True):
    """(rgb, height, rough) float arrays of one band at its slot size."""
    b = atlas.band(name)
    (w, _h), slot, _t = sizes(scale)
    smat, sname = seed_names(b.material, name)
    c = Canvas(b.w_m, b.h_m, w, slot, ss, wrap_y=False, seed=noise.seed_of(smat, sname))
    B.DRAW[name](c, b, _var(sname, vary))
    return _pad(c.finish(B.LIGHT.get(name)), scale)


def _pad(maps, scale: float):
    """Rows 0..PAD-1 and the last PAD rows repeat the band's own edge row (mip-maps must not bleed)."""
    pad = max(1, round(PAD * scale))
    for a in maps:
        a[:pad] = a[pad]
        a[-pad:] = a[-pad - 1]
    return maps


def render_tile(material: str, scale: float = 1.0, ss: int = 2):
    t = atlas.tile(material)
    _s, _slot, (w, h) = sizes(scale)
    c = Canvas(t.m[0], t.m[1], w, h, ss, wrap_y=True, seed=noise.seed_of(noise.seed_name(material)))
    T.DRAW[material](c)
    return c.finish(T.LIGHT.get(material))


def _filler(scale: float, ss: int):
    """An unused slot: plain render, so a wrong index still looks like a wall."""
    (w, _h), slot, _t = sizes(scale)
    c = Canvas(12.0, 3.0, w, slot, ss, seed=1)
    P.plaster(c, 5)
    return _pad(c.finish(False), scale)


def normal_map(hgt, px_x: float, px_z: float, wrap_y: bool, strength: float = 1.0, limit: float = 3.0):
    """RGB uint8 normals (x right, y up, z out) of a height field in metres."""
    h = box_blur(hgt, 1, 1, wrap_y)
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / F(2 * px_x)
    if wrap_y:
        gz = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / F(2 * px_z)
    else:
        gz = (np.concatenate([h[:1], h[:-1]]) - np.concatenate([h[1:], h[-1:]])) / F(2 * px_z)
    gx, gz = np.clip(gx * strength, -limit, limit), np.clip(gz * strength, -limit, limit)
    n = np.stack([-gx, -gz, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.round((n * 0.5 + 0.5) * 255).astype(np.uint8)


def to8(a):
    return np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)


def material_maps(material: str, scale: float = 1.0, ss: int = 2, vary: bool = True):
    """(color RGB uint8, normal RGB uint8, rough L uint8) of a whole sheet."""
    sheet = atlas.sheets()[material]
    if sheet["kind"] == "bands":
        (w, h), slot, _t = sizes(scale)
        rgb = np.zeros((h, w, 3), np.uint8)
        nrm = np.zeros((h, w, 3), np.uint8)
        rgh = np.zeros((h, w), np.uint8)
        names = band_names(material)
        for i in range(atlas.SLOTS):
            if i < len(names):
                b = atlas.band(names[i])
                c, hh, r = render_band(names[i], scale, ss, vary)
                px_x, px_z = b.w_m / w, b.h_m / slot
            else:
                c, hh, r = _filler(scale, ss)
                px_x, px_z = 12.0 / w, 3.0 / slot
            rows = slice(i * slot, (i + 1) * slot)
            rgb[rows], rgh[rows] = to8(c), to8(r)
            nrm[rows] = normal_map(hh, px_x, px_z, False)
        return rgb, nrm, rgh
    t = atlas.tile(material)
    c, hh, r = render_tile(material, scale, ss)
    return to8(c), normal_map(hh, t.m[0] / c.shape[1], t.m[1] / c.shape[0], True, T.NORMAL.get(material, 1.0)), to8(r)


def save_png(arr, path: Path):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    Image.fromarray(arr).save(tmp, format="PNG", optimize=False, compress_level=6)
    os.replace(tmp, path)


def build(out: Path, only: list[str] | None = None, scale: float = 1.0, ss: int = 2, log=print) -> dict:
    """Write every material's maps into out; returns {material: {color, normal, data}: path}."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    done = {}
    for mat in atlas.materials():
        if only and mat not in only:
            continue
        rgb, nrm, rgh = material_maps(mat, scale, ss)
        paths = {"color": out / f"{mat}.color.png", "normal": out / f"{mat}.normal.png",
                 "data": out / f"{mat}.data.png"}
        save_png(rgb, paths["color"])
        save_png(nrm, paths["normal"])
        save_png(rgh, paths["data"])
        done[mat] = paths
        if log:
            log(f"{mat}: {rgb.shape[1]}x{rgb.shape[0]}")
    return done
