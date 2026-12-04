import json

import yaml

from urbiq import pack
from urbiq.space_kit import trees


def test_files_caps_and_determinism(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    ra, rb = trees.build(a), trees.build(b)
    sp = trees.spec()
    for name, s in sp.items():
        assert (a / f"{name}.dae").read_bytes() == (b / f"{name}.dae").read_bytes(), name
        near, mid, far = ra["triangles"][name]
        caps = s["lods"]
        assert near <= caps[0] and mid <= caps[1] and far <= caps[2], name
        assert far < mid < near, name
        text = (a / f"{name}.dae").read_text(encoding="utf-8")
        for node in (f"{name}_a1000", f"{name}_a600", f"{name}_a200", "bb_autobillboard25", f"Colmesh_{name}_a-1"):
            assert f'name="{node}"' in text, (name, node)
    for tex in ("bark_plane", "bark_jacaranda", "leaf_plane", "leaf_jacaranda", "bloom_jacaranda"):
        assert (a / f"{tex}.color.png").read_bytes() == (b / f"{tex}.color.png").read_bytes()
    assert ra["materials"] == rb["materials"]
    leaf = ra["materials"]["bne_urbiq_scl_tree_leaf_plane"]
    assert leaf["alphaTest"] and leaf["doubleSided"] and (a / "leaf_plane.data.png").is_file()


def test_heights_match_the_catalog():
    """trees.yaml's heights are the variants' (the catalog picks the variant nearest a tree's height)."""
    groups = yaml.safe_load((pack.root() / "space/trees.yaml").read_text(encoding="utf-8"))["groups"]
    sp = trees.spec()
    for g in ("scl_plane", "scl_jacaranda"):
        assert len(groups[g]) >= 3
        for path, h in groups[g]:
            assert sp[path.rsplit("/", 1)[1]]["height"] == h
    assert all(8 <= sp[n]["height"] <= 14 for n in sp if "jacaranda" in n)
    assert all(9 <= sp[n]["height"] <= 30 for n in sp if "plane" in n)


def test_variants_stand_at_their_height():
    for name, s in trees.spec().items():
        lods, col, _ = trees.build_variant(name, s, trees.skeleton(name))
        lo, hi = lods[0][1].bounds()
        assert abs(hi[2] - s["height"]) < .08 * s["height"] and lo[2] > -.05, name
        assert col.triangles >= 8
        json.dumps(trees.materials(["bark_plane"]))
