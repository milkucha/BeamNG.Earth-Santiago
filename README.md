# Santiago for BeamNG.Earth

Santiago de Chile in BeamNG.drive, on top of [BeamNG.Earth](https://github.com/TecnaGamer/BeamNG.Earth). It draws
Santiago's own building types, façades, landmarks and public space (trees, paving, benches, lamps, the Metro viaducts)
at more accurate heights on the real footprints of 15 comunas (about 680 km²). Outside this area BeamNG.Earth stays untouched.

This is a showcase of what can be done with a tool I'm working on to streamline the building process of localized additions and modifications to city scapes in BeamNG.Earth. 

The only official downloads are the [GitHub releases](https://github.com/milkucha/BeamNG.Earth-Santiago/releases) of
this repo. Copies on other sites (mod re-upload sites included) are not mine, so I can't vouch for what's in them.

## Install
### Quick install

1. Unzip `BeamNG.Earth-Santiago-0.1.zip` (13 MB, the code and data) anywhere.
2. Double-click `install.bat` in the unzipped folder `BeamNG.Earth-Santiago`. It asks before it downloads
   or installs anything, and you can run it again if it stops, because it skips what is already done. It will:
   - install [uv](https://docs.astral.sh/uv/) if you don't have it (with Astral's own installer, after you say yes),
   - download BeamNG.Earth at the exact build the patch is written for, and make the Python environment,
   - ask whether to download the ready textures (356 MB, the default) or draw them yourself (slow),
   - patch BeamNG.Earth and install it into your BeamNG.drive user folder. Your current BeamNG.Earth mod is copied to
     `data/backup/` first. It won't touch the game while it is running: close it when it asks.
3. Double-click `play.bat`, wait for "Now start BeamNG.drive", then start the game. Go to Freeroam, BeamNG.Earth,
   press M and paste a "latitude, longitude" from [`docs/TEST_DRIVE.md`](docs/TEST_DRIVE.md), then Go and Teleport.

You don't need git, and it doesn't matter if you already have BeamNG.Earth: the installer brings its own copy, at the
right version, in the `upstream` folder. If one is already there at another version, it tells you which, and asks
before replacing it. Starting BeamNG.Earth's own launcher later puts its copy of the mod back over ours, so run
`play.bat` again afterwards.

If you downloaded the textures zip by hand, run `install.bat path\to\BeamNG.Earth-Santiago-0.1-textures.zip` and it
uses that instead.

### Manual install

The same steps by hand, if you'd rather see what happens. This route needs [git](https://git-scm.com/) and
[uv](https://docs.astral.sh/uv/) on your PATH.

1. Unzip `BeamNG.Earth-Santiago-0.1.zip` (13 MB, the code and data). Inside its `BeamNG.Earth-Santiago` folder, clone
   BeamNG.Earth at the build the patch is written against. It fails loudly on a different one.

   ```powershell
   cd BeamNG.Earth-Santiago
   git clone https://github.com/TecnaGamer/BeamNG.Earth.git upstream
   git -C upstream checkout bb9014a9295be29237c4ca5fcbed9096624b2269
   ```

2. Make a Python 3.12 environment in that folder and install what the patch needs. BeamNG.Earth's own packages go into
   its own environment in step 4, you don't do that by hand.

   ```powershell
   uv venv --python 3.12
   uv pip install numpy pillow pyyaml shapely
   ```

3. Get the textures, one of two ways. You end up with the same files either way, because the drawing is deterministic.

   - **Ready textures** (the easy one): download `BeamNG.Earth-Santiago-0.1-textures.zip` (356 MB) from the release page
     and unzip it where you unzipped the first zip, so its `BeamNG.Earth-Santiago` folder merges into yours. Do it
     after step 1, because it adds a folder inside `upstream/`.
   - **Draw them yourself**: it takes a while, depending on the machine, so go and make a coffee. I haven't run this
     route end to end on a clean machine yet, so tell me if it trips.

     ```powershell
     .venv\Scripts\python.exe -m urbiq.textures --out out/textures
     .venv\Scripts\python.exe -m urbiq.textures.night --out out/textures
     ```

4. Install into the game. This patches BeamNG.Earth, runs its own `install.py` (which makes its environment and
   installs its packages) and copies the mod into your BeamNG.drive user folder. It also encodes the textures, which
   takes a while too. Your current BeamNG.Earth mod is copied to `data/backup/` first.

   ```powershell
   .\play.bat --install
   ```

5. Start the server, and leave that window open while you play. A bare `.\play.bat` does the same.

   ```powershell
   .\play.bat --setup complex
   ```

   Wait for "Now start BeamNG.drive".

6. Start BeamNG.drive, go to Freeroam, BeamNG.Earth, press M and paste a "latitude, longitude" from
   [`docs/TEST_DRIVE.md`](docs/TEST_DRIVE.md), then Go and Teleport.

### Next time, and the setups

Next time you only need `play.bat` (step 5 above, and step 6 in the game). The first visit to a place builds its tiles, which is slow. Coming back is
fast, because they are cached in `data/bne-cache` (capped at 8 GB, `BNE_CACHE_GB` changes it).

`--setup complex` is the full Santiago: photo-referenced façades, Santiago's own models, every landmark and the Metro.
Two more setups are there for comparing, and they only change what the server draws, so no reinstall:
`.\play.bat --setup simple` is a lighter cut (fewer landmarks, no Metro, stock models in the public space) and
`.\play.bat --setup stock` is BeamNG.Earth's own buildings.

To put back the BeamNG.Earth mod copy you had before, close the game and run `.\play.bat --restore`. BeamNG.Earth's
own launcher also reinstalls its copy when you start it.

## Showcase
<p align="center"><img src="docs/media/sweep_centro.webp" alt="Centro: BeamNG.Earth on its own and with the Santiago City Pack" width="100%"><br><sub>Centro</sub></p>
<p align="center"><img src="docs/media/sweep_providencia.webp" alt="Providencia: BeamNG.Earth on its own and with the Santiago City Pack" width="100%"><br><sub>Providencia</sub></p>
<p align="center"><img src="docs/media/sweep_sanhattan.webp" alt="Sanhattan: BeamNG.Earth on its own and with the Santiago City Pack" width="100%"><br><sub>Sanhattan</sub></p>
<p align="center"><img src="docs/media/sweep_las_condes.webp" alt="Las Condes: BeamNG.Earth on its own and with the Santiago City Pack" width="100%"><br><sub>Las Condes</sub></p>
<p align="center"><img src="docs/media/sweep_nunoa.webp" alt="Ñuñoa: BeamNG.Earth on its own and with the Santiago City Pack" width="100%"><br><sub>Ñuñoa</sub></p>
<p align="center"><img src="docs/media/sweep_estacion_central.webp" alt="Estación Central: BeamNG.Earth on its own and with the Santiago City Pack" width="100%"><br><sub>Estación Central</sub></p>
<p align="center"><img src="docs/media/sweep_la_florida.webp" alt="La Florida: BeamNG.Earth on its own and with the Santiago City Pack" width="100%"><br><sub>La Florida</sub></p>

## Landmarks
| Place | Paste this | What should be there |
|---|---|---|
| La Moneda | -33.4437, -70.6537 | The palace (landmark), neoclassical and modernist blocks around it |
| Calle Nueva York / Club de la Unión | -33.4420, -70.6510 | Dense neoclassical and 1930-60 blocks, Club de la Unión, Universidad de Chile |
| Iglesia San Francisco | -33.4437, -70.6480 | Red church with its clock tower, Biblioteca Nacional one block east |
| San Borja / GAM | -33.4395, -70.6400 | Concrete towers, the GAM, Universidad Católica |
| Plaza Baquedano | -33.4372, -70.6345 | Torre Telefónica |
| Barrio Meiggs / Estación Central | -33.4515, -70.6790 | The station shed, street commerce, row houses |
| Las Rejas | -33.4575, -70.7060 | Low houses, workshops, new apartment towers |
| Providencia (Los Leones) | -33.4215, -70.6080 | Apartment blocks with balconies, shops on the avenue |
| Costanera Center | -33.4180, -70.6065 | Gran Torre Costanera and the mall, Titanium to the north-east |
| El Golf | -33.4165, -70.5980 | Glass office towers, houses behind |
| Escuela Militar | -33.4135, -70.5830 | The academy building, apartment blocks |
| Los Dominicos | -33.4083, -70.5445 | Houses with tiled roofs, the church with two towers |

| Torre Entel | -33.4452, -70.6561 | The concrete telecom tower with its antenna platforms (its outline is ours, not the map's) |
| Plaza de Armas | -33.4381, -70.6510 | The Catedral and the buildings round the square |
| Cerro San Cristóbal | -33.4262, -70.6335 | The Virgin on her pedestal and the summit masts; also look for them from Baquedano |

## Known limits

- BeamNG.Earth is heavy by itself, and this adds to it. On my machine the game and the world server take about 19 GB
  together, so close other big programs.
- The patch is written against one BeamNG.Earth build (v1.10.1-beta.dev.670). BeamNG.Earth is moving fast, so a newer
  one may not take it.
- The edge of the area is expected: past the 15 comunas you see BeamNG.Earth's stock buildings.
- I haven't seen every corner in the game. The heights and fronts of some landmarks are estimates, and a few were placed
  by judgement.

## Credits and licences

The code in this repository is MIT (`LICENSE`). BeamNG.Earth is by TecnaGamer, also MIT. The data comes from
OpenStreetMap contributors and Overture Maps (both ODbL), heights from Google Open Buildings (CC BY 4.0), and how green
each park is from EOX's Sentinel-2 cloudless 2023 (CC BY-NC-SA 4.0, so those values are non-commercial and
share-alike). The tree shapes were grown with EZ-Tree by Daniel Greenheck (MIT). Photos are only ever references I look
at, never pixels in a texture. `NOTICE.md` has the full credits and says which file carries what.

Open data only: no restricted source is used (`docs/decisions/028-no-restricted-sources.md`). Big brands and chains have
invented names. Small local shops keep their real ones, as the map has them. This isn't affiliated with BeamNG or the
BeamNG.Earth authors.

## The tool: Urbiquituous

For those curious about the broader project, the point of this repo is to showcase what Urbiquitious is being designed to do: streamlining the process of creating and correctly placing localized additions and modifications to cities. The tool is composed of three parts: an engine, a playbook and a city pack.

- **The engine** plugs into BeamNG.Earth. It decides what each building on the map should be and draws it, along with
  the landmarks, street furniture and signs.
- **A city pack** is one city's data: its building types, the rules for where each one goes, its landmarks and its
  textures. Santiago is the first one.
- **The playbook** is the agentic pipeline that builds a city pack from open data. It researches the city, fills in and
  corrects what the map data gets wrong, draws the textures by script, models the landmarks, packs it all up and
  tests it.

- `urbiq/`: the engine. Pure Python, no imports from BeamNG.Earth, and it adds nothing without a pack.
- `packs/scl/`: the Santiago pack, the example to read. Archetypes, rules, zones, landmarks, sheets and public space as
  data, plus a bit of code for landmark pieces and façade bands.
- `playbook/` (early draft): how to build a pack with AI agents. Fifteen skills (research, pack format and validator,
  data, zones and rules, archetypes, façades, landmarks, public space, trees, commerce, infrastructure, render review,
  install and more) and the agent roles that use them, in plain Markdown for any harness. `AGENTS.md` is the entry
  point. Parts are still wired to Santiago, and `playbook/REVIEW.md` says which.
- `pipeline/`: scripts that fetch the open data and write the run-time files. `urbiq/textures/`: every texture is drawn
  by script (numpy and Pillow), deterministic, no photo pixels.
- `docs/AGENT_BRIEF.md` and `docs/decisions/`: the rules the agents work under, and why each decision was made.

What is tested:

- With the module off, or outside the 15 comunas, the output is byte-identical to stock BeamNG.Earth (`tools/check.py`).
- Every random choice is a hash of the building's seed, so a building looks the same each time.
- Every rule and data key has to change the output, or a test fails (`tests/test_dead_config.py`).
- The release zip carries no restricted-source files (`tests/test_release.py`).
- Over 2,300 tests pass, the engine's `tests/` and the pack's `packs/scl/tests/`.

The run-time engine is Python today. Upstream is moving its new server logic to Rust, so I plan to move the engine to
Rust to match, starting with the building classifier and the mesh and façade builder. The playbook itself (pipeline,
texture scripts, tests) stays Python. Until then, this is why the install is from source.

Currently finishing polish in playbook, when that is done and acceptable, will sure so others can test it.

## Status

Hobby project, work in progress.
