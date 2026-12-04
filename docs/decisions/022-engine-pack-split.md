# 022 Engine and city pack: the engine adds nothing on its own

- Date: 2026-12-02
- Status: active (implemented 3 Dec: `urbiq/`, `packs/scl/`)

**Decision.** The code splits into an engine and city packs.
- The **engine** is only the workbench: the machinery that hooks a city pack's assets into the game, and that the
  playbook's agents use to build packs. It adds nothing by itself and is never shipped to players without a pack.
- A **city pack** holds everything about a city: archetypes, façade bands and sheets, zone rules, height files,
  landmarks, public-space data and models.
- No generic fallback sets in the engine (no default archetypes, no default façades).

**Why.** A generic fallback would compete with what BeamNG.Earth already does (its own US/EU styles), which goes
against complementing it (`docs/VISION.md`). A pack is the unit someone makes, shares and maintains.

**Replaced.** An earlier suggestion (in the cost-per-feature work, 2 Dec) that archetypes and fallbacks belong to the
engine. That was reversed. The plan for the split: `docs/release/split_proposal.md` (its decisions section says what
changed since it was written). Names: `023-naming.md`.
