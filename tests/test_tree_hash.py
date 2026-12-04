"""adapter/apply.py tree_hash (SCL_HASH, part of upstream's tile cache key): docs don't change it, code and assets do."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("urbiq_apply_test", ROOT / "adapter" / "apply.py")
apply = importlib.util.module_from_spec(spec)
spec.loader.exec_module(apply)


def test_readme_edit_keeps_the_hash_but_code_and_assets_change_it(tmp_path):
    files = {"README.md": "a", "m.py": "x = 1", "assets/a.yaml": "k: 1", "assets/b.json": "{}"}
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(exist_ok=True)
        (tmp_path / rel).write_text(text, encoding="utf-8")
    base = apply.tree_hash(tmp_path)
    (tmp_path / "README.md").write_text("changed", encoding="utf-8")
    (tmp_path / "assets" / "NOTES.md").write_text("new", encoding="utf-8")
    assert apply.tree_hash(tmp_path) == base
    for rel in ("m.py", "assets/a.yaml", "assets/b.json"):
        (tmp_path / rel).write_text("changed", encoding="utf-8")
        assert apply.tree_hash(tmp_path) != base, rel
        (tmp_path / rel).write_text(files[rel], encoding="utf-8")
        assert apply.tree_hash(tmp_path) == base
