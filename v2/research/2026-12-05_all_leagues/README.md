# Predict every league and internationals (2026-12-05)

`backtest.py` (results.json), `patterns.py` (patterns.json), `backtest_tests.py`. Walk-forward by day; settings chosen on
2021–22 (internationals: before 2022), reported on 2023–26 (internationals: 2022–26). Retrospective.

Engine: team rating inside each tournament, started from its players' carried values (handles rebrands/transfers),
updated per map. "Pooled" = all leagues + internationals with league offsets learned only from international maps.

| League (2023–26) | Series | Own-league model | Pooled model | Luck ceiling (Bo3) |
|---|---|---|---|---|
| MPL PH | 512 | 69.5% / LL 0.595 | 68.0% / 0.600 | 72.4% |
| MPL ID | 624 | 63.0% / 0.648 | 63.0% / 0.646 | 65.7% |
| MPL MY | 451 | 67.2% / 0.608 | 66.1% / 0.608 | 72.6% |
| MPL SG | 278 | 61.5% / 0.653 | 62.6% / 0.643 | 70.9% |
| Internationals 2022–26 | 394 | no offsets 64.5% / 0.631 | with offsets 66.0% / 0.619 | — |

Internationals between different regions only: 71.4% / 0.590 (266 series). Region record alone: 59.1%.
Learned offsets (Elo, end of data): PH +129, ID +80, MY −78, SG −169; 'unknown' +182 = non-SEA teams whose players
never appear in MPL rosters (e.g. CIS/MENA teams), so it is not one region.

Cross-league in-series pattern (beyond pre-series strength, 2021+): after winning a map, the next map is +3 to +5 pts
above expectation in every league; after a loss −4 (PH) to +1 (MY). Game-1 winner takes the series 77–80% everywhere.

PH gate (same 384 S12–S17 series): pooled data 65.1% / 0.6066 vs own-league 67.7% / 0.6026 — not passed.
Settings chosen on all four leagues instead of PH alone: for this engine 0.6026 -> 0.5917; applied to the PH reference
team Elo (k 24, regress 0.7): 67.4% / 0.5858 vs 68.2% / 0.5866 — log loss tie, accuracy −0.8 pt; not adopted.
Ceiling method: luck-vs-skill split of regular-season map records -> strength spread -> how often the truly stronger
team wins a Bo3. It ignores Bo5 playoffs and in-season changes, so treat it as approximate.
