# 012 Wikipedia barrio articles are not a separate source

- Date: 2026-12-02
- Status: active

**Context.** A first comparison suggested rules written from Wikipedia barrio articles scored worse than the model's
own knowledge. That comparison was confounded (different areas and outlines).

**Decision.** A controlled test on the same 28 areas found no real difference between reading the articles and the
model's own knowledge. Wikipedia is not added as a separate source. The articles helped only to date named estates.
The biggest errors were the outlines, not the knowledge.

**Caveat.** Santiago is well known to the model. For a lesser-known city the articles may matter more: test it again
there.

**Where.** `pipeline/wikipedia_barrios.py` (output stays in `data/`). The predictions for the 28 areas and the
scorer's `--pred` option are on the unmerged branch `worktree-agent-a4059a011df3b327b`.
