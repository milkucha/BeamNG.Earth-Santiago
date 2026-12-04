"""Template for a new building-data source: copy this file to pipeline/sources/<name>.py, fill it in, then add
<name> to the per-field lists in packs/<id>/sources.yaml (best first). Nothing else changes. Open licences only
(decision 028). Example: a national LiDAR height model or an open building register.

A source writes one row per footprint it knows, keyed by the footprint `id` of the buildings table (`buildings`),
with only the standard columns it can fill (select_sql nulls the rest). Joining to the footprints is your job:
by the id the buildings table already carries, or spatially (duckdb spatial / shapely) if your data has geometry."""
import duckdb

from . import Source, select_sql, write


def build(buildings: str, out: str, **inputs) -> int:
    con = duckdb.connect()
    # Replace this query: one SQL expression per standard column you can fill (height_m, height_max_m, floors,
    # year, use, material, name). Here: a register table, inputs["register"], keyed by the footprint id.
    q = select_sql("template", height_m="r.height", floors="r.storeys", year="r.year_built", name="r.name") + \
        f" from read_parquet('{inputs['register']}') r"
    return write(con, q, out)


SOURCE = Source(
    name="template",                                # the file name; the key used in sources.yaml
    licence="CC BY 4.0",                            # the licence of the data
    attribution="Name of the provider, licence",    # the string the release notices carry
    fields=("height_m", "floors", "year", "name"),  # the standard fields it can give
    build=build)
