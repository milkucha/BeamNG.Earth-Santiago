//! Grid lookups by footprint centre: `supermarkets.at` and `openheights.at` (cell 1/5000 deg, reach 8 m, nearest wins,
//! the first of equally near in file order).
use crate::tables::{OpenHeights, Store, Tables, CELL};

pub const ARCHETYPE: [(&str, &str); 2] = [("box", "liber"), ("big", "jambo")];
pub const EXPRESS_BAND: &str = "super_express";
/// `supermarkets.FASCIA`: (archetype, z0, z1, w, w_m).
pub const FASCIA: [(&str, f64, f64, f64, f64); 2] = [("liber", 3.95, 5.3, 10.6, 36.0), ("jambo", 6.15, 7.65, 17.0, 45.0)];
const REACH_M: f64 = 8.0;

pub fn archetype_of_format(format: &str) -> Option<&'static str> {
    ARCHETYPE.iter().find(|(f, _)| *f == format).map(|p| p.1)
}

fn nearest<'a, T>(grid: &'a std::collections::HashMap<(i64, i64), Vec<T>>, lat: f64, lon: f64, at: impl Fn(&T) -> (f64, f64)) -> Option<&'a T> {
    let (i, j) = ((lat / CELL).floor() as i64, (lon / CELL).floor() as i64);
    let kx = 111320.0 * lat.to_radians().cos();
    let (mut best, mut best_d) = (None, REACH_M);
    for di in -1..=1 {
        for dj in -1..=1 {
            for r in grid.get(&(i + di, j + dj)).into_iter().flatten() {
                let (rlat, rlon) = at(r);
                let d = ((rlon - lon) * kx).hypot((rlat - lat) * 111320.0);
                if d < best_d {
                    best = Some(r);
                    best_d = d;
                }
            }
        }
    }
    best
}

/// The store whose footprint centre is nearest (lat, lon) within 8 m.
pub fn store_at(t: &Tables, lat: f64, lon: f64) -> Option<&Store> {
    nearest(&t.stores, lat, lon, |s| (s.lat, s.lon))
}

/// Open Buildings floors of the footprint at (lat, lon).
pub fn open_floors(t: &Tables, lat: f64, lon: f64) -> Option<i64> {
    let h: &OpenHeights = t.heights.as_ref()?;
    nearest(&h.grid, lat, lon, |&n| (h.lat[n], h.lon[n])).map(|&n| h.floors[n])
}
