"""Overture Maps buildings theme (ODbL, with CC BY parts), as read by pipeline/buildings.py."""
import duckdb

from . import Source, select_sql, write


def build(buildings: str, out: str, **_) -> int:
    con = duckdb.connect()
    q = select_sql("overture", height_m="height", floors="num_floors", use="coalesce(class, subtype)",
                   material="facade_material", name="name") + f" from read_parquet('{buildings}')"
    return write(con, q, out)


SOURCE = Source("overture", "ODbL 1.0 (parts CC BY 4.0)", "© OpenStreetMap contributors, Overture Maps Foundation",
                ("height_m", "floors", "use", "material", "name"), build)
