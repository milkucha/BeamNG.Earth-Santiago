//! The Python module `urbiq_native`, in the style of upstream's `earthfast` (pyo3 cdylib, abi3, one `.pyd` beside the
//! server). Three calls: `load` once, then per building `classify` (JSON in, JSON out) and `draw` (a Design as JSON, the
//! ring flat; the mesh back as flat arrays plus the call list, which the adapter replays on upstream's `Mesh`).
//! shortcut: per building, not per tile: upstream calls adapt() and draw() one building at a time; a tile batch needs
//! the plan/draw split in buildings.py, which is beyond the hook sites.
use std::path::Path;
use std::sync::OnceLock;

use pyo3::exceptions::{PyRuntimeError, PyValueError};
use pyo3::prelude::*;

use crate::mesh::{self, Sink};
use crate::model::{Building, Design};
use crate::tables::Tables;

static TABLES: OnceLock<Tables> = OnceLock::new();

fn tables() -> PyResult<&'static Tables> {
    TABLES.get().ok_or_else(|| PyRuntimeError::new_err("urbiq_native.load() was not called"))
}

/// Read the tables once (tables_dir: native/tables as installed, pack_dir: packs/scl). Later calls change nothing.
#[pyfunction]
fn load(tables_dir: &str, pack_dir: &str) {
    TABLES.get_or_init(|| Tables::load(Path::new(tables_dir), Path::new(pack_dir)));
}

/// The Design (JSON) of a Building (JSON: model.rs), roof already the one that is drawn, or None (not ours).
#[pyfunction]
#[pyo3(signature = (building, landmark=None))]
fn classify(building: &str, landmark: Option<&str>) -> PyResult<Option<String>> {
    let b: Building = serde_json::from_str(building).map_err(|e| PyValueError::new_err(e.to_string()))?;
    let Some(mut d) = crate::classify::classify(tables()?, &b, landmark) else { return Ok(None) };
    let ring: Vec<(f64, f64)> = b.ring.iter().map(|p| (p[0], p[1])).collect();
    let drawn = mesh::drawn_roof(&ring, &d);
    crate::classify::set_drawn_roof(&mut d, drawn);
    Ok(Some(serde_json::to_string(&d).unwrap()))
}

type Drawn = (Vec<(String, f64, f64, f64)>, Vec<usize>, Vec<f64>, Vec<f64>);

/// (looks [(material, r, g, b)], ops [kind, points, look] flat (0 quad, 1 tri, 2 poly), P xyz flat, UV uv flat).
#[pyfunction]
fn draw(design: &str, ring: Vec<f64>, base_z: f64, bottom_z: f64, lod: &str) -> PyResult<Drawn> {
    let d: Design = serde_json::from_str(design).map_err(|e| PyValueError::new_err(e.to_string()))?;
    if !mesh::LODS.contains(&lod) {
        return Err(PyValueError::new_err(format!("lod {lod}")));
    }
    let ring: Vec<(f64, f64)> = ring.chunks(2).map(|c| (c[0], c[1])).collect();
    let mut s = Sink::new();
    mesh::draw(&mut s, &tables()?.atlas, &ring, &d, base_z, bottom_z, lod);
    let looks = s.raw_looks.iter().map(|l| (l.0.clone(), l.1[0], l.1[1], l.1[2])).collect();
    Ok((looks, s.ops.iter().flatten().copied().collect(), s.p, s.uv))
}

#[pymodule]
fn urbiq_native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(load, m)?)?;
    m.add_function(wrap_pyfunction!(classify, m)?)?;
    m.add_function(wrap_pyfunction!(draw, m)?)?;
    Ok(())
}
