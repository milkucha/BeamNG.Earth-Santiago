//! The classifier (`urbiq/classify.py`, the open setup `BNE_URBIQ_OPEN=on`): a building's Design, or None.
pub mod area;
pub mod corridor;
pub mod design;
pub mod known;
pub mod neighbourhood;
pub mod rules;
pub mod upkeep;

use crate::hash::{h01, Key};
use crate::model::{Building, Design, Fascia};
use crate::tables::Tables;

/// A year of the era range [from, to], a hash of the seed.
pub fn inferred_year(seed: f64, era: [i64; 2]) -> i64 {
    era[0] + ((era[1] - era[0] + 1) as f64 * h01(seed, &[Key::S("year")])) as i64
}

/// The adapter's step after `classify` (adapter/santiago.py `adapt`): `drawn` is `mesh.drawn_roof(ring, design)`, the roof
/// the mesher really draws; a flat roof cannot wear the tile material.
pub fn set_drawn_roof(d: &mut Design, drawn: &str) {
    d.roof = drawn.to_string();
    if d.roof == "flat" && d.roof_look.0 == "bne_urbiq_scl_roof_tile" {
        d.roof_look = crate::model::Look("bne_urbiq_scl_roof_flat".into(), [0.52, 0.52, 0.52]);
    }
}

/// The building's Design (before `set_drawn_roof`), or None: outside the area or not ours (the stock generator draws it).
/// `landmark`: a key of landmarks.yaml, its own model (the archetype then only gives the collision box its size).
pub fn classify(t: &Tables, b: &Building, landmark: Option<&str>) -> Option<Design> {
    if !area::in_area(t, b.lat, b.lon) {
        return None;
    }
    if let Some(key) = landmark.filter(|k| !k.is_empty()) {
        let mut d = design::make(t, "modern_continuous", b, None);
        d.landmark = Some(key.to_string());
        return Some(d);
    }
    let (z, zp) = rules::zone_of(t, b.lat, b.lon);
    let offset = if z.avenue.is_empty() { None } else { t.frame.offset(b.lat, b.lon) };
    let nb = zp.filter(|p| p.neighbourhood.is_some());
    let mut b = b.clone();
    b.year = b.year.filter(|y| *y != 0).or_else(|| nb.and_then(|n| n.era).or(z.era).map(|e| inferred_year(b.seed, e)));
    b.floors_band = nb.and_then(|n| n.floors);
    let comuna = zp.map(|p| p.comuna.as_str());
    let name = rules::archetype_of(t, &b, z, offset, t.frame.heritage_at(b.lat, b.lon), comuna, nb)?;
    let sm = known::store_at(t, b.lat, b.lon);
    if sm.is_some() && known::ARCHETYPE.iter().any(|p| p.1 == name) {
        (b.floors, b.height) = (Some(1), None); // one storey: the band is the whole wall
    }
    let mut d = design::make(t, &name, &b, rules::family_of(t, &name, &b, &z.id, comuna).as_deref());
    upkeep::apply(t, &mut d, comuna, &z.id);
    if let Some(sm) = sm {
        if sm.format == "express" && d.ground_h >= 2.9 {
            d.ground_band = known::EXPRESS_BAND.to_string();
        }
        if d.family == "chain" {
            if let Some(f) = known::FASCIA.iter().find(|f| f.0 == name) {
                d.extras.fascia = Some(Fascia { store: sm.chain.clone(), z0: f.1, z1: f.2, w: f.3, w_m: f.4 });
            }
        }
    }
    Some(d)
}
