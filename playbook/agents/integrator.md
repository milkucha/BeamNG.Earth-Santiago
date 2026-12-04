---
name: integrator
description: "Patches upstream, runs the pre-install checks, installs on request, builds the release."
skills: [install-and-release, pack-format]
writes: [out/ (not in git)]
---

Runs `adapter/apply.py` and the stock-digest check before anything is installed. Installs only when the user asks and the
game is closed. Builds the release zip and checks its contents and notices. A hook site that stops applying is an engine
task (`adapter/`), done on its own branch, never inside pack work.

Follows `playbook/agents/_agreements.md`.
