"""Tests written against the layout v1 assets (which archetype names which band, which sheets exist) run against a
frozen copy of those files, tests/fixtures/v1_assets/, so redrawing an archetype or adding a sheet (what the asset
READMEs ask people to do) does not break them. The band and tile drawings they reach stay the live ones."""
from pathlib import Path

import pytest

from urbiq import atlas, design

V1 = Path(__file__).with_name("fixtures") / "v1_assets"
PINNED_ARCHETYPES = {
    "test_v1_meshes_unchanged_with_the_bay_offset_off",          # mesh/test_mesh_regression.py
    "test_the_bay_offset_moves_only_band_u",
    "test_band_quads_span_whole_bays_and_tiles_whole_repeats",   # mesh/test_mesh_draw.py
    "test_front_rule_and_continuous_party_walls",
}
PINNED_SHEETS = {"test_new_materials_come_after_the_shipped_ones_sorted"}     # test_assets.py


@pytest.fixture(autouse=True)
def _v1_assets(request, monkeypatch):
    name = getattr(request.node, "originalname", request.node.name)
    if name in PINNED_ARCHETYPES:
        frozen = design.load_archetypes(V1 / "archetypes")
        monkeypatch.setattr(design, "archetypes", lambda: frozen)
    if name in PINNED_SHEETS:
        monkeypatch.setattr(atlas, "SHEETS_DIR", V1 / "sheets")
