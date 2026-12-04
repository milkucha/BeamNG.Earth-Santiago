# 001 A regional module on BeamNG.Earth, not a fork

- Date: 2026-11-27
- Status: active

**Context.** BeamNG.Earth (MIT, TecnaGamer) already streams real roads, terrain and per-tile building meshes into
BeamNG.drive. Its French regional houses (`server/francehouses.py`) showed that a regional style can plug into its
building code. The user only wanted better buildings, not road work.

**Decision.** Santiago is a module on top of BeamNG.Earth at a pinned tag (`config.yaml`). The patch to upstream stays
small and touches hook sites only (`adapter/apply.py`). The logic lives in `scl/` and `adapter/`, and `scl/` imports
nothing from BeamNG.Earth. With the module off, or outside the area, upstream's output is byte-identical
(`tools/check.py` proves it with stock digests).

**Why.** Upstream moves fast. A small patch can follow it, a fork can't. It also keeps the door open to upstream
taking the hooks one day (see `020-release-paths.md`).

**Replaced.** Nothing. A standalone level was considered and not taken.
