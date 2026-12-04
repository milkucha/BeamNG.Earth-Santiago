import xml.etree.ElementTree as ET

import yaml

from urbiq.space_kit import build, cap, pieces


def test_files_caps_and_determinism(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    kit = build(a)
    build(b)
    names = sorted(p.name for p in kit)
    files = sorted(f.name for f in a.iterdir())
    assert files == sorted([f"{n}.dae" for n in names] + ["kit.yaml", "main.materials.json"])
    for f in files:
        assert (a / f).read_bytes() == (b / f).read_bytes(), f
    groups = yaml.safe_load((a / "kit.yaml").read_text(encoding="utf-8"))["groups"]
    assert sorted(groups) == names
    for p in kit:
        assert p.near.triangles <= cap(p.name), p.name
        assert p.far.triangles <= p.near.triangles, p.name
        lo, hi = p.near.bounds()
        assert -.03 < lo[2] < 1e-6, p.name                  # stands on the ground at z=0 (feet may sink a little)
        assert groups[p.name]["height_m"] == p.height > 0
        root = ET.parse(a / f"{p.name}.dae").getroot()
        ns = "{http://www.collada.org/2005/11/COLLADASchema}"
        nodes = [n.get("name") for n in root.iter(ns + "node")]
        assert f"{p.name}48" in nodes and f"{p.name}2" in nodes
        assert (f"Colmesh_{p.name}-1" in nodes) == (p.col is not None)
        assert all(m.get("name").startswith("bne_urbiq_scl_kit_") for m in root.iter(ns + "material"))


def test_origin_conventions():
    kit = {p.name: p for p in pieces()}
    lo, hi = kit["scl_railing_park"].near.bounds()
    assert lo[0] > -.1 and abs(hi[0] - kit["scl_railing_park"].meta["length_m"]) < .1
    lo, hi = kit["scl_lamp_avenue"].near.bounds()
    assert lo[1] < -1.5 and hi[1] < .4                      # the arm reaches -y
