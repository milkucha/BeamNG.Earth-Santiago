//! `urbiq/classify.py`: which archetype and family a building gets (packs/scl/rules.yaml on what is known of it).
use super::{area, known, neighbourhood};
use crate::model::Building;
use crate::pick::weighted;
use crate::tables::{Mix, Tables, When, ZoneProps, ZoneRule};

/// Shoelace area, abs, in the ring's frame.
pub fn area_of(ring: &[[f64; 2]]) -> f64 {
    let n = ring.len();
    let (mut a, mut c) = (0.0, 0.0);
    for i in 0..n {
        let j = (i + 1) % n;
        a += ring[i][0] * ring[j][1];
        c += ring[i][1] * ring[j][0];
    }
    (a - c).abs() / 2.0
}

/// rules.yaml's zone entry for a zone type; unknown types take `default_zone`. An entry with a `comuna:` list (listed
/// before the general one) is that zone type's mix in those comunas.
pub fn zone_rules<'a>(t: &'a Tables, zone_type: &str, comuna: Option<&str>) -> &'a ZoneRule {
    let zs = &t.rules.zones;
    for want in [zone_type, t.rules.default_zone.as_str()] {
        let special = zs.iter().find(|z| z.id == want && z.comuna.as_ref().is_some_and(|l| comuna.is_some_and(|c| l.iter().any(|x| x == c))));
        if let Some(z) = special.or_else(|| zs.iter().find(|z| z.id == want && z.comuna.is_none())) {
            return z;
        }
    }
    panic!("no zone rule for {zone_type}")
}

/// (zone rule, zone polygon properties) at a point; outside every zone polygon: `default_zone` and None.
pub fn zone_of<'a>(t: &'a Tables, lat: f64, lon: f64) -> (&'a ZoneRule, Option<&'a ZoneProps>) {
    let zp = area::zone_at(t, lat, lon);
    (zone_rules(t, zp.map_or(t.rules.default_zone.as_str(), |z| z.type_.as_str()), zp.map(|z| z.comuna.as_str())), zp)
}

fn tier(t: &Tables, floors: i64) -> &str {
    t.rules.tiers.iter().find(|(_, r)| r[0] <= floors && floors <= r[1]).map_or("tower", |(n, _)| n.as_str())
}

fn floors_known(b: &Building) -> Option<i64> {
    if let Some(f) = b.floors.filter(|f| *f != 0) {
        return Some(f);
    }
    b.height.filter(|h| *h != 0.0).map(|h| ((h / 3.0).round_ties_even() as i64).max(1))
}

fn matches(w: &When, b: &Building, floors: Option<i64>, area: f64, zone: &str, comuna: Option<&str>) -> bool {
    let has = |l: &Vec<String>, s: &str| l.iter().any(|x| x == s);
    if w.zone.as_ref().is_some_and(|l| !has(l, zone)) || w.not_zone.as_ref().is_some_and(|l| has(l, zone)) {
        return false;
    }
    if w.comuna.as_ref().is_some_and(|l| !comuna.is_some_and(|c| has(l, c))) || w.cls.as_ref().is_some_and(|l| !has(l, &b.cls)) {
        return false;
    }
    if w.min_floors.is_some_and(|m| !floors.is_some_and(|f| f >= m)) || w.max_floors.is_some_and(|m| !floors.is_some_and(|f| f <= m)) {
        return false;
    }
    if w.min_area.is_some_and(|m| area < m) || w.year.is_some_and(|y| !b.year.is_some_and(|b| y[0] <= b && b < y[1])) {
        return false;
    }
    if w.material.as_ref().is_some_and(|l| !has(l, &b.material)) || w.use_.as_ref().is_some_and(|l| !has(l, &b.use_)) {
        return false;
    }
    if w.max_area.is_some_and(|m| area > m) {
        return false;
    }
    let name = b.name.to_lowercase();
    !w.name.as_ref().is_some_and(|l| !l.iter().any(|k| name.contains(k.as_str())))
}

fn pairs(mix: &Mix) -> Vec<(&String, f64)> {
    mix.iter().map(|(k, v)| (k, *v)).collect() // BTreeMap order = sorted(mix.items())
}

/// The archetype's name, or None: not ours (the stock generator draws it). `offset`: metres from the corridor's axis.
pub fn archetype_of(t: &Tables, b: &Building, z: &ZoneRule, offset: Option<f64>, heritage: Option<&str>, comuna: Option<&str>, nb: Option<&ZoneProps>) -> Option<String> {
    let r = &t.rules;
    let name = b.name.to_lowercase();
    if r.skip_classes.contains(&b.cls) || r.skip_names.iter().any(|k| name.contains(k.as_str())) {
        return None;
    }
    let (floors, area) = (floors_known(b), area_of(&b.ring));
    if area < r.min_area {
        return None;
    }
    if let Some(a) = known::store_at(t, b.lat, b.lon).and_then(|s| known::archetype_of_format(&s.format)) {
        return Some(a.to_string());
    }
    let pk = &r.park;
    if b.cls.is_empty() && b.name.is_empty() && area <= pk.max_area && floors.unwrap_or(1) <= pk.max_floors && area::park_at(t, b.lat, b.lon, pk.max_cover).is_some() {
        return None;
    }
    let mut mix: Option<&Mix> = r.global.iter().find(|g| matches(g.when.as_ref().unwrap(), b, floors, area, &z.id, comuna)).map(|g| &g.pick);
    if mix.is_none() {
        let her = &r.heritage;
        mix = Some(if heritage.is_some() && floors.unwrap_or(1) <= her.max_floors && her.zones.as_ref().map_or(true, |l| l.contains(&z.id)) {
            &her.pick
        } else if let Some(f) = floors {
            let on_avenue = offset.is_some_and(|o| o.abs() <= r.avenue_m);
            on_avenue.then(|| z.avenue.get(tier(t, f))).flatten().filter(|m| !m.is_empty()).unwrap_or(&z.known[tier(t, f)])
        } else {
            &z.unknown.iter().find(|u| u.max_area.map_or(true, |m| area <= m)).unwrap().pick
        });
    }
    let mix = neighbourhood::weigh(t, mix.unwrap(), nb);
    let p = pairs(&mix);
    Some(weighted(&p, b.seed, "archetype").to_string())
}

/// The family rules.yaml `families` gives this building (first matching row, a hashed pick of its mix), or None.
pub fn family_of(t: &Tables, name: &str, b: &Building, zone: &str, comuna: Option<&str>) -> Option<String> {
    if let Some(sm) = known::store_at(t, b.lat, b.lon) {
        if known::ARCHETYPE.iter().any(|p| p.1 == name) {
            return Some(if sm.chain == "lider" || sm.chain == "jumbo" { "own" } else { "chain" }.to_string());
        }
    }
    let (floors, area) = (floors_known(b), area_of(&b.ring));
    let rows = t.rules.families.get(name)?;
    let default = When::default();
    let row = rows.iter().find(|r| matches(r.when.as_ref().unwrap_or(&default), b, floors, area, zone, comuna))?;
    let p = pairs(&row.pick);
    Some(weighted(&p, b.seed, "family").to_string())
}
