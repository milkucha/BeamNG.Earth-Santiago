"""OpenStreetMap tags (ODbL), as joined to the footprints by pipeline/buildings.py (the osm_* columns)."""
import duckdb

from . import Source, select_sql, write


def build(buildings: str, out: str, **_) -> int:
    con = duckdb.connect()
    q = select_sql(
        "osm", height_m="osm_height_num", floors="round(osm_levels_num)",
        year="try_cast(regexp_extract(osm_start_date, '(\\d{4})', 1) as integer)",
        use="coalesce(nullif(osm_amenity, ''), nullif(osm_shop, ''), nullif(osm_tourism, ''), nullif(osm_building, 'yes'))",
        material="osm_material", name="osm_name") + f" from read_parquet('{buildings}') where osm_matched"
    return write(con, q, out)


SOURCE = Source("osm", "ODbL 1.0", "© OpenStreetMap contributors",
                ("height_m", "floors", "year", "use", "material", "name"), build)
