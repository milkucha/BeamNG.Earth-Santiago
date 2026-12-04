"""The texture generator (urbiq/textures), at reduced scale so it stays fast."""
import importlib
import json
import pkgutil
import sys
import uuid
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from urbiq import atlas, design
from urbiq.textures import __main__ as cli
from urbiq.textures import bands, export, preview, sheets, tiles

SCALE = 0.125                   # 256 x 512 band sheets, 128 x 128 tiles


@pytest.fixture(scope="session")
def built(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("tex")
    sheets.build(out, scale=SCALE, log=None)
    from urbiq.textures import night
    night.build(out, scale=SCALE, log=None)          # (the window sheets' night maps, which export ships too)
    return out


def _rgb(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path)).astype(np.int16)


def test_every_material_is_drawn_at_its_size(built):
    (bw, bh), slot, (tw, th) = sheets.sizes(SCALE)
    assert sheets.sizes(1.0) == ((2048, 4096), 512, (1024, 1024))
    for mat in atlas.materials():
        want = (bw, bh) if atlas.sheets()[mat]["kind"] == "bands" else (tw, th)
        for role, mode in (("color", "RGB"), ("normal", "RGB"), ("data", "L")):
            with Image.open(built / f"{mat}.{role}.png") as im:
                assert im.size == want and im.mode == mode, (mat, role, im.size, im.mode)


def test_every_band_and_tile_has_a_drawing():
    for mat, s in atlas.sheets().items():
        if s["kind"] == "bands":
            assert all(n in bands.DRAW for n in s["bands"]), mat
        else:
            assert mat in tiles.DRAW, mat


def test_two_runs_are_byte_identical(built, tmp_path):
    sheets.build(tmp_path, scale=SCALE, log=None)
    for p in sorted(built.glob("*.png")):
        if p.name.endswith(".emissive.png"):        # (night maps: tests/test_night.py checks theirs)
            continue
        assert p.read_bytes() == (tmp_path / p.name).read_bytes(), p.name


def _seam_ok(a: np.ndarray) -> tuple[float, float]:
    """(mean |last column - first column|, the largest mean difference between neighbouring columns inside the
    image): a seamless image's wrap-around step is no bigger than the steps inside it."""
    inner = np.abs(np.diff(a, axis=1)).mean(axis=tuple(i for i in range(a.ndim) if i != 1))
    seam = float(np.abs(a[:, 0] - a[:, -1]).mean())
    return seam, float(inner.max())


def test_bands_tile_horizontally(built):
    for mat, s in atlas.sheets().items():
        if s["kind"] != "bands":
            continue
        rgb = _rgb(built / f"{mat}.color.png")
        nrm = _rgb(built / f"{mat}.normal.png")
        slot = rgb.shape[0] // atlas.SLOTS
        for i, name in enumerate(s["bands"]):
            for a in (rgb[i * slot:(i + 1) * slot], nrm[i * slot:(i + 1) * slot]):
                seam, inner = _seam_ok(a)
                assert seam <= inner + 2, (name, seam, inner)


def test_tiles_tile_both_ways(built):
    for mat, s in atlas.sheets().items():
        if s["kind"] != "tile":
            continue
        for role in ("color", "normal"):
            a = _rgb(built / f"{mat}.{role}.png")
            for img in (a, np.swapaxes(a, 0, 1)):
                seam, inner = _seam_ok(img)
                assert seam <= inner + 2, (mat, role, seam, inner)


def test_band_edges_are_padded(built):
    pad = max(1, round(sheets.PAD * SCALE))
    for mat, s in atlas.sheets().items():
        if s["kind"] != "bands":
            continue
        rgb = _rgb(built / f"{mat}.color.png")
        slot = rgb.shape[0] // atlas.SLOTS
        for i in range(atlas.SLOTS):
            band = rgb[i * slot:(i + 1) * slot]
            assert (band[:pad] == band[pad]).all() and (band[-pad:] == band[-pad - 1]).all(), (mat, i)


@pytest.mark.parametrize("name", [n for s in atlas.sheets().values() for n in s.get("bands", {})])
def test_bays_are_equal_width(name):
    """With the per-bay variation turned off, the band's relief repeats every bay (every PERIOD bays for the
    bands that alternate door / window), so the mesher can start a wall at any bay."""
    b = atlas.band(name)
    _rgb_, hgt, _r = sheets.render_band(name, scale=0.125, ss=2, vary=False)
    prof = hgt.mean(axis=0).astype(np.float64)
    W = prof.size
    # compare the layout, not the fine texture (a brick bond or stucco grain need not repeat every bay)
    k = max(1, round(0.15 / (b.w_m / W)))
    prof = np.convolve(np.concatenate([prof[-k:], prof, prof[:k]]), np.ones(2 * k + 1) / (2 * k + 1), "valid")
    period = W * bands.PERIOD.get(name, 1) / b.bays
    assert b.bays % bands.PERIOD.get(name, 1) == 0
    x = np.arange(W)
    shifted = np.interp((x + period) % W, np.arange(W + 1), np.append(prof, prof[0]))
    err = np.abs(shifted - prof).mean()
    assert err < 0.08 * prof.std() + 1e-4, (name, err, prof.std())


def test_export_names_every_material_and_its_files(built, tmp_path):
    dest = export.default_dest(tmp_path)
    path = export.export(dest, built, webp_method=0)
    mats = json.loads(path.read_text(encoding="utf-8"))
    assert set(mats) == set(atlas.materials())
    manifest = json.loads((tmp_path / "texture_sources" / "textures.json").read_text(encoding="utf-8"))["textures"]
    ids = set()
    for name, m in mats.items():
        assert m["name"] == m["mapTo"] == name and m["class"] == "Material" and m["version"] == 1.5
        assert m["persistentId"] == str(uuid.uuid5(uuid.NAMESPACE_URL, name))
        ids.add(m["persistentId"])
        (stage,) = m["Stages"]
        assert stage["vertColor"] is True and stage["baseColorFactor"] == [1, 1, 1, 1]
        assert ("roughnessMap" in stage) != ("roughnessFactor" in stage)
        for slot in ("baseColorMap", "normalMap", "roughnessMap"):
            if slot not in stage:
                continue
            ref = stage[slot]
            assert ref.startswith("/levels/beamng_earth/art/shapes/beamngEarth/scl/") and ref.endswith(".dds")
            entry = manifest[ref.lstrip("/")]
            src = tmp_path / "texture_sources" / entry["source"]
            assert src.is_file(), src
            assert entry["format"] == {"baseColorMap": "BC7_SRGB", "normalMap": "BC5", "roughnessMap": "BC4"}[slot]
            with Image.open(src) as im:
                assert im.format == "WEBP"
    assert len(ids) == len(mats)


def test_export_keeps_other_manifest_entries(built, tmp_path):
    src = tmp_path / "texture_sources"
    src.mkdir()
    other = {"levels/beamng_earth/art/x.color.dds": {"source": "levels/beamng_earth/art/x.color.webp",
                                                     "format": "BC7_SRGB", "role": "color"}}
    (src / "textures.json").write_text(json.dumps({"_": "doc", "textures": other}), encoding="utf-8")
    export.export(export.default_dest(tmp_path), built, webp_method=0)
    data = json.loads((src / "textures.json").read_text(encoding="utf-8"))
    assert data["_"] == "doc" and set(other) <= set(data["textures"])


# ------------------------------------------------------------------------------------------------ band registry

def test_band_registry_imports_every_module():
    mods = sorted(m.name for m in pkgutil.iter_modules(bands.__path__) if not m.name.startswith("_"))
    assert {"colonial", "neoclassic", "rowhouse", "modern", "apartments", "houses", "commerce", "industrial"} <= set(mods)
    for m in mods:
        assert f"urbiq.textures.bands.{m}" in sys.modules, m
    assert {f.__module__ for f in bands.DRAW.values()} <= {f"urbiq.textures.bands.{m}" for m in mods}
    assert set(bands.DRAW) == {n for s in atlas.sheets().values() for n in s.get("bands", {})}


def test_a_new_band_module_registers_by_existing():
    probe = Path(bands.__file__).with_name("zz_probe_autoimport.py")
    probe.write_text("from urbiq.textures.bands._base import band\n\n\n@band(period=2)\n"
                     "def zz_probe_band(c, b, var):\n    pass\n", encoding="utf-8")
    try:
        importlib.invalidate_caches()
        importlib.reload(bands)
        assert bands.DRAW["zz_probe_band"].__module__ == "urbiq.textures.bands.zz_probe_autoimport"
        assert bands.PERIOD["zz_probe_band"] == 2
    finally:
        probe.unlink()
        for pyc in probe.parent.glob("__pycache__/zz_probe_autoimport.*"):
            pyc.unlink()
        bands.DRAW.pop("zz_probe_band", None)
        bands.PERIOD.pop("zz_probe_band", None)
        sys.modules.pop("urbiq.textures.bands.zz_probe_autoimport", None)
        importlib.invalidate_caches()


def test_a_band_drawn_twice_is_an_error():
    def colonial_window(c, b, var):
        pass
    with pytest.raises(ValueError, match="drawn twice"):
        bands.band(colonial_window)


# ------------------------------------------------------------------------------------------------ previews, CLI

def test_previews_of_every_archetype(built):
    paths = preview.all_previews(built)
    assert len(paths) == 1 + len(design.archetypes())
    for p in paths:
        with Image.open(p) as im:
            assert im.width > 100 and im.height > 100


def test_cli_only_one_sheet(tmp_path, capsys):
    cli.main(["--out", str(tmp_path), "--only", "bne_urbiq_scl_metal", "--scale", "0.0625", "--no-previews"])
    assert sorted(p.name for p in tmp_path.glob("*.png")) == [f"bne_urbiq_scl_metal.{r}.png" for r in
                                                                ("color", "data", "normal")]
    with pytest.raises(SystemExit):
        cli.main(["--out", str(tmp_path), "--only", "bne_urbiq_scl_nothing"])
