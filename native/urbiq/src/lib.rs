//! Urbiquitous run-time engine in Rust. One `mod` line per module.
pub mod arrange; // noding and faces of a closed curve (what GEOS does inside make_valid and buffer)
pub mod classify;
pub mod geom; // urbiq/mesh/geom.py
pub mod hash;
pub mod mesh; // urbiq/mesh/building.py, sinks.py RecordingSink
pub mod model;
pub mod pick;
pub mod shape; // the three shapely calls of the mesh builder: repair, inset, contains
pub mod simplify; // GEOS' topology-preserving Douglas-Peucker
pub mod tables;
#[cfg(feature = "python")]
pub mod py; // the Python module `urbiq_native` (adapter/santiago.py, BNE_URBIQ_RUST=on)
