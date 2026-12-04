"""Night emission maps: which windows of a bands sheet are lit at night (research and wiring: docs/scope/night_windows.md).

One emissive map per sheet and per step of the night, drawn from the sheet's own roughness map: a window is the glass
(low roughness) of a band, grouped into cells (a window with its bars, a shop's glass). Each cell has a hashed
number u in [0, 1) from (material, band, its place in metres), so it is lit or dark in every tile and session, and
the same on every building that shows that bay. It is lit at a step when u < the share of its kind (flat, office or
shop) at that step: a later step's lit windows are a subset of the evening's, as upstream's maps (nightlights.lua).
Each cell also has a level (brightness) and a warm or cool tint, hashed the same way.

Maps are RGB (upstream reads emissiveMap as a colour BC7 map) at a quarter of the sheet's size: 512 x 1024.

    .venv\\Scripts\\python.exe -m urbiq.textures.night --out out/night [--only <material> ...]
"""
import argparse
import re
from pathlib import Path

import numpy as np

from urbiq import atlas
from urbiq.textures import noise, sheets

SCALE = 0.25                                   # 512 x 1024 per sheet
NO_WINDOWS = {"bne_urbiq_scl_rejas"}                 # band sheets without windows: no night maps
STEPS = ("", "_late", "_dawn")                 # file name suffix of each step (nightlights.lua M.MAPS)
# lit share of a kind's windows at each step: the evening, from 23:15, from 3:00
SHARE = {"flat": (0.42, 0.28, 0.14), "office": (0.35, 0.10, 0.04), "shop": (0.80, 0.55, 0.30)}
LEVELS = ((1.0, 0.30), (0.45, 0.30), (0.18, 0.25), (0.06, 0.15))        # (level, probability)
WARM, COOL = (1.0, 0.70, 0.38), (0.78, 0.86, 1.0)
COOL_SHARE = {"flat": 0.15, "office": 0.70, "shop": 0.30}
NITS = 150                                     # emissiveIntensityNits set at night for every scl sheet
PANE_M, MAX_W_M = 1.5, 2.6
MIN_H_M, MIN_AREA_M2 = 0.75, 0.4               # smaller glass (a transom, a sign box) is not a window

_SHOP = re.compile(r"shop|almacen|galeria|arcade|mall|corner")
_OFFICE = re.compile(r"^(mod_|civ_|neo_bank|tf_|gam_|gv_|en_|uc_|hp_ground_office|apt_cw|apt_glass)")


def kind_of(material: str, band: str) -> str:
    band = sheets.seed_names(material, band)[1]          # (a v1_ band: as its old self)
    if _SHOP.search(band):
        return "shop"
    if material.startswith("bne_urbiq_scl_lm_") or _OFFICE.match(band):
        return "office"
    return "flat"


def _grow(m, r):
    """m dilated by r px each way (no wrap)."""
    h, w = m.shape
    p = np.pad(m, r)
    out = np.zeros_like(m)
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out |= p[dy:dy + h, dx:dx + w]
    return out


def label(mask) -> tuple[np.ndarray, int]:
    """4-connected components of a bool array: (labels from 1, count). Pure numpy + a stack."""
    lab = np.zeros(mask.shape, np.int32)
    h, w = mask.shape
    n = 0
    for y, x in zip(*np.nonzero(mask)):
        if lab[y, x]:
            continue
        n += 1
        lab[y, x] = n
        stack = [(y, x)]
        while stack:
            cy, cx = stack.pop()
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = n
                    stack.append((ny, nx))
    return lab, n


def cells(rough: np.ndarray, b: atlas.Band):
    """[(label mask bool, centre (x_m, z_m from the band's floor), height_m)] of a band's window cells."""
    h, w = rough.shape
    px_x, px_z = b.w_m / w, b.h_m / h
    glass = rough < 0.2
    lab, n = label(_grow(glass, 1))        # grown so a window's bars do not split it
    out = []
    for k in range(1, n + 1):
        m = lab == k
        g = m & glass
        if not g.any():
            continue
        ys, xs = np.nonzero(g)
        hm, area = (ys.max() - ys.min() + 1) * px_z, g.sum() * px_x * px_z
        if hm < MIN_H_M or area < MIN_AREA_M2:
            continue
        wm = (xs.max() - xs.min() + 1) * px_x
        # shortcut: a glazed strip (curtain wall: mullions as smooth as the glass) is cut into ~1.5 m panes
        n = round(wm / PANE_M) if wm > MAX_W_M else 1
        cuts = np.linspace(xs.min(), xs.max() + 1, n + 1)
        for i in range(n):
            col = m & (np.arange(w)[None, :] >= cuts[i]) & (np.arange(w)[None, :] < cuts[i + 1])
            gy, gx = np.nonzero(col & glass)
            if len(gx):
                out.append((col, ((gx.mean() + 0.5) * px_x, b.h_m - (gy.mean() + 0.5) * px_z), hm))
    return out


def cell_look(material: str, band: str, centre, kind: str):
    """(u, level, rgb tint) of one window cell: hashed from its place, so the same everywhere."""
    key = (noise.seed_name(material), band, round(centre[0] * 10), round(centre[1] * 10))
    u = noise.h01("night", *key, "u")
    r, level = noise.h01("night", *key, "lv"), LEVELS[-1][0]
    for lv, p in LEVELS:
        if r < p:
            level = lv
            break
        r -= p
    base = COOL if noise.h01("night", *key, "t") < COOL_SHARE[kind] else WARM
    jitter = 0.94 + 0.12 * noise.h01("night", *key, "j")
    return u, level, tuple(min(1.0, c * (jitter if c < 1 else 1.0)) for c in base)


def band_maps(b: atlas.Band, rgb, rough):
    """(list of 3 float (h, w, 3) emission arrays, one per step, and the cell count) of one band's maps (float rgb in
    0..1, rough 0..1, both at slot size)."""
    kind = kind_of(b.material, b.name)
    h, w = rough.shape
    outs = [np.zeros((h, w, 3), np.float32) for _ in STEPS]
    lum = rgb @ np.array([0.30, 0.59, 0.11], np.float32)
    soft = np.clip((0.32 - rough) / 0.14, 0, 1)
    found = cells(rough, b)
    for m, centre, _hm in found:
        u, level, tint = cell_look(b.material, b.name, centre, kind)
        ys, xs = np.nonzero(m)
        ref = max(float(np.percentile(lum[m & (soft > 0.5)], 80)), 1e-3)
        modulation = np.clip(0.1 + 0.9 * (lum / ref) ** 1.5, 0.08, 1.0)          # through the curtains
        vfrac = (np.arange(h)[:, None] - ys.min()) / max(ys.max() - ys.min(), 1)
        e = (soft * modulation * (1 - 0.25 * np.clip(vfrac, 0, 1)) * m * level)[..., None] * np.array(tint, np.float32)
        for i, share in enumerate(SHARE[kind]):
            if u < share:
                outs[i] += e
    return outs, len(found)


def sheet_maps(material: str, scale: float = SCALE, ss: int = 2):
    """([RGB uint8 per step], {band: cells}) of a bands sheet drawn at `scale`."""
    (w, h), slot, _t = sheets.sizes(scale)
    maps = [np.zeros((h, w, 3), np.float32) for _ in STEPS]
    counts = {}
    for i, name in enumerate(sheets.band_names(material)):
        rgb, _hgt, rough = sheets.render_band(name, scale, ss)
        outs, counts[name] = band_maps(atlas.band(name), rgb, rough)
        for mp, o in zip(maps, outs):
            mp[i * slot:(i + 1) * slot] = o
    return [sheets.to8(m) for m in maps], counts


def stage_fields(vfs_dir: str, material: str) -> dict:
    """What the material's stage in main.materials.json gains (dark by day: nightlights.lua turns it on)."""
    return {"emissiveMap": f"{vfs_dir}/{material}.emissive.dds", "emissiveFactor": [0, 0, 0]}


def lua_entries(vfs_rel: str = "scl") -> str:
    """Lines for nightlights.lua, after M.LATE: the glow and the three maps of every scl bands sheet."""
    names = [m for m, s in atlas.sheets().items() if s["kind"] == "bands" and m not in NO_WINDOWS]
    lines = ["-- Santiago (scl) window sheets: the lit windows of urbiq/textures/night.py", "for _, name in ipairs({"]
    lines += [f"  '{n}'," for n in names]
    lines += ["}) do",
              f"  M.MATERIALS[name] = {{ '1 1 1', {NITS} }}",
              f"  M.MAPS[name] = steps('{vfs_rel}/' .. name, '.emissive.dds')", "end"]
    return "\n".join(lines) + "\n"


def build(out: Path, only: list[str] | None = None, scale: float = SCALE, log=print) -> dict:
    """Write <material>.emissive.png, <material>_late.emissive.png, <material>_dawn.emissive.png for each bands sheet."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    done = {}
    for mat, sheet in atlas.sheets().items():
        if sheet["kind"] != "bands" or mat in NO_WINDOWS or (only and mat not in only):
            continue
        maps, counts = sheet_maps(mat, scale)
        paths = [out / f"{mat}{s}.emissive.png" for s in STEPS]
        for p, m in zip(paths, maps):
            sheets.save_png(m, p)
        done[mat] = paths
        if log:
            log(f"{mat}: {sum(counts.values())} windows, lit pixels {[int((m.max(2) > 8).mean() * 1000) / 10 for m in maps]} %")
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m urbiq.textures.night", description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("out/night"))
    ap.add_argument("--only", nargs="+", metavar="MATERIAL")
    a = ap.parse_args(argv)
    build(a.out, a.only)


if __name__ == "__main__":
    main()
