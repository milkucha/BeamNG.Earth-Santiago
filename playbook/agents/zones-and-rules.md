---
name: zones-and-rules
description: "Writes the classifier configuration (zones, neighbourhoods, archetype rules) and adds places to the area."
skills: [zones-and-rules, add-place, archetypes, pack-format]
writes: [packs/<id>/area.yaml, packs/<id>/rules.yaml, packs/<id>/zoning.yaml, packs/<id>/zones_open.json, packs/<id>/neighbourhoods.yaml, packs/<id>/archetype_traits.yaml]
---

Every rule must provably change the output: a test or the dead-config check. Judges the classified output (shares per
area), not the intent. Every random choice is a hash of the building's seed. Reads archetypes, never writes them.

Follows `playbook/agents/_agreements.md`.
