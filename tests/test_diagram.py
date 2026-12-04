import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import diagram  # noqa: E402


def test_diagrams_parse_and_edges_resolve():
    for name, (g, n, e) in diagram.DIAGRAMS.items():
        data = json.loads(json.dumps(diagram.excalidraw(g, n, e)))
        assert data["type"] == "excalidraw" and data["version"] == 2
        ids = {el["id"] for el in data["elements"]}
        assert len(ids) == len(data["elements"]), name
        for el in data["elements"]:
            if el["type"] == "arrow":
                assert el["startBinding"]["elementId"] in ids and el["endBinding"]["elementId"] in ids
            if el.get("containerId"):
                assert el["containerId"] in ids
        assert len(n) <= diagram.MAX_NODES
        assert all(s in set(g) | set(n) and d in set(g) | set(n) for s, d, _l, _t in e)


def test_main_does_not_overwrite_master(tmp_path, monkeypatch):
    monkeypatch.setattr(diagram, "OUT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["diagram.py"])
    diagram.main()
    f = next(tmp_path.glob("*.excalidraw"))
    f.write_text("hand edit")
    diagram.main()
    assert f.read_text() == "hand edit"
    monkeypatch.setattr(sys, "argv", ["diagram.py", "--force"])
    diagram.main()
    assert f.read_text() != "hand edit"
