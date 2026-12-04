"""The Santiago building mesher: a Design on its footprint into a Sink (urbiq.model.Sink).

    draw(sink, ring, design, base_z, bottom_z, lod="full")   one building ("full" | "lite" | "collision")
    drawn_roof(ring, design) -> str                           the roof draw() really uses on this ring
"""
from urbiq.mesh.building import LODS, draw, drawn_roof
from urbiq.mesh.sinks import CountingSink, RecordingSink, write_glb, write_obj

__all__ = ["LODS", "draw", "drawn_roof", "RecordingSink", "CountingSink", "write_obj", "write_glb"]
