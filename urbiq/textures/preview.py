"""Review images (not shipped): the contact sheet of every band and tile, and a flat street elevation per
archetype (packs/scl/archetypes), built from the written colour maps and tinted (multiply) as the vertex colour will."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None      # (the contact sheet of every sheet is our own image, and large)

from urbiq import atlas, design
from urbiq.textures import sheets

BG = (34, 36, 40)
INK = (230, 230, 226)


def _font(size: int):
    try:
        return ImageFont.load_default(size=size)       # Pillow's own bundled font (not a host font)
    except TypeError:
        return ImageFont.load_default()


def _sheet(out: Path, mat: str) -> np.ndarray:
    return np.asarray(Image.open(out / f"{mat}.color.png").convert("RGB"))


def band_image(out: Path, name: str, cache: dict | None = None) -> np.ndarray:
    """A band's slot of its sheet's colour map (rgb uint8, 2048 x 512 at full scale)."""
    b = atlas.band(name)
    cache = {} if cache is None else cache
    if b.material not in cache:
        cache[b.material] = _sheet(out, b.material)
    s = cache[b.material]
    slot = s.shape[0] // atlas.SLOTS
    return s[b.slot * slot:(b.slot + 1) * slot]


def contact_sheet(out: Path, path: Path | None = None) -> Path:
    """Every band at its true aspect (labelled left of it, outside its pixels), sheet by sheet, then every tile."""
    out = Path(out)
    path = path or out / "contact_sheet.png"
    W, label_w, gap = 1400, 230, 14
    font, big = _font(18), _font(24)
    rows = []                                   # (kind, payload)
    cache: dict = {}
    for mat in atlas.materials():
        sheet = atlas.sheets()[mat]
        if sheet["kind"] != "bands":
            continue
        rows.append(("title", mat))
        for name in sheets.band_names(mat):
            b = atlas.band(name)
            img = Image.fromarray(band_image(out, name, cache))
            h = round((W - label_w) * b.h_m / b.w_m)
            rows.append(("band", (f"{name}\n{b.h_m:g} m, {b.bays} bays\nslot {b.slot}", img.resize(
                (W - label_w, h), Image.LANCZOS))))
    tiles = [m for m in atlas.materials() if atlas.sheets()[m]["kind"] == "tile"]
    tw = (W - gap * 4) // 5
    H = sum((40 if k == "title" else p[1].height + gap) for k, p in rows) + 40
    H += ((len(tiles) + 4) // 5) * (tw + 40)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    y = 0
    for kind, p in rows:
        if kind == "title":
            d.text((8, y + 8), p, fill=INK, font=big)
            y += 40
        else:
            text, img = p
            d.multiline_text((8, y + 6), text, fill=INK, font=font, spacing=4)
            im.paste(img, (label_w, y))
            y += img.height + gap
    d.text((8, y + 8), "tiles (one repeat each)", fill=INK, font=big)
    y += 40
    for i, mat in enumerate(tiles):
        t = atlas.tile(mat)
        x0 = (i % 5) * (tw + gap)
        yy = y + (i // 5) * (tw + 40)
        img = Image.open(out / f"{mat}.color.png").convert("RGB").resize((tw, tw), Image.LANCZOS)
        im.paste(img, (x0, yy + 26))
        d.text((x0 + 2, yy + 4), f"{mat.removeprefix("bne_urbiq_scl_")}  {t.m[0]:g} x {t.m[1]:g} m", fill=INK, font=font)
    im.save(path)
    return path


# --- archetype elevations ---------------------------------------------------------------------------------------
def _archetypes() -> dict:
    return design.archetypes()


def _strip(img: np.ndarray, rep_m: float, start: float, width_m: float, h_m: float, S: float) -> np.ndarray:
    """width_m metres of a horizontally repeating image (one repeat = rep_m metres), from `start` (repeats) on,
    at S px per metre and h_m high."""
    reps = int(np.ceil(start + width_m / rep_m)) + 1
    w_px = max(1, round(rep_m * S))
    one = np.asarray(Image.fromarray(img).resize((w_px, max(1, round(h_m * S))), Image.LANCZOS))
    long = np.concatenate([one] * reps, axis=1)
    x0 = round(start * w_px)
    return long[:, x0:x0 + round(width_m * S)]


def _tile_strip(out: Path, mat: str, width_m: float, h_m: float, S: float) -> np.ndarray:
    t = atlas.tile(mat)
    img = np.asarray(Image.open(out / f"{mat}.color.png").convert("RGB"))
    one = np.asarray(Image.fromarray(img).resize((max(1, round(t.m[0] * S)), max(1, round(t.m[1] * S))),
                                                 Image.LANCZOS))
    ny = int(np.ceil(h_m / t.m[1])) + 1
    nx = int(np.ceil(width_m / t.m[0])) + 1
    big = np.tile(one, (ny, nx, 1))
    return big[big.shape[0] - round(h_m * S):, :round(width_m * S)]


def _mul(a: np.ndarray, tint) -> np.ndarray:
    return np.clip(a.astype(np.float32) * np.asarray(tint, np.float32), 0, 255).astype(np.uint8)


def typical_floors(a: dict) -> int:
    lo, hi = a["floors"]
    return lo + (hi - lo) // 3


def building(out: Path, a: dict, tint, i: int, S: float, width_target: float = 24.0, cache=None):
    """(rgb uint8, width m) of one flat elevation: ground, uppers, top, then cornice / parapet / roof. Building i
    takes family i (cycling), its ground band i and its upper variants floor by floor as the mesher picks them."""
    floors = typical_floors(a)
    fam = a["families"][i % len(a["families"])]
    ground = fam["ground"][i % len(fam["ground"])]
    uppers = fam["upper"]
    upper_of = design.floor_variants(float(i), len(uppers), floors)
    upper = uppers[0]
    top = fam["top"][0] if fam.get("top") and floors >= 3 else None
    gb = atlas.band(ground)
    width = round(width_target / gb.bay_m) * gb.bay_m
    layers = []                             # bottom first

    def band_layer(name, h_m, start_bay):
        b = atlas.band(name)
        return _mul(_strip(band_image(out, name, cache), b.w_m, start_bay / b.bays, width, h_m, S), tint)

    glass_upper = upper.startswith("@")
    wall_tint = (0.75, 0.76, 0.78) if glass_upper else tint
    layers.append(band_layer(ground, a["ground_h"], i) if not glass_upper else
                  _mul(_strip(band_image(out, ground, cache), gb.w_m, i / gb.bays, width, a["ground_h"], S),
                       wall_tint))
    for f in range(1, floors):
        name = top if (top and f == floors - 1) else uppers[upper_of[f]]
        if name.startswith("@"):
            layers.append(_mul(_tile_strip(out, name[1:], width, a["floor_h"], S), tint))
        else:
            layers.append(band_layer(name, a["floor_h"], i))
    roofs = dict(a["roof"])
    flat = roofs.get("flat", 0) >= 0.5
    if a["cornice"] > 0:
        trim = tuple(min(1.0, c * 1.06) for c in tint)
        layers.append(_mul(_tile_strip(out, "bne_urbiq_scl_trim", width, max(0.3, a["cornice"]), S), trim))
    if flat and a["parapet"] > 0:
        layers.append(_mul(_tile_strip(out, a["wall"], width, a["parapet"], S), wall_tint))
    img = np.concatenate(layers[::-1], axis=0)
    if not flat:                            # a pitched roof seen from the street: its tiles over the eave
        mat, tints = a["roof_look"][0]
        rh = min(3.0, 5.0 * np.tan(np.radians(a["pitch"])))
        roof = _mul(_tile_strip(out, mat, width, rh, S), tints[0])
        roof = roof.copy()
        roof[-max(1, round(0.12 * S)):] = (roof[-max(1, round(0.12 * S)):] * 0.45).astype(np.uint8)  # eave shadow
        img = np.concatenate([roof, img], axis=0)
    return img, width


def archetype_preview(out: Path, name: str, path: Path | None = None) -> Path:
    """Three buildings of the archetype side by side, each about 24 m wide, tinted with three palette colours."""
    path = path or Path(out) / f"preview_{name}.png"
    elevation(out, name).save(path)
    return path


def elevation(out: Path, name: str, tints=None, title: str | None = None, S: float | None = None) -> Image.Image:
    """The archetype preview as an image: three buildings (tints default to three palette colours)."""
    out = Path(out)
    a = _archetypes()[name]
    pal = a["palette"]
    tints = tints or [pal[0], pal[len(pal) // 2], pal[-1]]
    est_h = a["ground_h"] + (typical_floors(a) - 1) * a["floor_h"] + a["parapet"] + 3
    S = S or min(40.0, 2200.0 / est_h)
    cache: dict = {}
    blds = [building(out, a, t, i, S, cache=cache) for i, t in enumerate(tints)]
    gap = 0 if a["continuous"] else round(2.0 * S)
    Hb = max(b[0].shape[0] for b in blds)
    margin, ground_h, head = round(1.5 * S), round(0.8 * S), 44
    W = sum(b[0].shape[1] for b in blds) + gap * 2 + margin * 2
    H = Hb + margin + ground_h + head
    sky = np.linspace(0, 1, H)[:, None, None]
    canvas = (np.array([168, 196, 222]) * (1 - sky) + np.array([222, 230, 236]) * sky).astype(np.uint8)
    canvas = np.repeat(canvas, W, axis=1)
    x = margin
    base = H - ground_h
    for img, _w in blds:
        canvas[base - img.shape[0]:base, x:x + img.shape[1]] = img
        x += img.shape[1] + gap
    canvas[base:] = (150, 148, 144)
    canvas[base:base + max(2, round(0.15 * S))] = (185, 183, 178)       # the kerb of the sidewalk
    im = Image.fromarray(canvas)
    d = ImageDraw.Draw(im)
    floors = typical_floors(a)
    title = title or f"{name}: {a['label']}  ({floors} floors; tints {tints})"
    d.text((10, 8), title, fill=(20, 20, 20), font=_font(20))
    return im


def _stack(images: list[Image.Image], gap: int = 12) -> Image.Image:
    W = max(i.width for i in images)
    im = Image.new("RGB", (W, sum(i.height for i in images) + gap * (len(images) - 1)), BG)
    y = 0
    for i in images:
        im.paste(i, (0, y))
        y += i.height + gap
    return im


def compare_preview(out_a: Path, out_b: Path, name: str, path: Path, tints=None,
                    labels=("A: script only", "B: tuned to photo references")) -> Path:
    """Version A's elevation of the archetype over version B's: same buildings, width, floors and tints."""
    a = _archetypes()[name]
    floors = typical_floors(a)
    imgs = [elevation(out, name, tints, f"{lab}   |   {name}, {floors} floors")
            for out, lab in ((out_a, labels[0]), (out_b, labels[1]))]
    _stack(imgs).save(path)
    return path


def compare_bands(out_a: Path, out_b: Path, names: list[str], path: Path, width_px: int = 1024,
                  labels=("A", "B")) -> Path:
    """Each band at full resolution: a crop of width_px from A's sheet next to the same crop from B's."""
    font = _font(20)
    rows = []
    for name in names:
        a, b = (band_image(o, name)[:, :width_px] for o in (out_a, out_b))
        h = a.shape[0]
        row = Image.new("RGB", (width_px * 2 + 20, h + 30), BG)
        row.paste(Image.fromarray(a), (0, 30))
        row.paste(Image.fromarray(b), (width_px + 20, 30))
        d = ImageDraw.Draw(row)
        d.text((6, 4), f"{labels[0]}: {name}", fill=INK, font=font)
        d.text((width_px + 26, 4), f"{labels[1]}: {name}", fill=INK, font=font)
        rows.append(row)
    _stack(rows).save(path)
    return path


def all_previews(out: Path) -> list[Path]:
    return [contact_sheet(out)] + [archetype_preview(out, n) for n in _archetypes()]
