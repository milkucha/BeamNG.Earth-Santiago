"""The steps that add one comuna to an area that exists (docs/city_tool/ADD_PLACE.md): they leave the others as they were."""
import json

import duckdb
import numpy as np
import shapely
from shapely.geometry import Polygon, mapping

import runtime
import zones


def test_zones_add_keeps_the_other_comunas(tmp_path, monkeypatch):
    sq = lambda x: {"type": "Feature", "geometry": mapping(Polygon([(x, 0), (x + 1, 0), (x + 1, 1), (x, 1)])),
                    "properties": {"name": f"c{x}"}}
    (tmp_path / "comunas.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [sq(0), sq(1)]}))
    monkeypatch.setattr(zones, "OUT", tmp_path)
    monkeypatch.setattr(zones, "fetch_comunas", lambda names: {"features": [sq(2)]})
    assert zones.add(["c2"]) == ["c2"]
    got = json.loads((tmp_path / "comunas.geojson").read_text())["features"]
    assert [f["properties"]["name"] for f in got] == ["c0", "c1", "c2"] and got[:2] == json.loads(json.dumps([sq(0), sq(1)]))


def _table(path, rows):
    """A buildings table and its heights table (id, footprint at (lon, lat), h_med, h_max)."""
    con = duckdb.connect()
    con.execute("create table b(id varchar, geometry blob, area_m2 double)")
    con.execute("create table h(id varchar, h_max double, h_med double)")
    for i, (lon, lat, h, hmax) in enumerate(rows):
        g = Polygon([(lon, lat), (lon + 1e-4, lat), (lon + 1e-4, lat + 1e-4), (lon, lat + 1e-4)])
        con.execute("insert into b values (?, ?, 100)", [f"b{i}", shapely.to_wkb(g)])
        con.execute("insert into h values (?, ?, ?)", [f"b{i}", hmax, h])
    con.execute(f"copy b to '{path[0].as_posix()}' (format parquet)")
    con.execute(f"copy h to '{path[1].as_posix()}' (format parquet)")


def test_open_heights_add_keeps_the_old_records(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime, "ASSETS", tmp_path)
    (tmp_path / "sources.yaml").write_text((runtime.ROOT / "packs/scl/sources.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    _table((tmp_path / "b0.parquet", tmp_path / "h0.parquet"), [(-70.60, -33.40, 7.0, 7.0), (-70.61, -33.41, 20.0, 70.0)])
    runtime._write_heights(runtime._height_points((tmp_path / "b0.parquet").as_posix(), [(tmp_path / "h0.parquet").as_posix()]))
    old = json.loads((tmp_path / "open_heights.json").read_text())
    _table((tmp_path / "b1.parquet", tmp_path / "h1.parquet"), [(-70.60, -33.40, 7.0, 7.0), (-70.90, -33.42, 4.0, 4.0)])
    r = runtime.open_heights_add((tmp_path / "b1.parquet").as_posix(), (tmp_path / "h1.parquet").as_posix())
    new = json.loads((tmp_path / "open_heights.json").read_text())
    assert (len(old["columns"]["floors"]), r["records"]) == (2, 3)          # (the footprint met twice is kept once)
    assert len(new["tower"]) == len(old["tower"]) == 1                        # (the 70 m one)

    def points(d):
        c = d["columns"]
        return {(d["lat0"] + int(np.sum(c["dlat"][:i + 1])), d["lon0"] + c["lon"][i], f) for i, f in enumerate(c["floors"])}
    assert points(old) <= points(new) and len(points(new)) == 3
