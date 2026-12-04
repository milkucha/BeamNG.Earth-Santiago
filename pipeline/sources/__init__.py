"""Building-data sources as plug-ins: one small module per source in this folder (osm.py, overture.py, ...).

Every source declares a `SOURCE` (name, licence, attribution, the fields it can give) and a `build(buildings, out,
**inputs)` that writes a parquet table of the STANDARD columns, keyed by the footprint id of the buildings table
(`buildings.parquet`), plus a `source` column. Missing = null. The pack's `sources.yaml` ranks the sources per field;
`merge.py` combines the tables by it. A new source is one file here (copy `_template.py`); nothing else changes.
Light to import (no duckdb here): the pack validator imports it.
"""
import importlib
import pkgutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

# the standard columns after `id`, with their SQL types. height_max_m is the tallest part (for towers).
TYPES = {"height_m": "double", "height_max_m": "double", "floors": "integer", "year": "integer",
         "use": "varchar", "material": "varchar", "name": "varchar"}
FIELDS = tuple(TYPES)


@dataclass(frozen=True)
class Source:
    name: str
    licence: str
    attribution: str
    fields: tuple          # the FIELDS it can provide
    build: Callable        # build(buildings: str, out: str, **inputs) -> rows written


def available() -> list[str]:
    """Names of the source modules in this folder (files not starting with `_`), without importing them."""
    return sorted(m.name for m in pkgutil.iter_modules([str(Path(__file__).parent)])
                  if not m.name.startswith("_") and m.name != "merge")


def get(name: str) -> Source:
    return importlib.import_module(f"{__name__}.{name}").SOURCE


def select_sql(source: str, **exprs: str) -> str:
    """A SELECT of `id`, every standard column (the given SQL expressions, null for the others) and `source`."""
    cols = ", ".join(f"cast({exprs.get(f, 'null')} as {t}) as {f}" for f, t in TYPES.items())
    return f"select id, {cols}, '{source}' as source"


def write(con, query: str, out: str) -> int:
    """Write `query` (a select_sql) to `out`, dropping rows with no value at all. Returns the rows written."""
    any_val = " or ".join(f"{f} is not null" for f in FIELDS)
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"copy (select * from ({query}) where {any_val} order by id) to '{p.as_posix()}' (format parquet)")
    return con.execute(f"select count(*) from read_parquet('{p.as_posix()}')").fetchone()[0]
