"""urbiq/pack.py: where the pack is, and how its code folders are added to the engine."""
from urbiq import atlas, pack


def test_the_pack_is_packs_scl_and_the_engine_reads_it():
    assert pack.root() == pack.ROOT / "packs" / "scl" == atlas.ASSETS
    assert (pack.root() / "rules.yaml").is_file() and (pack.root() / "code" / "landmarks").is_dir()
    assert not (pack.ROOT / "scl").exists()


def test_extend_adds_the_packs_code_folder_once(tmp_path, monkeypatch):
    monkeypatch.setattr(pack, "ROOT", tmp_path)
    (tmp_path / "packs" / "scl" / "code" / "bands").mkdir(parents=True)
    path = ["engine"]
    pack.extend(path, "bands")
    pack.extend(path, "bands")
    pack.extend(path, "no_such_folder")
    assert path == ["engine", str(tmp_path / "packs" / "scl" / "code" / "bands")]
