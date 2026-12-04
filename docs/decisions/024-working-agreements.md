# 024 Working agreements

- Date: 2026-11-28 to 2026-12-02 (collected)
- Status: active

How agents work on this repo. Details for subagents: `docs/AGENT_BRIEF.md`.

- **Orchestrator.** The main session dispatches agents for the tasks the user asks for and stays orchestrator and
  discussion partner (stated 1 Dec). When the session runs on Fable 5.2 or Mythos 5.2, ask the user which model before starting any agent (the user's global rule).
- **Worktrees.** Each agent works in its own git worktree and edits only the files its brief names.
- **Heavy jobs** go through `tools/heavy.py` (one at a time, waits for free RAM). The 8 GB RAM reserve is soft when the
  user isn't working (2 Dec); with the game open, game and server take about 19 GB of 32 GB, so only light jobs then.
  Independent heavy jobs may run in parallel when RAM allows.
- **Commit, never push.** Don't merge into main from an agent; the orchestrator merges.
- **Install** into the game only when the user asks, with the game closed. Never stop the user's game or server; ask
  them to close it.
- **Measurements.** Ask before adding timing or proof runs to a brief (1 Dec: an unasked export timing run cost an
  hour). Correctness tests are fine.
- **Ask before** downloads over 1 GB and before deleting worktrees.
- **Say what is verified** offline (tests, renders) and what only the user can see in the game.
- **Copy renders worth showing** to `docs/progress/NN-name/` with a line in its README.
