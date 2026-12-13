# Brainstorm 8 (R433, 2026-12-13)

Closed families (do not re-open): results remixes, roles (R215), coaches (R5/R147/R217), off-season activity (R219),
production continuity (R32/R432), transfers beyond S4, experience (R116/R310), draft families, live terms, S4 4th part
(R419), S4 at internationals (R425), S4 weights (R426).

| # | Hypothesis | Duplicate? | Data | Expected size | Score |
|---|---|---|---|---|---|
| 1 | S4 by series format: helps Bo3 regular season but hurts/does nothing in Bo1 tiebreakers and Bo5 playoffs (early playoff series are not "early" for teams) | new (format slices) | have | descriptive; guards S4 scope | 4 |
| 2 | Decision value of S4: how often S4 flips the favourite on early series and how often the flip is right (vs coin) | new (R152 was for ensemble) | have | practical for picks | 5 |
| 3 | S4 priors in the season standings simulation (R150): does Spearman / playoff Brier improve when the sim starts from S4-adjusted early predictions? | new | have (s19_preseason.py, R150) | small, but a second outcome to watch on S19 | 4 |
| 4 | S4 for MY/SG split by import share | partly R336 (import gap null) | have | small n | 2 |
| 5 | S4 vs opening-week schedule strength (R214) | R214 null; likely dup | have | ~0 | 1 |
| 6 | S4 on map-level Bo1 calls | covered by R420 live early maps | have | dup | 1 |
| 7 | Ranked meta (mlbb.io) as a draft prior | queued ~Jan 5 (R334) | needs >= 10 snapshots | - | wait |
| 8 | "S4 confidence": is S4 calibrated (slope) on early series, or does it over-sharpen? (R417 found gains on favourites that win) | new | have | needed before any adoption | 5 |
| 9 | S4 on second-split vs first-split by league (R417 partial) | dup of R417/R418 | have | - | 1 |
| 10 | S4 + team1 listing intercept (pre-registered item 3) interaction | small, items independent | have | ~0 | 2 |

Chosen:
- R434 = #8 S4 calibration on early series: logistic recalibration slope/intercept of S4 vs ensemble on 2022-26 early
  series (fit-free: report slope, ECE, reliability bins), plus by league; if S4 over-sharpens (slope < 0.9), check
  a frozen half-shrink variant only as a diagnostic (no new pre-registration unless clearly better and fit on 2019-21).
- R435 = #2 + #1 decision value and format scope: on early series, share where S4 flips the ensemble favourite, accuracy
  on flips, and S4 gain by format (Bo1 / Bo3 / Bo5+, regular vs playoff), tournament bootstrap.
Later: #3 standings sim with S4 (R436 candidate).
