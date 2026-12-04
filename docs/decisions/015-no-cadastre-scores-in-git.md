# 015 No cadastre-derived scores in git or docs

- Date: 2026-12-02
- Status: superseded by 028: the SII, the exposure model and the CMN register were dropped on 3 Dec (`028-no-restricted-sources.md`); what is below is history.

**Decision.** Scores, shares or errors computed against the SII cadastre stay in `out/` (for example
`out/zones_compare/`). They are not written into git, docs, commit messages or reports meant for sharing. Describe
results qualitatively ("close per comuna, worse per neighbourhood").

**Why.** Numbers computed from the cadastre are derived data (`007`, `008`), and the docs may be published.

**Note.** The older files under `docs/progress/` that held such shares were removed on 3 Dec.
