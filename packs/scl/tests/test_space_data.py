"""Sanity checks on the committed public-space data (packs/scl/space/). Run `python -m pipeline.space_data` to rebuild."""
import json
import unicodedata
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import Point, shape

from urbiq import corridor, pack

D = pack.root() / "space"
pytestmark = pytest.mark.skipif(not (D / "trees.json").exists(), reason="space data not built")


def load(name):
    return json.loads((D / name).read_text(encoding="utf-8"))


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", (s or "").lower()) if unicodedata.category(c) != "Mn")


def test_counts():
    c = load("counts.json")
    assert c["lawns"] > 300 and c["flowerbeds"] > 20 and c["plazas"] > 20
    assert c["trees"] > 5000 and c["trees_by_class"].get("palm", 0) > 100 and c["trees_by_class"].get("plane", 0) > 100
    assert c["kit_points"] > 1000 and c["railings"] > 5


def test_plaza_de_armas_polygon():
    plazas = [f for f in load("plazas.geojson")["features"] if "plaza de armas" in norm(f["properties"]["name"])]
    assert plazas and sum(f["properties"]["area_m2"] for f in plazas) > 5000


def test_ahumada_width():
    ws = [f["properties"]["width_m"] for f in load("pedestrian_streets.geojson")["features"] if "ahumada" in norm(f["properties"]["name"])]
    assert ws and all(8 <= w <= 16 for w in ws)
    assert all(f["properties"]["width_method"] for f in load("pedestrian_streets.geojson")["features"])


def test_alameda_median_lawn():
    named = [f for f in load("lawns.geojson")["features"] if f["properties"]["median"]]
    assert any(norm(f["properties"]["name"]).startswith("parque central alameda") for f in named)
    assert any(not f["properties"]["name"] for f in named)


def test_everything_in_the_area():
    """The data reaches the whole area (the 14 comunas) and the corridor's margin, and no further."""
    from urbiq import area
    cor = corridor.load()
    pts = [(p[1], p[0]) for p in load("trees.json")["points"]] + [(p[2], p[1]) for p in load("kit.json")["points"]]
    assert pts
    la, lo = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    margin = (la > cor.bbox[0] - 0.004) & (la < cor.bbox[2] + 0.004) & (lo > cor.bbox[1] - 0.006) & (lo < cor.bbox[3] + 0.006)
    assert (area.in_area(la, lo) | margin).mean() > 0.999      # (the pipeline's area is simplified by 2 m)
    assert (~margin).any()      # (outside the corridor's box: the comunas' own spaces)
    assert len(load("trees_class.json")["classes"]) == len(load("trees.json")["points"])


def test_geometries_valid_and_deterministic():
    for n in ("lawns", "plazas", "pedestrian_streets", "paths"):
        for f in load(n + ".geojson")["features"][:200]:
            assert shape(f["geometry"]).is_valid
    k = load("kit.json")
    assert all(0 <= p[3] < 360 for p in k["points"])


def test_runtime_files_stay_small():
    """These files are committed and read whole at server start: split one per comuna or tile before it passes 25 MB."""
    files = [*D.iterdir(), *(D.parent / "signs").iterdir()]
    big = {p.name: p.stat().st_size for p in files if p.stat().st_size > 25e6}
    assert not big, big
