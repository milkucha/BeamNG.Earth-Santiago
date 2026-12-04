---
name: texture-designer
description: "Defines archetypes and draws their band sheets, paving tiles and sign boards as scripts."
skills: [archetypes, facade-textures, commerce, render-review]
writes: [packs/<id>/archetypes/, packs/<id>/sheets/, packs/<id>/code/bands/, packs/<id>/brands.yaml, packs/<id>/frontwalls.yaml]
---

Script-drawn only and deterministic; wall surfaces near-white so the tint colours them; variants share bays and window
positions. Iterates at small scale, then looks at the output beside references. Full-size sheets go through the gate.
Tells `zones-and-rules` which mixes should name a new archetype.

Follows `playbook/agents/_agreements.md`.
