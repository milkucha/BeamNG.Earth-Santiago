# 023 Naming: Urbiquitous, `urbiq`, `packs/scl/`

- Date: 2026-12-02
- Status: active (applied 3 Dec; before it the code used `scl/`, `bne_scl_*` and `BNE_SCL_*`)

**Decision.**

| Thing | Name |
|---|---|
| Engine | "Urbiquitous" (urban + ubiquitous) |
| Engine code | `urbiq/` |
| Santiago pack | `packs/scl/` ("SCL" is the pack's name only, never the engine's) |
| Santiago materials and textures | `bne_urbiq_scl_*` |
| Another city's | `bne_urbiq_<code>_*`, with an IATA-like city code |
| Server switches | `BNE_URBIQ_*` |

`urbiq` was chosen over `urbq` although a few small GitHub projects use "urbiq"; "Urbiquitous" itself had no web or
GitHub hits.

**How.** Applied during the split implementation. The already-encoded texture files and their hash records
(`export_hashes.json`) are renamed, not re-encoded. A full overnight re-export is the accepted fallback.

**Replaced.** `packs/santiago/` and "the package name `scl` and the prefix `bne_scl_` stay" (split proposal, 1 Dec),
"neutral engine names" and `BNE_CITY_*` aliases (city-tool roadmap step 7, 29 Nov), and "engine name not chosen yet".

**Applied (3 Dec).** `scl/` became `urbiq/` (engine) and `packs/scl/` (the pack), `bne_scl_*` became `bne_urbiq_scl_*`
(sheet files, material names, the kit's materials), `BNE_SCL_*` became `BNE_URBIQ_*` with no alias for the old names
(`tools/play.py` sets the new ones). The drawing's seeds keep the old material names (`urbiq.textures.noise.seed_name`), so
every texture is the same pixels and `tools/rename_textures.py` renames the encoded files instead of re-encoding. Not
renamed: the installed glue (`server/santiago.py`, `sclspace.py`, ...), the Forest groups `scl_*` and the mod folders
`scl/` and `scl_kit/` (they belong to the pack).
