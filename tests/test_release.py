"""A player install and the release zip carry no file of the names the private overlay had (docs/decisions/028)."""
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESTRICTED = {"known.json", "zones.json", "heritage.json"}


def _load(rel):
    spec = importlib.util.spec_from_file_location(Path(rel).stem, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod.__name__] = mod
    spec.loader.exec_module(mod)
    return mod


def _fake_root(tmp):
    """A tiny checkout: engine, pack, adapter, and stray private-named files inside the pack and under data/local."""
    files = {"urbiq/__init__.py": "", "packs/scl/rules.yaml": "a: 1\n", "packs/scl/local/known.json": "{}",
             "native/tables/rules.json": "{}", "adapter/santiago.py": 'SCL_HASH = "dev"\nRUST_HASH = "dev"\n',"adapter/space.py": "", "adapter/bridges.py": "",
             "adapter/metro.py": ""}
    files.update({f"data/local/scl/{n}": "{}" for n in RESTRICTED})
    for rel, text in files.items():
        (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp / rel).write_text(text)
    return tmp


def _install(apply, tmp):
    root, up = _fake_root(tmp / "root"), tmp / "up"
    (up / "server").mkdir(parents=True)
    apply.ROOT, apply.write_lua = root, lambda up: None
    apply.copy_code(up)
    return {p.name for p in (up / "server").rglob("*") if p.is_file()}, up / "server" / "packs" / "scl"


def test_install_carries_no_stray_private_files(tmp_path):
    apply = _load("adapter/apply.py")
    names, pack = _install(apply, tmp_path)
    assert not names & RESTRICTED and not (pack / "local").exists()


def test_release_zip_has_no_restricted_files_and_has_the_notices(tmp_path):
    release = _load("tools/release.py")
    names = release.build(tmp_path / "r.zip")
    import zipfile
    with zipfile.ZipFile(tmp_path / "r.zip") as z:
        assert z.namelist()[0].startswith("BeamNG.Earth-Santiago/")
    assert not [n for n in names if Path(n).name in RESTRICTED or "/sii/" in n or "/local/" in n]
    assert {"NOTICE.md", "README.md", "tools/play.py", "adapter/apply.py", "install.bat", "tools/install.ps1"} <= set(names)
    assert not [n for n in names if n.startswith(("data/", "out/", "upstream/", "pipeline/"))]


def test_nothing_restricted_is_tracked_by_git():
    tracked = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    assert not [f for f in tracked if Path(f).name in RESTRICTED or f.startswith("data/")]


def _in_zip(rel, names):
    return rel in names or any(n.startswith(rel.rstrip("/") + "/") for n in names)


def test_zip_has_what_the_install_reads(tmp_path):
    """Every ROOT-relative path adapter/apply.py and tools/play.py name (but the ones a player makes or clones:
    out/, upstream/, data/) is in the zip, and so is every tools/ module apply.py imports."""
    names = set(_load("tools/release.py").build(tmp_path / "r.zip"))
    need = set()
    for src in ("adapter/apply.py", "tools/play.py"):
        text = (ROOT / src).read_text(encoding="utf-8")
        for m in re.finditer(r'ROOT\s*/\s*"([^"]+)"((?:\s*/\s*"[^"]+")*)', text):
            rel = "/".join([m[1], *re.findall(r'"([^"]+)"', m[2])])
            if rel.split("/")[0] not in ("out", "upstream", "data"):
                need.add(rel)
        need |= {f"tools/{mod}.py" for mod in re.findall(r"^from (\w+) import", text, re.M)
                 if (ROOT / "tools" / f"{mod}.py").is_file()}
    assert {"native/tables", "tools/far_landmarks_patch.py", "packs/scl/space_kit", "adapter/space.py"} <= need
    assert not [r for r in sorted(need) if not _in_zip(r, names)]


def test_zip_licences_are_in():
    names = set(_load("tools/release.py").files())
    assert {"licenses/Apache-2.0.txt", "licenses/Foursquare-NOTICE.txt"} <= names


def test_adapter_imports_from_the_unzipped_release(tmp_path):
    """apply.py imports engine and tools code at load time: it must load with only the zip's files."""
    import zipfile
    _load("tools/release.py").build(tmp_path / "r.zip")
    zipfile.ZipFile(tmp_path / "r.zip").extractall(tmp_path / "x")
    root = tmp_path / "x" / "BeamNG.Earth-Santiago"
    subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, 'adapter'); import apply"],
                   cwd=root, check=True)


def test_textures_zip_has_each_recorded_source_and_its_png(tmp_path):
    """The ready-textures zip: the record, each WebP it lists, no PNG; a PNG changed since fails."""
    import hashlib
    import json
    import zipfile
    import pytest
    release = _load("tools/release.py")
    src, png = tmp_path / release.SCL_SOURCES, tmp_path / "out" / "textures" / "a.color.png"
    src.mkdir(parents=True), png.parent.mkdir(parents=True)
    png.write_bytes(b"png"), (src / "a.color.webp").write_bytes(b"webp")
    rel = "levels/beamng_earth/art/shapes/beamngEarth/scl/a.color.webp"
    (src / "export_hashes.json").write_text(json.dumps(
        {"encoder": 1, "files": {rel: hashlib.sha256(b"png").hexdigest() + ":color:6"}}))
    release.build_textures(tmp_path / "t.zip", tmp_path)
    top = "BeamNG.Earth-Santiago/"
    assert set(zipfile.ZipFile(tmp_path / "t.zip").namelist()) == {
        top + "upstream/mod/texture_sources/" + rel,
        top + release.SCL_SOURCES + "/export_hashes.json"}
    png.write_bytes(b"redrawn")
    with pytest.raises(SystemExit):
        release.build_textures(tmp_path / "t.zip", tmp_path)


def test_install_script_parses_and_names_the_pinned_tag_source():
    """The one-click installer (install.bat -> tools/install.ps1): a static check only, it is never run in tests."""
    import shutil
    ps = ROOT / "tools" / "install.ps1"
    assert "tools" + chr(92) + "install.ps1" in (ROOT / "install.bat").read_text(encoding="utf-8")
    text = ps.read_text(encoding="utf-8")
    assert "$ReleaseBase" in text and ".scl-tag" in text and "BeamNG.Earth/archive/refs/tags/$Tag.zip" in text
    assert "upstream:" in (ROOT / "config.yaml").read_text(encoding="utf-8")
    exe = shutil.which("powershell")
    if exe:
        cmd = ("$e=$null;$t=$null;[void][System.Management.Automation.Language.Parser]::ParseFile($env:PS_TO_PARSE,[ref]$t,[ref]$e);"
               "$e | % { $_.Message }; exit $e.Count")
        r = subprocess.run([exe, "-NoProfile", "-Command", cmd], capture_output=True, text=True,
                           env={**os.environ, "PS_TO_PARSE": str(ps)})
        assert r.returncode == 0, r.stdout


def test_play_bare_run_is_complex_unless_switches_are_set(tmp_path):
    play = _load("tools/play.py")
    assert play.default_setup({"PATH": "x"}) == "complex"
    assert play.default_setup({"BNE_URBIQ": "off"}) is None
    assert play.default_setup({"BNE_URBIQ_TEX": "v1"}) is None


def test_apply_resets_patched_files_without_git(tmp_path):
    """A source zip of BeamNG.Earth has no .git: the second run must see the files as upstream had them."""
    apply = _load("adapter/apply.py")
    (tmp_path / "config.yaml").write_text("upstream:\n  tag: v1\n")
    up = tmp_path / "up"
    (up / "server").mkdir(parents=True)
    f = up / "server" / "a.py"
    f.write_text("original\n")
    apply.ROOT = tmp_path
    apply.reset_files(up, ["server/a.py"])        # first run: keeps the original
    f.write_text("patched\n")
    apply.reset_files(up, ["server/a.py"])        # rerun: puts it back
    assert f.read_text() == "original\n"
    (tmp_path / "config.yaml").write_text("upstream:\n  tag: v2\n")
    f.write_text("a newer upstream\n")
    apply.reset_files(up, ["server/a.py"])        # a new tag: the copy is retaken
    assert f.read_text() == "a newer upstream\n"
