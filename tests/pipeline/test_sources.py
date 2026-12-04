"""The source plug-ins and the merge by sources.yaml's ranking (no network)."""
from pathlib import Path

import duckdb
import pytest
import yaml

import sources
from sources import merge

PACK = Path(__file__).resolve().parents[2] / "packs" / "scl"


def _tables(tmp_path, a_rows, b_rows):
    """Two source tables a and b (id, floors, name): rows (id, floors, name)."""
    con, out = duckdb.connect(), {}
    for n, rows in (("a", a_rows), ("b", b_rows)):
        con.execute(f"create or replace table t(id varchar, {', '.join(f'{f} {t}' for f, t in sources.TYPES.items())}, source varchar)")
        for i, fl, nm in rows:
            con.execute("insert into t(id, floors, name, source) values (?, ?, ?, ?)", [i, fl, nm, n])
        out[n] = tmp_path / f"{n}.parquet"
        con.execute(f"copy t to '{out[n].as_posix()}' (format parquet)")
    return con, out


def _floors(con, rank, tables, skip=()):
    return dict(con.execute(f"select id, floors from ({merge.merged_sql(rank, tables, skip)})").fetchall())


def test_first_source_with_a_value_wins_and_order_matters(tmp_path):
    con, t = _tables(tmp_path, [("1", 5, "A"), ("2", None, None)], [("1", 9, "B"), ("2", 3, "B"), ("3", 4, None)])
    assert _floors(con, {"floors": ["a", "b"]}, t) == {"1": 5, "2": 3, "3": 4}
    assert _floors(con, {"floors": ["b", "a"]}, t) == {"1": 9, "2": 3, "3": 4}
    assert _floors(con, {"floors": ["a", "b"]}, t, skip=["a"]) == {"1": 9, "2": 3, "3": 4}      # (upstream sources are skipped)
    src = dict(con.execute(f"select id, floors_source from ({merge.merged_sql({'floors': ['a', 'b']}, t)})").fetchall())
    assert src == {"1": "a", "2": "b", "3": "b"}
    cov = merge.coverage(con, f"({merge.merged_sql({'floors': ['a', 'b']}, t)})", 4)
    assert cov["floors"] == {"a": 1, "b": 2, "none": 1} and cov["name"] == {"none": 4}


def test_santiagos_ranking_is_valid_and_upstream_first():
    rank, up = merge.load_ranking(PACK)
    assert up == ["osm", "overture"] and rank["floors"] == ["osm", "overture", "open_buildings"]


@pytest.mark.parametrize("doc,word", [
    ({"rank": {"colour": ["osm"]}}, "unknown field"),
    ({"rank": {"floors": ["nope"]}}, "unknown source"),
    ({"rank": {"floors": ["open_buildings", "osm"]}, "upstream": ["osm"]}, "upstream sources must come first"),
    ({"rank": {"floors": ["osm", "osm"]}}, "different"),
    ({"upstream": ["osm"]}, "rank"),
])
def test_bad_ranking_is_reported(doc, word):
    assert any(word in p for p in merge.problems(doc))


def test_every_source_module_declares_itself():
    assert {"osm", "overture", "open_buildings"} <= set(sources.available()) and "_template" not in sources.available()
    for n in sources.available():
        s = sources.get(n)
        assert s.name == n and s.licence and s.attribution and set(s.fields) <= set(sources.FIELDS)


def test_a_new_source_is_one_file(tmp_path):
    """The template's build, pointed at a register table, writes the standard columns."""
    from sources import _template
    reg = tmp_path / "reg.parquet"
    duckdb.execute(f"copy (select 'x' as id, 12.5 as height, 4 as storeys, 1960 as year_built, 'Casa' as name) to '{reg.as_posix()}' (format parquet)")
    assert _template.build("", (tmp_path / "t.parquet").as_posix(), register=reg.as_posix()) == 1
    row = duckdb.sql(f"select * from '{(tmp_path / 't.parquet').as_posix()}'").fetchone()
    assert list(duckdb.sql(f"select * from '{(tmp_path / 't.parquet').as_posix()}'").columns) == ["id", *sources.FIELDS, "source"]
    assert row[0] == "x" and 4 in row and "Casa" in row


def test_osm_and_overture_read_the_buildings_table(tmp_path):
    b = tmp_path / "b.parquet"
    duckdb.execute(f"""copy (select 'o1' as id, 3.0 as osm_levels_num, 11.0 as osm_height_num, '1955-01-01' as osm_start_date,
        'yes' as osm_building, 'school' as osm_amenity, cast(null as varchar) as osm_shop, cast(null as varchar) as osm_tourism, cast(null as varchar) as osm_material,
        'Liceo' as osm_name, true as osm_matched, 2 as num_floors, 9.0 as height, 'house' as class, cast(null as varchar) as subtype,
        cast(null as varchar) as facade_material, cast(null as varchar) as name) to '{b.as_posix()}' (format parquet)""")
    assert sources.get("osm").build(b.as_posix(), (tmp_path / "osm.parquet").as_posix()) == 1
    assert duckdb.sql(f"select floors, height_m, year, use, name from '{(tmp_path / 'osm.parquet').as_posix()}'").fetchone() == \
        (3, 11.0, 1955, "school", "Liceo")
    assert sources.get("overture").build(b.as_posix(), (tmp_path / "ov.parquet").as_posix()) == 1
    assert duckdb.sql(f"select floors, height_m, use from '{(tmp_path / 'ov.parquet').as_posix()}'").fetchone() == (2, 9.0, "house")


def test_the_pack_file_parses():
    assert yaml.safe_load((PACK / "sources.yaml").read_text(encoding="utf-8"))["rank"]
