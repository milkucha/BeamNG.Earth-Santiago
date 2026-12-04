"""tools/rename_textures.py: the built textures and their records move to the bne_urbiq_scl_ names, nothing else."""
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("rename_textures", Path(__file__).resolve().parents[1] / "tools" / "rename_textures.py")
rt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rt)

SCL = "levels/beamng_earth/art/shapes/beamngEarth/scl"


def _tree(tmp_path):
    tex, src = tmp_path / "textures", tmp_path / "texture_sources"
    tex.mkdir()
    (tex / "bne_scl_apt_a.color.png").write_bytes(b"png")
    (tex / "other.png").write_bytes(b"x")
    (src / SCL).mkdir(parents=True)
    (src / SCL / "bne_scl_apt_a.color.webp").write_bytes(b"webp")
    (src / SCL / "export_hashes.json").write_text(json.dumps({"encoder": 1, "files": {
        f"{SCL}/bne_scl_apt_a.color.webp": "abc:color:6"}}), encoding="utf-8")
    (src / "textures.json").write_text(json.dumps({"_": "doc", "textures": {
        f"{SCL}/bne_scl_apt_a.color.dds": {"source": f"{SCL}/bne_scl_apt_a.color.webp", "format": "BC7_SRGB"},
        "levels/other/bne_scl_not_ours.dds": {"source": "levels/other/x.webp"}}}), encoding="utf-8")
    return tex, src


def test_dry_run_changes_nothing_and_apply_renames_files_and_records(tmp_path):
    tex, src = _tree(tmp_path)
    assert rt.run(tex, src, False) == {"png": 1, "webp": 1, "records": 2}
    assert (tex / "bne_scl_apt_a.color.png").exists()
    rt.run(tex, src, True)
    assert (tex / "bne_urbiq_scl_apt_a.color.png").read_bytes() == b"png" and (tex / "other.png").exists()
    assert (src / SCL / "bne_urbiq_scl_apt_a.color.webp").read_bytes() == b"webp"
    assert json.loads((src / SCL / "export_hashes.json").read_text())["files"] == {
        f"{SCL}/bne_urbiq_scl_apt_a.color.webp": "abc:color:6"}
    tj = json.loads((src / "textures.json").read_text())["textures"]
    assert tj[f"{SCL}/bne_urbiq_scl_apt_a.color.dds"]["source"] == f"{SCL}/bne_urbiq_scl_apt_a.color.webp"
    assert rt.run(tex, src, True) == {"png": 0, "webp": 0, "records": 0}          # (nothing left: safe to run twice)
