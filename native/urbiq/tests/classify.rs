//! native/fixtures/classify.json: the lookups, then the whole design of every building (SPEC section 8 tolerances).
use serde_json::Value;
use std::path::PathBuf;
use urbiq_native::classify::{self, area, rules};
use urbiq_native::hash::{h01, Key};
use urbiq_native::model::Building;
use urbiq_native::tables::Tables;

fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..").join("..")
}

fn load() -> (Tables, Vec<Value>) {
    let r = root();
    let t = Tables::load(&r.join("native/tables"), &r.join("packs/scl"));
    let doc: Value = serde_json::from_str(&std::fs::read_to_string(r.join("native/fixtures/classify.json")).unwrap()).unwrap();
    (t, doc["buildings"].as_array().unwrap().clone())
}

/// First difference as a path, or None. Numbers within `tol`; `exact` counts those that differ at all.
fn diff(a: &Value, b: &Value, tol: f64, path: &str, inexact: &mut usize) -> Option<String> {
    match (a, b) {
        (Value::Number(x), Value::Number(y)) => {
            let d = (x.as_f64().unwrap() - y.as_f64().unwrap()).abs();
            if d > 0.0 {
                *inexact += 1;
            }
            (d > tol).then(|| format!("{path}: {x} vs {y}"))
        }
        (Value::Array(x), Value::Array(y)) if x.len() == y.len() => x.iter().zip(y).enumerate().find_map(|(i, (p, q))| diff(p, q, tol, &format!("{path}[{i}]"), inexact)),
        (Value::Object(x), Value::Object(y)) if x.len() == y.len() => x.iter().find_map(|(k, p)| match y.get(k) {
            Some(q) => diff(p, q, tol, &format!("{path}.{k}"), inexact),
            None => Some(format!("{path}.{k}: missing")),
        }),
        _ => (a != b).then(|| format!("{path}: {a} vs {b}")),
    }
}

fn building(inp: &Value) -> Building {
    serde_json::from_value(inp.clone()).unwrap()
}

#[test]
fn seeds_are_h01_of_the_id() {
    let (_, bs) = load();
    for b in &bs {
        let i = &b["input"];
        assert_eq!(h01(0.0, &[Key::S(i["id"].as_str().unwrap())]), i["seed"].as_f64().unwrap());
    }
}

#[test]
fn lookups() {
    let (t, bs) = load();
    let mut bad = vec![];
    for x in &bs {
        let (b, l) = (building(&x["input"]), &x["lookups"]);
        let id = x["input"]["id"].as_str().unwrap();
        let mut err = |what: &str, got: String, want: &Value| {
            if got != want.to_string() {
                bad.push(format!("{id} {what}: {got} vs {want}"));
            }
        };
        err("in_area", area::in_area(&t, b.lat, b.lon).to_string(), &l["in_area"]);
        let (z, zp) = rules::zone_of(&t, b.lat, b.lon);
        err("zone_polygon.id", zp.map_or("null".into(), |p| format!("\"{}\"", p.id)), &l["zone_polygon"].get("id").cloned().unwrap_or(Value::Null));
        err("zone_rule", format!("\"{}\"", z.id), &l["zone_rule"]);
        let off = t.frame.offset(b.lat, b.lon);
        let ok = match (off, l["axis_offset_m"].as_f64()) {
            (Some(a), Some(w)) => (a - w).abs() <= 1e-6,
            (a, w) => a.is_none() && w.is_none(),
        };
        if !ok {
            err("axis_offset", format!("{off:?}"), &l["axis_offset_m"]);
        }
        let q = |s: Option<&str>| s.map_or("null".to_string(), |s| format!("\"{s}\""));
        err("heritage_osm", q(t.frame.heritage_at(b.lat, b.lon)), &l["heritage_osm"]);
        let pk = area::park_at(&t, b.lat, b.lon, t.rules.park.max_cover);
        err("park", q(pk.map(|p| p.id.as_str())), &l["park"]);
        err("open_heights", classify::known::open_floors(&t, b.lat, b.lon).map_or("null".into(), |f| f.to_string()), &l["open_heights_floors"]);
        let nb = zp.filter(|p| p.neighbourhood.is_some());
        err("neighbourhood", q(nb.and_then(|n| n.neighbourhood.as_deref())), &l["neighbourhood"]);
        let year = b.year.filter(|y| *y != 0).unwrap_or_else(|| nb.and_then(|n| n.era).or(z.era).map_or(0, |e| classify::inferred_year(b.seed, e)));
        err("year_used", year.to_string(), &l["year_used"]);
    }
    assert!(bad.is_empty(), "{} lookup mismatches, first: {:?}", bad.len(), &bad[..bad.len().min(8)]);
}

#[test]
fn supermarkets() {
    let (t, bs) = load();
    for x in &bs {
        let b = building(&x["input"]);
        let sm = classify::known::store_at(&t, b.lat, b.lon);
        let want = &x["lookups"]["supermarket"];
        match sm {
            None => assert!(want.is_null()),
            Some(s) => assert!(want["chain"] == s.chain.as_str() && want["format"] == s.format.as_str()),
        }
    }
}

#[test]
fn designs() {
    let (t, bs) = load();
    let (mut exact, mut tol, mut flips) = (0, 0, 0);
    let mut bad = vec![];
    for x in &bs {
        let (inp, want) = (&x["input"], &x["design"]);
        let b = building(inp);
        let id = inp["id"].as_str().unwrap();
        let landmark = inp.get("landmark").and_then(|l| l.as_str());
        let mut got = classify::classify(&t, &b, landmark);
        if let Some(d) = got.as_mut() {
            if landmark.is_none() {
                // the mesher's drawn_roof: a pitched roof on a footprint that is not box-like draws flat
                let ring: Vec<_> = b.ring.iter().map(|q| (q[0], q[1])).collect();
                let drawn = urbiq_native::mesh::drawn_roof(&ring, d);
                if drawn != d.roof {
                    flips += 1;
                }
                classify::set_drawn_roof(d, drawn);
                if let Some(f) = inp.get("fronts") {
                    d.extras.fronts = Some(serde_json::from_value(f.clone()).unwrap());
                }
            }
        }
        let got = got.map_or(Value::Null, |d| serde_json::to_value(d).unwrap());
        let mut inexact = 0;
        match diff(&got, want, 1e-9, "design", &mut inexact) {
            None if inexact == 0 => exact += 1,
            None => tol += 1,
            Some(e) => bad.push(format!("{id}: {e}")),
        }
    }
    eprintln!("designs: {} exact, {} within tolerance, {} fail ({} pitched roofs flattened by the mesher's drawn_roof)", exact, tol, bad.len(), flips);
    assert!(bad.is_empty(), "{} failures, first: {:#?}", bad.len(), &bad[..bad.len().min(8)]);
}
