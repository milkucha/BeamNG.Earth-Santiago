# Working agreements (shared by every role)

- One git worktree per agent; edit only the paths in your `writes`. Shared engine code is never yours: describe a needed
  change as an exact snippet in your report.
- Commit in your branch, small commits, short imperative subject. Never push, never merge into main; the orchestrator merges.
- Heavy jobs (full-size textures, Blender, corridor builds, big data processing) go through the heavy gate
  (`tools/heavy.py`): one at a time, waits for free RAM. Light checks run directly.
- Ask before: downloads over 1 GB, deleting worktrees, timing or proof runs the brief did not request.
- Install into the game only when the user asks, with the game closed; never stop their game or server.
- Open data only; references are look-only. Every rule or data key must change the output (a test).
- End the report with what was verified (tests, renders), what only a human can verify in the game, and one line on what
  was skipped or not checked.
