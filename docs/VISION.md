# Vision

## Two aims at once
1. **A Santiago I enjoy driving.** A map of Santiago de Chile in BeamNG.drive that looks like the real city, not a
   generic one. Maybe Chile later.
2. **Something other people build on.** The Santiago pack is the showcase. The real product is the tool behind it:
   the engine (Urbiquitous) and the playbook, so anyone can have their own AI agents build a city pack for their
   city, and the idea can spread to the whole world.

So there are three products, in this order: the Santiago city pack, the engine, the playbook.

## Complement, don't replace
The aim is not to replace BeamNG.drive or BeamNG.Earth, or to build a standalone project, unless modularity truly
needs it. This project supplies what the game and the mod don't do: a city's own look, its mix of buildings in the
right places, its landmarks. I'd like it, or parts of it, to be merged upstream some day.

That means, for every agent:
- Don't redo what the game or BeamNG.Earth already does. Don't compete unless ours is actually better.
- Before building anything big, check what BeamNG.Earth's developers are doing or planning (its repo, issues and
  PRs, regional work like the French houses), so we know whether we're reinventing something and how our work stays
  compatible.
- Keep the patch small and the hooks clean, so the module could become an upstream feature
  (`docs/release/split_proposal.md` section 5).

## What a city pack should feel like
- Recognisable from the car: tower heights, landmarks and the character of each district matter more than per-building
  accuracy.
- Honest about its sources: open data with attribution; restricted data only as knowledge, never shipped
  (`docs/decisions/008-derive-knowledge.md`).
- Cheap enough in the simple tier that someone could make one for their own city.

## How we work
Nothing is set in stone. Decisions get challenged and changed, and that is fine as long as it is traceable: every
decision has a file in `docs/decisions/` with why it was made and what replaced it, and the mistakes are in
`docs/history/lessons.md`. The point is to learn from what we did, not to forget it.

Open ideas that are not decided: `docs/ideas/`.
