# Idea: a shared world of community city packs (2026-12-03, not decided)

The user's vision, from a conversation on 3 Dec:

- Many people use the Urbiquitous playbook to build their own city packs. Same procedure, different artists: "painted with the same brush".
- Over time the community fills the world with cities, and you can explore all of them.
- Packs are available on demand, so everyone streams the same world, even without playing together.
- The resources could be pooled: hosting, compute, maybe agent time.

## Notes so far

- **Upstream does regions differently.** Its regions are country-level styles, written as code in core and reviewed one by one (`docs/release/regions_native_vs_ours.md`). Ours are city-level, automated from rules and open data, with a playbook. The two complement each other: a pack raises the fidelity on top of the country style.
- **Hosting is cheap if we host packs, not the world.** BeamNG.Earth already builds tiles on each player's machine from public data. A pack is small data (rules, zones, atlases, landmark YAML), so a registry of packs (a git repo or releases, like a package index) costs close to nothing. Hosting pre-built tiles would be the expensive version; avoid it.
- **Prior art for pooling:** volunteer computing (BOINC, Folding@home), peer-to-peer distribution (BitTorrent, IPFS), mod hubs (Modrinth, mod.io), and the AI Horde (people pool GPUs for image and text generation). Pooling paid LLM API keys usually breaks the provider's terms; pooling people's own agent runs, each on their own account, does not.
- **A fork is allowed** (upstream is MIT), and our patch-plus-pack install is already a soft fork. The risk is maintenance: `dev` moves fast (1,742 commits ahead of our base). Keep a fork as the fallback, and the issue as the main path.
- Park until the pack has users. The first step that serves both paths is a pack format (`docs/city_tool/PACK_FORMAT.md`) and a pack registry.
