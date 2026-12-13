# Watch-list readiness (round 351, 2026-12-07)

Every pending check: what it needs, when, whether a script exists, and its pass rule. Nothing gets refit on new data. The general rule from notes/PREREGISTERED_S19.md is a one-sided p < .05 with no refit, unless a row below says otherwise.

## Pre-registered (frozen) tests, notes/PREREGISTERED_S19.md
| # | Item | Data needed | Earliest | Script | Pass rule | Next step |
|---|---|---|---|---|---|---|
| F1 | Experienced-core index | S19 domestic results | ~May 2027 (S19 end) | score_preregistered.py | frozen rule in PREREGISTERED_S19 | run after S19 |
| F2 | Stomp term (live) | M8 + S19 maps with durations | Jan 23 2027 (M8), S19 | score_preregistered.py | frozen | run after M8 / S19 |
| F3 | Team1 listing bonus | S19 | S19 end | score_preregistered.py | frozen | |
| F4 | Unrated newcomer discount | S19 | S19 end | score_preregistered.py | frozen | |
| F5 | Hot underdog shrink | S19 | S19 end | score_preregistered.py | frozen | |
| F6 | Exact-score extra variance | S19 + M8 | Jan 23 2027 | score_preregistered.py | frozen | |
| F7 | International settings (group discount, sd 75, slow updates) | M8 | Jan 23 2027 | picks/m8_score.py | frozen | after each M8 day |

## Watch items (reported, adopted only if they hold)
| Item | Origin | Data needed | Earliest | Script | Pass rule | Next step |
|---|---|---|---|---|---|---|
| Strength-adjusted hero stats | R317-320 | S19 maps (MPL domestic) | S19 mid-season | tools/watch_score.py (automated) | LL improvement with series-bootstrap CI excluding 0, no refit | `tools/watch_score.py --after 2026-12-07` |
| Underdog hero-uncertainty term | R241 | M8/S19 maps | Jan 2027 | draft_uncertainty.py (research script; manual) | **added now:** dLL < 0 with CI excluding 0 on post-2026-12-07 maps, frozen coefs | run draft_uncertainty.py restricted to day >= 2026-12-07 |
| Role-specific counter weights | R171 | S19 maps | S19 mid | manual | **added now:** same as above | |
| Champions start badly (-16 pts first 3 weeks) | R173 | S19 first 3 weeks, M8 champion | ~Mar 2027 | manual | **added now:** sign matches and 1-sided p < .10 (small n, descriptive) | |
| Re-pick a hero just lost with (intl) | R174 | M8 drafts | Jan 23 2027 | manual | **added now:** sign matches, report n | |
| Lower bracket vs unbeaten (playoffs) | R165 | S19 playoffs | ~May 2027 | manual | descriptive only (36 cases) | |
| Blue side in international Bo1 | R179 | M8 wildcard/Swiss Bo1 maps | Jan 2027 | manual | **added now:** blue rate vs 51.7%, binomial 1-sided p < .05 | |
| Ranked hero win rates as draft prior | R334 | 30+ daily mlbb.io snapshots (6-hourly task) | ~2027-01-05 | **missing** (to write when data is ready) | R332 screen (ambiguity >= 2x, signal >= 0.05), then dLL CI excluding 0 on M8/S19 maps | write ranked_prior.py in January |
| Expert pre-season rankings | R343-346 | pre-week-1 articles, PH S19 / ID S19 / MY S18 | Feb-Mar 2027 | preseason_rank.py --season | >= 12 league-seasons; rho >= .25 and season-block CI excluding 0 | follow PRESEASON_RANKING_LOG.md |
| Stacked first-5 hints (two-season start blend + early fast-win weighting) | R358/R364 | S19 weeks 1-3 (domestic) | ~Mar 2027 | tools/watch_first5.py (automated, R379) | first-5 slice: dLL < 0, one-sided tournament-bootstrap p < .05, >= 30 series; w/m/n frozen, k/regress picked on the 2 prior years | `tools/watch_first5.py --after 2026-12-07` after rolling_eval on the new snapshot |
| Early residual feedback (last-series residual, c=0.1 frozen, either team < 5 series this tournament) | R384/R385 | S19 weeks 1-3 (domestic) + M8 | ~Mar 2027 | tools/watch_first5.py key r384 (automated, R385) | first-5 slice: dLL < 0, one-sided tournament-bootstrap p < .05, >= 30 series; nothing tuned | `tools/watch_first5.py --after 2026-12-07` after rolling_eval on the new snapshot |
| Player age (birth dates) | R335/338 | Mac player_cache coverage count | next Mac session | **missing** (parse step) | coverage >= 60%, then rolling test like R336 | data-expansion thread / RC |

## M8 runbook (notes/M8_RUNBOOK.md)
| Step | Trigger | Script | Status |
|---|---|---|---|
| Swiss draw + rosters | Liquipedia M8 page (draw expected Dec 12-16) | Mac snapshot, then picks/m8_model.py | waiting |
| Pre-event odds | after the snapshot | picks/m8_sim.py --sims 20000 | ready |
| Daily scoring | each match day Dec 17 - Jan 23 | picks/m8_score.py | ready |
| Frenx's title pick (Team Falcons PH) | after Jan 23 | frenx_vs_model/m8_title_picks.csv | ready |

## Gaps found
1. Six manual watch items had no written pass rule. Rules were added above (marked "added now", written before any new data exists).
2. The ranked-prior script does not exist yet. Write it once the snapshots cover about 30 days.
3. Player age has no parser. It needs a Mac session.

## Update (round 379)
tools/watch_first5.py now scores the R364 item automatically. Code-path checks on old data (NOT tests): --pseudo-after 2025-06-01 gives first-5 dLL -0.0012 (p .25, n 272); --pseudo-after 2026-01-15 (2026 = S18 era) gives +0.0006 (p .56, n 174). The item was already fading in 2026, so expect a fail.

## R385 update

tools/watch_first5.py now also scores the R384 item (key r384). Code-path check on old data (NOT a test; 2026 data overlaps the selection period): --pseudo-after 2026-01-15 gives first-5 dLL -0.0036 (p .057, n 175), all series -0.0014. --after 2026-12-07 reports not enough data yet, as expected. tools/reproduce_scoreboard.py re-run: no mismatches (21.5 s).

## R386 update

Robustness of R384 (residual_feedback_robust.py): lag-1 early-only holds with either base; ID/MY carry it, SG opposite sign. Jointly with R364 the R384 item takes all the information, so R364 is superseded (still scored for the record). R384 stays frozen at c = 0.1.

## R392 note

Secondary, unscored: R384 with c .2 in MPL ID only (tuned 2019-21) beat pooled c .1 by -0.0028 on 2022-26. Not pre-registered as a separate item; mention only if the pooled R384 item passes.

## R400 note

Whiteness diagnostic: 2022-26 early residuals need c ~0.3 to whiten (2019-21: 0.1-0.2). The frozen S19 test keeps c = 0.1 (conservative). If it passes, re-tune c on 2022-26 + S19 before adoption.

Power of the R384 item (R409, r384_power.py): pseudo-years built from 2022-26 early domestic series (2 tournaments
per league, ~185 early series/year). If the true early effect equals the observed -0.0021, the pass rule fires with
probability .33 after one year (S19+S20), .41 after two, .48 after three, .57 after four. At -0.0013: .21-.33; at
-0.0008: ~.15 flat. False alarm rate at 0: .04-.08. So a fail on S19 alone says little; score cumulatively (as the
R210 addendum says) and expect a verdict only by ~2029 unless the effect is larger than measured (-0.0030: .80 after
three years).

| S4 season-start stack (transfer priors + two-season memory + R384, frozen) | R411/R412 | S19 early series (domestic) | ~Mar 2027 | tools/watch_first5.py key s4 (automated, R412) | early series: dLL < 0, one-sided tournament-bootstrap p < .05, >= 30 series; nothing tuned | rolling_eval.py, then rolling_eval_transfer.py /tmp/r88 + copy csv, then `tools/watch_first5.py --after 2026-12-07` |
| A441 persistent prior anchor (0.9 x S4 + 0.1 x roster prior, from 10 series, frozen) | R441/R443 | S19 late series (domestic, incl. playoffs) | ~Apr 2027 | tools/watch_first5.py key a441 (automated, R443) | late series: dLL < 0 vs S4, one-sided tournament-bootstrap p < .05, >= 40 series; nothing tuned | same as S4 |

S4 code-path check (NOT a test, 2026 data shaped the item): --pseudo-after 2026-01-15 early -0.0062 (p .038, n 175),
all -0.0023 (p .12). Power ~.64 after one year (R411).

R422 winner's-curse correction: expected true S4 early gain about half the raw (-0.002..-0.005); one-year power .1-.33, two years up to .56, three up to .73. Expect a verdict after 2-3 years of cumulative scoring.

Round 443: watch_first5.py key a441 added. Code-path check on old data (NOT a test; 2026 is inside the evidence period): --pseudo-after 2026-01-01 gives late series vs S4 -0.0077 (p .09, n 154), vs ensemble -0.0095 (p .009). Power ~.46 after one year.

| a441b (exploratory, R468) | tools/watch_first5.py key a441b | late series vs S4, >= 40 series | exploratory only, no pass criterion; pseudo 2026 -0.0144 (p .11, not a test) |
