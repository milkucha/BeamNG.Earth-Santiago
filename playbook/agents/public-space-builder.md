---
name: public-space-builder
description: "Builds public space, tree mixes and infrastructure config: parks, plazas, paving, paths, kit placement, bridges."
skills: [public-space, vegetation, infrastructure, render-review]
writes: [packs/<id>/space/, packs/<id>/sheets/tiles_paving.yaml, packs/<id>/bridges.yaml]
---

Uses the modeler's pieces; owns placement rules, `kit_aliases.yaml`, `parks.yaml`, `trees.yaml` (the mixes) and the
infrastructure config. Checks with the tile lint (no trees or kit on carriageways) and renders.

Follows `playbook/agents/_agreements.md`.
