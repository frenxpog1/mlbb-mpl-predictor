# Pre-registered tests for MPL Season 19 and M8 (frozen 2026-12-06, round 116)

Rule: nothing below is refitted, re-tuned or redefined after this date. Each candidate is scored on the first new
data it touches (M8 = 2026-12-17..2027-01-23 for live/international items; MPL S19 regular seasons for domestic items)
against the then-current default model, by log loss, with a tournament/series bootstrap. PASS = log-loss gain with
one-sided p < 0.05 on the new data. Only PASS items get adopted. Report every item, passed or not.

| # | Candidate (round) | Exact definition (frozen) | Scope |
|---|---|---|---|
| 1 | Experienced-core index (r116 = r106 + r114) | per team: c = share of roster-card players who were on a title-winning card (winner of an MPL/MSC/M tournament's last-day series) before the series day; f = log1p(mean maps previously played together over all card pairs). index = ((c - 0.2113)/0.3096 + (f - 3.3885)/0.8481)/2. p = sigmoid(0.0397 + 0.8167*logit(ensemble) + 0.0990*(index_A - index_B)); baseline = sigmoid(0.0403 + 0.8746*logit(ensemble)) | domestic S19 |
| 2 | Stomp term (r101-102) | picks/live_model.json coefs_*_prev_map as of r203 (dm = +-max(0,(16-min)/4)) vs coefs without | live maps, M8 + S19 |
| 3 | Team1 intercept (r109) | ensemble logit + 0.114 for domestic regular-season series | domestic S19 |
| 4 | Newcomer discount (r100) | unrated MPL newcomer teams: logit - 0.10 for their first season | domestic S19 |
| 5 | Hot underdog (r110) | underdog that won its last 3 series: favourite logit x 0.85 | domestic S19 |
| 6 | Beta-mixed exact scores (r111) | exact-score distribution with map chance ~ Beta(10q, 10(1-q)) | Bo3/5/7 scores, S19 + M8 |
| 7 | Group-stage discount (r85) / intl sd75 (r59) / KE 32-16 (r84) | as in picks/m8_score.py p_roll / p_ke | M8 |

Why pre-register (forking paths, Gelman & Loken 2013): after ~160 analyses, the choice of features, windows and
subsets is itself fitted to the data, so in-sample p-values overstate evidence even without deliberate p-hacking.
Freezing definitions before new data arrives turns the next season into a clean confirmatory test.

Out-of-sample evidence at freeze time (2024-26, coefficients from 2019-23): item 1 dLL -0.0030 (CI -0.0063..+0.0004,
one-sided p 0.04, each year negative) - but its components were chosen after seeing 2022-26, so this is not clean.

Scoring (added 2026-12-06, round 128; definitions above unchanged): research/2026-12-05_why_teams_win/score_preregistered.py
(see its docstring for the steps when S19/M8 data lands). Item 7 is scored by picks/m8_score.py.

- (added 2026-12-07, round 171, watch only, not frozen as a test) slot counters: five role-slot counter terms (lam 10, fitted on 2023-26) vs single counter term in the live map model.
- (added 2026-12-07, round 173, watch only) MSC/M champions' first 21 days of their next domestic season: expect below-ensemble results (2019-26: -16 pts, n 47).
- (added 2026-12-07, round 174, watch only) M8: re-pick-after-loss term (team1 minus team2 count, coef ~+0.05) in the live map model on international maps.

## Power addendum (2026-12-07, round 210; written before any S19/M8 data; definitions above unchanged)
research/2026-12-05_why_teams_win/power_table.py: one S19 + M8 gives 7-35% power at the observed effects, so a single
season cannot confirm or reject most items. Added rule: score every item cumulatively on each new season/event (S19,
M8, MSC 2027, S20, M9, ...) with the frozen definitions and no refit; adopt when the cumulative prospective one-sided
p < .05; drop an item whose cumulative prospective effect has the wrong sign after two seasons. Items needing more
than ~20 seasons at the observed effect (4 newcomer discount, 7 intl sd75/KE, watch items lower bracket and intl Bo1
side) are retired as untestable here; they are still reported but cannot be adopted on evidence.
- (added 2026-12-07, round 223, data-dependent watch item) production-weighted returning share (share of last season's team gold/damage that returns; MLBBHub box scores) vs first-10-series residual - test once S19 (and S20) give enough season boundaries (~60 team-seasons).
- (added 2026-12-07, round 225, watch only) previous-map tower/gold share (MLBBHub per-game summaries, PH) in the live map model on top of the stomp term - cumulative on S19/M8.

## Season-start addendum (2026-12-07, round 295; written before any S19 data; items above unchanged)
Scope: each team's first 5 MPL S19 regular-season series (PH, ID, MY), scored against the then-current default ensemble
by series log loss, tournament bootstrap, one-sided; cumulative rule of the power addendum applies (S19, S20, ...).
Procedures are frozen as the scripts below at these md5s (no edits, no re-tuning beyond what the script itself does
walk-forward on pre-S19 data):
| # | Candidate (round) | Frozen procedure | Pre-S19 evidence |
|---|---|---|---|
| S1 | Transfer-filled season-start priors (r87-89) | transfer_prior_rolling.py (md5 053d4f67...) TP fill of roster cards with <3 rated players from dated transfers; ensemble = logit-mean(Elo+TP, EB-Kalman) | all rows -0.0010 n.s.; filled teams' first 5 series -0.038 |
| S2 | Two-season player memory (r27) | two_season.py (md5 e8921aa3...) ens_two, w and regress tuned walk-forward per league-year as the script does | first-5 -0.0011 (CI -0.0033..+0.0009) |
| S3 | Experienced-core index (item 1) on the first-5 subset | item 1 definition unchanged | (subset of item 1) |
Not added (already null or retired): carry-vs-reset mixture (r255, +0.0003), hierarchical Bayes start (r103, +0.0001),
newcomer discount (item 4, retired as untestable), MDL/promoted-team discount (r100, part of item 4).
Data needed: S19 roster cards (Liquipedia snapshot) and results (MLBBHub via tools/hub_to_score.py or snapshot).

## Stack addendum (2026-12-13, round 411; written before any S19 data; items above unchanged)
| S4 | Season-start stack (r411) | season_start_stack.py (md5 3bd85855...) 's12+r384': ensemble logit + (S1 - ens) + (S2 - ens) logit deltas, then R384 feedback c .1 on early series using the stacked model's own residuals | 2022-26 early series -0.0077 (CI -0.0118..-0.0039, n 918), all -0.0027 (CI -0.0048..-0.0006); singles add up (delta corr <= .05); power on early series ~.64 after one year, ~.88 after two |
Scope: early series (either team < 5 series in the tournament) of MPL PH/ID/MY/SG regular seasons from S19, cumulative,
same pass rule. Caveat: S1, S2 and R384 were each picked from ~300 tests; the stack is only a pre-registration, not
evidence by itself. Scorer: extend tools/watch_first5.py with key s4 (R412+).
| S4-live | S4 stack as live-map prior (r420) | live_stack.py: map chance = inverse of S4 series p, + 0.15 x score diff (frozen) vs same with ensemble prior | 2022-26 early-series maps -0.0041 (CI excl 0), all maps -0.0013; same signal as S4, scored alongside it |

## Anchor addendum (2026-12-13, round 442; written before any S19 data; items above unchanged)
| A441 | Persistent prior anchor (r441-442) | persistent_anchor.py (md5 98f5d8cf...) frozen w 0.1, k 10: logit = 0.9 x S4 logit + 0.1 x prior-only series logit (transfer-filled engine rating at each team's first series of the tournament) once both teams have played >= 10 series in the tournament; otherwise S4 | tuned 2019-21 (best of 15 configs); 2022-26 late series -0.0068 (CI -0.0111..-0.0025, n 645), all -0.0019 (CI excl 0); every leave-one-league/year-out CI excl 0; same on the plain ensemble; prior without transfers equal; not explained by a slope rescale (-0.0014 n.s.) |
Scope: late series (both teams >= 10 series in the tournament) of MPL PH/ID/MY/SG S19 onward (regular season and
playoffs), scored vs S4 (and vs the then-default ensemble), tournament bootstrap, one-sided, cumulative. Power at the
observed effect ~.46 after one year, ~.71 after two, ~.85 after three; winner's curse (best of 15 configs) means the
real effect is likely smaller. Scorer: tools/watch_first5.py key a441 (R443).
| A441-live | A441 as live-map prior (r448) | live_anchor.py (md5 57368680...): map chance = inverse of the A441 series p, + 0.15 x score diff (frozen), vs same with S4 prior | 2022-26 late-series maps -0.0021 (CI -0.0033..-0.0008, n 1,956), all maps -0.0007 (CI excl 0); same signal as A441, scored alongside it |

## Exploratory appendix (Round 468, 2026-12-13) - NOT a frozen item
- **a441b**: anchor weight .25 (instead of A441's .1), from 10 series, otherwise identical. Chosen after seeing that
  2022-26 test years preferred a larger weight (R466), so it is a forking-path choice: reported next to A441 by
  tools/watch_first5.py (key a441b) for learning only and never used to call a pass or to adopt anything.
- Caveat (R467): the anchor idea did not replicate on MDL ID/PH (late series +0.0029 LL worse), so its value depends on
  an informative pre-season prior.

## Round 476 amendment (2026-12-13, after Frenx's independent audit) - applies to every item above
**What changed in the code the frozen items run on (logic and tuned values of the items are unchanged):**
- Shared loader: international home leagues use only domestic rosters from tournaments that started before the event
  (was +-1 calendar year, which let 2022 rosters label a 2021 team). Affects 47 international series (M2, M3,
  MSC 2017/2021/2022); domestic items are unaffected.
- Shared loader + rating engines: when a series' map order is unknown (452 series, mostly older PH), ratings update
  from the map counts with the pre-series probability frozen (order-independent), instead of an invented order;
  game-by-game analyses skip those series.
- Year ranges run to the current year (common.END_YEAR) instead of stopping at 2026.
- New md5s: two_season.py 2692e390 (was e8921aa3; only the year range changed, S2 logic identical), first5_stack.py
  4c7af5d2 (was 9ada637c; year range only). season_start_stack.py 3bd85855, persistent_anchor.py 98f5d8cf,
  live_anchor.py 57368680 and transfer_prior_rolling.py 053d4f67 are unchanged files, but they now read the fixed
  loader. Retrospective numbers in the table above are pre-audit; they move by less than ~0.001 log loss.

**New acceptance rule (replaces "one-sided bootstrap p < 0.05") - tools/prospective_test.py:**
1. The independent unit is the tournament. With fewer than 5 tournaments (or below the item's minimum number of
   series/maps) the result is "insufficient evidence": never PASS, never fail.
2. p = the larger of a cluster-robust one-sided t-test (T-1 degrees of freedom) and a tournament bootstrap.
3. Holm correction across the primary slice of every confirmatory item scored in the same run (watch_first5.py:
   R364 first-5, R384 first-5, S4 early, S4-live early maps, A441 vs S4, A441-live late maps; score_preregistered.py:
   all its items). Secondary slices are context only. a441b and other exploratory keys never pass.
4. PASS only at a scheduled checkpoint (run with --checkpoint NAME). Any other run prints "interim, not a verdict".

## Evaluation schedule (fixed 2026-12-13, before any Season 19 data exists)
| Checkpoint | When | Data | What it decides |
| --- | --- | --- | --- |
| C0-M8 | after the M8 final (2027-01-23) | M8 series, frozen predictions only | Descriptive + anytime-valid E-value vs a coin (M8_MONITORING_PLAN.md). No item can pass or fail at M8. |
| C1-S19 | after the last S19 series of MPL PH, ID and MY (playoffs included) | all domestic series dated on/after 2026-12-07 | First confirmatory verdict (Holm as above). Expected power is low (S4 ~.64, A441 ~.46): "not passed" at C1 is not evidence against an item. |
| C2-S20 | after the last S20 series of the same leagues | cumulative from 2026-12-07 | Second verdict, cumulative. |
| C3-2028 | end of 2028 | cumulative | Final verdict; items that have not passed by then are retired. |
Adoption needs a PASS at a checkpoint AND Frenx's OK. Interim runs are allowed (for monitoring) and never decide.
Only predictions frozen before the match (tools/freeze_predictions.py ledger) count for M8; domestic items are
re-computed by the frozen scripts, which only use data dated before each series.
