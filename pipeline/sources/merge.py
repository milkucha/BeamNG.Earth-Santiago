"""Combine the source tables by the pack's ranking (packs/<id>/sources.yaml): per footprint and per field the value of
the first source in the field's list that has one, and which source gave it (`<field>_source`).

    merged_sql(ranking, tables, skip)   the SQL of the merged table (join it or copy it out)
    coverage(con, merged, total)        {field: {source: n, "none": n}} for a merged table
    load_ranking(pack_dir)              (rank, upstream) of the pack's sources.yaml, checked
"""
from pathlib import Path

import yaml

from . import FIELDS, TYPES, available


def load_ranking(pack: Path) -> tuple[dict, list]:
    """(rank {field: [source, ...]}, upstream [source, ...]) of `pack`/sources.yaml. Raises ValueError if it is wrong."""
    doc = yaml.safe_load((Path(pack) / "sources.yaml").read_text(encoding="utf-8")) or {}
    errs = problems(doc)
    if errs:
        raise ValueError("sources.yaml: " + "; ".join(errs))
    return doc["rank"], list(doc.get("upstream") or [])


def problems(doc) -> list[str]:
    """What is wrong with a parsed sources.yaml (empty list: nothing). Shared with tools/validate_pack.py."""
    if not isinstance(doc, dict) or set(doc) - {"upstream", "rank"} or not isinstance(doc.get("rank"), dict):
        return ["needs a `rank:` mapping (and optionally `upstream:`), nothing else"]
    names, out = set(available()), []
    up = doc.get("upstream") or []
    if not isinstance(up, list) or not all(isinstance(s, str) for s in up):
        return ["`upstream:` must be a list of source names"]
    for f, lst in doc["rank"].items():
        if f not in FIELDS:
            out.append(f"rank: unknown field {f!r} (standard fields: {', '.join(FIELDS)})")
        elif not isinstance(lst, list) or not lst or len(set(lst)) != len(lst):
            out.append(f"rank {f}: a non-empty list of different sources")
        else:
            out += [f"rank {f}: unknown source {s!r} (pipeline/sources/: {', '.join(sorted(names))})"
                    for s in lst if s not in names]
            ups = [i for i, s in enumerate(lst) if s in up]
            if ups and ups != list(range(len(ups))):
                out.append(f"rank {f}: upstream sources must come first (BeamNG.Earth reads them before our files)")
    out += [f"upstream: unknown source {s!r}" for s in up if s not in names]
    return out


def merged_sql(ranking: dict, tables: dict, skip=()) -> str:
    """SQL of the merged table: id, each ranked field, `<field>_source`. `tables` {source: parquet path}; sources in
    `skip`, or without a table, are left out of every list."""
    live = {n: Path(p).as_posix() for n, p in tables.items() if n not in skip}
    union = " union all by name ".join(f"select * replace ('{n}' as source) from read_parquet('{p}')"
                                       for n, p in live.items()) or \
        "select cast(null as varchar) as id, cast(null as varchar) as source where false"
    cols = []
    for f in FIELDS:
        lst = [s for s in ranking.get(f, []) if s in live]
        if not lst:
            cols.append(f"cast(null as {TYPES[f]}) as {f}, cast(null as varchar) as {f}_source")
            continue
        order = "case source " + " ".join(f"when '{s}' then {i}" for i, s in enumerate(lst)) + f" end, {f}"
        where = f"{f} is not null and source in ({', '.join(repr(s) for s in lst)})"
        cols.append(f"first({f} order by {order}) filter (where {where}) as {f}, "
                    f"first(source order by {order}) filter (where {where}) as {f}_source")
    return f"select id, {', '.join(cols)} from ({union}) group by id"


def coverage(con, merged: str, total: int) -> dict:
    """{field: {source: footprints, ..., "none": footprints} } of `merged` (a table or file name) over `total` footprints."""
    out = {}
    for f in FIELDS:
        rows = con.execute(f"select {f}_source, count(*) from {merged} where {f} is not null group by 1 order by 1").fetchall()
        out[f] = {s: n for s, n in rows} | {"none": total - sum(n for _, n in rows)}
    return out
