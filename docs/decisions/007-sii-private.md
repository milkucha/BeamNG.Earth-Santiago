# 007 The SII cadastre stays private and local

- Date: 2026-11-27 (licence re-checked 2026-12-01)
- Status: superseded by 028: the SII, the exposure model and the CMN register were dropped on 3 Dec (`028-no-restricted-sources.md`); what is below is history.

**Context.** The SII "Detalle Catastral" has year, material, quality, use and built area per property, no geometry.
It sits behind the user's own login. Its site terms allow personal, non-commercial use and forbid redistribution.

**Decision.** SII data is used locally only. It lives in `data/sii/`, is never sent to an online service (no
geocoder), and is never committed or shipped. Files derived from it per building are gitignored: `known.json`,
`zones.json` and `heritage.json` in `scl/assets/` (heritage because of the CMN, see `008`). The `cadastre` setup
exists locally, for comparison only.

**Why.** The terms forbid sharing it, and a public pack must not carry it.

**Replaced.** On 27 Nov the first plan was to go without the SII (the login was buggy); the user got the files the
same day and it was wired into the classifier. A "bring your own SII login" script for players was rejected on
2026-12-01: players won't do it and many have no RUT. See `008-derive-knowledge.md` for what the cadastre is still
used for.
