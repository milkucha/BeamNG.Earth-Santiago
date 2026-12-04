# 021 Release 1 scope

- Date: 2026-12-02 (brand names: 2026-11-30, brand-adjacent colours: 2026-12-03)
- Status: active

The user's answers to the questions in `docs/release/split_proposal.md` section 7:

- **Source install only.** The BeamNG.Earth .exe can't be patched (frozen code, and it copies its own mod over ours on
  every start). The hook issue (`020`) is the route to .exe users.
- **Linux deferred.** Windows only for release 1.
- **The generic kit is not shipped** as a player option (`BNE_URBIQ_KIT=generic` stays a dev setup; the simple tier
  uses the same idea).
- **Shop names.** Real small-shop names from OSM and Overture are kept. Chains and big brands get parody names (as
  Lider became "Liber" and Jumbo "Jambo"). No real logos. ~~No brand colours.~~ Colours: see the note of 2026-12-03.
- Restricted sources and their private overlay were dropped on 3 Dec (`028`); heritage from OSM plus hand-drawn zones.

**Replaced.** The proposal's own default "keep `scl` and `bne_urbiq_scl_`" (see `023-naming.md`).

**Note 2026-12-03: brand-adjacent colours.** The user decided that chain stores keep the real brand's hue family, in a
different shade and layout, with a parody name and no real logo, so people recognise a shop without us copying its trade
dress. This replaces "no brand colours" above (and the plum / burnt-orange Liber and Jambo, drawn on the first reading).
Liber is Lider's blue with a yellow accent, Jambo Jumbo's green with orange and yellow. Every other chain in
`packs/scl/brands.yaml` has a parody name and a 2-3 colour palette; its sign board takes them, and a chain's own
supermarket box carries that board on its fascia. Hues are the author's reading of the logos: the user checks them by
eye. Costs no texture and no geometry beyond a quad per sign (the boards are vertex-coloured).
