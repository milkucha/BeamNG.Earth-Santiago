"""The v2 architecture diagrams parse and every arrow joins existing elements."""
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

D = Path(__file__).resolve().parent.parent / "docs" / "diagrams" / "v2"
NAMES = ["sources_layers", "agents_layers"]


@pytest.mark.parametrize("name", NAMES)
def test_diagram(name):
    els = json.loads((D / f"{name}.excalidraw").read_text(encoding="utf-8"))["elements"]
    ids = {e["id"] for e in els}
    assert len(ids) == len(els)
    arrows = [e for e in els if e["type"] == "arrow"]
    assert arrows
    for a in arrows:
        assert a["startBinding"]["elementId"] in ids and a["endBinding"]["elementId"] in ids, a["id"]
    ET.parse(D / f"{name}.svg")
