//! The pack's data as the classifier reads it. `tables_dir` holds what `tools/rust_tables.py` writes (YAML as JSON);
//! `pack_dir` is the pack folder (`packs/scl/`) with its own JSON (area, zones_open, heritage_osm, axis, supermarkets,
//! open_heights, space/parks). The atlas's bands are read by name only here (`bands`): the mesher adds its own view.
use serde::Deserialize;
use serde_json::Value;
use std::collections::{BTreeMap, HashMap, HashSet};
use std::path::Path;

pub type Mix = BTreeMap<String, f64>;

// ------------------------------------------------------------------------------------------------ rules.yaml

#[derive(Debug, Default, Deserialize)]
#[serde(default)]
pub struct When {
    pub zone: Option<Vec<String>>,
    pub not_zone: Option<Vec<String>>,
    pub comuna: Option<Vec<String>>,
    pub cls: Option<Vec<String>>,
    pub min_floors: Option<i64>,
    pub max_floors: Option<i64>,
    pub min_area: Option<f64>,
    pub max_area: Option<f64>,
    pub year: Option<[i64; 2]>,
    pub material: Option<Vec<String>>,
    #[serde(rename = "use")]
    pub use_: Option<Vec<String>>,
    pub name: Option<Vec<String>>,
}

#[derive(Debug, Deserialize)]
pub struct Row {
    #[serde(default)]
    pub when: Option<When>,
    pub pick: Mix,
}

#[derive(Debug, Deserialize)]
pub struct Unknown {
    pub max_area: Option<f64>,
    pub pick: Mix,
}

#[derive(Debug, Deserialize)]
pub struct ZoneRule {
    pub id: String,
    pub known: BTreeMap<String, Mix>,
    #[serde(default)]
    pub avenue: BTreeMap<String, Mix>,
    pub unknown: Vec<Unknown>,
    #[serde(default)]
    pub era: Option<[i64; 2]>,
    #[serde(default)]
    pub comuna: Option<Vec<String>>,
}

#[derive(Debug, Deserialize)]
pub struct Heritage {
    pub max_floors: i64,
    #[serde(default)]
    pub zones: Option<Vec<String>>,
    pub pick: Mix,
}

#[derive(Debug, Deserialize)]
pub struct Park {
    pub max_area: f64,
    pub max_floors: i64,
    pub max_cover: f64,
}

#[derive(Debug, Deserialize)]
pub struct UpkeepCfg {
    pub clean_income: f64,
    pub span: f64,
    pub max: f64,
    pub zone_add: BTreeMap<String, f64>,
}

#[derive(Debug, Deserialize)]
pub struct Rules {
    pub min_area: f64,
    pub avenue_m: f64,
    pub upkeep: UpkeepCfg,
    pub tiers: BTreeMap<String, [i64; 2]>,
    pub skip_classes: Vec<String>,
    pub skip_names: Vec<String>,
    pub park: Park,
    pub global: Vec<Row>,
    pub heritage: Heritage,
    pub default_zone: String,
    pub zones: Vec<ZoneRule>,
    #[serde(default)]
    pub families: BTreeMap<String, Vec<Row>>,
}

// ------------------------------------------------------------------------------------------------ archetypes

#[derive(Debug, Deserialize)]
pub struct Family {
    pub name: String,
    pub weight: f64,
    pub ground: Vec<String>,
    pub upper: Vec<String>,
    #[serde(default)]
    pub top: Option<Vec<String>>,
    #[serde(default)]
    pub side: Option<Vec<String>>,
    // the family's own overrides of the archetype's
    #[serde(default)]
    pub palette: Option<Vec<[f64; 3]>>,
    #[serde(default)]
    pub roof: Option<Vec<(String, f64)>>,
    #[serde(default)]
    pub roof_look: Option<Vec<(String, Vec<[f64; 3]>)>>,
    #[serde(default)]
    pub pitch: Option<f64>,
    #[serde(default)]
    pub continuous: Option<bool>,
}

#[derive(Debug, Deserialize)]
pub struct Archetype {
    pub floors: [i64; 2],
    pub floor_h: f64,
    pub ground_h: f64,
    pub families: Vec<Family>,
    pub roof: Vec<(String, f64)>,
    pub pitch: f64,
    pub roof_look: Vec<(String, Vec<[f64; 3]>)>,
    pub wall: String,
    pub palette: Vec<[f64; 3]>,
    pub cornice: f64,
    pub parapet: f64,
    pub balcony: f64,
    pub setback_top: f64,
    pub continuous: bool,
}

#[derive(Debug, Deserialize)]
pub struct Trait {
    pub era: [i64; 2],
    pub materials: BTreeMap<String, f64>,
}

// ------------------------------------------------------------------------------------------------ geometry

pub type Ring = Vec<[f64; 2]>;

/// An outer ring and its holes (lon/lat), with its bounding box.
#[derive(Debug)]
pub struct Poly {
    pub rings: Vec<Ring>,
    pub bbox: [f64; 4], // x0, y0, x1, y1
}

impl Poly {
    pub fn new(rings: Vec<Ring>) -> Poly {
        let (mut x0, mut y0, mut x1, mut y1) = (f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY);
        for p in &rings[0] {
            x0 = x0.min(p[0]);
            y0 = y0.min(p[1]);
            x1 = x1.max(p[0]);
            y1 = y1.max(p[1]);
        }
        Poly { rings, bbox: [x0, y0, x1, y1] }
    }

    /// Inside the outer ring and in no hole (a point on the boundary may go either way: real points never sit on one).
    pub fn contains(&self, x: f64, y: f64) -> bool {
        let b = self.bbox;
        x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3] && self.rings.iter().enumerate().all(|(i, r)| inside(r, x, y) == (i == 0))
    }
}

/// Ray casting, the same crossing test as `corridor._inside`.
pub fn inside(ring: &[[f64; 2]], x: f64, y: f64) -> bool {
    let n = ring.len();
    let mut odd = false;
    for i in 0..n {
        let (a, b) = (ring[i], ring[(i + 1) % n]);
        if (a[1] > y) != (b[1] > y) {
            let xi = a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]);
            if x < xi {
                odd = !odd;
            }
        }
    }
    odd
}

#[derive(Deserialize)]
#[serde(tag = "type", content = "coordinates")]
enum Geometry {
    Polygon(Vec<Ring>),
    MultiPolygon(Vec<Vec<Ring>>),
}

#[derive(Deserialize)]
struct Feature {
    properties: Value,
    geometry: Geometry,
}

#[derive(Deserialize)]
struct Collection {
    features: Vec<Feature>,
}

fn polys(g: Geometry) -> Vec<Poly> {
    match g {
        Geometry::Polygon(r) => vec![Poly::new(r)],
        Geometry::MultiPolygon(m) => m.into_iter().map(Poly::new).collect(),
    }
}

// ------------------------------------------------------------------------------------------------ zones

/// A zone polygon's properties (`area.py`): id, type, comuna, and for a neighbourhood the rest.
#[derive(Clone, Debug, Default, Deserialize)]
pub struct ZoneProps {
    pub id: String,
    #[serde(rename = "type")]
    pub type_: String,
    pub comuna: String,
    #[serde(default)]
    pub neighbourhood: Option<String>,
    #[serde(default)]
    pub era: Option<[i64; 2]>,
    #[serde(default)]
    pub floors: Option<[i64; 2]>,
    #[serde(default)]
    pub materials: Option<Vec<String>>,
}

#[derive(Debug)]
pub struct Zone {
    pub props: ZoneProps,
    pub polys: Vec<Poly>,
}

#[derive(Debug, Deserialize)]
struct Neighbourhood {
    id: String,
    name: String,
    comuna: String,
    #[serde(rename = "type")]
    type_: String,
    era: Option<[i64; 2]>,
    floors: Option<[i64; 2]>,
    materials: Option<Vec<String>>,
    ring: Ring,
}

#[derive(Debug)]
pub struct ParkPoly {
    pub id: String,
    pub cover: f64,
    pub poly: Poly,
}

// ------------------------------------------------------------------------------------------------ corridor etc.

#[derive(Debug)]
pub struct Corridor {
    pub axis: Vec<[f64; 2]>, // lon, lat
    pub buffer_m: f64,
    pub heritage_osm: Vec<(String, Ring)>,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Store {
    pub lat: f64,
    pub lon: f64,
    pub format: String,
    #[serde(default)]
    pub chain: String,
}

pub const CELL: f64 = 1.0 / 5000.0;

pub type Grid<T> = HashMap<(i64, i64), Vec<T>>;

#[derive(Debug)]
pub struct OpenHeights {
    pub grid: Grid<usize>, // record indices, file order within a cell
    pub lat: Vec<f64>,
    pub lon: Vec<f64>,
    pub floors: Vec<i64>,
}

#[derive(Debug)]
pub struct Tables {
    pub rules: Rules,
    pub archetypes: BTreeMap<String, Archetype>,
    pub traits: BTreeMap<String, Trait>,
    pub income: BTreeMap<String, f64>,
    pub bands: HashSet<String>,
    pub area: Vec<Poly>,
    pub zones: Vec<Zone>,
    pub parks: Vec<ParkPoly>,
    pub frame: crate::classify::corridor::Frame,
    pub stores: Grid<Store>,
    pub heights: Option<OpenHeights>,
    pub atlas: Atlas,
}

fn read(p: &Path) -> String {
    std::fs::read_to_string(p).unwrap_or_else(|e| panic!("{}: {e}", p.display()))
}

fn json<T: for<'a> Deserialize<'a>>(p: &Path) -> T {
    serde_json::from_str(&read(p)).unwrap_or_else(|e| panic!("{}: {e}", p.display()))
}

impl Tables {
    pub fn load(tables_dir: &Path, pack_dir: &Path) -> Tables {
        let rules: Rules = json(&tables_dir.join("rules.json"));
        let archetypes = json(&tables_dir.join("archetypes.json"));
        let traits = json(&tables_dir.join("traits.json"));
        let income = json(&tables_dir.join("income.json"));
        let atlas: Value = json(&tables_dir.join("atlas.json"));
        let bands = atlas["bands"].as_object().unwrap().keys().cloned().collect();
        let atlas: Atlas = serde_json::from_value(atlas).unwrap();

        let area = json::<Collection>(&pack_dir.join("area.json")).features.into_iter().flat_map(|f| polys(f.geometry)).collect();

        // priority order with the open setup: the hand-drawn neighbourhoods, then zones_open.json
        let mut zones: Vec<Zone> = json::<Vec<Neighbourhood>>(&tables_dir.join("neighbourhoods.json"))
            .into_iter()
            .map(|n| Zone {
                props: ZoneProps {
                    id: n.id,
                    type_: n.type_,
                    comuna: n.comuna,
                    neighbourhood: Some(n.name),
                    era: n.era,
                    floors: n.floors,
                    materials: n.materials,
                },
                polys: vec![Poly::new(vec![n.ring])],
            })
            .collect();
        for f in json::<Collection>(&pack_dir.join("zones_open.json")).features {
            let props = serde_json::from_value(f.properties).unwrap();
            zones.push(Zone { props, polys: polys(f.geometry) });
        }

        let parks_doc: Value = json(&pack_dir.join("space").join("parks.json"));
        let parks = parks_doc["parks"]
            .as_array()
            .unwrap()
            .iter()
            .map(|p| ParkPoly {
                id: p["id"].as_str().unwrap().to_string(),
                cover: p["cover"].as_f64().unwrap(),
                poly: Poly::new(serde_json::from_value(p["rings"].clone()).unwrap()),
            })
            .collect();

        let axis: Value = json(&pack_dir.join("axis.json"));
        let heritage: Value = json(&pack_dir.join("heritage_osm.json"));
        let corridor = Corridor {
            axis: serde_json::from_value(axis["axis"].clone()).unwrap(),
            buffer_m: axis["buffer_m"].as_f64().unwrap(),
            heritage_osm: heritage["zones"]
                .as_array()
                .unwrap()
                .iter()
                .map(|h| (h["name"].as_str().unwrap().to_string(), serde_json::from_value(h["ring"].clone()).unwrap()))
                .collect(),
        };

        let mut stores: Grid<Store> = HashMap::new();
        let sm: Value = json(&pack_dir.join("supermarkets.json"));
        for s in sm["stores"].as_array().unwrap() {
            let s: Store = serde_json::from_value(s.clone()).unwrap();
            stores.entry(((s.lat / CELL).floor() as i64, (s.lon / CELL).floor() as i64)).or_default().push(s);
        }

        let heights = pack_dir.join("open_heights.json").exists().then(|| {
            let d: Value = json(&pack_dir.join("open_heights.json"));
            let (scale, lat0, lon0) = (d["scale"].as_f64().unwrap(), d["lat0"].as_i64().unwrap(), d["lon0"].as_i64().unwrap());
            let col = |k: &str| -> Vec<i64> { d["columns"][k].as_array().unwrap().iter().map(|v| v.as_i64().unwrap()).collect() };
            let (dlat, dlon, fl) = (col("dlat"), col("lon"), col("floors"));
            let mut tower = vec![0i64; fl.len()];
            for (i, f) in d["tower"].as_object().unwrap() {
                tower[i.parse::<usize>().unwrap()] = f.as_i64().unwrap();
            }
            let (mut lat, mut lon, mut acc) = (vec![], vec![], lat0);
            let mut grid: Grid<usize> = HashMap::new();
            for n in 0..fl.len() {
                acc += dlat[n];
                lat.push(acc as f64 / scale);
                lon.push((lon0 + dlon[n]) as f64 / scale);
                grid.entry(((lat[n] / CELL).floor() as i64, (lon[n] / CELL).floor() as i64)).or_default().push(n);
            }
            OpenHeights { grid, lat, lon, floors: (0..fl.len()).map(|n| fl[n].max(tower[n])).collect() }
        });

        let frame = crate::classify::corridor::Frame::new(&corridor);
        Tables { rules, archetypes, traits, income, bands, area, zones, parks, frame, stores, heights, atlas }
    }
}

/// Bands per texture sheet (`atlas.SLOTS`).
pub const SLOTS: f64 = 8.0;

/// One band of a texture sheet (`atlas.Band`): `slot` is its row, `bays` window columns over `w_m` metres.
#[derive(Debug, Clone, Deserialize)]
pub struct Band {
    pub material: String,
    pub slot: i64,
    pub h_m: f64,
    pub w_m: f64,
    pub bays: i64,
}

impl Band {
    pub fn v(&self) -> (f64, f64) {
        (1.0 - (self.slot + 1) as f64 / SLOTS, 1.0 - self.slot as f64 / SLOTS)
    }
    pub fn bay_m(&self) -> f64 {
        self.w_m / self.bays as f64
    }
}

/// `native/tables/atlas.json`: the bands of the sheets and the metres one repeat of a tile material covers.
#[derive(Debug, Clone, Default, Deserialize)]
pub struct Atlas {
    pub bands: HashMap<String, Band>,
    pub tiles: HashMap<String, (f64, f64)>,
}

impl Atlas {
    pub fn load(tables_dir: &Path) -> Atlas {
        json(&tables_dir.join("atlas.json"))
    }
    /// `building._tile_m`: (3, 3) for a material that is not a tile.
    pub fn tile_m(&self, material: &str) -> (f64, f64) {
        self.tiles.get(material).copied().unwrap_or((3.0, 3.0))
    }
    pub fn band(&self, name: &str) -> &Band {
        self.bands.get(name).unwrap_or_else(|| panic!("no band {name} in atlas.json"))
    }
}
