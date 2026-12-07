# Brainstorm 6 (Round 387): why do early-season residuals persist?

Starting point (R384/R386): within a tournament, in each team's first 5 series, the last series' ensemble residual
predicts the next one (lag-1 autocorr +0.064; feedback c=0.1 -0.0021 LL on early series 2022-26). Only lag-1 matters,
only early, ID/MY carry it, SG goes the opposite way. Duplicates checked against README (R22 faster early Elo,
R233/R117 streaks, R358/R364 first-5 margin/stack, R359 start variance, R27 transfers).

| # | Hypothesis | What would show it | Data in hand | Duplicate? |
|---|---|---|---|---|
| H1 | Under-reaction: both ensemble members update too little early, so the residual is leftover learning | A residual from map shares (not series result) carries more; R384 = a series-level k bump | rolling preds + map scores | R22 tested faster map-level Elo only, not a series-level surprise term |
| H2 | Map margin: a 2-0 vs 2-1 surprise holds more information than win/loss | residual on map-share minus expected map share beats series residual | events() map scores | new |
| H3 | League persistence: leagues where strength is stable (ID/MY .97/.83) keep surprises, volatile SG (.64) mean-reverts | per-league c sign tracks Round-1 persistence | out of R1 + R386 | descriptive, partly in R386 |
| H4 | Roster turnover: teams that changed most in the off-season are mis-priced longest | feedback stronger for high-turnover teams | transfers.csv, roster cards | new interaction (R27/R87 used turnover for priors, not for feedback) |
| H5 | Opponent misrating: the last opponent was itself misrated, so the residual is partly the opponent's | adjust residual by opponent's own later-known surprise (walk-forward only) | rolling preds | new, risk of leakage |
| H6 | Patch timing: a new patch near week 1 rewards fast adapters | feedback stronger when a patch landed within 14 days before the series | csv_data/patches.csv | R9/R160 patches null on level, not on feedback |
| H7 | Cross-tournament carry: the last residual of the previous tournament predicts the first series of the next | lag-1 across the tournament boundary | rolling preds | new (R384 resets per tournament) |
| H8 | Schedule density: teams playing twice in a week carry form (ID/MY schedules) | feedback stronger when gap to previous series <= 4 days | series dates | R4 rest null on level only |
| H9 | Psychology/momentum | - | - | duplicate of R117/R233 (streaks = independence), skip |

Ranking (value x testability, no leakage): H2 (+H1) first, H4 second. H7 is cheap and can ride along with H2.
Queue: R388 = H2/H1/H7 (map-margin residual, series vs map, cross-tournament lag); R389 = H4 turnover x feedback
(+H3 per-league persistence table); R390 data check Dec 12+ (M8 draw); R391 meta-review 28.
