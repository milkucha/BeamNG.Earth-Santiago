"""The old-town sheets (bne_urbiq_scl_old_a .. _d) and the four archetypes redrawn from street photos (tex_old):
colonial_row, rowhouse_1900, neoclassic, modern_continuous."""
import numpy as np
import pytest
from PIL import Image

from urbiq import atlas, design
from urbiq.textures import bands, preview_old, sheets

SCALE = 0.125
OLD_SHEETS = ("bne_urbiq_scl_old_a", "bne_urbiq_scl_old_b", "bne_urbiq_scl_old_c", "bne_urbiq_scl_old_d")
ARCHETYPES = ("colonial_row", "rowhouse_1900", "neoclassic", "modern_continuous")
CONTRACT = ("neo_ground", "neo_upper", "neo_top", "colonial_window", "colonial_door", "rowhouse_1900",
            "rowhouse_ground", "mod_shop", "mod_arcade", "mod_punched", "mod_ribbon")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("old")
    sheets.build(out, only=list(OLD_SHEETS) + ["bne_urbiq_scl_facade_old", "bne_urbiq_scl_facade_mod", "bne_urbiq_scl_plaster",
                                               "bne_urbiq_scl_trim", "bne_urbiq_scl_roof_tile", "bne_urbiq_scl_roof_zinc",
                                               "bne_urbiq_scl_roof_flat"], scale=SCALE, log=None)
    return out


def _arr(p):
    return np.asarray(Image.open(p)).astype(np.int16)


def test_old_sheets_exist_and_are_full():
    for mat in OLD_SHEETS:
        s = atlas.sheets()[mat]
        assert s["kind"] == "bands" and len(s["bands"]) == atlas.SLOTS, mat
        assert all(n in bands.DRAW for n in s["bands"]), mat
        assert {bands.DRAW[n].__module__.rsplit(".", 1)[1] for n in s["bands"]} <= {
            "old_colonial", "old_rowhouse", "old_neo", "old_modern"}, mat


def test_old_sheets_draw_at_their_size(built):
    (bw, bh), _slot, _t = sheets.sizes(SCALE)
    for mat in OLD_SHEETS:
        for role, mode in (("color", "RGB"), ("normal", "RGB"), ("data", "L")):
            with Image.open(built / f"{mat}.{role}.png") as im:
                assert im.size == (bw, bh) and im.mode == mode, (mat, role)


def test_old_sheets_tile_horizontally(built):
    for mat in OLD_SHEETS + ("bne_urbiq_scl_facade_old", "bne_urbiq_scl_facade_mod"):
        for role in ("color", "normal"):
            a = _arr(built / f"{mat}.{role}.png")
            slot = a.shape[0] // atlas.SLOTS
            for i, name in enumerate(atlas.sheets()[mat]["bands"]):
                band = a[i * slot:(i + 1) * slot]
                inner = np.abs(np.diff(band, axis=1)).mean(axis=tuple(j for j in range(band.ndim) if j != 1))
                seam = float(np.abs(band[:, 0] - band[:, -1]).mean())
                assert seam <= float(inner.max()) + 2, (name, role)


@pytest.mark.parametrize("name", [n for m in OLD_SHEETS for n in atlas.sheets()[m]["bands"]])
def test_old_bays_are_equal_width(name):
    """Relief repeats every bay (or every PERIOD bays) once the per-bay hash is held constant."""
    b = atlas.band(name)
    period_bays = bands.PERIOD.get(name, 1)
    assert b.bays % period_bays == 0
    _c, hgt, _r = sheets.render_band(name, scale=SCALE, ss=2, vary=False)
    prof = hgt.mean(axis=0).astype(np.float64)
    W = prof.size
    k = max(1, round(0.15 / (b.w_m / W)))
    prof = np.convolve(np.concatenate([prof[-k:], prof, prof[:k]]), np.ones(2 * k + 1) / (2 * k + 1), "valid")
    shift = W * period_bays / b.bays
    x = np.arange(W)
    moved = np.interp((x + shift) % W, np.arange(W + 1), np.append(prof, prof[0]))
    assert np.abs(moved - prof).mean() < 0.08 * prof.std() + 1e-4, name


def test_contract_bands_still_exist():
    for n in CONTRACT:
        assert n in bands.DRAW and atlas.band(n).material in ("bne_urbiq_scl_facade_old", "bne_urbiq_scl_facade_mod"), n


@pytest.mark.parametrize("name", ARCHETYPES)
def test_families_validate_and_match_the_storey_heights(name):
    a = design.archetypes()[name]
    design.validate(name, a)
    assert 2 <= len(a["families"]) <= 3
    for f in a["families"]:
        assert len(set(f["ground"])) >= 2, (name, f["name"])
        for g in f["ground"]:
            assert atlas.band(g).h_m == pytest.approx(a["ground_h"]), (name, g)
        for key in ("upper", "top"):
            for u in f.get(key) or ():
                assert atlas.band(u).h_m == pytest.approx(a["floor_h"]), (name, u)
        if a["floors"][1] >= 2:
            assert len(set(f["upper"])) >= 3, (name, f["name"])


@pytest.mark.parametrize("name", ARCHETYPES)
def test_variants_of_a_family_share_geometry(name):
    for f in design.archetypes()[name]["families"]:
        for key in ("upper", "top"):
            refs = f.get(key) or []
            geo = {(atlas.band(r).bays, atlas.band(r).w_m, atlas.band(r).h_m) for r in refs}
            assert len(geo) <= 1, (name, f["name"], key, geo)
        up = {(atlas.band(r).bays, atlas.band(r).w_m) for r in f["upper"]}
        top = {(atlas.band(r).bays, atlas.band(r).w_m) for r in f.get("top") or []}
        assert not top or top == up, (name, f["name"])


@pytest.mark.parametrize("name", ARCHETYPES)
def test_street_and_family_previews(built, name):
    S = 8.0
    im = preview_old.street(built, name, S=S)
    assert im.width >= 76 * S and im.height > 4 * S
    fams = preview_old.family_elevations(built, name, S=S)
    assert fams.height > len(design.archetypes()[name]["families"]) * 4 * S


@pytest.mark.parametrize("name", ARCHETYPES)
def test_every_family_is_picked(name):
    a = design.archetypes()[name]
    seen = {design.family(a, i / 500)["name"] for i in range(500)}
    assert seen == {f["name"] for f in a["families"]}
