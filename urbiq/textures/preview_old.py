"""Review images for the old-town archetypes (not shipped): a flat elevation per family with its per-floor upper
variants, an ~80 m street front of neighbours of mixed families, tints, widths and heights, and a before / after of
that street against an older archetype file and texture set.

    python -m urbiq.textures.preview_old --out <textures dir> --dest <dir> [--before-tex D --before-ref GITREF]

Buildings are built the way the mesher builds them: a family (weighted hash), a ground band, an upper variant per
floor (design.floor_variants, never 3 in a row), the top band for 3+ floors, cornice, parapet or a pitched roof."""
import argparse
import subprocess
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw

from urbiq import atlas, design
from urbiq.textures import noise
from urbiq.textures import preview as PV

SKY0, SKY1 = np.array([168, 196, 222]), np.array([222, 230, 236])


def _h(*keys) -> float:
    return noise.h01(*keys)


def building(out: Path, a: dict, fam: dict, tint, ground: str, floors: int, seed: float, S: float, width: float,
             cache: dict, bandset=None):
    """(rgb uint8) flat elevation of one building of family `fam`; width in metres (rounded to whole ground bays)."""
    bandset = bandset or atlas.band
    uppers = fam["upper"]
    upper_of = design.floor_variants(seed, len(uppers), floors)
    top = fam["top"][int(_h(seed, "top") * len(fam["top"]))] if fam.get("top") and floors >= 3 else None
    start = _h(seed, "bay")

    def layer(name, h_m):
        b = bandset(name)
        img = PV.band_image(out, name, cache)
        return PV._mul(PV._strip(img, b.w_m, int(start * b.bays) / b.bays, width, h_m, S), tint)

    layers = [layer(ground, a["ground_h"])]
    for f in range(1, floors):
        name = top if (top and f == floors - 1) else uppers[upper_of[f]]
        layers.append(layer(name, a["floor_h"]))
    roofs = dict(a["roof"])
    flat = _h(seed, "roof") < roofs.get("flat", 0)
    if a["cornice"] > 0:
        trim = tuple(min(1.0, c * 1.06) for c in tint)
        layers.append(PV._mul(PV._tile_strip(out, "bne_urbiq_scl_trim", width, max(0.3, a["cornice"]), S), trim))
    if flat and a["parapet"] > 0:
        layers.append(PV._mul(PV._tile_strip(out, a["wall"], width, a["parapet"], S), tint))
    img = np.concatenate(layers[::-1], axis=0)
    if not flat:
        mat, tints = a["roof_look"][0]
        rh = min(3.0, 5.0 * np.tan(np.radians(a["pitch"])))
        roof = PV._mul(PV._tile_strip(out, mat, width, rh, S), tints[0]).copy()
        e = max(1, round(0.12 * S))
        roof[-e:] = (roof[-e:] * 0.45).astype(np.uint8)
        img = np.concatenate([roof, img], axis=0)
    return img


def _scene(blds, S, title, gap_m=0.0):
    """Buildings (rgb arrays) side by side on a sidewalk under a sky, titled."""
    gap = round(gap_m * S)
    margin, ground_h, head = round(1.0 * S), round(0.8 * S), 40
    Hb = max(b.shape[0] for b in blds)
    W = sum(b.shape[1] for b in blds) + gap * (len(blds) - 1) + 2 * margin
    H = Hb + margin + ground_h + head
    t = np.linspace(0, 1, H)[:, None, None]
    canvas = np.repeat((SKY0 * (1 - t) + SKY1 * t).astype(np.uint8), W, axis=1)
    x, base = margin, H - ground_h
    for img in blds:
        canvas[base - img.shape[0]:base, x:x + img.shape[1]] = img
        x += img.shape[1] + gap
    canvas[base:] = (150, 148, 144)
    canvas[base:base + max(2, round(0.15 * S))] = (185, 183, 178)
    im = Image.fromarray(canvas)
    ImageDraw.Draw(im).text((10, 8), title, fill=(20, 20, 20), font=PV._font(20))
    return im


def family_elevations(out: Path, name: str, a: dict | None = None, S: float = 28.0) -> Image.Image:
    """One row per family: a building per ground variant (each a different tint), typical floors + 1."""
    a = a or design.archetypes()[name]
    pal = a["palette"]
    rows = []
    cache: dict = {}
    for fi, fam in enumerate(a["families"]):
        lo, hi = a["floors"]
        floors = min(hi, max(lo, PV.typical_floors(a) + 1))
        grounds = list(dict.fromkeys(fam["ground"]))
        blds = []
        for gi, g in enumerate(grounds):
            gb = atlas.band(g)
            width = round(16.0 / gb.bay_m) * gb.bay_m
            tint = pal[(fi * 3 + gi * 2) % len(pal)]
            blds.append(building(out, a, fam, tint, g, floors, 0.17 + 0.29 * gi + 0.11 * fi, S, width, cache))
        rows.append(_scene(blds, S, f"{name} / family {fam['name']}: grounds {', '.join(grounds)}; uppers "
                                    f"{', '.join(fam['upper'])}; top {fam.get('top')}", gap_m=0.6))
    return PV._stack(rows)


def street(out: Path, name: str, a: dict | None = None, length: float = 80.0, S: float = 22.0, seed: str = "street",
           title: str | None = None, bandset=None) -> Image.Image:
    """About `length` m of continuous street front: neighbours of hashed family, ground band, tint, width, floors."""
    a = a or design.archetypes()[name]
    cache: dict = {}
    blds, total, i = [], 0.0, 0
    lo, hi = a["floors"]
    while total < length - 4:
        s = _h(seed, name, i)
        fam = design.family(a, s)
        g = fam["ground"][min(int(_h(s, "ground") * len(fam["ground"])), len(fam["ground"]) - 1)]
        gb = (bandset or atlas.band)(g)
        width = max(gb.bay_m, round((8 + 12 * _h(s, "w")) / gb.bay_m) * gb.bay_m)
        width = min(width, max(gb.bay_m, length - total))
        floors = lo + int((hi - lo + 1) * _h(s, "floors") ** 1.5)
        tint = a["palette"][min(int(_h(s, "wall") * len(a["palette"])), len(a["palette"]) - 1)]
        blds.append(building(out, a, fam, tint, g, floors, s, S, width, cache, bandset))
        total += width
        i += 1
    return _scene(blds, S, title or f"{name}: {total:.0f} m of street front, {len(blds)} buildings")


def _yaml_at(ref: str, path: str) -> dict:
    txt = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, text=True, check=True).stdout
    return yaml.safe_load(txt)


def _bands_at(ref: str):
    """atlas.band for the sheet files as they were at git ref (only the shipped sheets existed then)."""
    sheets = {}
    for mat in ("bne_urbiq_scl_facade_old", "bne_urbiq_scl_facade_mod"):
        sheets[mat] = _yaml_at(ref, f"packs/scl/sheets/{mat}.yaml")
    bands = atlas.bands_of(sheets)
    return bands.__getitem__


def before_after(out: Path, before_tex: Path, ref: str, name: str, path: Path, S: float = 20.0) -> Path:
    """The same 80 m street drawn with the archetype file and textures of `ref` (before) and the current ones."""
    old = _yaml_at(ref, f"packs/scl/archetypes/{name}.yaml")
    old_bands = _bands_at(ref)
    imgs = [street(before_tex, name, old, S=S, title=f"BEFORE ({ref}): {name}, families "
                   f"{[f['name'] for f in old['families']]}", bandset=old_bands),
            street(out, name, S=S, title=f"AFTER (tex_old): {name}, families "
                   f"{[f['name'] for f in design.archetypes()[name]['families']]}")]
    PV._stack(imgs).save(path)
    return path


ARCHETYPES = ("colonial_row", "rowhouse_1900", "neoclassic", "modern_continuous")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m urbiq.textures.preview_old", description=__doc__)
    ap.add_argument("--out", type=Path, required=True, help="texture folder (every sheet the archetypes use)")
    ap.add_argument("--dest", type=Path, required=True)
    ap.add_argument("--before-tex", type=Path)
    ap.add_argument("--before-ref", default="4cb7210")
    ap.add_argument("--only", nargs="+", default=list(ARCHETYPES))
    a = ap.parse_args(argv)
    a.dest.mkdir(parents=True, exist_ok=True)
    for name in a.only:
        family_elevations(a.out, name).save(a.dest / f"families_{name}.png")
        street(a.out, name).save(a.dest / f"street_{name}.png")
        print("preview:", a.dest / f"street_{name}.png")
        if a.before_tex:
            print("preview:", before_after(a.out, a.before_tex, a.before_ref, name, a.dest / f"before_after_{name}.png"))


if __name__ == "__main__":
    main()
