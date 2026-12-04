"""What each archetype stands for, in the bins of docs/zones/knowledge_predictions.md (era, material, use).

Written from the archetypes' own labels (packs/scl/archetypes/*.yaml) and general knowledge,
so the open setup's output can be scored against it (tools/score_place.py). Each entry: era shares
[pre-1930, 1930-59, 1960-89, 1990+], material shares [adobe, brick / masonry, concrete, light / other], use shares
[housing, commercial, industrial, other]. Floors need no table: the design's own floors are binned.

A row is per archetype (BINS) and, where the families of an archetype stand for different things, per (archetype,
family) (FAMILY_BINS, read through bins()). The material bin is the building's structure (a stucco house on
brick is masonry); what the street shows is FACADE_BRICK: the share of the visible wall that is exposed brick, by
what the sheets draw, so a table of structure cannot hide that the game draws no brick house.
"""


# archetype: (era, material, use)
BINS = {
    "colonial_row":      ((1.0, 0, 0, 0), (0.75, 0.2, 0, 0.05), (0.8, 0.15, 0, 0.05)),
    "rowhouse_1900":     ((0.9, 0.1, 0, 0), (0.1, 0.8, 0.1, 0), (0.7, 0.25, 0, 0.05)),
    "neoclassic":        ((0.8, 0.2, 0, 0), (0.05, 0.75, 0.2, 0), (0.45, 0.4, 0, 0.15)),
    "modern_continuous": ((0.05, 0.75, 0.2, 0), (0, 0.3, 0.7, 0), (0.45, 0.45, 0, 0.1)),
    "casa_50s":          ((0, 0.33, 0.62, 0.05), (0, 0.85, 0.05, 0.1), (0.95, 0.05, 0, 0)),     # (its label: 1950s-70s)
    "suburban_house":    ((0.05, 0.4, 0.4, 0.15), (0, 0.7, 0.1, 0.2), (0.95, 0.05, 0, 0)),
    "poblacion_house":   ((0, 0.15, 0.6, 0.25), (0, 0.55, 0.1, 0.35), (0.97, 0.03, 0, 0)),
    "condo_house":       ((0, 0, 0.2, 0.8), (0, 0.65, 0.1, 0.25), (1.0, 0, 0, 0)),             # (drawn 1985-2010 too)
    "social_block":      ((0, 0.1, 0.8, 0.1), (0, 0.45, 0.5, 0.05), (0.98, 0.02, 0, 0)),
    "bloque_walkup":     ((0, 0.05, 0.85, 0.1), (0, 0.5, 0.45, 0.05), (0.98, 0.02, 0, 0)),
    "brutalist_slab":    ((0, 0.1, 0.9, 0), (0, 0.05, 0.95, 0), (0.6, 0.2, 0, 0.2)),
    "midrise_res":       ((0, 0, 0.55, 0.45), (0, 0.15, 0.85, 0), (0.85, 0.1, 0, 0.05)),
    "highrise_res":      ((0, 0, 0.05, 0.95), (0, 0.02, 0.98, 0), (0.9, 0.05, 0, 0.05)),
    "torre_residencial": ((0, 0, 0.05, 0.95), (0, 0.02, 0.98, 0), (0.95, 0.03, 0, 0.02)),
    "glass_tower":       ((0, 0, 0.1, 0.9), (0, 0, 1.0, 0), (0.1, 0.8, 0, 0.1)),
    "commercial_low":    ((0.1, 0.3, 0.35, 0.25), (0.05, 0.6, 0.2, 0.15), (0.25, 0.65, 0.02, 0.08)),
    "strip_commercial":  ((0, 0.2, 0.5, 0.3), (0, 0.35, 0.25, 0.4), (0.05, 0.65, 0.2, 0.1)),
    "galpon":            ((0, 0.2, 0.45, 0.35), (0, 0.2, 0.2, 0.6), (0.03, 0.17, 0.7, 0.1)),
    "liber":             ((0, 0, 0.1, 0.9), (0, 0.1, 0.6, 0.3), (0, 1.0, 0, 0)),
    "jambo":             ((0, 0, 0.1, 0.9), (0, 0.1, 0.6, 0.3), (0, 1.0, 0, 0)),
    "parish_church":     ((0.4, 0.3, 0.3, 0), (0.2, 0.5, 0.3, 0), (0, 0, 0, 1.0)),
}

# (archetype, family): where a family stands for another time or material than its archetype's row says
FAMILY_BINS = {
    ("casa_50s", "brick70"):             ((0, 0.05, 0.8, 0.15), (0, 0.95, 0.03, 0.02), (0.95, 0.05, 0, 0)),
    ("suburban_house", "west_villa"):    ((0, 0.05, 0.55, 0.4), (0, 0.7, 0.1, 0.2), (0.95, 0.05, 0, 0)),         # "1970-90s"
    ("suburban_house", "las_condes"):    ((0, 0.05, 0.55, 0.4), (0, 0.7, 0.1, 0.2), (0.95, 0.05, 0, 0)),         # "1970-90s"
    ("suburban_house", "providencia"):   ((0.1, 0.65, 0.25, 0), (0, 0.7, 0.1, 0.2), (0.95, 0.05, 0, 0)),         # 1930-50s
    ("suburban_house", "west_fachada"):  ((0.1, 0.55, 0.3, 0.05), (0, 0.7, 0.1, 0.2), (0.95, 0.05, 0, 0)),       # old fronts
}

# (archetype, family): share of the street wall drawn as exposed brick (the sheets; a family not listed has none)
FACADE_BRICK = {
    ("casa_50s", "brick70"): 1.0,
    ("poblacion_house", "brick"): 0.6,          # the ground floor; the added floor above is block
    ("bloque_walkup", "brick"): 0.9,
    ("midrise_res", "brick80"): 0.9,
    ("social_block", "portales"): 0.5,
    ("suburban_house", "west_fachada"): 0.15,   # one upper-floor variant of three or four
    ("suburban_house", "west_villa"): 0.15,
    ("suburban_house", "las_condes"): 0.15,     # brick panels on two bands
}
BRICK_FACADE = 0.5                              # a family at or above this share counts as a brick facade


def bins(archetype: str, family: str | None = None):
    """(era, material, use) of a building: its family's row, else its archetype's."""
    return FAMILY_BINS.get((archetype, family)) or BINS[archetype]


def is_brick_facade(archetype: str, family: str | None) -> bool:
    return FACADE_BRICK.get((archetype, family), 0.0) >= BRICK_FACADE
