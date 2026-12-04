"""Google Open Buildings 2.5D Temporal (CC BY 4.0): the height tables of pipeline/open_buildings_height.py.

Input: `heights=[parquet, ...]` (id, h_max, h_med); the default is Santiago's corridor and area tables. Floors are
open_buildings_height.floors_from_height of the median height (one rule for every building)."""
from pathlib import Path

import duckdb
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from . import FIELDS, TYPES, Source


def _default_heights() -> list[str]:
    import common
    ob = common.MAIN / "data/open_sources/open_buildings"
    return [(ob / "heights_corridor.parquet").as_posix(), (ob / "heights_area.parquet").as_posix()]


def build(buildings: str, out: str, heights=None, **_) -> int:
    from open_buildings_height import floors_from_height
    union = " union all ".join(f"select id, h_max, h_med from '{h}'" for h in heights or _default_heights())
    t = duckdb.sql(f"select id, h_max, h_med from ({union}) where h_med is not null and not isnan(h_med) "
                   f"and not isnan(h_max)").arrow().read_all()
    cols = {"id": t["id"], "height_m": t["h_med"], "height_max_m": t["h_max"],
            "floors": pa.array(floors_from_height(t["h_med"].to_numpy()).astype(np.int32))}
    cols |= {f: pa.nulls(len(t), pa.int32() if TYPES[f] == "integer" else pa.string()) for f in FIELDS if f not in cols}
    cols["source"] = pa.array(["open_buildings"] * len(t))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table(cols).select(["id", *FIELDS, "source"]), out)
    return len(t)


SOURCE = Source("open_buildings", "CC BY 4.0", "Google Open Buildings 2.5D Temporal, CC BY 4.0 "
                "(https://sites.research.google/open-buildings/)", ("height_m", "height_max_m", "floors"), build)
