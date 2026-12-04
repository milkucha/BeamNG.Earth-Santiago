"""The two guards against an install whose buildings show "no texture" (3 Dec: a `git checkout` of upstream reset
textures.json, apply.py skipped the export as "unchanged", and none of our DDS were encoded)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "adapter"), str(ROOT / "tools")]
import apply  # noqa: E402
import play  # noqa: E402

SCL = Path("levels/beamng_earth/art/shapes/beamngEarth/scl")


def _mod(tmp_path):
    scl = tmp_path / "mod" / "beamng_earth" / SCL
    scl.mkdir(parents=True)
    ref = "/" + (SCL / "bne_urbiq_scl_x.color.dds").as_posix()
    (scl / "main.materials.json").write_text(json.dumps({"x": {"Stages": [{"baseColorMap": ref}, {}]}}))
    return scl, ref


def test_missing_textures_names_the_absent_dds(tmp_path):
    scl, ref = _mod(tmp_path)
    assert play.missing_textures(scl) == [ref]
    (scl / "bne_urbiq_scl_x.color.dds").write_bytes(b"DDS ")
    assert play.missing_textures(scl) == []


def test_sources_listed_needs_our_entries_in_textures_json(tmp_path):
    scl, ref = _mod(tmp_path)
    manifest = tmp_path / "mod" / "texture_sources" / "textures.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"textures": {}}))
    assert not apply._sources_listed(scl)          # reset by a checkout: the export must run again
    manifest.write_text(json.dumps({"textures": {ref.lstrip("/"): {}}}))
    assert apply._sources_listed(scl)
