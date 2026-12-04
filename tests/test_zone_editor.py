"""tools/zone_editor.py data and the page's own logic (tools/zone_editor.html, run with node): every mix sums to 1,
exporting with no edits (or with every row set to its own mix) gives an empty patch, an edit gives a patch, and the
page's neighbourhood weights equal urbiq.neighbourhood.weight."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import zone_editor  # noqa: E402

NODE = r"""
const fs = require("fs");
const html = fs.readFileSync(process.argv[1], "utf8"), data = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
eval(html.split("// LOGIC-BEGIN")[1].split("// LOGIC-END")[0] + "; globalThis.L = {exportPatch, weight, round2, setWeight};");
const empty = { rows: {}, nb: {}, notes: {} };
const own = { rows: {}, nb: {}, notes: {} };
data.entries.forEach((e, i) => e.rows.forEach(r => own.rows[i + "|" + r.key] = { ...r.mix }));
data.zones.filter(z => z.kind === "nb").forEach(z => own.nb[z.id] = { type: z.type, era: z.era, floors: z.floors, materials: z.materials });
const e0 = data.entries[0], r0 = e0.rows[0], ks = Object.keys(r0.mix);
const edit = { rows: { ["0|" + r0.key]: L.setWeight(r0.mix, ks[0], 0.5) }, nb: {}, notes: {} };
const w = {};
for (const z of data.zones.filter(z => z.kind === "nb")) for (const a of data.archetypes) w[z.id + "|" + a.name] = L.weight(data, a.name, z);
const r2 = L.round2({ a: 0.333, b: 0.333, c: 0.334 });
console.log(JSON.stringify({ empty: L.exportPatch(data, empty), own: L.exportPatch(data, own), edit: L.exportPatch(data, edit), w, r2 }));
"""


@pytest.fixture(scope="module")
def data():
    return zone_editor.build()


def test_every_mix_sums_to_one(data):
    assert len(data["zones"]) >= 100 and len(data["archetypes"]) == 21
    names = {a["name"] for a in data["archetypes"]}
    for e in data["entries"]:
        for r in e["rows"]:
            assert abs(sum(r["mix"].values()) - 1) < 1e-4, (e["id"], r["key"])
            assert set(r["mix"]) <= names
    for z in data["zones"]:
        assert 0 <= z["entry"] < len(data["entries"])
    assert abs(sum(data["heritage"]["pick"].values()) - 1) < 1e-4


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_page_logic_round_trip_and_weights(data, tmp_path):
    from urbiq import neighbourhood
    p = tmp_path / "d.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    r = subprocess.run(["node", "-e", NODE, str(ROOT / "tools" / "zone_editor.html"), str(p)], capture_output=True,
                       text=True)
    assert r.returncode == 0, r.stderr
    got = json.loads(r.stdout)
    assert got["empty"] == "" and got["own"] == ""            # no edits, or every row set to itself: an empty patch
    assert "rules.yaml" in got["edit"] and "id: " + data["entries"][0]["id"] in got["edit"]
    assert abs(sum(got["r2"].values()) - 1) < 1e-9
    for z in (z for z in data["zones"] if z["kind"] == "nb"):
        for a in data["archetypes"]:
            nb = {"era": z["era"], "floors": z["floors"], "materials": z["materials"]}
            assert got["w"][z["id"] + "|" + a["name"]] == pytest.approx(neighbourhood.weight(a["name"], nb), abs=1e-9)
