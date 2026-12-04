"""Comuna entry signs kept off the carriageways (pure geometry; adapter/space.py's town_rows is the hook).

Upstream puts a sign 1.5 m beyond its own road's edge. In Santiago many commune boundaries run along avenues and many
avenues are dual carriageways, so a sign lands on the median or in the other carriageway. Here each sign moves to the
nearest spot outside every carriageway (medians narrower than CLOSE_M * 2 counted as road), or is dropped.
"""
import numpy as np

CLEAR_M = 1.2           # m beyond the carriageways' edge a sign stands
CLOSE_M = 6.0           # m: gaps between carriageways up to twice this (a median) are not a place for a sign
MAX_MOVE_M = 6.0        # m: farther than this from where upstream put it, the sign is dropped
DUP_M = 50.0            # m: a commune's sign of one kind within this of another is the same sign


def relocate(rows, lines):
    """rows: town_signs' rows [group, x, y, z, yaw, scale, height, rank, name, ...] (an entry face and its exit face
    share a spot: they move together); lines [(xy (k, 2), half width m)]: every road near. The rows kept, moved."""
    import shapely
    from shapely.ops import nearest_points
    from urbiq.lint import carriageways
    cw = carriageways(lines, CLOSE_M).buffer(-CLOSE_M + CLEAR_M, join_style="mitre") if lines else None
    spots, kept, seen = {}, [], []
    for r in rows:
        k = (r[1], r[2])
        if k not in spots:
            spots[k] = k
            if cw is not None and not cw.is_empty and shapely.contains_xy(cw, r[1], r[2]):
                q = nearest_points(shapely.Point(k), cw.boundary)[1]
                spots[k] = (q.x, q.y) if q.distance(shapely.Point(k)) <= MAX_MOVE_M else None
        if spots[k] is None:
            continue
        if any(g == r[0] and n == r[8] and (x - spots[k][0]) ** 2 + (y - spots[k][1]) ** 2 < DUP_M ** 2
               for g, n, x, y in seen):
            continue
        seen.append((r[0], r[8], *spots[k]))
        kept.append([r[0], round(float(spots[k][0]), 2), round(float(spots[k][1]), 2)] + list(r[3:]))
    return kept
