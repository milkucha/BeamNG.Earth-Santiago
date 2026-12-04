# 004 Textures drawn by script; photos are references only

- Date: 2026-11-27 (photo references added the same day, after the first look)
- Status: active

**Decision.** Every texture is drawn by script (numpy + Pillow, `scl/textures/`), deterministic, with no host fonts.
Photos (Mapillary CC BY-SA, Commons, the user's own) are for looking at. No photo pixel enters a texture or the repo,
and no façade is traced pixel for pixel: a type is drawn from several references. References stay in
`data/reference/` with an `index.json` (id, creator, licence).

**Why.** Licences: a pack built from photo pixels can't be shared. It also scales: a drawing script makes variants
for free.

**Replaced.** The first textures (27 Nov) were script-only with no references. They were redrawn after looking at
about 30 street photos per type, and the user kept the photo-informed set. The script-only set survives as the
`v1` sheets, used by the simple tier (`016-release-tiers.md`).
