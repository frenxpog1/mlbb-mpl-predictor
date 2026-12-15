# New research priorities (Frenx, 2026-12-13 19:45Z): preregistration, round 481

Rules for all three priorities:
- Historical data (2019-2026) is development only. Nothing here changes the official model, the frozen M8/S19
  forecasts, PREREGISTERED_S19.md or the forecast ledger. A candidate goes forward only by a written S19/S20 amendment
  that Frenx approves, and is then judged on prospective data.
- Each hypothesis below is fixed before it is run: data cutoff, baseline, single model spec, metric, stopping rule.
  No grid search. Negative results are recorded.
- Evaluation: time-ordered (anything fitted uses only earlier seasons/years), on the same eligible matches for
  candidate and baseline. Report accuracy, log loss, calibration slope, coverage (eligible / all) and tournament-cluster
  bootstrap 95% CI; MPL PH separately wherever PH has eligible matches.

## Earlier rounds that overlap (checked before starting)
| Priority | Earlier rounds | What they found | What is new now |
|---|---|---|---|
| 1 Player-level | R8 lineup changes, R154 ID player Elo (previous lineup), R233 lineup deviation (hub), R235 player Elo hub 3 leagues, R16/R236 player-hero, R13 synergy, R114 familiarity, R116 experience-core (frozen S3) | all null or n.s. (R154 blend -0.006 LL, CI spans 0; R235 +0.003) | forecast-time availability audit; shrinkage; compared on the SAME eligible series as the official ensemble; coverage reported |
| 2 Playstyle | R31-36 style traits, R38-40 style clashes (out_style_clash.json), R257 comeback style, R286 draft discipline, R142 pace | null | profiles fitted per training window, stability check, interaction vs continuous features (not started) |
| 3 Self-supervised draft | R159 supervised pretrain + fine-tune (nn_pretrain.py: worse, +0.0046 LL), R272 hero BT, R325 RAPM | worse | masked-hero objective on unordered drafts (no win labels in pretraining); embeddings fed to the existing locked-draft model (not started) |

## Priority 1, step A: availability audit (descriptive, no model)
What is known at forecast time (before game 1) for each domestic series:
- announced starters: no free source publishes them (MLBBHub, id-mpl.com, Liquipedia all record players after play).
- season roster card (Liquipedia tournament page): registration list, page revision time not stored -> "known at
  season start, timestamp unverified".
- last observed lineup: from tools/p2_lineups.py, dated strictly before the series day -> usable at forecast time.
- game-1 lineup: observed only after play began -> NOT usable pre-match; used only to measure how often the last
  observed lineup was right.
- roles: MLBBHub 'lane' (part of 2026 only), Liquipedia transfers 'pos'; coverage reported.
Script: tools/p2_player_audit.py.

## Priority 1, step B: H-P1 one simple player model (fixed before running)
- Ratings: player Elo on the 400 scale, k = 16 per map, start 0, carried across seasons with no regression, updated
  only from maps with 5 dated players per side (p2_lineups.csv: id-mpl.com MPL ID S9-S18, MLBBHub PH/ID S17-18, MY
  S18). One source per map (MLBBHub preferred where both exist; they agree 740/740).
- Shrinkage: a player's rating used for forecasting = raw x n/(n+20), n = maps played before the series.
- Feature: x = (mean shrunk rating of team A's last observed lineup - same for B) x ln10/400.
- Prediction: logit p = logit(p_ensemble) + beta x; beta = logistic regression with offset, fitted on eligible series
  from earlier calendar years only (pooled leagues). Baseline: p_ensemble from out_rolling_predictions.csv (official
  rolling dev predictions, fixed pipeline).
- Eligible: domestic series in out_rolling_predictions.csv, years 2023-2026, both teams with a last observed lineup
  dated before the series day; years with no earlier eligible data for beta are skipped.
- Primary metric: log-loss difference vs the ensemble on eligible series, tournament-cluster bootstrap CI.
- Stopping rule: one run. If the CI is entirely below 0, it becomes a development candidate (written up, no adoption,
  S19 amendment only with Frenx's OK). Otherwise it is recorded as negative and player-strength work waits for a new
  kind of data (announced starters or wider lineup coverage).
Script: tools/p2_player_model.py.

## Priority 2 and 3: plans (to be fixed in full before their runs)
- P2-S (playstyle): features only from verified per-map data available before the series (duration, kills, gold/min,
  objective shares where present, draft role mix); z-scaling and k-means fitted inside each training window; stability
  = same-team profile correlation across adjacent windows; added value tested as (a) continuous style differences and
  (b) cluster x cluster interaction, both on top of ensemble + league + patch; no style names unless a cluster is
  stable and interpretable.
- P3-M (masked hero): train on unordered 10-hero drafts from all layers dated before each test year; mask one hero,
  predict it from the other 9 (+ bans). Baselines: hero frequency, co-occurrence (PMI). Downstream: add the learned
  draft-quality score to the current live locked-draft model (form + counters) on 2023-26 maps, same rows. No pick-order
  models (order not independently verified). Draft never enters pre-match forecasts.

## Priority 1, step C (round 484): what is left after the overlap check
- Roles: only MPL MY S18 has per-map roles (MLBBHub lane, 41 eligible series) -> not testable; gap recorded.
- Hero experience: player-hero records already null twice (R16 id-mpl.com, R236 MLBBHub) -> not repeated.
- Hero synergy: R13 null -> not repeated.
- Continuity: R8 (lineup changed vs not, per-map ID) and R233 (lineup deviation, MLBBHub) null -> not repeated.
- Familiarity was only tested with season roster cards (R114, -0.0015 borderline). With dated per-map lineups it can be
  measured on the players who actually play. That one test is H-P2.

### H-P2 lineup familiarity (fixed before running; one run)
- Feature per team: log1p(mean over the 10 player pairs of the last observed lineup of the number of maps that pair
  played together for this team before the series day). x = feature(A) - feature(B).
- Same data, linking, earlier-day cutoff, eligible series rule, baseline (official ensemble), beta fit (earlier years
  only, pooled), metric and bootstrap as H-P1; the eligible set is required to be identical to H-P1's 610 series.
- Stopping rule: one run; CI entirely below 0 -> development candidate (no adoption); otherwise negative and the
  player-level priority closes until new data (announced starters, roles) exists.

## Priority 2: playstyle matchups (spec fixed in round 485, before any outcome is looked at)
Earlier, single continuous style terms were null: pace and fast-win share (R39 style_clash.py), comeback/late game
(R257), draft pace (R142), team comfort/discipline (R44, R286). New here: multi-feature profiles, window-fitted
scaling and clustering, a stability gate, and cluster interactions compared against continuous differences.

Profile (per team key, casefold across seasons; only maps dated on EARLIER days; 180-day exponential half-life; core
Liquipedia maps, all four MPLs; a team needs >= 10 decayed maps):
  p1 mean map duration (min); p2 share of wins under 13.3 min (shrunk to league share with 5 pseudo-wins);
  p3 mean loss duration minus mean win duration; p4 blue-minus-red win rate (shrunk, 10 pseudo-maps per side);
  p5 hero-pool breadth = exp(entropy) of the team's picks; p6 meta conformity = mean league pick share of the team's
  picks in the same window.
Step A (round 485, descriptive, no outcomes): profiles at each season's start (first day of every MPL season
2021-26); z-scaling and k-means (k = 4, fixed, 20 seeds, best inertia) fitted on that cut-off's profiles only.
Stability gate: (a) same-team profile correlation between consecutive season starts vs different-team pairs;
(b) adjusted Rand index of cluster labels for teams present at consecutive cut-offs. Gate passes if (a) same-team
mean r - different-team mean r >= 0.2 and (b) median ARI >= 0.2. Gate fails -> clusters are not used (only continuous
features go to step B), and no style labels are assigned.
Step B (one run, later): on the ensemble logit + league intercepts, rolling by year (fit on earlier years only),
2023-26 domestic series: (i) continuous: 6 profile differences (A - B, z-scaled in window), (ii) only if the gate
passed: cluster(A) x cluster(B) one-hot (16 cells, ridge 1.0). Primary: dLL vs ensemble on the same eligible series
(both teams profiled), tournament bootstrap CI, PH separately, coverage, calibration. Stopping: one run each; a CI
entirely below 0 makes a development candidate only.

Step A result and one correction (round 485): the first stability run compared profiles at consecutive season starts,
which share most of the same 180-day window and so looked very stable (r ~.93). Before any outcome was used, the gate
was re-run as written in spirit, on DISJOINT windows ([c-180, c) vs [c, c+180), scaling and k-means fitted separately).
Result: same-team r .11 vs different-team -.02 (gap .12 < .2), median ARI .00 (< .2) -> GATE FAILED. Clusters are not
used and no style labels are assigned. Per-feature persistence: duration .23, pool breadth .25, fast wins .14,
loss-minus-win duration .13, side split .02, meta conformity .01. Step B keeps only (i), the continuous differences.

Step B result (round 486, tools/p2_style_test.py, one run): 1,464 of 1,907 domestic series 2023-26 eligible (both teams
profiled; SG lowest, 23-48 per year). LL 0.6161 vs ensemble 0.6135 (+0.0027, CI -0.0017..+0.0073), accuracy 64.9 vs
66.1%, calibration slope .89 vs .95. PH +0.0016 (CI -0.0060..+0.0095), ID +0.0005, MY +0.0097, SG -0.0014 (all spans
0). By year +0.0033, -0.0044, +0.0006, +0.0098. NEGATIVE: playstyle priority closed (profiles unstable, no added value).

## Priority 3: self-supervised masked-hero draft learning (spec fixed in round 487, before any outcome is looked at)
Difference from round 159 (nn_pretrain.py): R159 pretrained a SUPERVISED win-label model (hero biases + antisymmetric
counter embeddings, target = which side won) and was worse (+0.0046 LL). Here the training target never uses the map
result: the model learns which hero completes a draft (masked-hero prediction, like a word-in-context model). No pick or
ban order is used (pick order is not verified; lists are role-ordered from 2023), so every draft is treated as two
unordered sets. Draft information stays out of pre-match forecasts.

Data: all drafted maps of the core, extra and 'more' Liquipedia layers (deduplicated exactly as in R159; hero names via
hero_alias.canon_maps). Bans are not in the map loader and are left out.
Time: refit at the start of every quarter 2023Q1-2026Q4 on maps dated strictly before the cut-off, sample weights
halving every 180 days back from the cut-off. Test rows = core-layer maps inside the quarter.
Task: for each test map, each of its 10 heroes in turn is hidden; predict it from the other 9 (4 teammates, 5
opponents) over all heroes seen before the cut-off minus the 9 shown (a hero unseen before the cut-off counts as
p = 1/(n+1) for every model, so all models score the same rows).
Models (fixed, no tuning on test quarters):
  M0 frequency: decayed pick share before the cut-off (+1 pseudo-count each).
  M1 co-occurrence (PMI): log M0(h) + sum over teammates t of shrunk PMI_team(h,t) + sum over opponents o of shrunk
     PMI_opp(h,o); PMI from decayed pair counts with 5 pseudo-pairs toward independence.
  M2 embedding (self-supervised, numpy, Adam): score(h) = b_h + e_h . (mean_t T_t + mean_o O_o), d = 16, full softmax,
     L2 1e-4, 4 epochs, lr 3e-3, seed 487; trained on every hero position of every training map.
Step A metric: mean masked log loss on 2023-26 test rows (primary), top-1 and top-5 accuracy, PH separately; tournament
cluster bootstrap (2,000) for M2 - M1 and M2 - M0.
Step A stopping rule: step B runs only if M2's log loss is below BOTH baselines with the CI vs M1 entirely below 0.
Otherwise priority 3 closes for unordered drafts (record negative; reopen only with verified pick order).
Step B (one run, next round, spec fixed now): draft-fit score per side = sum over its 5 heroes of log p_M2(h | other
9) minus the same for the opponent (pseudo-likelihood difference), added as one extra term to the adopted live map
model (pre-series map logit, score, side, form, counter, stomp) on the same 2023-26 rows as R159, rolling by year,
series-cluster bootstrap, PH separately, accuracy, LL, calibration slope. CI entirely below 0 -> development candidate
only (no adoption without prospective validation).
Step B implementation note (round 488, written before the run): as in round 159, the quarterly M2 models are also fit
from 2022Q1 so that the 2023 coefficient of the rolling-by-year fit has earlier rows (2022) to learn from; scored test
years stay 2023-26. A map whose 10 heroes are not all seen before its cut-off gets draft-fit 0 (row kept, counted).
Rows = the R159/R138 live map rows (domestic Bo3/5/7 from out_rolling_predictions.csv, ensemble prior). Seed 488.

Step B result (round 488, tools/p3_draft_fit.py, one run): 4,785 live map rows 2023-26 (1,819 series; 15% of maps had
a hero unseen before the cut-off -> draft-fit 0). LL 0.6441 vs 0.6439 (+0.0001, CI -0.0002..+0.0004), accuracy 62.8 vs
62.8%, slope 1.106 vs 1.109; PH +0.0003 (CI -0.0003..+0.0009); every league and year spans 0; coefficient ~0
(-0.0003). Draft-fit alone picks the map winner 49.6%. NEGATIVE: knowing which heroes "belong" in a draft says nothing
about who wins beyond form + counters. Priority 3 closes for unordered drafts (reopen only with verified pick order).
