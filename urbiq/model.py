"""Shared types of the Santiago building generator. No imports from BeamNG.Earth here or anywhere in `urbiq`.

Units are metres. Rings are (n, 2) float arrays, counter-clockwise, in a local east/north frame, not closed.
UVs are (u, v) with v up (Collada), as BeamNG.Earth's Mesh takes them.
"""
from dataclasses import dataclass, field
from typing import Protocol, Sequence

import numpy as np

RGB = tuple[float, float, float]
Look = tuple[str, RGB]          # (material name, tint 0..1): the tint multiplies the texture (vertex colour)
P3 = Sequence[float]            # (x, y, z)
UV = Sequence[float]            # (u, v)


class Sink(Protocol):
    """Where geometry goes. Same calls as BeamNG.Earth's buildings.Mesh, but a material is a Look."""

    def quad(self, a: P3, b: P3, c: P3, d: P3, uva: UV, uvb: UV, uvc: UV, uvd: UV, mat: Look) -> None:
        """Corners counter-clockwise seen from outside."""

    def tri(self, a: P3, b: P3, c: P3, uva: UV, uvb: UV, uvc: UV, mat: Look) -> None: ...

    def poly(self, pts3: Sequence[P3], uv: Sequence[UV], mat: Look) -> None:
        """A flat polygon, facing up when counter-clockwise seen from above."""


@dataclass(frozen=True)
class Building:
    """What is known about one footprint (the classifier's input). None = not known."""
    ring: np.ndarray
    lat: float
    lon: float
    seed: float                         # 0..1, stable per building (hash of the map feature id)
    cls: str = ""                       # Overture / OSM building class ("", "apartments", "retail", ...)
    name: str = ""
    floors: int | None = None
    height: float | None = None
    year: int | None = None
    neighbours: int = 0                 # buildings sharing a wall
    front: int | None = None            # index of the ring edge facing the street, if known
    facade_rgb: RGB | None = None       # mapped facade colour
    roof_shape: str = ""                # mapped roof shape
    material: str = ""                  # main structure, when a source gives it: "adobe" | "masonry" | "concrete" |
                                        # "steel" | "wood" | "" (not known)
    use: str = ""                       # main use, when a source gives it: "housing" | "commerce" | "office" |
                                        # "industry" | "public" | "" (not known)
    floors_band: tuple[int, int] | None = None   # the neighbourhood's floors band (open setup): the fallback range
    floors_sure: bool = True            # False: floors is an estimate from the neighbours, not this building's own


@dataclass
class Design:
    """What is drawn for one footprint (the classifier's output, the mesher's input)."""
    archetype: str                      # name of packs/scl/archetypes/<name>.yaml
    seed: float
    floors: int
    floor_h: float                      # upper floors
    ground_h: float                     # ground floor
    roof: str                           # "flat" | "gabled" | "hipped"
    pitch: float                        # degrees (0 for flat)
    wall: Look                          # plain wall (sides, plinth, parapet)
    roof_look: Look
    trim: Look
    ground_band: str                    # band (packs/scl/sheets/) of the street wall's ground floor
    upper_band: str                     # ... of the upper floors (the first of upper_bands when that is set)
    top_band: str | None = None         # ... of the top floor, if it differs
    side_band: str | None = None        # ... of walls that are not the front (None: plain wall; the first of
                                        # side_bands when that is set)
    family: str = "default"             # the archetype's family this building took
    upper_bands: tuple[str, ...] = ()   # the family's upper variants, one per floor by hash (urbiq.mesh.building);
                                        # () or not starting with upper_band: upper_band alone
    side_bands: tuple[str, ...] | None = None   # side-wall variants likewise; None or not starting with side_band:
                                                # side_band alone
    front: int | None = None            # ring edge facing the street
    cornice: float = 0.0                # m the cornice projects (0: none)
    parapet: float = 0.0                # m of wall above the roof line
    balcony: float = 0.0                # m the balconies project (0: flat, drawn in the band only)
    setback_top: int = 0                # top floors set back (penthouse)
    landmark: str | None = None         # key of landmarks.yaml: its own model, the rest ignored
    extras: dict = field(default_factory=dict)

    @property
    def height(self) -> float:
        return self.ground_h + (self.floors - 1) * self.floor_h
