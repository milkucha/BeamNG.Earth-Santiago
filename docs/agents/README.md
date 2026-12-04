# Agent records (internal, not for release)

Reference for writing the playbook's skills and agents.

- `briefs/`: every brief and follow-up sent to a subagent, per session, made by `tools/sessions_digest.py` from the
  archived transcripts.
- `token_use.md`: tokens per session and per model, from the same transcripts.
- The full transcripts (about 1.1 GB, every message and tool call) are archived in `data/sessions/claude_transcripts/`
  (not in git). Claude Code deletes its own copies after 30 days; rerun the robocopy in this file's history to
  refresh the archive before that.
