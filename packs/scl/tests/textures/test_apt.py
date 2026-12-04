"""The apartment / tower archetypes and their sheets (bne_urbiq_scl_apt_a .. _d, packs/scl/code/bands/apt_*.py)."""
import numpy as np
import pytest

from urbiq import atlas, design
from urbiq.textures import bands, sheets

APT = ("midrise_res", "highrise_res", "brutalist_slab", "social_block", "glass_tower")
APT_SHEETS = ("bne_urbiq_scl_apt_a", "bne_urbiq_scl_apt_b", "bne_urbiq_scl_apt_c", "bne_urbiq_scl_apt_d")
CONTRACT = ("midrise_balcony", "midrise_glassbal", "midrise_plain", "lobby", "social_block", "brutal_grid")


def test_shipped_band_names_still_exist():
    for name in CONTRACT:
        assert atlas.band(name).material in ("bne_urbiq_scl_facade_apt", "bne_urbiq_scl_facade_mod")
    assert atlas.tile("bne_urbiq_scl_glass").m == (6.0, 3.6)


def test_at_most_four_new_sheets_of_eight_bands():
    mats = [m for m in atlas.materials() if m.startswith("bne_urbiq_scl_apt_")]
    assert sorted(mats) == list(APT_SHEETS)
    for m in mats:
        assert 1 <= len(sheets.band_names(m)) <= atlas.SLOTS
        assert all(n in bands.DRAW for n in sheets.band_names(m))


@pytest.mark.parametrize("name", APT)
def test_families_have_variants(name):
    a = design.archetypes()[name]
    fams = a["families"]
    assert 2 <= len(fams) <= 3
    assert len({f["name"] for f in fams}) == len(fams)
    for f in fams:
        assert len(f["upper"]) >= 2, f["name"]
        assert not any(r.startswith("@") for r in f["upper"]), "curtain walls are bands (draw-call budget)"
    assert all(len(f["ground"]) >= 2 for f in fams if f["name"] != "portales")
    # every tall archetype draws something on its non-street walls
    if name != "social_block":
        assert all(f["side"] for f in fams)


@pytest.mark.parametrize("name", APT)
def test_band_heights_match_the_archetype(name):
    """A band stands for one storey: its h_m is the floor height it is stretched to (ground bands: ground_h), give
    or take 10 % (side walls shared between archetypes); the shipped `lobby` is the one exception."""
    a = design.archetypes()[name]

    def near(r, h):
        return r == "lobby" or 0.9 <= atlas.band(r).h_m / h <= 1.1

    for f in a["families"]:
        for r in f["upper"] + (f["top"] or []):
            assert atlas.band(r).h_m == pytest.approx(a["floor_h"]), (f["name"], r)
        for r in f["ground"]:
            assert near(r, a["ground_h"]), (f["name"], r)
        for r in f["side"] or []:
            assert near(r, a["floor_h"]), (f["name"], r)


def test_every_family_is_picked():
    """Over many buildings each family turns up about as often as its weight says."""
    for name in APT:
        a = design.archetypes()[name]
        total = sum(f["weight"] for f in a["families"])
        seen = {f["name"]: 0 for f in a["families"]}
        n = 600
        for i in range(n):
            seen[design.family(a, (i + 0.5) / n)["name"]] += 1
        for f in a["families"]:
            assert abs(seen[f["name"]] / n - f["weight"] / total) < 0.08, (name, seen)


def _render(name):
    rgb, hgt, _r = sheets.render_band(name, scale=0.125, ss=1)
    return rgb, hgt


@pytest.mark.parametrize("fam", [(a, f["name"]) for a in APT for f in design.archetypes()[a]["families"]])
def test_variants_differ_in_detail_not_in_kind(fam):
    """Upper variants of a family (same bays and size: the loader checks) are not the same image, but the same
    building: their overall colour stays close."""
    a, fname = fam
    f = next(x for x in design.archetypes()[a]["families"] if x["name"] == fname)
    ups = f["upper"]
    imgs = [_render(u)[0] for u in ups]
    for rgb, u in zip(imgs[1:], ups[1:]):
        assert not np.array_equal(rgb, imgs[0]), u
        assert np.abs(rgb.mean(axis=(0, 1)) - imgs[0].mean(axis=(0, 1))).max() < 0.08, u


@pytest.mark.parametrize("name,z0,z1,bays_with_signs", [("apt_shop", 3.0, 3.55, (1, 2, 3)),
                                                         ("apt_social_shop", 1.95, 2.40, (0, 2)),
                                                         ("apt_pilotis", 2.95, 3.45, (1,))])
def test_sign_fascia_zone_is_a_clean_panel(name, z0, z1, bays_with_signs):
    """The fascia zone over each shop is one flat colour panel (a sign pass writes on it): low variation inside."""
    b = atlas.band(name)
    rgb, _h = _render(name)
    H, W = rgb.shape[:2]
    rows = slice(int((1 - (z1 - 0.08) / b.h_m) * H), int((1 - (z0 + 0.08) / b.h_m) * H))
    for k in bays_with_signs:
        x0 = int((k + 0.35) * W / b.bays)
        x1 = int((k + 0.65) * W / b.bays)
        patch = rgb[rows, x0:x1].reshape(-1, 3)
        assert patch.std(axis=0).max() < 0.06, (name, k, patch.std(axis=0))


def test_glass_bands_are_drawn_in_their_own_colour():
    """Curtain walls are not near-white: blue, dark grey and bronze glass, told apart before any tint."""
    means = {n: _render(n)[0].mean(axis=(0, 1)) for n in ("apt_cw_blue_a", "apt_cw_band_a", "apt_cw_stone_a")}
    assert means["apt_cw_blue_a"][2] > means["apt_cw_blue_a"][0] + 0.05          # blue
    assert means["apt_cw_stone_a"][0] > means["apt_cw_stone_a"][2] + 0.03        # bronze / stone
    assert max(means["apt_cw_band_a"]) - min(means["apt_cw_band_a"]) < 0.06      # neutral grey


def test_mural_continues_from_floor_to_floor():
    """The mural gable's stripes run on from one floor's top to the next floor's bottom (same bay): the bottom row,
    moved along the stripes' slope by the rows between them, matches the top row."""
    rgb, _h = _render("apt_mural")
    H, W = rgb.shape[:2]
    pad = max(1, round(sheets.PAD * 0.125)) + 1
    top, bottom = rgb[pad].astype(float), rgb[H - pad - 1].astype(float)
    b = atlas.band("apt_mural")
    shift = round((2 * pad + 1) * (W / b.w_m) * (b.h_m / H))      # metres between the rows, in columns
    err = min(np.abs(top - np.roll(bottom, s, axis=0)).mean() for s in (shift, -shift))
    assert err < 0.12                       # (stripe edges are a pixel off at this scale)
