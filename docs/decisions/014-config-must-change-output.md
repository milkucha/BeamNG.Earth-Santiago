# 014 Every rule or data key must change the output

- Date: 2026-12-02
- Status: active

**Context.** Work that never reached the game, more than once: neighbourhood `era` / `materials` / `floors` fields
the code never read, calibration written into a document, runtime files left in a worktree. The user: "This should
not repeat ever again."

**Decision.** Every key of a rule or data file must provably change the output: a test that changes its value and
sees the classification change (`tests/test_dead_config.py`), or an entry in its `DOC_ONLY` allow-list with the
reason. Evaluate what the game would draw (classified or built output), never an intent document. When an agent
reports a gain, check that it changed files the runtime reads, and that those files reached main and the install.

**Why.** The user judges by what shows in the game. Config that is never read looks like progress and isn't.

**Replaced.** Nothing. Applies to every brief that adds rules or data.
