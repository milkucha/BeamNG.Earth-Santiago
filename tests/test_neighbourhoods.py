"""The hand-drawn neighbourhood overrides (packs/scl/neighbourhoods.yaml): well formed, they win over the 250 m cells of
zones_open.json, and nothing changes in corridor mode."""
import json
import os
from pathlib import Path

import pytest
import shapely
import yaml
from shapely.geometry import shape

from urbiq import area, atlas, classify, pack

PATH = atlas.ASSETS / "neighbourhoods.yaml"
AREAS = yaml.safe_load(PATH.read_text(encoding="utf-8"))["areas"]
MATERIALS = {"adobe", "brick", "concrete", "light"}
VILLA_FREI = (-33.4568, -70.5830)
YUNGAY = (-33.4420, -70.6730)
NUNOA = (-33.4569, -70.5978)                # Plaza Nunoa: in no override


def _scale(g):
    """lon/lat to metres (local equirectangular, good to a fraction of a percent over the area)."""
    return shapely.transform(g, lambda xy: xy * [92_900.0, 111_000.0])


def test_areas_are_well_formed():
    ids = [a["id"] for a in AREAS]
    assert len(ids) == len(set(ids))
    types = {z["id"] for z in classify.rules()["zones"]}
    comunas = set(area.config()["comunas"])
    for a in AREAS:
        assert a["type"] in types, a["id"]
        assert a["comuna"] in comunas, a["id"]
        assert a["source"] and a["name"] and a["use"], a["id"]
        assert 1500 < a["era"][0] <= a["era"][1] <= 2030, a["id"]
        assert 1 <= a["floors"][0] <= a["floors"][1] <= 60, a["id"]
        assert a["materials"] and set(a["materials"]) <= MATERIALS, a["id"]
    for props, g in area.neighbourhoods(PATH):
        assert g.is_valid and 0.05e6 < _scale(g).area < 15e6, props["id"]
        assert area.in_area(*g.representative_point().coords[0][::-1]), props["id"]


def test_no_area_is_hidden_by_an_earlier_one():
    """The first polygon holding a point wins: each area keeps most of its own outline."""
    done = None
    for props, g in area.neighbourhoods(PATH):
        if done is not None:
            assert g.difference(done).area > 0.5 * g.area, props["id"]
        done = g if done is None else done.union(g)


def _comunas_file():
    """The comunas' OSM polygons of the area run (data/area/zones/comunas.geojson), None if not on disk."""
    root = Path(__file__).resolve().parents[1]
    if os.environ.get("SCL_DATA") and (Path(os.environ["SCL_DATA"]) / "zones" / "comunas.geojson").exists():
        return Path(os.environ["SCL_DATA"]) / "zones" / "comunas.geojson"      # (the pipeline's data root, as the pipeline reads it)
    return next((p / "data" / "area" / "zones" / "comunas.geojson" for p in (root, *root.parents)
                 if (p / "data" / "area" / "zones" / "comunas.geojson").exists()), None)


def test_each_area_is_mostly_in_its_comuna():
    f = _comunas_file()
    if f is None:
        pytest.skip("no data/zones/comunas.geojson (pipeline data not on disk)")
    com = {c["properties"]["name"]: shape(c["geometry"]) for c in json.loads(f.read_text(encoding="utf-8"))["features"]}
    if set(area.config()["comunas"]) - set(com):
        pytest.skip("data/area/zones/comunas.geojson lacks a comuna of area.yaml (copy the pipeline run's file in)")
    for props, g in area.neighbourhoods(PATH):
        share = {n: c.intersection(g).area / g.area for n, c in com.items()}
        best = max(share, key=share.get)
        assert best == props["comuna"] and share[best] >= 0.6, (props["id"], best, round(share[best], 2))


@pytest.fixture
def comunas_mode(tmp_path, monkeypatch):
    """Comunas mode with a zones_open.json that covers the whole area with one type."""
    for name in ("zones_corridor.json", "area.json", "area.yaml", "neighbourhoods.yaml"):
        (tmp_path / name).write_bytes((atlas.ASSETS / name).read_bytes())
    ring = [[-70.80, -33.70], [-70.40, -33.70], [-70.40, -33.30], [-70.80, -33.30], [-70.80, -33.70]]

    def fc(t):
        return {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": {
            "type": "Polygon", "coordinates": [ring]}, "properties": {"id": f"all.{t}", "type": t, "comuna": None}}]}
    (tmp_path / "zones_open.json").write_text(json.dumps(fc("suburban")), encoding="utf-8")
    monkeypatch.setattr(area, "ASSETS", tmp_path)
    monkeypatch.setitem(area.config(), "area", "comunas")
    area.zones.cache_clear()
    yield tmp_path
    area.zones.cache_clear()


def test_overrides_win_over_the_open_cells(comunas_mode):
    z = area.zone_at(*VILLA_FREI)
    assert (z["id"], z["type"], z["comuna"]) == ("villa_frei", "estates_6080", "Ñuñoa")
    assert area.zone_at(*YUNGAY)["id"] == "yungay_brasil"
    assert area.zone_at(*NUNOA)["id"] == "all.suburban"          # outside every override: the cell
    props, _ = area.zones()
    idx = area.zones_at([VILLA_FREI[0], NUNOA[0]], [VILLA_FREI[1], NUNOA[1]])
    assert [props[i]["id"] for i in idx] == ["villa_frei", "all.suburban"]


def test_the_corridor_still_comes_first(comunas_mode):
    """Inside the corridor its own zones win, as before (Lastarria is both)."""
    lastarria = (-33.4380, -70.6400)
    assert area.zone_at(*lastarria)["id"] == area.zone_at(*lastarria)["id"] == "lastarria_san_borja"


def test_without_the_file_the_open_mode_is_as_before(comunas_mode):
    (comunas_mode / "neighbourhoods.yaml").unlink()
    area.zones.cache_clear()
    assert area.zone_at(*VILLA_FREI)["id"] == "all.suburban"


def test_corridor_mode_reads_no_overrides(comunas_mode, monkeypatch):
    monkeypatch.setitem(area.config(), "area", "corridor")
    area.zones.cache_clear()
    assert area.zones()[0] == area.zones(True)[0]
    assert area.zone_at(*VILLA_FREI) is None
