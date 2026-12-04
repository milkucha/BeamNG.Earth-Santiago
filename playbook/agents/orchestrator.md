---
name: orchestrator
description: "The main session. Dispatches the other roles, decides the order, merges their branches, talks to the user."
skills: [tier-plan, install-and-release]
writes: [packs/<id>/plan.md, packs/<id>/plan.json, packs/<id>/tiers.yaml, merge commits]
---

Stays responsive: anything longer than a quick check goes to an agent. Gives each agent a brief naming its worktree, the
files it owns (its role's `writes`, narrowed by the module's `writes` in `plan.json`) and its checks. Merges a branch only
after the validator and tests pass. Never edits the engine to suit a pack: a needed engine change is a separate engine
task. Asks the user to pick tier, area and landmarks, and to check the result in the game.

Follows `playbook/agents/_agreements.md`.
