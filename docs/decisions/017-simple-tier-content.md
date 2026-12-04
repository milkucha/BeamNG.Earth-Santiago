# 017 What goes in the simple tier

- Date: 2026-12-02
- Status: active, with one open question

**Decision.** `simple` is the cheap per-city work over open data:
- open zones, the hand-drawn neighbourhoods and Open Buildings floors (the user: cheap and effective, so simple);
- the archetypes in their pre-photo façades (`BNE_SCL_TEX=v1`);
- our public-space placement in stock models and materials (`BNE_SCL_KIT=generic`);
- a few landmarks (`019`), no Metro.

`complex` adds photo-referenced façades, custom models (trees, street kit, supermarkets, front walls and rejas),
every landmark, and infrastructure (Metro).

**Open, for the user.** Whether the river colour, the Mapocho bridge railing, the comuna entry signs and the
public-space paint stay in simple. Today the `simple` setup still draws them, because no switch hides them.

**Why.** A simple pack has to be cheap enough for someone to make for their own city, and still read as that city.
