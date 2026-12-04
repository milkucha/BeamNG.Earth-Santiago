"""packs/scl/archetypes/ and packs/scl/sheets/ agree with each other; their loaders reject malformed files."""
import shutil

import pytest
import yaml

from urbiq import atlas, design


def test_every_band_and_material_an_archetype_names_exists():
    mats = set(atlas.materials())
    arch = design.archetypes()
    assert arch and list(arch) == sorted(arch)
    for name, a in arch.items():
        for f in a["families"]:
            for key in design.LISTS:
                for ref in f.get(key) or []:
                    if ref.startswith("@"):
                        assert atlas.tile(ref[1:]), (name, ref)
                    else:
                        assert atlas.band(ref), (name, ref)
        assert a["wall"] in mats, name
        for mat, tints in a["roof_look"]:
            assert mat in mats and tints, name
        assert a["palette"] and 1 <= a["floors"][0] <= a["floors"][1], name
        assert abs(sum(w for _, w in a["roof"]) - 1.0) < 1e-9, name


def test_archetype_files_are_one_per_archetype():
    files = sorted(p.stem for p in design.ARCHETYPES_DIR.glob("*.yaml"))
    assert files == list(design.archetypes())
    assert not (atlas.ASSETS / "archetypes.yaml").exists() and not (atlas.ASSETS / "sheets.yaml").exists()


def test_bands_fill_their_slots():
    b = atlas.band("neo_upper")
    assert b.material == "bne_urbiq_scl_facade_old" and b.v == (1 - 4 / 8, 1 - 3 / 8) and b.bay_m == 4.0


# ------------------------------------------------------------------------------------------------ materials order

def test_materials_keep_the_shipped_order():
    assert atlas.materials()[:len(atlas.SHIPPED)] == atlas.SHIPPED
    assert set(atlas.materials()) == {p.stem for p in atlas.SHEETS_DIR.glob("bne_urbiq_scl_*.yaml")} | set(
        m for p in atlas.SHEETS_DIR.glob("tiles*.yaml") for m in yaml.safe_load(p.read_text(encoding="utf-8"))["tiles"])


def _sheet(tmp_path, name, bands):
    (tmp_path / f"{name}.yaml").write_text(yaml.safe_dump({"kind": "bands", "bands": bands}, sort_keys=False),
                                           encoding="utf-8")


def _band(**kw):
    return {"h_m": 3.0, "w_m": 12.0, "bays": 4, **kw}


def test_new_materials_come_after_the_shipped_ones_sorted(tmp_path):
    for p in atlas.SHEETS_DIR.glob("*.yaml"):
        shutil.copy(p, tmp_path / p.name)
    _sheet(tmp_path, "bne_urbiq_scl_zz_new", {"zz_a": _band()})
    _sheet(tmp_path, "bne_urbiq_scl_aa_new", {"aa_a": _band(), "aa_b": _band()})
    s = atlas.load_sheets(tmp_path)
    assert tuple(s) == atlas.SHIPPED + tuple(sorted(set(s) - set(atlas.SHIPPED)))
    assert {"bne_urbiq_scl_aa_new", "bne_urbiq_scl_zz_new"} <= set(s)
    bands = atlas.bands_of(s)
    for name in atlas.sheets()["bne_urbiq_scl_facade_old"]["bands"]:        # nothing shipped moves
        assert bands[name] == atlas.band(name)
    assert (bands["aa_b"].material, bands["aa_b"].slot) == ("bne_urbiq_scl_aa_new", 1)


def test_sheet_errors(tmp_path):
    _sheet(tmp_path, "bne_urbiq_scl_full", {f"b{i}": _band() for i in range(atlas.SLOTS + 1)})
    with pytest.raises(ValueError, match="more than 8 bands"):
        atlas.bands_of(atlas.load_sheets(tmp_path))
    (tmp_path / "bne_urbiq_scl_full.yaml").unlink()
    _sheet(tmp_path, "bne_urbiq_scl_one", {"same": _band()})
    _sheet(tmp_path, "bne_urbiq_scl_two", {"same": _band()})
    with pytest.raises(ValueError, match="same is also on"):
        atlas.bands_of(atlas.load_sheets(tmp_path))
    (tmp_path / "bne_urbiq_scl_two.yaml").unlink()
    _sheet(tmp_path, "bne_urbiq_scl_two", {"nobays": {"h_m": 3.0, "w_m": 12.0}})
    with pytest.raises(ValueError, match="nobays needs h_m, w_m and bays"):
        atlas.bands_of(atlas.load_sheets(tmp_path))
    (tmp_path / "bne_urbiq_scl_two.yaml").unlink()
    (tmp_path / "junk.yaml").write_text("kind: other\n", encoding="utf-8")
    with pytest.raises(ValueError, match="junk.yaml"):
        atlas.load_sheets(tmp_path)
    (tmp_path / "junk.yaml").write_text("tiles:\n  bne_urbiq_scl_one: {m: [1, 1]}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="bne_urbiq_scl_one is defined twice"):
        atlas.load_sheets(tmp_path)


# ------------------------------------------------------------------------------------------------ archetype checks

def _arch(**fam):
    a = {k: v for k, v in design.archetypes()["neoclassic"].items()}
    a["families"] = [{"name": "default", "weight": 1.0, "ground": ["neo_ground"], "upper": ["neo_upper"],
                      "top": None, "side": None, **fam}]
    return a


@pytest.mark.parametrize("fam, msg", [
    ({"upper": ["mod_punched", "mod_ribbon"]}, "share bays, w_m and h_m"),         # 4 bays and 3 bays
    ({"upper": ["neo_upper", "midrise_balcony"]}, "share bays, w_m and h_m"),      # 4.0 m and 2.7 m high
    ({"side": ["house_window", "midrise_plain"]}, "share bays, w_m and h_m"),
    ({"upper": ["@bne_urbiq_scl_glass", "neo_upper"]}, "mixes a @tile"),
    ({"side": ["neo_upper", "@bne_urbiq_scl_glass"]}, "mixes a @tile"),
    ({"upper": ["no_such_band"]}, "not a band"),
    ({"upper": ["@bne_urbiq_scl_nothing"]}, "not a tile material"),
    ({"upper": []}, "non-empty list"),
    ({"ground": None}, "`ground` must be a non-empty list"),
    ({"top": []}, "`top` must be a non-empty list of band names or null"),
    ({"weight": 0}, "weight"),
    ({"colour": "x"}, "unknown key"),
])
def test_family_errors(fam, msg):
    with pytest.raises(ValueError, match=msg):
        design.validate("probe", _arch(**fam))


def test_archetype_errors(tmp_path):
    a = _arch()
    design.validate("probe", a)                                     # the probe itself is valid
    with pytest.raises(ValueError, match="layout v1"):
        design.validate("probe", {**a, "upper": ["neo_upper"]})
    with pytest.raises(ValueError, match="missing field.*families"):
        design.validate("probe", {k: v for k, v in a.items() if k != "families"})
    with pytest.raises(ValueError, match="non-empty list"):
        design.validate("probe", {**a, "families": []})
    with pytest.raises(ValueError, match="used twice"):
        design.validate("probe", {**a, "families": a["families"] * 2})
    bad = {**a, "families": [{**a["families"][0], "upper": ["mod_punched", "mod_ribbon"]}]}
    (tmp_path / "broken.yaml").write_text(yaml.safe_dump(bad), encoding="utf-8")
    with pytest.raises(ValueError, match=r"archetypes/broken\.yaml: family default"):
        design.load_archetypes(tmp_path)
