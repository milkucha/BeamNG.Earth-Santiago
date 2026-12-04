"""The golden fixtures (native/fixtures/, tools/golden.py) match what the Python reference gives now. A failure means
the engine or the pack changed: rerun tools/golden.py and commit the fixtures (the Rust port must follow)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "native" / "fixtures"
sys.path.insert(0, str(ROOT / "tools"))
import golden  # noqa: E402


@pytest.fixture(autouse=True)
def _complex_setup(monkeypatch):
    monkeypatch.setenv("BNE_URBIQ_OPEN", "on")
    monkeypatch.delenv("BNE_URBIQ_TEX", raising=False)
    monkeypatch.delenv("BNE_URBIQ_TIER", raising=False)


def test_fixtures_are_current():
    cls = json.loads((FIX / "classify.json").read_text(encoding="utf-8"))
    meshes = {r["id"]: r["meshes"] for r in json.loads((FIX / "mesh.json").read_text(encoding="utf-8"))["buildings"]}
    rows = cls["buildings"]
    drawn = [r for r in rows if r["design"] and not r["design"]["landmark"]]
    pick = drawn[:2] + drawn[2::25] + [r for r in rows if r["design"] is None][:1] + [r for r in rows if r["design"] and r["design"]["landmark"]][:1]
    assert len(pick) >= 8
    for r in pick:
        out = golden.run_one(r["input"], tuple(meshes.get(r["input"]["id"], {"full": 0})))
        assert out["design"] == r["design"], r["input"]["id"]
        assert out["lookups"] == r["lookups"], r["input"]["id"]
        assert out["mesh"] == meshes.get(r["input"]["id"], {}), r["input"]["id"]
