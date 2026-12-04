"""The A/B switches (urbiq/switches.py): BNE_URBIQ_TEX=v1 and BNE_URBIQ_KIT=generic, off by default
(BNE_URBIQ_KIT's effect on the public space: test_ab_kit.py)."""
import numpy as np
import pytest

from urbiq import area, atlas, classify, design, frontwall, switches
from urbiq.model import Building
from urbiq.textures import night, sheets
from urbiq.textures import bands as B

LA_MONEDA = (-33.4429, -70.6506)
NUNOA = (-33.4569, -70.5978)
V1_SHEETS = ("bne_urbiq_scl_v1_facade_old", "bne_urbiq_scl_v1_facade_mod", "bne_urbiq_scl_v1_facade_apt", "bne_urbiq_scl_v1_facade_low")
SWAPPED = ("brutalist_slab", "colonial_row", "commercial_low", "galpon", "glass_tower", "highrise_res", "midrise_res",
           "modern_continuous", "neoclassic", "rowhouse_1900", "social_block", "suburban_house")


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.delenv("BNE_URBIQ_TEX", raising=False)
    monkeypatch.delenv("BNE_URBIQ_KIT", raising=False)
    monkeypatch.delenv("BNE_URBIQ_OPEN", raising=False)
    monkeypatch.delenv("BNE_URBIQ_RUST", raising=False)


def test_switches_default_off(monkeypatch):
    assert switches.texture_set() == "current" and switches.kit() == "santiago"
    assert switches.active() == {}
    monkeypatch.setenv("BNE_URBIQ_TEX", "V1")
    monkeypatch.setenv("BNE_URBIQ_KIT", "Generic")
    assert switches.texture_set() == "v1" and switches.kit() == "generic"
    assert switches.active() == {"BNE_URBIQ_TEX": "v1", "BNE_URBIQ_KIT": "generic"}
    monkeypatch.setenv("BNE_URBIQ_TEX", "current")
    monkeypatch.setenv("BNE_URBIQ_KIT", "santiago")
    assert switches.active() == {}


def test_rust_switch_needs_the_open_setup(monkeypatch):
    monkeypatch.setenv("BNE_URBIQ_RUST", "on")
    assert not switches.rust() and switches.active() == {}      # (not the open setup: Python only)
    monkeypatch.setenv("BNE_URBIQ_OPEN", "on")
    assert switches.rust() and switches.active() == {"BNE_URBIQ_OPEN": "on", "BNE_URBIQ_RUST": "on"}
    monkeypatch.setenv("BNE_URBIQ_TEX", "v1")
    assert not switches.rust()                                  # (the simple tier's v1 archetypes: Python only)
    monkeypatch.delenv("BNE_URBIQ_TEX")
    monkeypatch.delenv("BNE_URBIQ_RUST")
    assert not switches.rust()


# --------------------------------------------------------------------------------------------- BNE_URBIQ_TEX=v1

def _building(seed, floors=None, **kw):
    ring = np.array([[0, 0], [14, 0], [14, 22], [0, 22]], float)
    return Building(ring=ring, lat=-33.44, lon=-70.65, seed=seed, floors=floors, **kw)


def test_v1_sheets_keep_the_v1_layout():
    for mat in V1_SHEETS:
        old = atlas.sheets()[mat.replace("bne_urbiq_scl_v1_", "bne_urbiq_scl_")]["bands"]
        new = atlas.sheets()[mat]["bands"]
        assert list(new) == ["v1_" + n for n in old]
        for n, b in old.items():
            assert {k: new["v1_" + n][k] for k in ("h_m", "w_m", "bays")} == {k: b[k] for k in ("h_m", "w_m", "bays")}
            assert "v1_" + n in B.DRAW
            assert sheets.seed_names(mat, "v1_" + n) == sheets.seed_names(mat.replace("bne_urbiq_scl_v1_", "bne_urbiq_scl_"), n)
            assert night.kind_of(mat, "v1_" + n) == night.kind_of(mat.replace("bne_urbiq_scl_v1_", "bne_urbiq_scl_"), n)
    assert sheets.seed_names("bne_urbiq_scl_facade_old", "neo_ground") == ("bne_scl_facade_old", "neo_ground")      # (seeds keep the pre-rename names: urbiq.textures.noise.seed_name)


def test_v1_materials_come_last():
    mats = atlas.materials()
    assert mats[-4:] == tuple(sorted(V1_SHEETS))


def test_v1_archetypes_are_the_frozen_v1_set_on_the_v1_sheets():
    from tests.conftest import V1
    frozen = design.load_archetypes(V1 / "archetypes")
    v1 = design.archetypes_v1()
    assert tuple(sorted(v1)) == SWAPPED == tuple(sorted(frozen))
    for name, a in v1.items():
        f = frozen[name]
        for k in design.FIELDS:
            if k != "families":
                assert a[k] == f[k], (name, k)
        for fa, ff in zip(a["families"], f["families"], strict=True):
            for key in design.LISTS:
                want = [r if r is None or r.startswith("@") else "v1_" + r for r in (ff.get(key) or [])] or None
                assert (fa.get(key) or None) == want, (name, key)
                for r in fa.get(key) or ():
                    assert r.startswith("@") or atlas.band(r).material in V1_SHEETS


@pytest.mark.parametrize("name", SWAPPED)
def test_v1_design_wears_the_v1_bands(name, monkeypatch):
    for i in range(12):
        b = _building(i / 12 + 0.013, floors=None if i % 2 else 4)
        cur = design.make(name, b)
        monkeypatch.setenv("BNE_URBIQ_TEX", "v1")
        d = design.make(name, b)
        monkeypatch.delenv("BNE_URBIQ_TEX")
        assert d.archetype == name and d.seed == cur.seed
        for band in (d.ground_band, d.upper_band, d.top_band, d.side_band, *d.upper_bands, *(d.side_bands or ())):
            assert band is None or band.startswith("@") or atlas.band(band).material in V1_SHEETS
        assert d.extras["fw_family"] == cur.family
        assert "fw_family" not in cur.extras
        assert design.make(name, b) == cur          # (unset again: as before)


def test_v1_leaves_the_other_archetypes(monkeypatch):
    b = _building(0.37, floors=3)
    others = [n for n in design.archetypes() if n not in SWAPPED]
    assert others
    before = [design.make(n, b) for n in others]
    monkeypatch.setenv("BNE_URBIQ_TEX", "v1")
    assert [design.make(n, b) for n in others] == before


def test_front_walls_keep_the_current_family(monkeypatch):
    seen = 0
    for i in range(60):
        b = _building(i / 60 + 0.001, floors=1)
        cur = design.make("suburban_house", b, "providencia")
        monkeypatch.setenv("BNE_URBIQ_TEX", "v1")
        d = design.make("suburban_house", b, "providencia")
        monkeypatch.delenv("BNE_URBIQ_TEX")
        assert frontwall.style_of(d) == frontwall.style_of(cur)
        seen += frontwall.style_of(cur) is not None
    assert seen > 10


def test_play_setups_set_only_their_switches(monkeypatch):
    import sys
    from pathlib import Path
    monkeypatch.setenv("LOCALAPPDATA", str(Path.home()))
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    sys.modules.pop("play", None)
    import play
    base = {"PATH": "x", "BNE_URBIQ_TEX": "v1", "BNE_URBIQ": "off", "BNE_URBIQ_KIT": "generic"}
    got = {s: {k: v for k, v in play.setup_env(base, s).items() if k.startswith("BNE_URBIQ")} for s in play.SETUPS}
    assert got == {"stock": {"BNE_URBIQ": "off"},
                   "complex": {"BNE_URBIQ": "on", "BNE_URBIQ_OPEN": "on"},
                   "simple": {"BNE_URBIQ": "on", "BNE_URBIQ_OPEN": "on", "BNE_URBIQ_TEX": "v1",
                              "BNE_URBIQ_KIT": "generic", "BNE_URBIQ_TIER": "simple"},
                   "lab-v1tex": {"BNE_URBIQ": "on", "BNE_URBIQ_TEX": "v1"},
                   "lab-simple": {"BNE_URBIQ": "on", "BNE_URBIQ_TEX": "v1"},
                   "lab-basic": {"BNE_URBIQ": "on", "BNE_URBIQ_TEX": "v1", "BNE_URBIQ_KIT": "generic"}}
    assert play.setup_env(base, None)["BNE_URBIQ_TEX"] == "v1" and play.setup_env(base, "complex")["PATH"] == "x"

