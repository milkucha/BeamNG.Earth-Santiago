"""playbook/: skills have valid front matter, roles name real skills, and every repo path cited in backticks exists."""
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PB = ROOT / "playbook"
SKILLS = sorted(p.parent for p in PB.glob("skills/*/SKILL.md"))
ROLES = sorted(p for p in PB.glob("agents/*.md") if not p.name.startswith("_"))
DOCS = sorted(PB.rglob("*.md")) + [ROOT / "AGENTS.md"]

# Roots a cited path must start with to be checked. upstream/, data/, out/, .venv/ exist only in the main checkout.
CHECKED = ("urbiq/", "packs/", "tools/", "pipeline/", "adapter/", "native/", "docs/", "tests/", "playbook/", ".claude/")
# Placeholders and paths that are not files of this repo by design.
IGNORE = ("<", "*", "$", "NN", "{", "...", "docs/progress/")    # (the progress pictures are kept out of this repo)


def front(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path}: no front matter"
    return yaml.safe_load(text.split("---\n", 2)[1])


@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: p.name)
def test_skill_front_matter(skill):
    fm = front(skill / "SKILL.md")
    assert fm["name"] == skill.name
    assert fm.get("description", "").strip()
    assert len((skill / "SKILL.md").read_text(encoding="utf-8").splitlines()) < 300


@pytest.mark.parametrize("role", ROLES, ids=lambda p: p.stem)
def test_role_skills_exist(role):
    fm = front(role)
    assert fm["name"] == role.stem
    assert fm["skills"] and fm["writes"]
    names = {s.name for s in SKILLS}
    assert set(fm["skills"]) <= names, set(fm["skills"]) - names


def test_every_skill_has_a_role():
    used = {s for r in ROLES for s in front(r)["skills"]}
    assert {s.name for s in SKILLS} <= used, {s.name for s in SKILLS} - used


@pytest.mark.parametrize("role", ROLES, ids=lambda p: p.stem)
def test_role_writes_are_in_the_pack_layout(role):
    layout = (PB / "skills" / "pack-format" / "SKILL.md").read_text(encoding="utf-8")
    for w in front(role)["writes"]:
        if w.startswith("packs/<id>/"):
            top = w.removeprefix("packs/<id>/").split("/")[0].split(" ")[0]
            assert f"`{top}" in layout or f" {top}" in layout, f"{w}: not in pack-format's layout"


def test_claude_stubs_in_sync():
    import subprocess
    import sys
    assert subprocess.run([sys.executable, str(ROOT / "tools" / "sync_skills.py"), "--check"]).returncode == 0
    names = {s.name for s in SKILLS}
    assert {p.name for p in (ROOT / ".claude" / "skills").iterdir()} <= names


def cited(text: str):
    for span in re.findall(r"`([^`\n]+)`", text):
        for tok in span.split():
            tok = tok.replace("\\", "/").strip("(),;:'\"")
            if tok.startswith(CHECKED) and not any(m in tok for m in IGNORE):
                yield tok.split("#")[0].split("::")[0]


def test_cited_paths_exist():
    missing = []
    for doc in DOCS:
        for p in cited(doc.read_text(encoding="utf-8")):
            # A bare prefix such as `docs/decisions/018` names the file that starts with it.
            if not (ROOT / p).exists() and not list((ROOT / p).parent.glob((ROOT / p).name + "*")):
                missing.append(f"{doc.relative_to(ROOT)}: {p}")
    assert not missing, "\n".join(missing)


def test_cited_finds_paths():
    assert list(cited("run `tools\\check.py` and `packs/<id>/x`")) == ["tools/check.py"]
