# Build notes (step 4 of the landmarks skill)

Pitfalls found while building the 144 landmark files, the kit and the trees.

## Texture band pitfalls
- Band names are global: grep `packs/scl/sheets` first (`sa_front` was taken; the loader fails with "drawn twice").
- A pack band module imports the shared helpers as `urbiq.textures.bands.<module>` (the Correo's `_arch_win`, `_rect_win`,
  `_column`, `_entab` in `lm_civic.py`: reuse them).
- Draw `P.surround` before `P.window` (it paints a filled box).
- `tests/textures/test_textures.py::test_bays_are_equal_width` needs the relief to repeat every bay (every `period` bays for
  `@band(period=2)`): draw a balustrade per bay, not across the band.
- A `box` part with `roof: hip` raises the drawn top above `landmarks.height()` (the height test fails): leave the roof flat or
  lower z1.

## A kit piece for one mapped item
`packs/scl/space/kit_aliases.yaml` `items: {<osm id>: <kit group>}` (read by `adapter/space.py _resolve`) overrides the hashed
pick of its group. The Plaza de Armas statues need it (the hash put a horse under two cardinals). Test it with the `space`
fixture of `tests/test_space_integration.py` (`from test_space_integration import space`, as `test_plaza.py` does).

## Heights and positions
- The model's top is `landmarks.height(key)`; a test checks it against the sourced range.
- Repeated measured parts (boarding bridges): derive them with a script that keeps the reference (`tools/scel_landmarks.py`
  writes `packs/scl/landmarks/scel_*.yaml` from the outline fixture and OSM data), so they reproduce.
