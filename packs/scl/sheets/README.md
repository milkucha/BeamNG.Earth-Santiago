# Texture sheets

One file per bands sheet (`<material>.yaml`) and one file for every tile material (`tiles.yaml`). The texture
generator (`urbiq/textures`) draws one PNG set per material from these files; the mesher reads them through
`urbiq/atlas.py`. Names are the contract: archetypes name bands, so don't rename a band without changing the
archetypes that use it.

## Layout rules

**Bands sheet.** 2048 x 4096 px, tiling horizontally. It has 8 slots of 512 px, top to bottom; the band listed
i-th (from 0) under `bands:` fills slot i. An unused slot is filled with plain render.

**Band.** One floor of a wall. It stands for `h_m` metres of height and `w_m` metres across the whole sheet width,
holding `bays` equal bays. A wall floor is one quad whose u runs over a whole number of bays, from a hashed first
bay (so every bay must be a valid place to start a wall). `draw:` says what the band shows.

- At most 8 bands per sheet. A 9th is a load error: start a new sheet.
- Keep 4 px of each band's own edge colour at its top and bottom rows so mip-maps don't bleed between bands
  (`urbiq/textures/sheets.py` does this for you).
- Wall surfaces are drawn near-white, because the building's tint is the vertex colour. Glass, iron, wood and
  signs are drawn in their own colours.
- Bands meant as upper variants of one family must share `bays`, `w_m` and `h_m`, so the window columns line up
  from floor to floor (the archetype loader checks this).

**Tile.** 1024 x 1024 px, repeating both ways; `m` is the metres one repeat covers (u, v). Tiles live in
`tiles.yaml` under `tiles:`.

**Order.** `atlas.materials()` lists the 13 materials shipped before this layout first, in their old order
(`atlas.SHIPPED`), so nothing already shipped is renumbered. New materials follow, sorted by name.

## File format

```yaml
# bne_urbiq_scl_facade_<name>.yaml (the file name is the material name)
kind: bands
bands:
  my_ground: {h_m: 4.5, w_m: 12.0, bays: 3, draw: "what it shows"}
  my_upper:  {h_m: 3.2, w_m: 12.0, bays: 4, draw: "..."}
```

## Adding a band or a sheet

- **A new sheet.** Add `packs/scl/sheets/bne_urbiq_scl_facade_<name>.yaml` with `kind: bands` and its bands in slot
  order. Never add bands to a shipped sheet that another person is also changing: a sheet of your own avoids
  merge conflicts and keeps every shipped slot where it is.
- **The drawing.** Each band needs a function with the band's name in a module of `packs/scl/code/bands/`,
  decorated with `@band` (`@band(period=2)` if its layout repeats only every 2 bays, like a door every second
  bay). A new module is picked up just by existing; the shared helpers are in `_base.py` and `prims.py`.
- **Generate only your sheet**:
  `.venv\Scripts\python.exe -m urbiq.textures --out out/textures --only bne_urbiq_scl_facade_<name> --scale 0.25`
  (previews are drawn only when every material's colour map is in `--out`, so run the full set once into the
  same folder first, or add `--no-previews`).
- Run `.venv\Scripts\python.exe -m pytest -q`: it checks that every band has a drawing, repeats every bay
  (or every `period` bays) and fits its slot.
