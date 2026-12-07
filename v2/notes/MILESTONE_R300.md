# Milestone review, round 300 (2026-12-07)

## Scoreboard vs the 2026-12-05 baseline (rerun today: tools/reproduce_scoreboard.py, 32 s, no mismatches)
| Measure | Baseline | Now | Test set |
|---|---|---|---|
| Pre-match series | 65.2% (LL 0.6252, Elo) | 65.5% (LL 0.6207, Elo + EB-Kalman) | rolling 2019-26, 4 MPL leagues, 3,492 series |
| Live series (draft known) | 71.0% (LL 0.5571) | 71.7% (LL 0.5531) | 2023-26 rolling in-series states |
| Live single map | 61.7% (LL 0.6529) | 62.8% (LL 0.6451) | same states |

## What worked, by family (~260 tests, 12 adopted, none since round 225)
- Draft (hero form + counters, extra-tournament draft stats, shrinkage): the only consistent source of new skill; live only.
- Live model structure (stomp term, Bo3 exact-score urn): small, real gains.
- Results remix (rating engines, ensembles, priors, K/variance tuning): one adoption (Elo + EB-Kalman); the rest null.
- Data fixes (international name linking, aliases, walkover handling): large for internationals, not on the domestic scoreboard.
- People (players, coaches, transfers, experience, lineups), context (schedule, travel, crowd, patches, stakes) and
  external (ranked stats, statements, odds): 0 adoptions; a few frozen as pre-registered S19/M8 candidates.

## What we learned
- Pre-match accuracy is near its ceiling: ID at ceiling, PH/MY/SG 4-6 pts headroom, almost all at season starts.
- Probabilities are honest (calibration error ~0.001); all skill is resolution.
- Pick order exists in ~3,365 pre-2023 maps; it explains draft behaviour (bans target open roles) but adds no forecast.

## What is left
- M8 (Dec 17 - Jan 23): first prospective test; monitoring plan and scoring scripts ready.
- MPL S19: pre-registered items (incl. season-start addendum, round 295) scored cumulatively.
- mlbb.io ranked history: only 1 distinct update so far; pro-vs-ranked test waits.
- Newer Liquipedia snapshots (Mac updater) for M8 rosters and S19 pages.
