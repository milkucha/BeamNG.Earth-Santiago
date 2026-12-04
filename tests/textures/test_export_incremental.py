"""The texture export encodes again only the PNGs whose content changed (urbiq/textures/export.py, export_hashes.json)."""
import json
import os

import numpy as np
import pytest
from PIL import Image

from urbiq.textures import export

MATS = ("bne_urbiq_scl_plaster", "bne_urbiq_scl_metal")         # tiles: a colour and a normal map each


@pytest.fixture
def setup(tmp_path, monkeypatch):
    pngs = tmp_path / "png"
    pngs.mkdir()
    rng = np.random.default_rng(1)
    for m in MATS:
        for role in ("color", "normal"):
            Image.fromarray(rng.integers(0, 255, (16, 16, 3), np.uint8)).save(pngs / f"{m}.{role}.png")
    names = list(MATS)
    monkeypatch.setattr(export, "materials", lambda vfs: {m: export.material(m, vfs) for m in names})
    lines = []

    def run():
        lines.clear()
        export.export(export.default_dest(tmp_path / "mod"), pngs, webp_method=0, log=lines.append)
        return lines[-1]

    return tmp_path / "mod" / "texture_sources", pngs, names, run


def _webps(src):
    return sorted(p.relative_to(src).as_posix() for p in src.rglob("*.webp"))


def test_only_changed_pngs_are_encoded_again(setup):
    src, pngs, names, run = setup
    assert run() == "textures: 4 encoded, 0 unchanged, 0 removed"
    first = {p: (src / p).stat().st_mtime_ns for p in _webps(src)}
    assert len(first) == 4
    assert run() == "textures: 0 encoded, 4 unchanged, 0 removed"
    assert {p: (src / p).stat().st_mtime_ns for p in _webps(src)} == first

    png = pngs / "bne_urbiq_scl_metal.color.png"                          # new content: that one again
    Image.fromarray(np.full((16, 16, 3), 200, np.uint8)).save(png)
    assert run() == "textures: 1 encoded, 3 unchanged, 0 removed"
    with Image.open(next(src.rglob("bne_urbiq_scl_metal.color.webp"))) as im:
        assert np.asarray(im.convert("RGB")).min() == 200

    st = png.stat()                                                 # a new mtime alone: nothing
    os.utime(png, ns=(st.st_atime_ns, st.st_mtime_ns + 10 ** 9))
    assert run() == "textures: 0 encoded, 4 unchanged, 0 removed"

    next(src.rglob("bne_urbiq_scl_plaster.normal.webp")).unlink()         # an output gone: made again
    assert run() == "textures: 1 encoded, 3 unchanged, 0 removed"


def test_outputs_of_a_material_no_longer_exported_are_removed(setup):
    src, pngs, names, run = setup
    run()
    names.remove("bne_urbiq_scl_metal")
    assert run() == "textures: 0 encoded, 2 unchanged, 2 removed"
    assert all("bne_urbiq_scl_metal" not in p for p in _webps(src))
    manifest = json.loads((src / "textures.json").read_text(encoding="utf-8"))["textures"]
    assert manifest and all("bne_urbiq_scl_metal" not in k for k in manifest)
    mats = json.loads(next((src.parent / "beamng_earth").rglob("main.materials.json")).read_text(encoding="utf-8"))
    assert set(mats) == {"bne_urbiq_scl_plaster"}


def test_a_lost_or_older_record_encodes_everything(setup):
    src, pngs, names, run = setup
    run()
    rec = next(src.rglob(export.HASHES))
    data = json.loads(rec.read_text(encoding="utf-8"))
    rec.write_text(json.dumps(dict(data, encoder=export.ENCODER - 1)), encoding="utf-8")
    assert run() == "textures: 4 encoded, 0 unchanged, 0 removed"
    rec.write_text("not json", encoding="utf-8")
    assert run() == "textures: 4 encoded, 0 unchanged, 0 removed"


def test_recorded_webp_without_its_png_is_kept(setup):
    """The ready-textures zip has no PNGs: a recorded WebP counts as unchanged; one not recorded still needs its PNG."""
    src, pngs, names, run = setup
    run()
    for p in pngs.glob("*.png"):
        p.unlink()
    assert run() == "textures: 0 encoded, 4 unchanged, 0 removed"
    assert len(_webps(src)) == 4
    next(src.rglob("bne_urbiq_scl_metal.normal.webp")).unlink()
    with pytest.raises(FileNotFoundError):
        run()
