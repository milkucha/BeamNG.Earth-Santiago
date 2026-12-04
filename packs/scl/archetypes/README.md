# Archetypes

One file per building type: `<name>.yaml`, where the file name is the archetype's name (the key the classifier
and `urbiq.model.Design.archetype` use). `urbiq.design.archetypes()` loads every file here, sorted by file name, and
checks each one; a malformed file fails at load time with the file and the problem in the message.

## Fields

- `label`: what the archetype is, in words.
- `floors: [min, max]`: used when the map gives neither floors nor height (picked by hash, biased low).
- `floor_h` / `ground_h`: metres of an upper floor and of the ground floor.
- `families`: the looks a building of this type can take (below).
- `roof`: list of `[shape, weight]` (flat, gabled, hipped), weights summing to 1; `pitch` in degrees.
- `roof_look`: list of `[material, [tints...]]`.
- `wall`: plain material of side walls, plinth and parapet; `palette`: wall tints (RGB 0..1), picked by hash.
- `cornice` / `parapet` / `balcony`: metres (see `urbiq.model.Design`).
- `setback_top`: share of buildings (6+ floors) whose top floor is set back.
- `continuous`: built to the lot line on both sides (party walls are blank).

## Families

```yaml
families:
  - name: default
    weight: 1.0
    ground: [band, ...]       # one picked per building
    upper: [band, ...]        # variants: each upper floor takes one, picked per floor by hash
    top: [band, ...] | null   # the top floor (buildings of 3+ floors), one picked per building
    side: [band, ...] | null  # non-facade walls: variants as upper; null = plain wall
```

A building takes one family (weighted, by hash), then one ground band and one top band of it. Its upper floors
take the family's upper variants floor by floor: the same floor takes the same variant on every facade wall (so
it reads continuous round a corner), and no variant runs for more than 2 floors in a row. Side walls do the same
with `side`. Every wall starts at a hashed bay, the same for all its floors, so the window columns stay aligned.

Rules checked at load:

- `ground` and `upper` are non-empty lists; `top` and `side` a non-empty list or `null`.
- Every name is a band of `packs/scl/sheets/`, or `"@material"` for a tile material (one quad over the floors it
  covers, as `glass_tower` uses `"@bne_urbiq_scl_glass"`). A list is either all tiles or all bands.
- All `upper` variants of a family share `bays`, `w_m` and `h_m`; so do all `side` variants.
- `weight` is a number above 0. Family names are unique within the archetype.

Use variants for floors that differ only in detail (a balcony here, a closed shutter there) and families for
buildings that look different as a whole (punched windows against ribbon windows). `modern_continuous` and
`suburban_house` have two families each for that reason.

## How to add or redraw an archetype

These are the only files you touch, so several people can work at once without conflicts:

- `packs/scl/archetypes/<name>.yaml`: the archetype (new, or the one you redraw).
- `packs/scl/sheets/bne_urbiq_scl_facade_<name>.yaml`: a new sheet for your bands (up to 8; layout rules in
  `packs/scl/sheets/README.md`). Shipped sheets stay as they are.
- `packs/scl/code/bands/<name>.py`: a new module with one `@band` function per band of your sheet. It registers
  itself just by existing.

Then generate only your sheet and look at it:

```
.venv\Scripts\python.exe -m urbiq.textures --out out/textures --only bne_urbiq_scl_facade_<name> --scale 0.25
.venv\Scripts\python.exe -c "from urbiq.textures import preview; print(preview.archetype_preview('out/textures', '<name>'))"
```

The preview reads every colour map the archetype uses from `--out`, so draw the other sheets it names there once
(or the whole set: `python -m urbiq.textures --out out/textures --scale 0.25`). `contact_sheet.png` in the same
folder shows every band at its true aspect. Run `.venv\Scripts\python.exe -m pytest -q` before handing
over. A new archetype is drawn in the game only once `packs/scl/rules.yaml` picks it; that file isn't part of
this list, so say so to whoever owns the classifier.
