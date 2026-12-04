"""Our exported textures become DDS the way upstream makes them (modtextures.py + earthfast): header, format, mips, texels."""
import os
import struct
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from urbiq.textures import export

UP = Path(os.environ.get("URBIQ_UPSTREAM", Path(__file__).resolve().parents[2] / "upstream"))
pytestmark = pytest.mark.skipif(not (UP / "modtextures.py").is_file() or not list((UP / "server").glob("earthfast*")),
                                reason="needs upstream with its native module (set URBIQ_UPSTREAM)")
DXGI = {"color": 99, "normal": 83, "data": 80}
M = "bne_urbiq_scl_plaster"


def test_exported_textures_build_to_dds(tmp_path, monkeypatch):
    pngs = tmp_path / "png"
    pngs.mkdir()
    rng = np.random.default_rng(1)
    base = np.repeat(np.repeat(rng.integers(0, 255, (16, 16, 3), np.uint8), 4, 0), 4, 1)
    for role in ("color", "normal"):
        Image.fromarray(base).save(pngs / f"{M}.{role}.png")
    monkeypatch.setattr(export, "materials", lambda vfs: {M: export.material(M, vfs)})
    mod = tmp_path / "mod" / "beamng_earth"
    export.export(export.default_dest(tmp_path / "mod"), pngs, webp_method=0)
    done = export.build_dds(mod, UP)
    assert len(done) == 2
    for rel in done:
        d = (mod / rel).read_bytes()
        assert d[:4] == b"DDS " and d[84:88] == b"DX10"
        h, w = struct.unpack_from("<2I", d, 12)
        mips = struct.unpack_from("<I", d, 28)[0]
        assert (h, w, mips) == (64, 64, 7)
        role = rel.split(".")[-2]
        assert struct.unpack_from("<I", d, 128)[0] == DXGI[role]
        if role in ("color", "normal"):          # BC7 / BC5 decode (Pillow) back to within block-coding error of the PNG
            with Image.open(mod / rel) as im:
                got = np.asarray(im.convert("RGB"), np.int16)
            ref = base.astype(np.int16)
            if role == "normal":                 # BC5 keeps x, y only
                got, ref = got[..., :2], ref[..., :2]
            assert np.abs(got - ref).mean() < 6
