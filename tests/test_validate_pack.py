"""tools/validate_pack.py: packs/scl passes; broken copies fail for the right reason; the scaffold is incomplete."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import validate_pack as vp  # noqa: E402

SCL = ROOT / "packs" / "scl"


@pytest.fixture
def pack(tmp_path):
    """A small copy of packs/scl: the files the validator reads."""
    p = tmp_path / "scl"
    p.mkdir()
    for f in ("area.yaml", "area.json", "rules.yaml", "tiers.yaml"):
        shutil.copy(SCL / f, p / f)
    for d in ("archetypes", "sheets", "landmarks"):
        shutil.copytree(SCL / d, p / d)
    return p


def test_scl_passes():
    rep = vp.validate(SCL)
    assert not rep.invalid and not rep.missing


def test_copy_passes(pack):
    assert vp.validate(pack).invalid == []


def test_private_file(pack):
    (pack / "known.json").write_text("{}")
    assert any("known.json" in m for m in vp.validate(pack).invalid)


def test_unknown_archetype_in_rules(pack):
    t = (pack / "rules.yaml").read_text(encoding="utf-8").replace("parish_church", "no_such_archetype", 1)
    (pack / "rules.yaml").write_text(t, encoding="utf-8")
    assert any("no_such_archetype" in m for m in vp.validate(pack).invalid)


def test_missing_band(pack):
    f = pack / "archetypes" / "casa_50s.yaml"
    f.write_text(f.read_text(encoding="utf-8").replace("c50_side", "c50_gone"), encoding="utf-8")
    assert any("c50_gone" in m for m in vp.validate(pack).invalid)


def test_bad_landmark(pack):
    (pack / "landmarks" / "bahai.yaml").write_text("name: x\n", encoding="utf-8")
    assert any("bahai.yaml" in m for m in vp.validate(pack).invalid)


def test_no_licence_note(pack):
    (pack / "area.json").write_text('{"type": "FeatureCollection", "features": []}', encoding="utf-8")
    assert any("licence" in m for m in vp.validate(pack).invalid)


def test_scaffold_is_incomplete(tmp_path):
    p = tmp_path / "xyz"
    (p / "archetypes").mkdir(parents=True)
    (p / "sheets").mkdir()
    (p / "landmarks").mkdir()
    rep = vp.validate(p)
    assert any("rules.yaml" in m for m in rep.missing)
    assert vp.main([str(p)]) in (1, 2)       # licence note is also missing: invalid beats incomplete


def test_guard(tmp_path):
    def git(*a):
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)
    git("init", "-q")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    (tmp_path / "packs" / "x").mkdir(parents=True)
    (tmp_path / "urbiq").mkdir()
    (tmp_path / "packs" / "x" / "a.txt").write_text("1")
    (tmp_path / "urbiq" / "e.py").write_text("1")
    git("add", ".")
    git("commit", "-qm", "base")
    (tmp_path / "packs" / "x" / "a.txt").write_text("2")
    rep = vp.Report()
    cwd = Path.cwd()
    import os
    os.chdir(tmp_path)
    try:
        vp.guard(tmp_path / "packs" / "x", "HEAD", rep)
        assert rep.invalid == []
        (tmp_path / "urbiq" / "e.py").write_text("2")
        vp.guard(tmp_path / "packs" / "x", "HEAD", rep)
    finally:
        os.chdir(cwd)
    assert any("urbiq/e.py" in m for m in rep.invalid)
