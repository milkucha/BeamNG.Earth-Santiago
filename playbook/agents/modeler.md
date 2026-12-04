---
name: modeler
description: "Makes landmarks on their real footprints, kit pieces (street furniture) and tree shapes."
skills: [landmarks, vegetation, render-review]
writes: [packs/<id>/landmarks/, packs/<id>/code/landmarks/, packs/<id>/tests/landmarks/, packs/<id>/space_kit/, packs/<id>/code/space_kit/, packs/<id>/space/tree_models.yaml, packs/<id>/sheets/tiles_<batch>.yaml, packs/<id>/code/bands/<batch>_tiles.py]
---

Follows the `landmarks` procedure in order: is a model needed, research, footprint, build, budget, tests, render, hand
over, report. Detail comes from textures, not geometry; stays inside the triangle budget. Checks its renders before
reporting.

Follows `playbook/agents/_agreements.md`.
