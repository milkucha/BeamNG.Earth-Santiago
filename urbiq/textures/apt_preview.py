"""Review images of the apartment / tower archetypes (not shipped): per family a flat front and side elevation of a
building of realistic height, floors picked as the mesher picks them, in several tints; and a before / after
against an older texture set.

    python -m urbiq.textures.apt_preview --out out/tex_apt --tex out/tex_apt/tex out/textures [--before out/textures]

Colour maps are looked up in the `--tex` folders in order (the first that has the material wins), so a folder with
only the sheets being worked on can sit in front of a full set."""
import argparse
import subprocess
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw

from urbiq import atlas, design
from urbiq.textures import preview as PV

ARCHETYPES = ("midrise_res", "highrise_res", "brutalist_slab", "social_block", "glass_tower")
FLOORS = {"midrise_res": 9, "highrise_res": 22, "brutalist_slab": 16, "social_block": 4, "glass_tower": 20}
FRONT_M = {"midrise_res": 24.0, "highrise_res": 26.0, "brutalist_slab": 30.0, "social_block": 30.0,
           "glass_tower": 30.0}
SIDE_M = 14.0


class Maps:
    """Colour maps of materials, from the first folder that has them."""

    def __init__(self, dirs):
        self.dirs = [Path(d) for d in dirs]
        self.cache = {}

    def get(self, mat: str) -> np.ndarray:
        if mat not in self.cache:
            for d in self.dirs:
                p = d / f"{mat}.color.png"
                if p.is_file():
                    self.cache[mat] = np.asarray(Image.open(p).convert("RGB"))
                    break
            else:
                raise FileNotFoundError(f"no colour map of {mat} in {self.dirs}")
        return self.cache[mat]

    def band(self, name: str) -> np.ndarray:
        b = atlas.band(name)
        s = self.get(b.material)
        slot = s.shape[0] // atlas.SLOTS
        return s[b.slot * slot:(b.slot + 1) * slot]


def _resize(img, w, h):
    return np.asarray(Image.fromarray(img).resize((max(1, w), max(1, h)), Image.LANCZOS))


def _band_quad(maps: Maps, name: str, L: float, h_m: float, S: float, k0: int) -> np.ndarray:
    """One wall floor as the mesher maps it: round(L / bay) bays from bay k0, stretched to L x h_m."""
    b = atlas.band(name)
    n = max(1, round(L / b.bay_m))
    img = maps.band(name)
    bay_px = img.shape[1] / b.bays
    reps = (k0 + n) // b.bays + 2
    long = np.concatenate([img] * reps, axis=1)
    part = long[:, round(k0 * bay_px):round((k0 + n) * bay_px)]
    return _resize(part, round(L * S), round(h_m * S))


def _tile_quad(maps: Maps, mat: str, L: float, h_m: float, S: float) -> np.ndarray:
    """A tile quad as the mesher maps it: round(L / mu) x round(h / mv) whole repeats stretched to L x h_m."""
    mu, mv = atlas.tile(mat).m
    nu, nv = max(1, round(L / mu)), max(1, round(h_m / mv))
    img = maps.get(mat)
    big = np.tile(img, (nv, nu, 1))
    return _resize(big, round(L * S), round(h_m * S))


def _mul(a, tint):
    return np.clip(a.astype(np.float32) * np.asarray(tint, np.float32), 0, 255).astype(np.uint8)


def wall(maps: Maps, a: dict, fam: dict, seed: float, floors: int, L: float, S: float, side: bool, tint):
    """(rgb uint8) of one wall from the ground up to the parapet: the ground band (or the side list's variant),
    the upper variants floor by floor (tiles merged over consecutive floors), the top band, the parapet."""
    gh, fh = a["ground_h"], a["floor_h"]
    levels = [(gh, "ground", 0)] + [(fh, "upper", f) for f in range(1, floors)]
    top = fam["top"][int(design.h01(seed, "top") * len(fam["top"]))] if fam.get("top") and floors >= 3 else None
    glass = fam["upper"][0].startswith("@")
    btint = tint
    if side:
        lst = fam.get("side")
        if not lst:
            names = [None] * len(levels)
        else:
            of = design.floor_variants(seed, len(lst), floors, "side floor", 0)
            names = [lst[of[f]] for _h, _r, f in levels]
    else:
        ups = fam["upper"]
        of = design.floor_variants(seed, len(ups), floors, "floor", 1)
        ground = fam["ground"][int(design.h01(seed, "ground") * len(fam["ground"]))]
        names = [ground if r == "ground" else (top if (top and f == floors - 1) else ups[of[f]])
                 for _h, r, f in levels]
    k0 = int(design.h01(seed, "bay", side) * 12)
    out = []
    i = 0
    while i < len(levels):
        h, nm = levels[i][0], names[i]
        if nm is None:
            out.append(_mul(_tile_quad(maps, a["wall"], L, h, S), (0.75, 0.76, 0.78) if glass else tint))
        elif nm.startswith("@"):
            while i + 1 < len(levels) and names[i + 1] == nm:
                i += 1
                h += levels[i][0]
            out.append(_mul(_tile_quad(maps, nm[1:], L, h, S), btint))
        else:
            b = atlas.band(nm)
            kk = (k0 if levels[i][1] != "ground" or side else int(design.h01(seed, "bay ground") * 12)) % b.bays
            out.append(_mul(_band_quad(maps, nm, L, h, S, kk), btint))
        i += 1
    if a["parapet"] > 0 and dict(a["roof"]).get("flat", 0) >= 0.5:
        out.append(_mul(_tile_quad(maps, a["wall"], L, a["parapet"], S), (0.75, 0.76, 0.78) if glass else tint))
    return np.concatenate(out[::-1], axis=0)


def family_sheet(maps: Maps, name: str, fam_i: int, tints=None, floors=None, S=None) -> Image.Image:
    """Front + side of three buildings of one family, each in its own tint, each with its own seed."""
    a = design.archetypes()[name]
    fam = a["families"][fam_i]
    floors = floors or FLOORS[name]
    pal = a["palette"]
    tints = tints or [pal[0], pal[len(pal) // 2], pal[-1]]
    est_h = a["ground_h"] + (floors - 1) * a["floor_h"] + a["parapet"] + 4
    S = S or min(40.0, 1500.0 / est_h)
    blds = []
    for i, t in enumerate(tints):
        seed = 0.17 + 0.29 * i + 0.013 * fam_i
        f = wall(maps, a, fam, seed, floors, FRONT_M[name], S, False, t)
        s = wall(maps, a, fam, seed, floors, SIDE_M, S, True, t)
        s = (s.astype(np.float32) * 0.82).astype(np.uint8)           # the side in shade
        blds.append(np.concatenate([f, np.full((f.shape[0], 2, 3), 40, np.uint8), s], axis=1))
    gap, margin, head, ground = round(3 * S), round(1.5 * S), 40, round(0.8 * S)
    W = sum(b.shape[1] for b in blds) + gap * (len(blds) - 1) + 2 * margin
    Hb = max(b.shape[0] for b in blds)
    H = Hb + margin + head + ground
    sky = np.linspace(0, 1, H)[:, None, None]
    cv = (np.array([168, 196, 222]) * (1 - sky) + np.array([222, 230, 236]) * sky).astype(np.uint8)
    cv = np.repeat(cv, W, axis=1)
    x, base = margin, H - ground
    for b in blds:
        cv[base - b.shape[0]:base, x:x + b.shape[1]] = b
        x += b.shape[1] + gap
    cv[base:] = (150, 148, 144)
    im = Image.fromarray(cv)
    d = ImageDraw.Draw(im)
    d.text((10, 8), f"{name} / {fam['name']}: front {FRONT_M[name]:g} m + side {SIDE_M:g} m, {floors} floors; "
                    f"tints {tints}", fill=(20, 20, 20), font=PV._font(18))
    return im


def before_after(before_dir: Path, maps: Maps, name: str, path: Path) -> Path:
    """The archetype as committed (git HEAD's yaml on the old textures) over the new families."""
    try:
        old = yaml.safe_load(subprocess.run(["git", "show", f"HEAD:packs/scl/archetypes/{name}.yaml"],
                                            capture_output=True, text=True, check=True).stdout)
    except subprocess.CalledProcessError:
        old = design.archetypes()[name]
    old_maps = Maps([before_dir])
    a_new = design.archetypes()[name]
    floors = FLOORS[name]
    est_h = a_new["ground_h"] + (floors - 1) * a_new["floor_h"] + 6
    S = min(30.0, 1100.0 / est_h)
    pal = old["palette"]
    ims = []
    olds = []
    for i, t in enumerate([pal[0], pal[len(pal) // 2], pal[-1]]):
        seed = 0.17 + 0.29 * i
        f = wall(old_maps, old, old["families"][0], seed, floors, FRONT_M[name], S, False, t)
        olds.append(f)
    ims.append(_row(olds, S, f"BEFORE: {name} as installed ({floors} floors)"))
    news = []
    pal = a_new["palette"]
    for i, fam in enumerate(a_new["families"]):
        t = pal[(i * 2) % len(pal)]
        seed = 0.17 + 0.29 * i
        news.append(wall(maps, a_new, fam, seed, floors, FRONT_M[name], S, False, t))
        news.append(wall(maps, a_new, fam, seed + 0.5, floors, FRONT_M[name], S, False, pal[(i * 2 + 1) % len(pal)]))
    ims.append(_row(news, S, f"AFTER: {name}, families " + ", ".join(f["name"] for f in a_new["families"])))
    PV._stack(ims).save(path)
    return path


def _row(walls, S, title):
    gap, margin, head, ground = round(2.5 * S), round(1.0 * S), 36, round(0.6 * S)
    W = sum(w.shape[1] for w in walls) + gap * (len(walls) - 1) + 2 * margin
    Hb = max(w.shape[0] for w in walls)
    H = Hb + margin + head + ground
    sky = np.linspace(0, 1, H)[:, None, None]
    cv = (np.array([168, 196, 222]) * (1 - sky) + np.array([222, 230, 236]) * sky).astype(np.uint8)
    cv = np.repeat(cv, W, axis=1)
    x, base = margin, H - ground
    for w in walls:
        cv[base - w.shape[0]:base, x:x + w.shape[1]] = w
        x += w.shape[1] + gap
    cv[base:] = (150, 148, 144)
    im = Image.fromarray(cv)
    ImageDraw.Draw(im).text((10, 8), title, fill=(20, 20, 20), font=PV._font(20))
    return im


def street_crop(maps: Maps, name: str, fam_i: int, path: Path, tint=None) -> Path:
    """The lowest 3 floors of one family's front at 100 px / m: what a driver sees."""
    a = design.archetypes()[name]
    fam = a["families"][fam_i]
    tint = tint or a["palette"][0]
    S = 100.0
    f = wall(maps, a, fam, 0.31, 3, 14.0, S, False, tint)
    Image.fromarray(f).save(path)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tex", type=Path, nargs="+", required=True)
    ap.add_argument("--before", type=Path)
    ap.add_argument("--only", nargs="+", default=list(ARCHETYPES))
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    maps = Maps(a.tex)
    for name in a.only:
        arch = design.archetypes()[name]
        for i, fam in enumerate(arch["families"]):
            p = a.out / f"{name}__{fam['name']}.png"
            family_sheet(maps, name, i).save(p)
            street_crop(maps, name, i, a.out / f"street_{name}__{fam['name']}.png")
            print(p)
        if a.before:
            print(before_after(a.before, maps, name, a.out / f"before_after_{name}.png"))


if __name__ == "__main__":
    main()
