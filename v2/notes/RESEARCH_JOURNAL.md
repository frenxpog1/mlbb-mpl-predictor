# Research journal (running, newest first)

## 2026-12-22 — Round 491: MLBBHub team-kill fix (data quality, no modelling)
Reported by the "Research features coaches need most" thread, confirmed. tools/mlbbhub_flatten.py swapped the PH summary
(gold, Lords, ...) when team A was red but left the kill totals blue side first: kills_a/kills_b were on the wrong team in 148 PH
games (S17 75, S18 73; one more S18 game had tied kills). ID and MY were already right. In two of these all other totals were reversed too: 2026-05-02
Aurora vs Twisted Minds G2 (no side label) and 2026-10-25 Falcons vs Aurora G4 (side label disagrees with the player rows).
Now totals are placed by comparing with each team's own player rows. After the fix, kills match the player sums in 931/931
games and gold in 341/341 PH games. Regression test added (31 pass); players.csv and series.csv unchanged.
Earlier results: no script read kills_a/kills_b. objectives_live.py (R225, watch item) read the other totals and one game
changed there: all four features -0.0104 -> -0.0150 LL (CI -0.0279..-0.0018, was -0.0223..+0.0011). One game moved it that
much, it is one of five uncorrected tests on two seasons of reused data, so nothing is promoted; it stays watch-only.
Scoreboard reproduces with no mismatches; models, M8/S19 protocols and the ledger are untouched.

## Round 490 (2026-12-16): M8 scorer can read MLBBHub results
m8_score --hub scores completed MLBBHub M8 matches against the frozen ratings, with fuzzy-safe name lookup and a PH
split; M7 output unchanged. First real scoring after wildcard day 1 (Dec 17).

## Round 489 (2026-12-15): M8 freeze rehearsal, wildcard name fix
Rehearsal found only 6/20 wildcard matches would get a forecast (2 teams missing, 2 named differently). Added
m8_model --participants + MLBBHub names; now 20/20. Freeze task updated. Next: the real freeze Dec 16 8:30 AM Manila.

## Round 488 (2026-12-15): masked-hero step B negative
Draft-fit score from the self-supervised model adds nothing to the live map model (+0.0001 LL, CI -0.0002..+0.0004;
alone 49.6%). Priority 3 closed; all three new priorities closed. Next: dated M8 freeze (Dec 16), then reliability items.

## Round 487 (2026-12-15): masked-hero step A passes its gate
A self-supervised embedding predicts a hidden hero from the other 9 far better than frequency or co-occurrence
(masked LL 3.36 vs 3.76 PMI, CI excludes 0, PH too). Intrinsic only. Next: step B, draft-fit score in the live map model.

## Round 486 (2026-12-14): playstyle differences negative
Continuous style differences on the ensemble: +0.0027 LL (CI -0.0017..+0.0073) on 1,464 series. Playstyle closed.
Next: NEW-3 masked-hero draft learning (spec first).

## Round 485 (2026-12-14): playstyle profiles unstable
Team style profiles barely persist across disjoint 6-month windows (r .11, ARI .00): cluster gate failed, no labels.
Next: step B continuous profile differences only (one run).

## Round 484 (2026-12-14): lineup familiarity negative; CI green
H-P2 familiarity from per-map lineups +0.0011 LL (CI -0.0013..+0.0035) on the H-P1 series; player priority closed until
new data. Fixed a crash in p2_player_model.py from R482 and added an end-to-end test. Next: NEW-2 playstyle spec.

## Round 483 (2026-12-14): REL-1 M8 dry run
Predict -> freeze -> verify -> score -> live replay all run clean on a temp ledger; 3 edge-case tests added (23 pass).
6 M8 teams still unrated (blank rosters) - the Dec 16 run must regenerate with fixed code before freezing.

## Round 482 (2026-12-13): second audit fixes
All 10 of Frenx's findings confirmed and fixed with tests (notes/AUDIT2_FIXES.md). Bo1 now = map chance; M8 live Bo1
no longer 50%; checkpoints validated; scorer verifies the ledger. Scoreboard 65.55% / 0.6205.

## Round 481 (2026-12-13): new priorities preregistered; availability audit; H-P1 negative
Frenx approved player-level, playstyle and self-supervised draft priorities. Prereg notes/PREREG_NEW_PRIORITIES_R481.md.
No announced starters anywhere; last observed lineup right 56-93% for game 1. Shrunk player Elo adds nothing over the
ensemble on the same 610 series (+0.0014 LL, CI -0.0003..+0.0030). Next: NEW-1C only where coverage allows, else NEW-2.

## Round 480 (2026-12-13): P2 batch 1, lineups + published-commit check
Fresh clone of commit 8f46878 reproduces the scoreboard; 2027 runs. Viewing-pack exact scores now sum to printed odds.
Lineup table from MLBBHub + id-mpl.com: 740/740 cross-source agreement; 602 dated changes; 4 foreign-lineup suspects,
39 incomplete, 185 undated, 16 possible renames flagged. Draft order unknown in both sources. No model change.

## Round 479 (2026-12-13): audit P1, consolidate engines
v2/mlbbpred/ package = one import point (loader, Engine/Kalman/EBKalman/StackElo, inv_series, prospective test,
run_frozen). watch_first5.py and watch_score.py no longer exec research sources; frozen scripts run only through
md5-checked mlbbpred.run_frozen. Live slices now skip unknown-order maps (10 maps in 2026). 9 tests pass;
reproduce_scoreboard identical in fixed and legacy modes. Remaining exec use is confined to archived research scripts.
All audit P0 and P1 items done; P2 (lineups, player-hero, sequential draft, prospective vs baselines) is next.

## Rounds 477-478 (2026-12-13): audit fixes, P1
- R477 exact vs series (confirmed: Bo3 at 0-1, pre .7: series 38.7% but 2-1 37.3%). exact_reconcile.py: keep the
  urn's score shape, rescale A-win/B-win scores to the series chance. Bo3 2023-26: exact-score LL same as the urn
  (+0.0002, CI -0.0011..+0.0013), series LL unchanged; adopted in picks/live_model.py and m8_live.py (now 2-1 38.7%).
- R478 best-of (confirmed: 869 evaluated series had no best_of and were treated as Bo3, incl. 37 that ended 3-x).
  backtest.load now uses the format the final score proves (1-0 Bo1, 3-x Bo5, 4-x Bo7; 2-x Bo3), flag bo_inferred.
  Pre-match ensemble 65.52% / LL 0.6207 (Elo 65.12% / 0.6257). Live evaluation gains 191 states (4,797): with draft
  series 71.92%, map 62.37% (LL 0.6463); without draft 71.34% / 61.64%. Draft gain map LL -0.0064 (was -0.0077).
- Draft order: no independent source exists; adopted draft features are order-invariant (verified in code); order
  findings R276-282 stay "inferred, unverified". Same-day cutoff documented (earlier UTC days only for ratings and
  hero stats). notes/DRAFT_ORDER_AND_CUTOFF.md, notes/ENGINE_CONSOLIDATION.md (inventory + plan),
  tests/test_audit_fixes.py (6 tests pass). Scoreboard and selective numbers refreshed (77.9% on 35.4% fixed 70%).

## Round 476 (2026-12-13): audit fixes, P0 (Frenx's independent audit of commit 155d842)
New exploratory rounds paused. Each finding verified before fixing:
- P0-1 future rosters (confirmed: build.py used domestic rosters within +-1 year, incl. the next year; 47 series in
  M2, M3, MSC 2017/2021/2022 changed home league when restricted). Fix: only domestic tournaments that started
  before the international one. International 2023-26 test unchanged (66.0%, LL 0.6194); cross-region 71.4 -> 70.7%.
- P0-2 invented map order (confirmed: 452 series without observed map winners got [1]*s1+[2]*s2, e.g. 1-1-2 for a
  2-1). Fix: maps_known flag; Elo/Kalman update order-independently (frozen pre-series p); game-by-game analyses skip
  those series. Pre-match: Elo 65.23 -> 65.12%, ensemble 65.46 -> 65.49%, LL 0.6207 -> 0.6209; live unchanged within
  0.1 pt (live analyses already needed draft rows).
- P0-3 one-tournament PASS (confirmed with the audit's example). New tools/prospective_test.py: >= 5 tournaments
  else 'insufficient evidence', cluster t (T-1 df) + bootstrap (larger p), Holm over primary items, PASS only at a
  scheduled checkpoint (PREREGISTERED_S19.md "Evaluation schedule": C0-M8 descriptive, C1-S19, C2-S20, C3-2028).
  Null simulation false-positive rate 5.5%. Wired into watch_first5.py, watch_score.py, score_preregistered.py.
- P0-4 tools/freeze_predictions.py: hash-chained, timestamped ledger in /mnt/project-files/forecast_ledger/; refuses
  freezes after the first match; m8_score.py now reads only frozen m8_teams.csv per match day.
- P0-5 year ranges: common.END_YEAR (current year); rolling_eval/two_season/first5_stack/live_* now include 2027;
  headline summaries stay on 2019-26 development data ('prospective' block for later years); tested with 2027.
- Reporting: notes/SCOREBOARD.md now shows accuracy and log loss separately per league (PH: Elo 67.48% vs ensemble
  66.80% accuracy, but ensemble LL 0.6019 vs 0.6069); 76.8% claim corrected (fixed 70% threshold 77.9% on 35.3% vs
  adaptive 76.7% on 37.5% of 2021-26; neither is all-match accuracy). 2019-26 declared development data.
- MLBB_LEGACY=1 reproduces the pre-audit scoreboard byte for byte (tools/reproduce_scoreboard.py); fixed mode is
  deterministic. Next: P1 items.

## Round 470 (2026-12-13): summary doc update, rounds 451-469
Summary doc section "Update, rounds 451-469" added (anchor diagnostics, nothing-at-stake null, continuity null, MDL
non-replication, exploratory a441b, M8 scoring list). Next anchor mpy6dzx40n6.39702.

## Round 464 (2026-12-13): meta-review 36
Since R454: R459 lit drift (covered), R461 scorer smoke test ok, R462 A441 case study (internal), R463 brainstorm 11,
R465 nothing-at-stake null, R466 continuity null, R467 anchor does not replicate on MDL, R468 a441b exploratory key,
R469 M8 scoring list. 0 adopted; scoreboard unchanged (pre 65.5, live series 71.7, live map 62.8). Pre-registered
pending: S4, S4-live, A441, A441-live (+ older frozen items). R467 narrows A441's claim to leagues with informative
priors. GitHub rows 450-469 sent (github_publish/research_rows_450-469.md).
Queue: R470 summary doc 451-469 (anchor mpy6dzx40n6.36313), R471 site research_status v12, R472 lit dive 29
(external validity / transportability of rating priors across tiers), R473 brainstorm 12, R474 when do priors carry
(MPL vs MDL regress by league-year, descriptive), R475 meta-review 37. R460 = R416 data check stays on Dec 16 00:30Z;
R413 M8 day 1 Dec 17.

## Round 469 (2026-12-13): M8 scoring list
notes/M8_SCORING_LIST.md (copy in frenx_vs_model/): everything M8 can score (pre-match model + variants via m8_score.py,
after-G1, live model incl. stomp/exact, draft signal at internationals, title TRPS, watch items, Frenx's title pick),
with commands and what ~67 series can and cannot show; domestic-only items (S4, A441, a441b, R384, frozen S19 items)
listed as N/A at M8. All referenced scripts exist.

## Round 468 (2026-12-13): A441b exploratory watch key
tools/watch_first5.py key a441b: anchor w .25 from 10 series, late series vs S4, labelled exploratory (chosen after seeing
2022-26 in R466, never a pass criterion; R467 caveat: no MDL replication). Its result string never says PASS. Pseudo
2026 check (not a test): a441b -0.0144 LL vs S4 (p .11), frozen A441 -0.0077 (p .09). Notes added as an exploratory
appendix in PREREGISTERED_S19.md and a WATCHLIST_READINESS row (copies in frenx_vs_model/). Smoke run ok.

## Round 467 (2026-12-13): MDL out-of-domain check of the anchor - does not replicate
mdl_anchor.py on liquipedia_extra MDL ID (2020-26) and MDL PH (2023-26), played non-qualifier series. Walk-forward
series Elo (tuned on MDL ID <2022: k 48, season regress .3, i.e. MDL teams keep little from season to season), prior =
carried rating at a team's first series of the tournament. Frozen A441 spec (w .1 from 10 series) on test late series
(n 193): +0.0029 LL worse (CI +0.00001..+0.0062), accuracy 64.3 -> 64.8%; ID +0.0016 (CI spans 0), PH +0.0072. Larger w
is worse still (w .5, which the small tune set picked, +0.023). Only 193 late series: MDL tournaments are short and
2025-26 seasons never reach 10 series per team. Reading: the anchor is not a universal rating fix; in MDL, where
rosters churn and the carried team rating is weak (regress .3), the pre-season prior carries no lasting information.
In MPL the prior is strong (stable orgs, TP roster prior) - consistent with R446 (anchor = roster info, not a k fix).
A441 stays pre-registered unchanged; this narrows its claim to leagues with informative priors.

## Round 463 (2026-12-13): brainstorm 11
Options: M8 prospective items, A441b larger weight, MDL out-of-domain anchor check, data checks. Chosen: R467 MDL
anchor replication (Elo + start-of-season prior .9/.1 after 10 series, tune MDL ID 2020-21), R468 A441b w .25 as an
exploratory secondary key only (chosen after seeing 2022-26, never used to call a pass), R469 one-page M8 scoring
list. Then R464 meta-review 36. Notes: notes/BRAINSTORM_R463.md.

## Round 462 (2026-12-13): A441 case study

notes/CASE_STUDY_A441.md (internal), exercises verified.

## Round 466 (2026-12-13): anchor by continuity

Null: uniform w .25 beats a continuity split; test years prefer larger w than 2019-21 chose. A441 frozen at .1.

## Round 461 (2026-12-13): scorer smoke test

All four scorers run (20/6/7/5 s) and report no data yet; runbook note on running score_preregistered.py.

## Round 459 (2026-12-13): lit dive 28 drift

All covered; queued R466 anchor by roster continuity.

## Round 465 (2026-12-13): nothing at stake (Frenx's idea)

Snapshot shows Falcons Academy won MDL PH S8, no DQ recorded. MPL 2019-26: teams with nothing at stake -2.0 pts vs model
(n.s., n 182); eliminated n 22 only; CV shift hurts. Dead rubbers slightly less predictable (62.0 vs 66.8%, n.s.). Null.

## Round 454 (2026-12-13): meta-review 35

S4 + A441 fully characterised. Queue R459 lit 28, R461 smoke test, R462 CASE_STUDY_A441 (internal), R463 brainstorm 11,
R464 meta 36. Scheduled R416 (Dec 16), R413 (Dec 17).

## Round 458 (2026-12-13): why 10-14

Gain at 10-14 holds in every subset (rematch, gap, patch, playoff); none at 5-9. No schedule story. Next R454 meta 35.

## Round 457 (2026-12-13): anchor and playoff odds

No change in late-season playoff odds (Brier -0.0001, Spearman -0.002, 21 seasons). Next R458 why 10-14.

## Round 456 (2026-12-13): anchor prior quality

All five priors help late (-0.0055..-0.0068 on 2022-26); A441's TP prior best/tied. A441 unchanged.

## Round 455 (2026-12-13): 5-9 hole

Real: bucket bootstrap gives w 0 at 5-9 (82%) and 15+ (96%), ~.2 at 0-4 and 10-14. S12 parts slightly worse than ens at
5-9. Queued R458: what is special about series 10-14 (rematch leg, mid-season break, patches).

## Round 453 (2026-12-13): brainstorm 10

Next R455 5-9 hole, R456 anchor prior quality, R457 late playoff odds, R454 meta-review 35.

## Round 452 (2026-12-13): site v11

research_status v11 (452/316/12).

## Round 451 (2026-12-13): summary doc 438-450

Section added.

## Round 450 (2026-12-13): GitHub rows 437-449

Sent research_rows_437-449.md.

## Round 449 (2026-12-13): S4 + A441 season view

Combined vs ensemble 2022-26: all -0.0045 LL (CI excl 0), 65.7 -> 66.1%; gains at 0-4 and 10-14 series, nothing at 5-9.
MY and PH carry it. Diagnostic; S19 decides.

## Round 445 (2026-12-13): meta-review 34

A441 is the second live candidate (late season), S4 the first (early). Queue R449 combined season view, R450 GitHub rows
437-448, R451 summary doc, R452 site v11, R453 brainstorm 10, R454 meta-review 35.

## Round 448 (2026-12-13): live anchor

A441 prior in the live map model: late maps -0.0021 (CI excl 0), all maps -0.0007. Pre-registered A441-live; scorer key
a441_live. Next R445 meta-review 34.

## Round 447 (2026-12-13): season curve w(n)

Bucket fit zigzags (noise); smooth fit = constant .1 = A441. Gain lives at 10-14 series; MY strongest. A441 unchanged.

## Round 446 (2026-12-13): late learning rate vs anchor

Lower late k: no gain (-0.0006 n.s.); anchor adds -0.0068 on top either way; late residual autocorr ~0. Anchor = roster
information, not a k fix. Next R447 w(n) season curve.

## Round 444 (2026-12-13): brainstorm 9

Next: R446 learning rate vs anchor, R447 season curve w(n), R448 live anchor (conditional), then R445 meta-review 34.

## Round 443 (2026-12-13): A441 scorer

watch_first5.py key a441 (late series vs S4 and ensemble); pseudo 2026 -0.0077 vs S4 (not a test). Runbook + watchlist.

## Round 442 (2026-12-13): anchor robustness - holds

LOLO/LOYO all CI excl 0; same on plain ensemble; not a slope fix; transfers not needed (carried player prior is the
signal); regular and playoff alike. Pre-registered A441 (late series). Power .46/.71/.85 at 1/2/3 years. Next R443
watch_first5.py key a441.

## Round 441 (2026-12-13): persistent prior anchor - CANDIDATE

Blend 10% of the roster-based pre-season prior into S4 once both teams have 10+ series (tuned 2019-21): test 2022-26
late -0.0068 LL (CI excl 0), all -0.0019 (CI excl 0); beats plain shrink; every year and league. Robustness next (R442).

## Round 440 (2026-12-13): lit dive 27 dynamic paired comparisons

All covered except KenPom's "preseason rating stays useful all season": queued R441 persistent prior anchor. R442
brainstorm 9, R443 meta-review 34.

## Round 439 (2026-12-13): S19 transfer-prior dry run

s19_prior_dryrun.py runs end-to-end (PH 8/8, ID 9/9, MY 7/8 priors); few off-season moves yet (transfers end Dec 4).
Re-run in January after the transfer pages refresh. No claims.

## Round 438 (2026-12-13): summary doc 429-437

Summary doc section added; scoreboard unchanged, S4 still candidate.

## Round 437 (2026-12-13): GitHub rows 424-436

Sent research_rows_424-436.md (413/416/430 pending, CASE_STUDY_S4 internal).

## Round 431 (2026-12-13): meta-review 33

S4 fully characterised (R425-436): sharpening in regular-season Bo3, no table-level gain, not at internationals. Queue
R437 GitHub rows 413+424-436, R438 summary doc 429-436, R439 S19 transfer-prior dry run, R440 lit dive 27, R441
brainstorm 9, R442 meta-review 34. Scheduled R416 (Dec 16), R413 (Dec 17); R430 after M8 day 1.

## Round 436 (2026-12-13): S4 in standings forecasts
Question: does S4 make season tables / playoff odds better? standings_s4.py, out_standings_s4.json.
Result: 25 seasons; Spearman +0.008 (CI -0.019..+0.040), qualify Brier -0.0021 (CI -0.0074..+0.0036, 17/25 lower), later LL -0.0003. Direction right, size inside noise. No table-level claim for S4.
Next: R431 meta-review 33 (R430 data check waits for M8 day 1).

## Round 435 (2026-12-13): S4 decision value and format scope
Question: does S4 change picks, and in which formats does its gain live? stack_decisions.py, out_stack_decisions.json.
Result: flips rare (4.7% of early series) and right only 55.8% (CI .41-.70); gain sits in regular-season Bo3 (early -0.0066/-0.0080, CI excl 0); playoffs/Bo5 too small to judge. S4 = sharpening, not flipping. Pre-registration unchanged.
Next: R436 S4 priors in the standings simulation.

## Round 434 (2026-12-13): S4 calibration

S4 calibrated like the ensemble on early series (slope 1.03 vs 1.02, ECE .050); no over-sharpening, no shrink.

## Round 433 (2026-12-13): brainstorm 8

Next R434 S4 calibration, R435 S4 decision value + format scope; candidate R436 standings sim with S4.

## Round 432 (2026-12-13): ID production-weighted continuity

Null on top of S4 (n 193 early ID series; LOSO worse). R223 watch item closed for ID.

## Round 429 (2026-12-13): summary doc 414-428

Section added; next anchor mpy6dzx40n6.34583. Next R432 ID production-weighted continuity.

## Round 428 (2026-12-13): lit dive 26, player-value priors

Transfermarkt/Elo, PandaSkill, HLTV. One testable idea queued: R432 role-normalised production-weighted returning share
for MPL ID (id-mpl.com box scores) as an S4 complement.

## Round 427 (2026-12-13): S4 case study

notes/CASE_STUDY_S4.md written (internal learning material); pointer in LEARNING_PATH_DRAFT.md.

## Round 426 (2026-12-13): S4 part weights

2019-21-fit weights (1, 0, 1.5) slightly worse than equal on 2022-26 (n.s.); equal weights stay; no S4b.

## Round 425 (2026-12-13): S4 at internationals

Not applicable: intl teams arrive after a median 17 domestic series (2.8% < 5), where S4 is ~0; R384 null at intl.
S4 stays domestic.

## Round 424 (2026-12-13): meta-review 32

S4 dissected and selection-corrected; core index null as 4th part. Queue R425 S4 at internationals, R426 shrinkage
weights, R427 case study note, R428 lit dive 26 player-value priors, R429 summary doc, R430 data check Dec 18+, R431
meta-review 33. Scheduled R416 (Dec 16), R413 (Dec 17).

## Round 423 (2026-12-13): site v10 + GitHub rows

research_status v10 (423/304/12); GitHub rows 417-423 sent.

## Round 422 (2026-12-13): winner's curse for S4

Selection-corrected S4 early gain ~-0.002..-0.005 (30-70% of raw -0.0077); one-year power .1-.33 (not .64). Keep
frozen, cumulative scoring; expect a verdict after 2-3 years.

## Round 421 (2026-12-13): gap closed by S4

S4 closes 27.5% of the early-series gap to hindsight (most in lopsided games), worth ~0.87x expert pre-season info.
watch_first5.py key s4_live added.

## Round 420 (2026-12-13): S4 in the live model

Stack prior in live map model: early maps -0.0041, all maps -0.0013 (CI excl 0); after-G1 early 82.9 -> 83.1%.
Corollary of S4, pre-registered as S4-live. Live tools unchanged.

## Round 419 (2026-12-13): core index as fourth part

Core index adds nothing on early series (-0.0005 n.s.), only whole-season (-0.0016 n.s., additive). S4 stays 3 parts;
item 1 stays separate.

## Round 418 (2026-12-13): stack stability

S4 early gain negative 5/5 years 2022-26, LOLO/LOYO all CI excl 0; 2019-21 ~0 (modern-era effect). Robust; S4 stands.

## Round 417 (2026-12-13): stack anatomy

Parts divide the work: transfer priors fix high-turnover teams, R384 fixes stable rosters/second splits, two-season
memory first splits. Gains on MY/SG, least on PH. Stack sharpens favourites, neutral on upsets. No subgroup harmed.

## Round 415 (2026-12-13): meta-review 31

1 candidate (S4 stack), 1 null, power study, lit dive. GitHub rows 406-415 sent. Queue R416 data check Dec 16, R413 M8
day 1, R417 stack anatomy, R418 stack stability, R419 core index as fourth part, R420 stack in live model, R421 oracle
gap closed, R422 lit dive 25 winner's curse, R423 site v10 + GitHub, R424 meta-review 32.

## Round 414 (2026-12-13): summary doc 395-413

Section added; next anchor mpy6dzx40n6.32278. Next R415 meta-review 31; R416 data check Dec 16; R413 M8 day 1 Dec 17.

## Round 412 (2026-12-13): S4 in the scorer

watch_first5.py key s4 scores the season-start stack on S19 early series; runbook + watchlist updated. Data check
moved to R416 (Dec 16).

## Round 411 (2026-12-13): season-start stack CANDIDATE

Transfer priors + two-season memory + R384, frozen, stacked: early series -0.0077 LL (CI excl 0), all -0.0027
(CI excl 0), 65.7 -> 66.1%. Gains add up (uncorrelated). Pre-registered as S4 (power .64 after one year). Next:
add S4 to watch_first5.py; summary doc; meta-review 31; data check Dec 16.

## Round 410 (2026-12-13): lit dive 24, early-event form

Literature agrees: form faint beyond ratings, season-start uncertainty is the lever, autocorrelated errors = slow
early updates (R384). Nothing new queued. Notes in notes/LITERATURE_EARLYFORM_2026-12.md.

## Round 409 (2026-12-13): R384 power

At the observed effect, the R384 check passes with probability .33 after one year (S19+S20), .57 after four.
Score cumulatively; an S19 fail is uninformative. Watchlist updated.

## Round 408 (2026-12-13): uncertainty-weighted feedback

Null. Weighting R384 surprises by the team's own EB-Kalman variance hurts (+0.0014 vs R384); opponent-certainty
weighting adds nothing. Plain R384 stays (c frozen .1). Variance export reproduces rolling run exactly.

## Round 407 (2026-12-13): meta-review 30

2 tests null, 1 diagnostic. Queue R408 uncertainty-weighted feedback, R409 R384 power, R410 lit dive 24, R411 season-
start stack, R412 data check Dec 16, R413 M8 day 1, R414 summary doc, R415 meta-review 31.

## Rounds 405-406 (2026-12-13): data check + GitHub rows

Nothing new; rows 392-405 sent to the GitHub mirror. Next R407 meta-review 30.

## Round 404 (2026-12-13): day of week

Null: 96% of series on Fri-Sun; weekend term = global shrink, -0.0007 n.s. Next R405 data check, R406 GitHub rows.

## Round 403 (2026-12-13): R384 asymmetry

No variant beats R384 reliably: sign asymmetry does not replicate; squared-magnitude (k 2, c .3) -0.0014 vs R384 n.s.
R384 unchanged. Next R404 day of week.

## Round 402 (2026-12-13): brainstorm 7

Most non-strength angles already tested. Next R403 R384 asymmetry, R404 day of week.

## Round 401 (2026-12-13): M8 readiness

All M8 tools dry-run clean; outputs reproduce; copies identical. Rosters still blank on Dec 6 snapshot. Next R402
brainstorm 7.

## Round 400 (2026-12-13): whiteness diagnostic

2019-21 residuals white at c .1-.2; 2022-26 need c ~.3 (effect grew). Frozen c .1 kept for S19 (conservative); re-tune
only after a pass. Recursive = plain. Next R401 M8 readiness.

## Round 399 (2026-12-13): meta-review 29

3 tests, all null/n.s.; R384 only open candidate. Queue R400 whiteness diagnostic, R401 M8 readiness, R402 brainstorm 7,
R403-404 tests, R405 data check Dec 16+, R406 GitHub rows 392-405, R407 meta-review 30.

## Round 398 (2026-12-13): data check

Nothing new (no M8 draw/matches, no S19, no newer snapshot); mlbb.io 2nd update saved. Next R399 meta-review 29.

## Round 397 (2026-12-13): lit dive 23 rating lag

Literature: lag-1 innovation autocorr short-lived -> AR(1) innovation term (= R384), not more process noise (matches our
nulls). Queue R400 whiteness diagnostic. Next R398 data check.

## Round 396 (2026-12-13): site status v9

396 rounds / 296 tests / 12 adopted on the site. Next R397 lit dive 23.

## Round 395 (2026-12-13): summary doc 382-394

Section added. Next R396 site research_status v9.

## Round 394 (2026-12-13): R384 in live map model

Same sign, n.s.: all-maps c .1 -0.00046 (CI touches 0), G1-only weaker. No live-tool change. Next R395 summary doc.

## Round 393 (2026-12-07, written up 2026-12-13): R384 at internationals

Null: intl 2019-21 tunes c to 0, frozen c .1 slightly worse on 2022-26 (9 events). R384 stays domestic-only.
Session gap Dec 8-13 (API errors); 6-hourly runs queued but not executed.

## Round 392 (2026-12-07): SG sign

SG has no pre-2022 data to tune a league sign; its yearly autocorr flips (-.24, +.12, -.04, -.23, +.02) -> no SG item.
ID tunes c .2 (beats pooled -0.0028); c .1 looks conservative everywhere else. Keep frozen pooled c .1. Next R393.

## Round 391 (2026-12-07): meta-review 28

R384 small candidate frozen; R364 superseded; mechanism narrowed (last series, early, within tournament); SG reverses.
Queue: R392 SG mean reversion, R393 R384 at internationals, R394 R384 in live map model, R395 summary doc 382-394,
R396 site v9, R397 lit dive 23 rating lag vs form, R398 data check, R399 meta-review 29.

## Round 390 (2026-12-07 22:37Z): data check

Nothing new: M8 no matches, MLBBHub S17-18 only, mlbb.io unchanged, no newer data-thread ZIP than r142, no M8 draw yet
(re-check Dec 12+). Next R391 meta-review 28.

## Round 389 (2026-12-07): turnover x feedback

Turnover interaction tunes to 0; R384 gain larger for stable rosters (low tercile -0.0032). SG has negative early
lag-1 autocorr (-.09), matching its low strength persistence; ID/MY/PH positive. No change. Next R390 data check.

## Round 388 (2026-12-07): what carries R384

Map margin adds nothing (c 0, corr .90 with series residual); cross-tournament carry hurts (+0.0003); cumulative
series-level k bump n.s. The R384 effect is the last series result within early tournament weeks only. Next R389.

## Round 387 (2026-12-07): brainstorm 6

Why do early residuals persist? Nine hypotheses in notes/BRAINSTORM_R387.md. Next R388 map margin / under-reaction /
cross-tournament carry, R389 turnover x feedback, R390 data check, R391 meta-review 28.

## Round 386 (2026-12-07): R384 robustness

R384 early residual feedback holds in shape: EB-Kalman base similar (-0.0007), lag-1 only (2-series memory tunes to
c=0), early-only beats all-series and decaying c. Per league: ID/MY carry it, PH weak, SG wrong sign. Joint with R364:
R384 takes all the information (R364 adds -0.0001 on top). Keep R384 frozen as watch item; R364 superseded. Next R387
brainstorm 6.

## Round 385 (2026-12-07): watch scorer for R384 + reproducibility

Housekeeping round. tools/watch_first5.py now scores R384 (frozen c=0.1) beside R364. Pseudo dry run on 2026 data
(not a test): R384 first-5 -0.0036 (p .057), R364 +0.0006, so R384 is the livelier watch item. Real scoring waits
for S19/M8 data. reproduce_scoreboard.py: no mismatches. Next: R386 robustness of R384 (EB-Kalman base, 2-series
memory, all series smaller c, per league, joint with R364).

## Round 384 (2026-12-07) residual autocorrelation: small candidate

**Diagnostic:** first-5-series lag-1 residual autocorrelation is +0.064 vs null +0.014 (p .001). Later series show none. Ratings adapt too slowly early.

**Fix:** add 0.1 x (team A's last residual - team B's last residual) to the early-series logit, c tuned on 2019-21. On 2022-26:
- all series -0.0008 LL (CI -0.0016..-0.0000);
- early series -0.0021;
- 3 of 5 years negative.

Not adopted (below Holm). Pre-registered for S19 with c = 0.1 frozen.

## Round 383 (2026-12-07) meta-review 27

Most candidate questions were already answered (R167/168, R50/51, R113, R163, R204/R300). The one new item is R384, within-season residual autocorrelation. Then R385 reproducibility re-run, R386 brainstorm 6, R387-388 from it, R389 data check (Dec 12+), R390 meta-review 28.

## Round 382 (2026-12-07) summary doc update

Section for rounds 367-381 added. Next anchor mpy6dzx40n6.29628.

## Round 381 (2026-12-07) learning-path module map

Internal addendum to LEARNING_PATH_DRAFT.md: 10 modules mapped to scripts, exercises and skills. To be offered in January.

## Round 380 (2026-12-07) data check

Nothing new.

## Round 379 (2026-12-07) watch-item scorer

tools/watch_first5.py scores the R364 item with frozen settings. Old-data code checks: 2025-06 cut -0.0012 (p .25); S18-era 2026 cut +0.0006, so the hint has already faded. The readiness note and runbook are updated. All items now have scorers except ranked_prior and player age.

## Round 378 (2026-12-07) M8 pipeline re-check

All dry runs pass (m8_score on M7, m8_live, s19_preseason, score_preregistered, live_model, draft_helper), and the frenx_vs_model copies are identical. No changes.

## Round 377 (2026-12-07) meta-review 26

Rounds 362-376: 0 adopted, 1 watch item. Research is at diminishing returns, so the focus is prospective scoring tooling:
- R378 M8 pipeline re-check;
- R379 s19_scorer.py (one scorer for all frozen tests and watch items, dry run on S18);
- R380 data check;
- R381 learning-path outline (internal until January);
- R382 summary/site;
- R383 meta-review 27.

## Round 376 (2026-12-07) housekeeping

GitHub rows 362-376 sent; site status 376/289/12.

## Round 375 (2026-12-07) brainstorm 5: new information sources

No free, rule-respecting source left with plausible early-season value. Patch text is parked, earnings are redundant, popularity needs API keys, social media and solo-queue ranks are unavailable or ruled out, scrims are private, and age waits for the Mac. Focus moves to prospective scoring plus learning-path and repo material.

## Round 374 (2026-12-07) literature dive 22: series formats

Momentum findings in other esports match ours: strength information, already in the live model via the score and the stomp term. Everything else is covered. Nothing queued.

## Round 373 (2026-12-07) data check

Nothing new.

## Round 372 (2026-12-07) learning curve

The curve is flat:
- Halving the prior's data costs about +0.0005 LL.
- A prior from the last 2-3 years only is as good as one from all history.
- Longer tuning windows are slightly worse (n.s.).

More history or leagues won't pay; results-only information is the limit. No change.

## Round 371 (2026-12-07) robustness to data errors

- **Wrong map winners:** each 1% costs about 0.0015 LL (10%: +0.016, -1.9 pt). Our measured error rate (about 0.1%) costs about 0.0002, which is negligible.
- **Roster noise:** hurts EB-Kalman (+0.005), but the ensemble only by +0.001 to +0.002.

Cleaning data further won't buy accuracy. The ensemble's two halves fail differently.

## Round 370 (2026-12-07) simplicity ladder

| Rung | Accuracy | Log loss |
|---|---|---|
| Coin flip | 50% | 0.693 |
| Prior only | 58.8% | 0.666 |
| Win % | 64.9% | 0.656 |
| Plain Elo | 64.6% | 0.636 |
| Tuned Elo + carry | 65.3% | 0.625 |
| EB-Kalman | 65.6% | 0.622 |
| Ensemble | 65.5% | 0.621 |

EB-Kalman alone is within 0.002 of the ensemble, so it is the minimal model. Plain in-season updating gives about 80% of the total gain. notes/SIMPLICITY_LADDER.md.

## Round 369 (2026-12-07) meta-review 25: reframe

The early-season lever is mined out. The new block asks how solid, simple and data-hungry the current model is:
- R370 simplicity ladder;
- R371 label-noise robustness;
- R372 learning curve;
- R373 data check (Dec 12);
- R374 literature dive on series formats in other esports;
- R375 brainstorm 5;
- R376 housekeeping;
- R377 meta-review 26.

Selective picking, bands and biggest misses were done earlier.

## Round 368 (2026-12-07) literature dive 21: in-season learning rates

GAS, Glicko-2 and changepoint literature all map to earlier rounds. A binary GAS update is Elo, and inverse-Fisher scaling is the Kalman gain. Nothing new is queued.

## Round 367 (2026-12-07) summary doc update

The summary doc has a new section covering rounds 352-366.

## Round 366 (2026-12-07) data check

Nothing new.

## Round 365 (2026-12-07) bought core vs retained core: NULL

The EB prior's core feature was split by whether the core stayed with its org (206 since 2019) or moved to another org (72 since 2019).

- **Coefficients:** almost equal (0.707 vs 0.688).
- **Rolling ensemble:** +0.0018 LL, worse in every league.

Players carry their strength regardless of org. Closed.

## Round 364 (2026-12-07) stacked first-5 hints: watch item

R27 two-season start blend plus R358 early duration weighting in one Elo.

- **Ensemble, all series:** -0.0009 LL (CI -0.0020..+0.0004).
- **First-5 series:** -0.0025 (CI excludes 0), accuracy 64.6% to 65.0%.
- **By period:** both negative, but 2023-26 is weak (-0.0006 overall, -0.0007 first-5).

Gate not met. The S19 watch item is now the stacked version.

## Round 363 (2026-12-07) meta-review 24

Rounds 355-362: 0 adopted, 1 watch item (R358), 2 nulls. TwoElo (start blend) and FastElo (step size) combine cleanly in one subclass. Queue: R364 stacked first-5 hints, R365 bought-core prior, R366 data check (Dec 12), R367 summary doc, R368 literature dive 21, R369 meta-review 25.

## Round 362 (2026-12-07) brainstorm 4

notes/BRAINSTORM_R362.md: 8 early-season ideas, 4 duplicates, 2 low-value. Picks: R364 stacks the first-5 hints (R27 + R358); R365 tests a bought-core vs retained-core flag in the EB prior.

## Round 361 (2026-12-07) housekeeping

GitHub rows 348-361 sent via a file; site status set to 361 rounds, 284 tests, 12 adopted.

## Round 360 (2026-12-07) data check

Nothing new (ranked snapshot 12-07, Mac snapshot 12-06b, MLBBHub M8 0 matches).

## Round 359 (2026-12-07) team-specific start variance: NULL

The start variance was scaled by roster turnover and league parity, on top of the existing known-player split. Rolling ensemble +0.0003 LL (n.s.), first-5 series +0.0009, eb_calibrated +0.0008. The extra freedom overfits; the existing known-share split already prices start uncertainty. Closed.

## Round 358 (2026-12-07) first-5 margin speed: weak hint, not adopted

Duration-weighted Elo steps applied only in a team's first n maps of a tournament (R43 had applied them all season).

- **Rolling 2019-26:** all series -0.0004 LL (n.s.). First-5 series -0.0015 (CI -0.0028..-0.0002), accuracy 64.6% to 64.9%.
- **By period:** the gain is concentrated in 2019-22 (-0.0025). 2023-26 is -0.0007 (n.s.).
- **Grid:** the result is sensitive to the grid. A wider m grid makes it n.s.

Watch item for S19.

## Round 357 (2026-12-07) off-season draft-quality prior: NULL by prior evidence

Duplicate of R15: draft edge persists only at r 0.04-0.07 across tournaments and adds 0.0000 LL pre-series. Also covered by R32 (meta fit, worse) and the hero-pool rounds. R219 shows the off-season coverage is thin: 54% of returning team-seasons played anything, median 5 series, so the reliability is about 0. Closed without a script.

## Round 356 (2026-12-07) literature dive 20: cold-start priors

TrueSkill, Matchbox, evaluations of rating systems, SP+. Almost everything is already tested here: feature-based prior mean, two-season mix, continuity, early shrink. The one new idea is a per-team start variance scaled by roster turnover, so churned teams learn faster in weeks 1-3. R359 now tests it together with parity. Notes in notes/LITERATURE_COLDSTART_2026-12.md.

## Round 355 (2026-12-07) meta-review 23

Rounds 348-354 point at one lever: early-season team strength. It makes up 53% of the pre-match gap to hindsight and 71% of the live gap to the oracle. Draft information is orthogonal. Experts add at most about +0.4 pt, and a perfect oracle caps the gain at about +3 pts. Queue R356-363: cold-start literature, off-season draft-quality prior, first-5-series box-score speed, prior variance by parity, data check from Dec 12, GitHub rows, brainstorm 4, meta-review 24.

## Round 354 (2026-12-07) live gap decomposition
The live map model's gap to a hindsight-strength oracle (0.0105 LL) is 71% early-season and about 0 late, with G1 the largest share. Draft gains are identical with perfect strength, so they are orthogonal. All remaining live headroom is the same season-start strength problem.

## Round 353 (2026-12-07) brainstorm 3
Four of five reframed questions were already answered. R355 decomposes the live map model's gap against hindsight.

## Round 352 (2026-12-07) summary doc update
Summary doc now covers rounds 338-351 in plain language.

## Round 351 (2026-12-07) watch-list readiness
One table of every pending check. Pass rules were written for 6 manual items before any new data. Gaps: ranked-prior script (Jan), age parser (Mac).

## Round 350 (2026-12-07) pre-season ranking log scaffold
Protocol and the --season scorer are ready. First use expected around Feb-Mar 2027 (PH S19, ID S19, MY S18).

## Round 349 (2026-12-07) value of pre-season information
Oracle mix of hindsight strength into the season-start prior. Expert-level knowledge (rank corr 0.47) would be worth about -0.003 ensemble LL / +0.4 pt. Scrim-level knowledge (0.73) would give +1.3 pts, and near-perfect knowledge caps at about +3 pts (68.5% pre-match). This bounds the season-start lever.

## Round 348 (2026-12-07) meta-review 22
The season-start information gap is the main open thread. Next: value-of-information ceiling (R349), ranking log scaffold, watch-list review, summary doc, brainstorm 3, data check, test, meta-review 23.

## Round 347 (2026-12-07) housekeeping
GitHub rows 332-347 sent. Site status v6 (347/282/12).

## Round 346 (2026-12-07) expert decomposition
Experts partly re-weight public signals (continuity, stars; partial R2 0.19), but those don't predict the season. Their leftover judgment does predict it (0.20, CI 0.007..0.345), which points to private information. The season-start gap is a data problem.

## Round 345 (2026-12-07) data check + brainstorm 2
No new data. Every public proxy for expert judgment was already tested and failed. R346 decomposes expert rank to see whether their edge is public signals or private information.

## Round 344 (2026-12-07) pre-season rankings with ID/MY: close, not passed
69 team-seasons over 8 league-seasons. Experts rank new seasons better than our prior (0.47 vs 0.38). Residual over the prior is 0.22 with the CI just touching 0. Below the bar. This is the best non-results lead so far; log future rankings prospectively.

## Round 343 (2026-12-07) expert pre-season rankings: suggestive
Only 3 PH seasons have a pre-week-1 ranking (24 team-seasons). Experts track season strength about as well as our prior (0.53 vs 0.50) and largely agree with it. Residual signal is 0.28 with a CI spanning 0. Watch: S19 ranking, prospectively. More data: ID/MY rankings.

## Round 342 (2026-12-07) lit dive 18: crowds and experts
Expert pre-season power rankings are the free source most likely to hold the missing season-start information. They are published per season, and pick'em data is not public. R343 tests PH S11-S18 rankings against the EB-prior residual. Research only; adoption would need Frenx's OK (rankings are opinion).

## Round 341 (2026-12-07) gap decomposition
Half of the remaining gap to hindsight is early-season lopsided series (model 75.8% vs hindsight 83.9%). Late-season gap is ~0. The early phase is calibrated, so the gap is missing pre-season information, not a fixable bias. Future effort goes to season-start information.

## Round 340 (2026-12-07) side edge by patch: null
Blue wins 51.7%. Per-patch variation is pure binomial noise (chi2 43.4/43 df, tau 0.4 pts), and a per-patch side term adds nothing (+-0.00004 LL).

## Round 339 (2026-12-07) meta-review 21
Rounds 332-338: nothing adopted. Results-only models are saturated (ambiguity screen), and non-results signals are rare or Mac-only. Next 8: side x patch, hindsight-gap decomposition, crowd-forecast literature/test, data check, brainstorm 2, GitHub rows, meta-review 22.

## Round 338 (2026-12-07) housekeeping
Summary doc updated for rounds 330-337. Player age: birth dates exist only in raw Mac player pages. Coverage count deferred to the next Mac session (test if >= 60%).

## Round 337 (2026-12-07) data check + site status
Nothing new. Site research_status v5: 337 rounds, 278 tests, 12 adopted.

## Round 336 (2026-12-07) PH-import level shift: null
Only ~31 team-seasons (2022-26) outside PH have a player arriving from MPL PH. The pre-registered split prior overfit badly (+0.0074 LL). A ph_n-only variant was -0.00013 n.s. Not adopted. Too rare to learn from.

## Round 335 (2026-12-07) brainstorm: signals not from results
Ten candidates; seven are closed by earlier rounds. Next test (R336): Filipino imports. The season-start prior counts an import's old-team strength relative to their old league, so it misses the gap between leagues. Watch: ranked hero rates, player age.

## Round 334 (2026-12-07) lit dive 17: esports prediction
The published MOBA/esports results agree with ours: counters over hero strength, mastery effects only in ranked, pre-match ~60-70%. The extra signal sources (odds, telemetry) are unavailable. Queued: ranked-meta hero win rate (mlbb.io) as a draft prior once 30+ snapshots exist; added to the watch list.

## Round 333 (2026-12-07) data check: nothing new
No M8 draw yet; the snapshots are unchanged. Next draw check is Dec 12-16.

## Round 332 (2026-12-07) ensemble ambiguity screen
Seven saved candidate members vs the Elo+EB-Kalman pool (3,492 OOS series). Only trend Kalman (q 1.6e-4) is diverse enough (2.37x pair ambiguity), but its disagreement is noise (signal corr 0.003; a 3-pool is +0.0005 LL). The best signal (plain Kalman, 0.026) is far too weak. Revised screen: ambiguity >= 2x AND signal >= 0.05. Results-only engines are saturated, as rounds 3 and 309 suggested.

## Round 331 (2026-12-07) meta-review 20
Rounds 324-330 all null or descriptive; scoreboard unchanged. Next: ambiguity screen for pool members (R332), data check, lit dive 17 on esports prediction, brainstorm of new-information members, test, data check, housekeeping, meta-review 21. GitHub rows 324-331 sent.

## Round 330 (2026-12-07) summary doc refresh
Research summary doc now covers rounds 311-329 (new section after the 301-310 update). Scoreboard unchanged.

## Round 329 (2026-12-07) lit dive 16: forecast combination
The forecast-combination puzzle (simple averages beat estimated weights because weight noise outweighs the bias) matches our nulls: R20, R113, R218, R259. Our equal Elo+EB-Kalman pool is the recommended design. More gain needs a member with different information, not better weights. Idea queued: an ambiguity/diversity screen before new pool members. See notes/LITERATURE_COMBINE_2026-12.md.

## Round 328 (2026-12-07) data check: nothing new; site status refreshed
Next: R329 lit dive 16 (forecast combination / BMA).

## Round 327 (2026-12-07) MY upset audit: genuine upsets
No data errors (hub agrees); SRG calibrated (31 wins vs 29.9 expected); MY 85%+ favs 86.1 vs 90.7% (n 36). Next: R328 data check.

## Round 326 (2026-12-07) tools/watch_score.py
Watch-item scorer (frozen pre-date coefficients, one-sided bootstrap); adjusted hero stats automated, others manual; S19 maps only. Pseudo run (not a test) -0.0012, p .145. Runbook step 7b. Next: R327 MY upset audit.

## Round 325 (2026-12-07) RAPM-style hero ratings: worse
Strength offset + ridge hero ratings: vs form+counter +0.0015 LL (worse, CI excl 0), lam 0 chosen. Same as R272. Adjusted-hero family closed (watch item stays). Next: R326 watch_score.py.

## Round 324 (2026-12-07) Ramadan (league-level calendar): null
ID/MY favourites in Ramadan +1.3 pts vs +0.5 other days (CIs wide); slopes 0.96 vs 0.99; map length DiD +1.0 min (CI spans 0, maybe season phase). Nothing to model. Next: R325 RAPM-style ridge hero model.

## Round 323 (2026-12-07) meta-review 19
R316-R322: 5 tests, 0 adopted, 1 watch item (adjusted hero stats). ~272 tests, 12 adopted. Queue: R324 Ramadan, R325 RAPM ridge heroes, R326 watch_score.py, R327 MY upset audit vs MLBBHub, R328 data check, R329 lit dive 16 BMA, R330 summary doc, R331 meta-review 20.

## Round 322 (2026-12-07) biggest live misses 2025-26 (descriptive)
notes/BIGGEST_MISSES_2025_26.md. 80%+ calls lost 8.5% vs 16.6% expected; misses cluster in game 2 after fav won G1, and when draft disagrees (44% vs 25%); MY S17-18 series upsets. Next: R323 meta-review 19 + GitHub rows.

## Round 321 (2026-12-07) lit dive 15: adjusted plus-minus
notes/LITERATURE_ADJUST_2026-12.md. Adjusting hero stats for user skill matters in ranked, little among pros (matches R317-R320). Queued R325 RAPM-style ridge hero model with strength offset. Next: R322 biggest live misses.

## Round 320 (2026-12-07) data check + adjusted hero stats on MSL holdout
No new data. Adjusted hero stats on MSL holdout -0.0025 LL (CI touches 0; Thailand -0.0065). Tally: rolling -0.0006, tuning worse, holdout borderline -> watch item for M8/S19. Next: R321 lit dive 15.

## Round 319 (2026-12-07) league-specific draft weights: null
Ridge-tuned league interactions shrink to pooled (lam 1000); unshrunk per-league weights trade form vs counters = noise. Draft weighs the same in every MPL league. Next: R320 data check.

## Round 318 (2026-12-07) strength-adjusted hero stats, all layers: not a candidate
Elo-credited hero stats on every map: rolling -0.0004/-0.0006 LL (CIs span 0), tuning 2021-22 worse. Watch item only. Next: R319 league-specific draft weights.

## Round 317 (2026-12-07) strength-adjusted hero stats: weak, consistent sign
Residual credit (0.5 + y - p) on rated maps (32% of all): replace -0.0003 LL, every year negative, CI spans 0. Queued R324 = residualise all layers with in-layer walk-forward Elo. Next: R318 Ramadan effect.

## Round 316 (2026-12-07) frequency-dependent hero form: null
Popularity diff and form x popularity both ~0 LL (CIs span 0), sign as expected but tiny. Next: R317 strength-adjusted hero stats.

## Round 315 (2026-12-07) meta-review 18
R308-R314: 3 tests, 0 adopted (~267 tests, 12 adopted, none since R225). Queue: R316 form x pick share, R317 strength-adjusted hero form/counters, R318 Ramadan effect ID/MY, R319 league-specific draft weights, R320 data check, R321 lit dive 15 opponent adjustment, R322 biggest live misses 2025-26, R323 meta-review 19.

## Round 314 (2026-12-07) GitHub rows + site refresh
Rows 308-313 sent to GitHub thread; site research_status v3 (313 rounds, ~267 tests, 12 adopted). Next: R315 meta-review 18.

## Round 313 (2026-12-07) lit dive 14: evolutionary game theory
notes/LITERATURE_EGT_2026-12.md. Metas cycle in card games via frequency-dependent payoffs; our data shows no cycling beyond form. Queued R316: hero form x pick share (popular heroes' edge shrinks?). Next: R314 GitHub rows + site refresh.

## Round 312 (2026-12-07) data check: nothing new; scoreboard reproduces
No new data or Swiss draw. reproduce_scoreboard.py 0 mismatches. Next: R313 lit dive 14 (evolutionary game theory of metas).

## Round 311 (2026-12-07) summary doc refresh
Summary doc: "Update, rounds 301-310" added. Next: R312 data check + M8 Swiss draw.

## Round 310 (2026-12-07) young-roster learning: experience family again
Rookie-heavy teams under-perform early (-3.3 pts) and recover a little; rookie share term -0.0017 LL walk-forward, learning interaction only -0.0003. Correlates -0.57 with the frozen experienced-core index and adds nothing beyond it (-0.0003, CI spans 0). Index itself replicates (-0.0022 on 2021-26). No new candidate. Next: R311 summary doc refresh.

## Round 309 (2026-12-07) rating velocity (trend Kalman): null
Slope-state EB-Kalman (S0=0 reproduces exactly). Tuned S0 +0.00024 LL, fixed 1e-5 -0.00013 (CI spans 0), bigger slopes worse. Momentum family closed again. Next: R310 young-roster in-season learning.

## Round 308 (2026-12-07) meta speed x stomp: null
Stomp coef flat across fast/mid/slow metas (-0.37/-0.34/-0.42); interaction with 60-day median map length +0.00014 LL (CI spans 0). Fixed 16-min threshold stays. Next: R309 rating velocity.

## Round 307 (2026-12-07) meta-review 17
R300-R306: 2 tests (both null/worse), 0 adopted; ~264 tests, 12 adopted, none since R225. Queue: R308 meta speed x stomp, R309 rating velocity (local linear trend Kalman), R310 young-roster in-season learning, R311 summary doc 301-310, R312 data check + Swiss draw, R313 lit dive 14 evolutionary game theory, R314 GitHub rows + site refresh, R315 meta-review 18.

## Round 306 (2026-12-07) data check: nothing new
MLBBHub seasons 17-18 only, M8 schedule only, /live empty; no newer Liquipedia snapshot; no M8 Swiss draw yet. Next: R307 meta-review 17.

## Round 305 (2026-12-07) meta diversity x favourite edge: null/worse
Effective heroes in the last 30 days (1/Simpson, all layers) rises 25 (2019) -> 43 (2026). Ensemble calibration slope by tercile 0.93/0.85/0.90, flat. Interaction term walk-forward +0.0074 LL (worse, CI excl 0), 2022-26 ~0. Favourites are equally reliable in narrow and wide metas. Not adopted. Next: R306 data check.

## Round 304 (2026-12-07) hero meta as predator-prey: null
Pressure from rising heroes (rise x logit pair rate) on a team's locked heroes, added to the live map draft model, rolling 2023-26: dLL +0.00001 (CI -0.00019..+0.0002), 6,642 maps, every year ~0. Pressure correlates 0.81 with hero form, so it is the same patch-meta signal. Not adopted. Next: R305 meta diversity as moderator of favourite edge.

## Round 303 (2026-12-07) brainstorm
notes/BRAINSTORM_R303.md: 10 hypotheses, 6 already covered (R45, R14/R160, R104, R98, long-map test, experience family).
Picks: R304 hero meta as predator-prey (lagged counter-pressure term in hero form); R305 meta diversity (Simpson index)
x favourite edge. Velocity trend and meta-speed x stomp judged low.

## Round 302 (2026-12-07) M8 Swiss seeding: not published yet
No M8 Swiss draw/seeds yet (GosuGamers M8 page: format only, 16 teams, 3 wins advance / 3 losses out, top 8 to double-
elim KO; schedule 'updated soon'). M7's draw was revealed ~Dec 12 last year, so expect M8's ~Dec 12-16: re-check then
and run a seeded m8_sim. MLBBHub M8 still matches 0. No sim change.

## Round 301 (2026-12-07) summary doc + GitHub rows
Summary doc has "Update, rounds 295-300". Round-log rows 299-301 and safe files sent to the GitHub publishing thread.

## Round 300 (2026-12-07) milestone review
notes/MILESTONE_R300.md. reproduce_scoreboard.py reruns all numbers (no mismatches): pre-match 65.2 -> 65.5% (LL .6252
-> .6207), live series 71.0 -> 71.7% (.5571 -> .5531), live map 61.7 -> 62.8% (.6529 -> .6451). ~260 tests, 12 adopted
(draft family carries the gains), none since R225. Waiting on M8, S19, snapshots, ranked history.

## Round 299 (2026-12-07) meta-review 16
R293-R298: 0 adopted (strength audit holds nulls, pick-sequence with strength not confirmed, S19 season-start prereg,
lit dive 13, viewing pack draft guide, data check). ~260 tests, 12 adopted, none since R225. Public GitHub mirror exists
(other thread publishes; rows sent through 298). Map-length forecasting skipped (R111/R172 null). Queue:
- R300 milestone review (as R200): improvement vs the 2026-12-05 baseline, what worked by family, what is left;
  rerun tools/reproduce_scoreboard.py to confirm the numbers.
- R301 summary doc update (rounds 295-300) + new round-log rows to the GitHub publishing thread.
- R302 M8 Swiss seeding: if seeds/pairing rules are published, seeded m8_sim run; else data check.
- R303 brainstorm: 10 untested hypotheses, each grep-checked against README; pick the top 2.
- R304-R305 run the top 2 from R303.
- R306 data check.
- R307 meta-review 17.

## Round 298 (2026-12-07) data check + ranked snapshot count
14:54Z: M8 schedule only, seasons 17-18, /live empty, snapshot 12-06b. mlbb.io: 3 daily files but ONE distinct update
(created_at 2026-12-06 03:04Z; identical rows). At this rate the R198 pro-vs-ranked test (needs ~10 distinct updates)
cannot run by 12-21; re-check 12-14, and if still <=3 distinct by 12-21, move it to watch-only.

## Round 297 (2026-12-07) M8 viewing pack: reading a draft
M8_VIEWING_PACK.md (frenx_vs_model) + picks/m8_viewing_pack.py now end with "Reading a draft": draft ~1 pt/map, ~5 in
deciders; 70%+ favourite with agreeing draft 83.5% vs 64.9%; last two bans target open roles (75% vs 42%); final
counter pick = colour only (not confirmed with strength).

## Round 296 (2026-12-07) lit dive 13 draft AI
notes/LITERATURE_DRAFTAI_2026-12.md: draft-only outcome accuracy is 55-57% across published pro data (KPL, MSC 2025),
matching ours (55.1%); draft AI (MCTS, JueWu, DraftRec) optimises picks against predictors no better than ours; next-pick
and personalised ideas already null here (R104, R286, R16, R236). Nothing new to test.

## Round 295 (2026-12-07) S19 season-start pre-registration
PREREGISTERED_S19.md season-start addendum: S1 transfer-filled priors (transfer_prior_rolling.py), S2 two-season memory
(two_season.py ens_two), S3 experienced-core index on first-5 subset; scored on each team's first 5 S19 series,
cumulative rule. Scripts frozen by md5. Null/retired season-start ideas listed as not added.

## Round 294 (2026-12-07) pick-sequence weights with team strength (+ istlesports check)
draft_sequence_strength.py: only 343 MPL maps (2022 S9 PH/ID/MY/MYSG, S8 MY, SG S3) are both draft-order and in the
rolling test. With strength, full draft gain 0.0049 (CI -0.0033..+0.0080, n.s.); step shares erratic (negative until
B3); the R288 'last pick ~2.5x' does not replicate (R5 per-pair 0.59 vs 1.08 equal-value, CI -2.1..1.6). R282/R288
stay descriptive draft-only patterns, not confirmed with strength (sample too small). Also: istlesports.com (Frenx's
link) = Liquipedia + id-mpl.com repackaged, no pick order/per-map lineups/timelines - not used.

## Round 293 (2026-12-07) strength-control audit
Draft-only tests R280-R290 audited. Team-count features only in R289 (fixed there). Reruns with the strength proxy in
base and test (base LL 0.688 -> 0.647): adherence +0.0003, early flex +0.0002 - both stay null. Hero-only features
(R282 sequence shares, R288 last-pick weight) have no team counts but could still absorb strength through hero choice;
R294 checks them with real ratings on MPL 2022. R281 bans and R280 order checks have no outcome term.

## Round 292 (2026-12-07) meta-review 15
Data check 14:34Z: nothing new. R286-R291: 0 adopted (discipline = team style, flex null, last pick ~2.5x per pair,
denial confounded by strength, era split ok, site refreshed). ~256 tests, 12 adopted, none since R225. Pick-order
family mostly exhausted. Queue (grep-checked):
- R293 strength-control audit (R289 lesson): list every draft-only or team-count test since R277 and re-check any
  without a team-strength control.
- R294 with-strength check of the pick-sequence weights: MPL 2022 draft-order maps in the live model (ratings known),
  do blue's first pick and red's last counter still carry the most?
- R295 S19 season-start addendum to PREREGISTERED_S19.md (options to freeze before S19 starts).
- R296 lit dive 13: draft AI / sequential pick evaluation.
- R297 M8 viewing pack note on draft reading (first pick, last counter, bans on open roles).
- R298 data check.
- R299 meta-review 16.

## Round 291 (2026-12-07) showcase website refresh
datasets/research_status on the showcase site now reads round 290, ~256 tests, 12 adopted, 0 since R200 (asset
/_blob/e938f49f..., CSV in site_r291/). Pick-order work is descriptive, so the adopted list is unchanged.

## Round 290 (2026-12-07) data check + era split of R282
12:44Z: M8 still schedule only, no S19, snapshot 12-06b, m8_teams.csv still name fallback (0 players). Era split
(draft_sequence_era.py): 2020-21 drafts carry almost no signal (845 maps, gain 0.001; shares meaningless); 2022+ (2,530
maps, gain 0.0061) B1 31%, R5 step 21% - the first-pick/last-pick pattern holds where there is signal, slightly smaller.

## Round 289 (2026-12-07) pick denial
pick_denial.py, 3,329 draft-order maps. Raw, 'denial' looked significant (-0.0069 LL) but with the wrong sign: picking
heroes you play more than the opponent helps. It is a strength proxy (comfort counts grow with games played): a team
volume + win-rate proxy alone gives -0.041, and on top of it denial adds +0.0003 (CI +0.0001..+0.0004, coef 0.001),
own/opp comfort +0.0003 n.s. Null. Lesson: in draft-only tests, team-count features need a strength control.

## Round 288 (2026-12-07) last-pick counter value
last_pick_counter.py, 3,311 draft-order maps: per counter pair, red's last pick (R5 x blue five) weighs ~2.5x an average
pair (coef 0.99 vs 0.40 if equal, 90% CI 0.59-1.55); B4/B5 vs red's first four weigh less (0.27 vs 0.65, CI wide). So
the last counter pick matters most per pair (matches R282's 28%), but splitting adds nothing to prediction (-0.0002 LL,
CI -0.0012..+0.0009): the single counter term already captures it. Descriptive.

## Round 287 (2026-12-07) flex-pick timing
flex_timing.py, 3,311 draft-order maps: flex heroes are not picked earlier at equal presence (-0.02 slots per SD vs -0.34
for presence) and early flex does not win (+0.0003 LL, CI -0.0003..+0.0010). Null; flex roles measured on 2023+ lists.

## Round 286 (2026-12-07) draft discipline
draft_discipline.py, 3,329 draft-order maps: teams mostly take contested heroes first (mean adherence +0.25) and how much
they do is a stable team style (split-half r .45, 243 team-tournaments), but it does not win: +0.0003 LL (worse, CI
0.0000-0.0007), coefficient ~0, blue win 53/49/51% by adherence-gap tercile. Null.

## Round 285 (2026-12-07) meta-review 14
Data check 12:27Z: nothing new (M8 matches 0; snapshot 12-06b). R280-R284: 0 adopted (pick order extended to 3,365 maps and
confirmed by phase-2 bans; pick-sequence shares; readiness OK; summary doc refreshed). Totals ~250 tests, 12 adopted,
none since R225. Queue R286-R292 (grep-checked: R119 ban denial, R112 MCTS lit, R137 flex, R15 team trait):
- R286 draft discipline: on draft-order maps, does following meta priority (high-presence heroes picked early) win
  beyond form+counters?
- R287 flex-pick timing: heroes with ambiguous roles picked early vs late (hide role), effect beyond R137 hero flex.
- R288 last-pick counter value: counter term for the final pick (R5/B5 pair) vs earlier picks, by era.
- R289 pick denial: do blue's B2-B3 picks take heroes red wanted (red comfort/meta), and does denial pay off?
  (R119 tested denial by bans only.)
- R290 data check + M8 roster check.
- R291 showcase website research_status refresh.
- R292 meta-review 15.

## Round 284 (2026-12-07) summary doc refresh
Summary doc Aj2TCuJXVQ8vgCMAgZ9gxg has "Update, rounds 253-283" (pick order + ban confirmation, pick-sequence shares,
Murphy, transitivity, M8 readiness, data rules). Next R285 meta-review 14.

## Round 283 (2026-12-07) S19/M8 readiness + data check (12:21Z)
MLBBHub: seasons PH/ID/MY still 17-18 (no S19); /events/m8 schedule only (matches 0, results_published false); /live empty.
Newest Mac snapshot still mac_update_2026-12-06b; ranked snapshots up to 2026-12-07. Dry runs OK: m8_score.py (M7),
m8_live.py --once, s19_preseason.py (S18 dry run), score_preregistered.py. Runbook unchanged. Next M8 slot 12-17 12:00Z.

## Round 282 (2026-12-07) win chance along the real pick sequence
draft_sequence.py, 3,375 draft-order maps (32 tournaments, mostly 2020-22), draft-only model, leave-one-tournament-out.
Full draft -0.0054 LL vs side-only (CI 0.0009-0.0102; acc 51 -> 55%; weaker than modern MPL, as R15). Share of the edge
after B1 37%, R2 39%, B3 43%, R3 53%, R4 58%, B5 72%, R5 100%: blue's first pick and red's last pick carry the most
(first pick = top meta hero, last pick = counter with full view). Noisy per step. Descriptive; viewing aid only.

## Round 281 (2026-12-07) phase-2 bans vs the opponent's open roles
ban_phase2_roles.py on 2,602 draft-order maps (32 tournaments): a team's phase-2 bans hit a role the opponent has not yet
filled 74.8% of the time vs 41.6% for its phase-1 bans (chance 42.9%); diff +0.33 (CI 0.31-0.35). They also hit the roles
the opponent then picks last 62.7% vs 38.5%. Strong independent confirmation that these lists are real draft order and
that ban phases are as assumed. Descriptive (bans are known before the map; R119 bans added nothing). Next R282.

## Round 280 (2026-12-07) pick order in the extra + more layers
pick_order_layers.py: of 267 tournaments (>=30 maps) in extra/more, 19 (1,555 maps) look like real snake draft order
(mostly 2021-22: MDL ID S5, SEA Games 2021, women's leagues, Razer/Upoint invitationals; also GMX Lightborn 2025),
240 (20,750 maps) role order, 8 unclear. Lower tiers switched to role order earlier than MPL. With R277: ~3,365 maps
with likely draft order in total. No model change (R277: order adds nothing); R281/R282 can use the wider set.

## Round 279 (2026-12-07) meta-review 13
0 adopted R271-R278 (~244 tests, 12 adopted, none since R225). Pick order found (no gain). Queue R280-R285: pick order in
extra/more layers, ban-phase validation, in-draft win probability by real sequence, S19/M8 readiness, summary doc,
meta-review 14. Next: R280.

## Round 278 (2026-12-07) data check + lit dive 12
No new data. mElo/blade-chest need cyclic structure (none, R271); first-pick literature weak, matches R277. Next: R279
meta-review 13.

## Round 277 (2026-12-07) pick order found in pre-2023 Liquipedia lists (Frenx's request)
13 tournaments / 1,810 maps follow the 1-2-2-2-2-1 snake in presence and form = likely real draft order. Late picks
don't counter better; order features add nothing (+0.0009). Next: R278 lit dive 12, R279 meta-review 13.

## Round 276 (2026-12-07) Dota 2 replication -> literature only
OpenDota robots.txt disallows Anthropic agents -> not used, host removed. Literature: Dota/CS:GO map dependence and weak
hero-only prediction match our MLBB findings. Next: R277 data check + lit dive 12.

## Round 275 (2026-12-07) M8 monitoring plan
notes/M8_MONITORING_PLAN.md: accuracy bands by checkpoint (final 80% 63-76%), e-process E>=20 rule (98.5% power if
honest); versions need ~630 series. Next: R276 Dota 2 replication.

## Round 274 (2026-12-07) forfeits/walkovers/remakes audit
Walkovers never enter events(); 3 core series with map-vs-score contradictions and one 2:04 map flagged, not fixed
(no second source, ~0 effect). Extra/more layers noisier but only feed draft stats from full-pick maps. Next: R275.

## Round 273 (2026-12-07) Murphy decomposition
Pre-match Brier: reliability 0.001, resolution 0.033, uncertainty 0.249; ensemble gain is resolution. Per-year
reliability = binning noise. Gains need separating information, not recalibration. Learning-path addendum. Next: R274.

## Round 272 (2026-12-07) hero Bradley-Terry ratings
Joint hero ratings find the draft signal (-0.0053 vs no draft) but lose to adopted form+counter (+0.0014, CI excl 0),
add-on also worse; corr with form 0.94. WORSE, no change. Next: R273 Murphy decomposition.

## Round 271 (2026-12-07) intransitivity / style cycles
Triangles: 321 cycles vs 442 simulated from ensemble odds (fewer in every league) = results more transitive than
pre-match odds (season-start gap), no rock-paper-scissors. Blade-chest rank-2 term shrinks to zero (test 0.0000). NULL.
Next: R272 hero Bradley-Terry ratings.

## Round 270 (2026-12-07) meta-review 12
Nothing new in data (M8 schedule only). 0 adopted R263-R268 (~236 tests, 12 adopted, none since R225). Queue R271-R278:
intransitivity/blade-chest, hero Bradley-Terry ratings, Murphy decomposition, forfeit audit, M8 SPRT plan, Dota 2
replication via OpenDota, data check + lit dive 12, meta-review 13. Next: R271.

## Round 268 (2026-12-07) Bo5/Bo7 exact scores on MSL
35 Bo5 + 6 Bo7: urn kappa 10 -0.038 LL Bo5 (CI spans 0); more 3-0s than independence (15 vs 9.7). Split with MPL
(R127 urn slightly worse), crude Elo caveat. No change; watch item for M8 knockouts. Next: R270 meta-review 12.

## Round 267 (2026-12-07) showcase website refresh
Hero KPIs on the scoreboard, Research status section (266 rounds, ~230 tests, 12 adopted, 0 since R200), adopted
list, MLBBHub credit. Data in research/2026-12-05_why_teams_win/site_r267/. Next: R268 Bo5 exact-score sheet vs MSL.

## 2026-12-07 — Round 244: literature dive 8 (tournament formats)
m8_sim already does the key thing (rating noise); pairing/seeding refinements wait for M8 seeds. Next: R245 data check.

## 2026-12-07 — Round 243: information arrival (information_arrival.py)
Results carry 98% of in-series learning; drafts matter in deciders (~5 pts). Viewing guide INFO_ARRIVAL.md.
Next: R244 lit dive 8 (tournament formats).

## 2026-12-07 — Round 242: Swiss-stage check of m8_sim (swiss_backtest.py)
M6 Swiss odds beat naive clearly (log loss 0.52 vs 0.69); keep sd 150. Found M7 team-key duplicates (srg.og/SRG, dfyg).
Next: R243 information arrival.

## 2026-12-07 — Round 241: underdog draft risk (underdog_risk.py)
Underdogs don't take more draft risk. Uncertainty term -0.0010 out of sample (1 of 2 variants) - watch item only.
Next: R242 Swiss-stage calibration of m8_sim.

## 2026-12-07 — Round 240: meta-review 8
0 adopted in R233-R239. Queue R241-R246 (grep-checked):
- R241 underdog draft risk: do underdogs pick higher-variance drafts (counter-heavy, low-form, rare heroes), and do
  those drafts pay off for them beyond form+counters? (game-theory: trailing side should take variance).
- R242 Swiss-stage calibration of picks/m8_sim.py: replay past Swiss stages (M6/M7 if Swiss in core) and compare
  predicted qualification odds with outcomes (Brier vs naive), since M8 has a Swiss stage Jan 3-10.
- R243 information arrival: per-series odds timeline (pre, G1 draft, G1 result, G2 draft, ...) on 2023-26; how much
  each step moves the odds and reduces log loss - a 'when to trust the call' guide for Frenx's M8 viewing.
- R244 literature dive 8: forecasting tournament formats (Swiss, double elimination) and simulation calibration.
- R245 data freshness + M8 roster check (MLBBHub /events/m8, regions/seasons, Mac snapshot).
- R246 meta-review 9.

## 2026-12-07 — Round 239: S19 scoring path via MLBBHub (tools/hub_to_score.py)
Pipeline check passes (925/925 map winners). Next: R240 meta-review 8.

## 2026-12-07 — Round 238: literature dive 7 (player ratings)
Fixed fives make player ratings noise; season-boundary carry already tested. Next: R239 S19/M8 scoring dry run on hub data.

## 2026-12-07 — Round 237: MLBBHub data audit (hub_audit.py)
Hub data agrees with Liquipedia/id-mpl.com on winners 99.9%, sides 100%, durations 98%, drafts 99%, players 100%.
Next: R238 lit dive 7 (player rating systems).

## 2026-12-07 — Round 236: player-hero comfort (comfort_hub.py)
Null in all three leagues; no first-time-hero penalty. Next: R237 MLBBHub data audit.

## 2026-12-07 — Round 235: player Elo from actual lineups, 3 leagues (player_elo_hub.py)
Null (blend +0.003 LL vs ensemble on 203 S18 series). PH-only hint is one cell of nine. Next: R236 player-hero comfort.

## 2026-12-07 — Round 234: mid-series substitutions (subs_hub.py)
Too rare to test (14 of ~1,100 team-maps, n 10 usable). Next: R235 player ratings from actual lineups.

## 2026-12-07 — Round 233: PH/MY/ID lineup deviation (lineup_hub.py)
Null in all three leagues (series -1.2 pts, maps +1.8 pts, CIs span 0); replicates R8. Next: R234 mid-series subs.

## 2026-12-07 — Round 232: meta-review 7
0 adopted in R225-R231; tools ready for M8. Queue R233-R240 (grep-checked):
- R233 PH/MY lineup deviation (MLBBHub S17-18 per-map players): a player outside the usual five, pre-series and
  next-map; extends R8 (ID, -1.5 pts n.s.) and R185 (not testable then). Pool with ID for power.
- R234 mid-series substitutions: a player swapped in after a lost map - next-map effect beyond score + stomp.
- R235 player Elo from actual lineups for PH/MY S17-18 (R154 was ID-only weak candidate -0.0062); pooled 3 leagues.
- R236 player-hero comfort for PH/MY (R16 was ID-only, null): player's own shrunk record on the hero vs hero form.
- R237 data audit: MLBBHub durations (ID/MY) and lineups vs Liquipedia/id-mpl.com; flag disagreements.
- R238 literature dive 7: player-level rating systems for team esports (TrueSkill/OpenSkill, lineup-based Elo).
- R239 S19/M8 scoring dry run reading MLBBHub as source (score_preregistered.py input adapter, pseudo split).
- R240 meta-review 8.

## 2026-12-07 — Round 231: data freshness check
Nothing new (no S19, M8 has no teams/matches yet, no newer snapshot). Next: R232 meta-review 7.

## 2026-12-07 — Round 230: summary doc refreshed to round 229
Next: R231 data freshness + M8 roster check.

## 2026-12-07 — Round 229: literature dive 6 (in-play win probability)
In-map models need a minute timeline we don't have; between-map dominance = stomp (adopted) + R225 watch item.
Next: R230 summary doc refresh.

## 2026-12-07 — Round 228: live poller replay over all S18 (m8_live_replay.py)
Two bugs fixed before M8 (MY label-only game teams credited to team B; Bo7 finals listed as Bo5). 208/208 linked,
557 maps; pipeline works end to end (in-sample, not a test). Next: R229 lit dive 6 (in-play objectives).

## 2026-12-07 — Round 227: M8 live poller (picks/m8_live.py)
Tool built and checked (once: no live games; replay of an S18 PH match equals live_model.py output). Runbook 3c.
Next: R228 replay over all S18 matches (pipeline + calibration).

## 2026-12-07 — Round 226: hero box-score prior (hero_boxscore.py)
Null: damage share is role, not strength (as R8 for players). Next: R227 M8 live poller.

## 2026-12-07 — Round 225: PH previous-map objectives (objectives_live.py)
Fixed MLBBHub PH summary orientation (blue-first). Previous-map tower/gold dominance carries to the next map (all four
-0.010 LL, CI just spans 0, n 209) - the stomp family. Watch item for S19/M8. Next: R226 hero box-score prior.

## 2026-12-07 — Round 224: meta-review 6
0 adopted in R209-R223; scoreboard unchanged. Queue R225-R232 (grep-checked):
- R225 PH previous-map objective control (lord/turtle/towers/gold share, MLBBHub S17-18) in the live map model beyond
  score + stomp (R10 tested last-map gold/kills on other data: <0.001; lord/turtle untested).
- R226 hero strength from box scores (MLBBHub hero gold/damage efficiency) as a draft prior vs win-rate form - low
  power (931 games), exploratory.
- R227 M8 live poller: picks/m8_live.py polls MLBBHub /live (<= 1 request/min, well under 600/min) during M8 and
  prints live_model odds after each map (score + previous-map minutes + draft) - product for Frenx's M8 viewing.
- R228 dry run of the live poller against S18 match details (replay mode) to check the pipeline end to end.
- R229 literature dive 6: in-play win probability from objectives (Dota/LoL), to plan live-model features for when
  M8/S19 per-game data accumulates.
- R230 summary doc refresh to R229.
- R231 data freshness + M8 roster check (MLBBHub + Liquipedia), rerun m8_model/m8_sim/viewing pack if names land.
- R232 meta-review 7.

## 2026-12-07 — Round 223: literature dive 5 (off-season change)
Literature agrees: regression + roster carry is what is predictable; experts don't beat last season. New watch item:
production-weighted returning share (needs more season boundaries of MLBBHub box scores). Next: R224 meta-review 6.

## 2026-12-07 — Rounds 221-222: MLBBHub API (new permitted source)
MLBBHub gave permission (credit required). mpl.mlbbhub.com added to the allowlist; 425 responses fetched; 931 games
with per-map players and box scores; scores agree with Liquipedia on 347/348 matched series. No pick order. Value is
mostly forward (S19/M8 per-map lineups). Literature dive 5 moves to R223, meta-review 6 to R224.

## 2026-12-07 — Round 220: S19 standings intervals
s19_preseason.py now gives 80% bands; calibration needs ~140 Elo of pre-season rating error to cover 80% of actual
win totals (schedule luck alone covers 51%). Next: R221 literature dive 5 (off-season change).

## 2026-12-07 — Round 219: off-season activity (offseason_activity.py)
Idle returning teams start ~2 pts below the model, active ones on par (z 1.7), but series-level terms fitted on
<=2022 flip sign and hurt 2023-26. Null. Next: R220 S19 standings intervals.

## 2026-12-07 — Round 218: model averaging over the Elo grid (model_averaging.py)
Averaging beats picking for Elo alone in 2019-22 (0.633 -> 0.625) but not in 2023-26, and adds nothing inside the
ensemble. Null. Next: R219 off-season activity.

## 2026-12-07 — Round 217: coach change x previous strength (coach_strength.py)
Null; if anything strong teams with a new coach do slightly better (n.s.). Coach family closed.
Queue R218-R224 (grep-checked: no 'model averaging', 'off-season activity', 'conformal' in README):
- R218 online Hedge / Bayesian model averaging over the Elo k/regress grid instead of picking one config per year
  (R216 showed picks jump between grid edges - averaging may beat picking).
- R219 off-season activity: maps/events a returning team played between MPL seasons (extra + more layers) vs its
  first-10-series residual (R213 says the headroom is off-season change; activity is the one visible proxy left).
- R220 conformal / bootstrap standings intervals for S19 (product for s19_preseason.py).
- R221 literature dive 5: what predicts off-season change in team sports/esports (preseason ranking accuracy,
  continuity indices, 'second-year' effects).
- R222 meta-review 6 (since R209).
- R223 data freshness check + summary doc refresh to R222.
- R224 best idea from R221, else M8 readiness re-check (rosters due ~Dec 17).

## 2026-12-07 — Round 216: league-specific carry (league_regress.py)
Already in the default (per-league, per-year tuned regress/k; R22 early K). Wider grid / longer tuning window both
worse. Lesson: check the pipeline's own tuning before queueing 'per-league' variants. Next: R217 coach change x strength.

## 2026-12-07 — Round 215: role changed over the off-season (role_change.py)
Null: no role (jungler, roamer or other) predicts a returning team's early residual; term worse OOS. Card-name noise
caveat. Next: R216 league-specific season-start carry weight.

## 2026-12-07 — Round 214: opening-schedule bias (opening_schedule.py)
Hard early schedules leave teams ~1-2 pts underrated afterwards, same sign in both periods, but the usable term is
-0.0005 LL n.s. - too small to ever confirm. Null. Next: R215 jungler/roamer change at season start.

## 2026-12-07 — Round 213: gap anatomy (gap_anatomy.py)
Headroom = returning teams whose strength moved in the off-season, misread in their first 5 (PH, SG) to 10 (MY)
series; new teams are not the problem. Results/roster-based fixes already failed, so the missing signal is off-season
change that shows only in play: scrims (unavailable), off-season tournaments (R7 null), draft/meta readiness at season
start (R214-216 angles: opening schedule, role changes, league carry weight). Next: R214 opening-schedule bias.

## 2026-12-07 — Round 212: M8 viewing pack
picks/m8_viewing_pack.py -> M8_VIEWING_PACK.md (28 top-8 pairs; provisional ratings). Added to runbook flow (rerun after
rosters). Next: R213 where the PH/MY gap lives.

## 2026-12-07 — Round 211: literature dive 4 (player carry)
notes/LITERATURE_CARRY_2026-12.md. Published carry methods = ours or need data we lack. New: coach change x previous
strength (KenPom) -> R217. Next: R212 M8 viewing pack.

## 2026-12-07 — Round 210: D2 power table (power_table.py)
One S19 + M8 gives only 7-35% power for the frozen tests at their observed effects (best: stomp 35%, intl-champ dip
30%). A single-season fail is uninformative, so PREREGISTERED_S19.md gets a cumulative-scoring addendum (before any
data); items needing >20 seasons retired as untestable. Lesson: small LL effects (~0.001-0.003) need thousands of
series; future candidates should state their power before testing. Next: R211 literature dive 4 (player carry).

## 2026-12-07 — Round 209: D1 luck ceilings with uncertainty (ceiling_ci.py)
Tournament-bootstrap 90% CIs: PH ceiling 73.8 (68.0-79.1), ID 64.1 (61.1-67.0), MY 73.6 (70.8-76.4), SG 67.3
(61.3-73.2). Model gap PH 4.1, ID 0.3 (CI spans 0), MY 5.8, SG 4.3. ID has no headroom; PH/MY/SG headroom sits at
season starts. Back-to-back rounds resumed (Frenx's standing rule: go deeper, don't slow). Next: R210 D2 power table.

## 2026-12-07 — Round 208: meta-review 5 + pacing
Rounds 201-207: 2 nulls, 5 tools/products. No new data anywhere. Every idea I can still list is a re-run of a tested
family (checked against README), so 1-minute back-to-back rounds would now mostly burn usage on duplicates - usage
better kept for M8 (Dec 17 - Jan 23), when genuinely new data arrives. This is not standby: the 6-hourly task keeps
doing one deep item per run, and every run checks for new data first. Frenx gets a decision card to override.
Deep queue for the 6-hourly runs:
- D1 luck ceilings with uncertainty: Bayesian intervals for each league's ceiling (round 1 gave point values).
- D2 per-item power table for the frozen S19/M8 tests: series needed for each to reach p < .05 at its effect size.
- D3 literature dive 4: rating systems that carry players across rosters (NBA/soccer player-value carry, esports
  roster Elo) - anything we have not tried in rounds 1-2, 27-29, 87-90.
- D4 M8 viewing pack: one-page odds sheet per likely knockout matchup once rosters land.
When data lands: M8 rosters -> rerun m8_model/m8_sim (runbook); M8 results -> m8_score + watch items; S19 pages ->
s19_preseason.py; S19 results -> score_preregistered.py; MLBBHub yes -> pick-order import + tests; mlbb.io updates
(>= 10 distinct) -> pro-vs-ranked test; Frenx's Polymarket builder sign-up -> market benchmark.

## 2026-12-07 — Round 207: S19 pre-season pipeline (picks/s19_preseason.py)
Ready for S19 pages. S18 dry run: PH Spearman 0.95, MY 0.74, ID -0.03 (ID S18 was unpredictable pre-season, as R150).
Next: R208 meta-review 5.

## 2026-12-07 — Round 206: learning-path draft
notes/LEARNING_PATH_DRAFT.md (8 weeks, exercises on this repo). Held for January. Next: R207 S19 pre-season pipeline.

## 2026-12-07 — Round 205: literature dive 3 (live win probability)
LoL 2026 paper's ideas already tested here (side form, margins, deciders). Polymarket has MLBB markets with a public
price API, but its Terms bar automated collection outside the builder program: not used, offered to Frenx as an
option (benchmark only). Next: R206 learning-path notes.

## 2026-12-07 — Round 204: reproducibility pack
tools/reproduce_scoreboard.py rebuilds all scoreboard numbers in ~21 s; all match. Next: R205 literature dive 3.

## 2026-12-07 — Round 203: summary doc refresh
Summary doc updated to round 202 (new section at the end). Next: R204 reproducibility pack.

## 2026-12-07 — Round 202: upset-rate persistence (upset_regime.py)
Recent league upset rate (7-28 days) does not predict the next series (|r| <= 0.01; term +0.0007 LL). No chaotic-meta
regimes. NULL. Next: R203 summary doc refresh.

## 2026-12-07 — Round 201: matchday common shock (matchday_shock.py)
Same-day upsets across different matches are uncorrelated (ICC ~0.005, p 0.45); earlier same-day results add nothing
(+0.0001 LL). NULL. Next: R202 upset-rate persistence.

## 2026-12-07 — Round 200: milestone meta-review 4
~175 tests: 12 adopted, ~16 frozen/watch, 5 leakage catches, rest null. Scoreboard vs 12-05: pre-match 65.2 -> 65.5%,
live series 71.0 -> 71.7%, live map 61.7 -> 62.8%. Since R123: 1 adoption in ~57 tests. Waiting on: M8 rosters (~Dec
17), M8/S19 results, MLBBHub reply, ranked history (~Dec 21). Queue (README-checked, non-duplicates):
- R201 matchday common shock: are upsets across different matches on the same day/league correlated (shared
  patch/meta surprise)? If yes, live within-day updating of other matches.
- R202 shock persistence: does a league's recent upset rate (last 7 days) predict the next days' upsets (regime/HMM)?
- R203 summary doc refresh: research summary Claude Doc (last at round 69) brought to round 200 for Frenx.
- R204 reproducibility pack: one script that rebuilds every scoreboard number from the snapshot.
- R205 literature dive 3: in-game/live win-probability models in esports (LoL/Dota) for live-model ideas.
- R206 learning-path notes for Frenx's January study plan, using this project's models (offer in January).
- R207 S19 pre-season standings table prep (needs rosters; build the pipeline now).
- R208 meta-review 5 and pacing decision.

## 2026-12-07 — Round 199: live error anatomy 2 (live_anatomy2.py)
No state x favourite-size x decider cell survives BH; game-1 favourites still look underpriced (+5 pts) as in R132,
deciders slightly overpriced, not stable or fixable out of sample. NULL. Next: R200 meta-review 4.

## 2026-12-07 — Round 198: ranked snapshot check
mlbb.io served the same stats (created 12-06 03:04Z) on all three days: 1 distinct snapshot, not 3. Snapshot tool
now skips unchanged data. Pro-vs-ranked test waits for >= 10 distinct updates (~12-21). Next: R199 live error anatomy.

## 2026-12-07 — Round 197: uncertainty of quoted chances (call_bands.py)
Each favourite band is honest within ~+-5 pts (90% intervals contain the quote); engine disagreement is no shakiness
flag (shrink term null). Table for Frenx: frenx_vs_model/CALL_BANDS.md. Next: R198 ranked snapshot check.

## 2026-12-07 — Round 196: free-source scan 3
No new usable source (notes/SOURCE_SCAN_3.md). MLBBHub's new agents.md is friendly but its Terms still require written
permission (Frenx asked them 12-06). Next: R197 uncertainty intervals.

## 2026-12-07 — Round 195: M8 day-1 readiness
All M8 scripts run clean on the 12-06b snapshot and reproduce shipped files; copies in frenx_vs_model match.
Runbook gained a watch-item scoring section. Still waiting on M8 player names / results. Next: R196 source scan 3.

## 2026-12-07 — Round 194: data quality pass 2 (data_quality2.py)
notes/DATA_COVERAGE.md: core leagues ~100% complete from 2019; gaps intl 2022 (84%), Brazil 2022, SG 2023, 35 undated
SG maps; lower tiers 50-75%. Alias 'matilda' -> mathilda added; 'js' likely Johnson but unverified, left.
Next: R195 M8 readiness run.

## 2026-12-07 — Round 193: exact-score sheet (exact_sheet.py)
Product for Frenx: frenx_vs_model/exact_score_sheet.md. Bo3 predicted score chances match 2023-26 actuals within ~5
pts per band; Bo5/Bo7 samples small. Next: R194 data quality pass.

## 2026-12-07 — Rounds 191-192: skipped (duplicates of R111 / R142)
Map-length and stomp-chance forecasts were already null in rounds 111 and 142 (R2 ~0 within league-season).
Lesson: check README before queueing. Next: R193 exact-score sheet.

## 2026-12-07 — Round 190: meta-review 3 (rounds 171-189)
15 tests: 0 adopted, 2 weak candidates (R171, R174) + R173 hint on the S19/M8 watch list, 10 null, 1 leakage (R186),
1 not testable (R185). Since R123: 1 adopted in 48. Pre-match is saturated on our data; the live/draft side and new
targets are where value is left. No newer snapshot. Queue (new targets + readiness):
- R191 map-duration forecast from pre-map strength + locked draft (feeds the stomp term before the map ends).
- R192 stomp chance (map < 13.3 min) forecast and its calibration; does it sharpen the live series call?
- R193 exact-score sheet for Frenx: pre-match chances of 2-0/2-1/... by favourite band, with backtest calibration.
- R194 data quality: resolve 'js' alias, coverage of side/duration/bans by league-year, flag gaps.
- R195 M8 day-1 readiness: run every M8 script on the current snapshot end to end, fix rot.
- R196 free-source scan 3: public MLBB esports APIs/datasets (GitHub, Kaggle, HF) with dates + drafts, check terms.
- R197 uncertainty intervals: bootstrap/conformal bands for series probabilities (how sure is 70%?).
- R198 ranked snapshot check (mlbb.io): accumulation, alignment with pro meta (test only after 2+ weeks).
- R199 per-league live-tool error anatomy 2023-26: where the live model is most wrong (states, leagues).
- R200 meta-review 4 + round-log summary refresh.

## 2026-12-07 — Round 189: literature dive 2 (luck, rating methods)
notes/LITERATURE_LUCK_2026-12.md: EsportsBench (Elo-family best on sparse esports), luck-vs-skill coefficient
(luck sets the ceiling, = our R167), temporalized Massey. Massey on map margins: alone 63.1%, blend -0.0002 LL n.s.
NULL. Next: R190 meta-review 3.

## 2026-12-07 — Round 188: giant-killer persistence (giant_killer.py)
Underdog over-performance does not carry to the next tournament (r -0.04, 278 pairs); prior giant-killers +2.7 pts
as underdogs (z 1.6) but the term is null out of sample (-0.00016 LL). NULL. Next: R189 literature dive 2.

## 2026-12-07 — Round 187: hero-pool overlap / ban war (pool_overlap.py)
Teams wanting the same heroes (pool cosine) neither flatten nor sharpen favourites (terciles +0.9/-3.6/+0.6 pts, not
monotonic; rolling -0.00006 LL); ban-war share and overlap terms in the live map model null. NULL.
Next: R188 giant-killer persistence.

## 2026-12-07 — Round 186: MSC/M-bound teams in domestic play (msc_bound.py) — LEAKAGE
Teams about to play MSC/M won 85.3% vs 59.0% expected (z 4.85) and the flag cut rolling LL by 0.0043, but the slot
is earned by those very results (selection on the outcome). Not adopted; lesson logged: any 'later status' flag must
be fixed before the series. Next: R187 hero-pool overlap / ban war.

## 2026-12-07 — Round 185: lineup deviation, all leagues (not testable)
events() players are season roster cards (0/615 team-seasons vary), so per-series lineup tests only work for MPL ID
(round 8). Parked. Next: R186 MSC-qualified teams in domestic playoffs.

## 2026-12-07 — Round 184: hero-pool depth in long series (pool_depth.py)
Deeper pools: Bo3 +0.7 pts, Bo5/7 0.0; terms add nothing. NULL. Next: R185 lineup deviation (all leagues).

## 2026-12-07 — Round 183: import coaches (import_coach.py)
Foreign or Filipino head coaches abroad: domestic +0.9 / -0.4 pts, terms add nothing; intl samples tiny. NULL;
coach family closed. Next: R184 Bo5 hero-pool depth.

## 2026-12-07 — Round 182: grand-final pedigree (final_pedigree.py)
73 finals: experienced finalists do not beat expectation (players -2.7, orgs -9.9 pts, n.s.). NULL.
Next: R183 import coaches.

## 2026-12-07 — Round 181: Pythagorean luck (pyth_luck.py)
Winning more close series than map share implies neither regresses next season (r -0.05) nor helps in-season
(-0.0003 LL n.s.). NULL. Next: R182 grand-final pedigree.

## 2026-12-07 — Round 180: S19/M8 readiness + queue R181-R190
No new snapshot; watch list written (frenx_vs_model/S19_M8_watchlist.md). Queue (existing data, Frenx-style):
- R181 Pythagorean luck: teams whose series record beats their map differential (close-series luck) regress next season?
- R182 grand-final pedigree: first-time finalists vs repeat finalists in finals specifically.
- R183 import coaches (staff flags differ from league country) - domestic and at internationals.
- R184 Bo5/Bo7 hero-pool depth: unique heroes a team used in the season vs long-series results.
- R185 lineup deviation in all leagues: series where a team fields a player outside its usual five (events players).
- R186 already-qualified-for-MSC teams in domestic playoffs (motivation/split focus).
- R187 hero-pool overlap between opponents (both want the same heroes - ban war) as a variance term.
- R188 giant-killer trait: do teams that upset favourites keep doing it (persistence of upset rate)?
- R189 literature dive 2: luck vs skill, regression to the mean, Pythagorean expectation in esports.
- R190 third meta-review.

## 2026-12-07 — Round 179: international Bo1 side (bo1_side.py)
Blue wins 54.8% of intl Bo1 maps vs 51.7% expected (n 93); terms add nothing. NULL, underpowered; recheck after M8.
Next: R180 S19 readiness / meta-check.

## 2026-12-07 — Round 178: nothing to play for (tanking.py)
Teams already locked in dip -3 pts, eliminated teams +6.5 (n 71), both n.s.; terms worse. No tanking. NULL.
Next: R179 intl Bo1 side.

## 2026-12-07 — Round 177: draft-agreement confidence tiers (draft_tiers.py)
Cheat sheet for M8 in frenx_vs_model/: strong favourite + agreeing draft 83.5% (domestic), against 64.9%; slight
favourite with the draft against loses more than half (domestic 47.9%, intl 40.3%). Descriptive. Next: R178.

## 2026-12-07 — Round 176: franchise-slot sales / rebrands (rebrand.py)
Renamed teams keeping their core and same-name teams with new rosters both start as expected; the prior follows
players. NULL. Next: R177 draft-agreement pick rule.

## 2026-12-07 — Round 175: dataset audit (data_audit.py)
No cross-layer duplicate maps; 7 repeated drafts in core (wiki copy errors, harmless); 12k partial drafts dropped
in the lower-tier layer; alias 'zx' -> zhuxin added. Data fit for purpose. Next: R176 franchise-slot sales.

## 2026-12-07 — Round 174: same-hero re-picks inside a series (repick.py)
Domestic: nothing. Internationals: re-picking a hero you just lost with helps a bit (-0.0016 LL, every year), weak
candidate (8 comparisons) for the M8 watch list. Next: R175 dataset audit.

## 2026-12-07 — Round 173: champion hangover (hangover.py)
Domestic champions keep their level (+2.8 pts); international champions dip early in their next domestic season
(-16 pts in first 3 weeks, z -2.4, n 47) then recover; terms add nothing. NULL with a hint to watch in S19.

## 2026-12-07 — Round 172: live duration kernel (duration_kernel.py)
Richer previous-map length shapes add nothing over the adopted 16-min stomp term (hinge +0.0005, long +0.0006,
linear worse). NULL, adopted shape confirmed. Next: R173 champion hangover.

## 2026-12-07 — Round 171: slot-weighted draft (slot_draft.py)
Per-slot counters -0.0005 LL (lam 10 CI just excl 0, every year), per-slot form worse. Mid-lane counters and
gold/roam hero form carry the most. Weak candidate (6 variants), S19 watch list. Next: R172 live duration kernel.

## 2026-12-07 — Round 170: second meta-review (meta_review2.py)
Rounds 123-169: 1 adopted / 29 tests (3%); draft family saturated (0/14); context hypotheses all priced in.
Queue R171-R180 (existing data, live/draft-slot/Frenx-style):
- R171 slot-weighted draft: per role-slot weights for hero form and counters (R144: slot 3 most informative).
- R172 live duration kernel: long close losses (>20 min) vs stomps as a continuous next-map signal.
- R173 champion hangover: domestic champion's next season vs expectation (Frenx-style).
- R174 same-hero re-pick inside a series: teams re-picking a hero that won/lost the previous map.
- R175 dataset audit: duplicate series across core/extra/more layers, date flags, alias collisions.
- R176 relegated/rebranded orgs: does a franchise slot sold to a new org keep strength (Frenx-style)?
- R177 confidence by draft agreement: pick-only-when-draft-agrees selection rule (decision value).
- R178 late-season tanking/seeding locked: teams with nothing to play for (standings sim from R150).
- R179 intl group-stage Bo1 draft-first teams (blue side in Bo1 at internationals).
- R180 S19 readiness: rerun pipeline on newest snapshot if any; else third meta-check.

## 2026-12-07 — Round 169: rivalries (rivalry.py)
Long-running pairs (ONIC-RRQ etc.) behave like any matchup; H2H record adds nothing beyond ratings. NULL.
Next: R170.

## 2026-12-07 — Round 168: read a season's balance early? (early_balance.py)
First 21 days' spread says nothing about the rest (r .05); stretch/shrink by early balance or surprise adds nothing.
NULL. Balance is only visible in hindsight. Next: R169.

## 2026-12-07 — Round 167: competitive balance vs predictability (balance.py)
How uneven a season is explains accuracy (r .75) and the whole PH predictability lead; but it is not known in advance
(prev-season r .19). S19 bands (68%): PH 62-76, ID 58-73, MY 59-73, SG 58-72. Use these when judging S19 results.

## 2026-12-07 — Round 166: brand-new heroes (new_heroes.py)
Teams picking heroes in their first 30/60 pro days win as expected (terms +0.0001 LL, coefs ~0). NULL. Next: R167.

## 2026-12-07 — Round 165: lower-bracket run momentum (lower_bracket.py)
36 lower-bracket vs unbeaten meetings: +2.9 pts (z 0.4), residual terms add nothing. NULL, underpowered. Next: R166.

## 2026-12-07 — Round 164: own-league meta comfort at internationals (home_meta.py)
Drafting heroes popular in your own league adds nothing at MSC/M (domestic coefs 0.0000; intl-only LOTO +0.0014
worse). NULL. Next: R165.

## 2026-12-07 — Round 163: match slot within the matchday (day_slot.py)
Start times exist (minute UTC). Favourites hold equally in every slot and hour (3rd slot -3.0 pts, z -1.6; late
night -2.8, z -1.1); second series of a day rare (84). Residual terms worse out of sample. NULL. Next: R164.

## 2026-12-07 — Round 162: revenge rematches (revenge.py)
Last meeting's loser wins exactly as often as expected (38.7 vs 38.5%, 1,447 rematches); no sweep/close, gap or
league effect; residual terms add nothing (rolling 2023-26). NULL. Next: R163.

## 2026-12-07 — Round 161: upset anatomy by draft (upset_draft.py)
Favourites >= 65% lose 33% of maps. The draft leans to the underdog on 55% of those (44% on fav wins) but flips the
live model on only 4.5% and explains ~1% of upset log loss; strongly bad drafts drop the fav to 57% (8% of maps).
23% of series upsets had no draft warning at all. Descriptive; nothing to adopt. Next: R162 Frenx-style hypothesis.

## 2026-12-07 — Round 160: discount hero form after a patch changed it (patch_discount.py)
Official site's patch API is signed with a server key: not used (no bypass). With patches.csv (35 hero-change patches)
no variant helps the live map model: fresh-hero form split +0.0003, since-patch reset +0.0005, buff/nerf +0.0004 LL
(all CIs span 0). NULL; confirms round 14. Next: R161 upset anatomy by draft.

## 2026-12-07 — Round 159: pretrain + fine-tune draft model (nn_pretrain.py), Frenx-approved
Small embedding net pretrained on 41k maps incl. lower tiers, refit quarterly, fine-tuned on MPL: worse than the
current form+counter terms (+0.0046 LL, CI excl 0); pretraining adds nothing over core-only training. NULL.
Environment: api.gms.moontontech.com added by Claude (01:42Z; Frenx wants Claude to add hosts itself). Next: R160
official patch notes via that API (robots/terms check first), then R161 upset anatomy.

## 2026-12-07 — Round 158: official patch-notes source (parked)
mobilelegends.com content comes from api.gms.moontontech.com (blocked); asked Frenx to allow it. Archive still resets.
Next: R159 Frenx-approved fine-tuning test (pretrain draft representation on all ~53k drafted maps, fine-tune on MPL).

## 2026-12-07 — Round 157: rating uncertainty vs trust (uncertainty_trust.py)
Early-tournament series are not less reliable at a given probability (slope 1.27, slightly under-confident); shrinking
by uncertainty group hurts out of sample. NULL. Next: R158 official patch notes from www.mobilelegends.com (now
reachable, no robots.txt) - patch dates/numbers as meta-change markers.

## 2026-12-07 — Round 156: the "90%+ MPL Malaysia" study (box_score_leakage.py)
Frenx asked (09:34 Manila). Found: UPN Jatim 2025 CatBoost thesis, MPL MY S14, 96.5% - features are the same game's
end-of-match GPM/tower damage/KDA, so it predicts the past. On our ID box scores: more-gold-wins 97.6%, same-game
logistic 98.9-99.6%; previous-maps box scores -> next map 52.9%. Not usable. Round 156 (uncertainty) moves to 157.

## 2026-12-07 — Round 155: LoL-paper benchmark (lol_benchmark.py)
The published LoL pre-game design (ridge strength + same-side EWMA) is clearly worse on our data than the ensemble
(+0.012 LL on game-1 maps, CI excl 0). Our approach is at or above the published state of the art for this setup.
Frenx added web.archive.org + mobilelegends.com himself (09:29 Manila): mobilelegends.com reachable but redirects to
www (asked him to add www.mobilelegends.com); web.archive.org passes the proxy but the site resets connections -
retry later. Next: R156 rating uncertainty vs trust.

## 2026-12-07 — Round 154: MPL ID player Elo from official lineups (id_player_elo.py)
A properly tuned player Elo (previous lineup only) blended 50/50 with the ensemble: -0.0062 LL on S11-S18 MPL ID
(CI spans 0; -0.0080 just significant if the game-1 lineup is used, which is only known at the draft). Same direction
as the round-1 finding that strength travels with players. Weak candidate, MPL ID only; data source limits it.
Frenx is back (01:25Z): environment change to allow web.archive.org + mobilelegends.com was rejected by the service
twice; asked him to add them in the environment settings. Next: R155 LoL-paper benchmark.

## 2026-12-07 — Round 153: MPL playoff title odds (playoff_title_odds.py)
Domestic champions always come from the model's top 3 at playoff start (#1 half the time); PH is the most open (#1 won
2/8). No overconfidence: top seed path chance 47% vs 50% realised; sd 150 noise hurts domestically (keep it for
internationals only). Next: R154 player Elo from MPL ID official lineups.

## 2026-12-07 — Round 152: decision value of picks (decision_value.py)
Coverage curve: 65%+ picks cover half the series at ~75% right; 70%+ a third at ~79%. Against a market priced by plain
Elo, Kelly growth is +0.004/series (CI just above 0): the ensemble's edge is real but too thin to survive a bookmaker
margin. After G1 the model equals the game-1-winner rule (79.4 vs 79.1%) unless the draft is used. Next: R153 MPL
playoff title-odds calibration.

## 2026-12-07 — Round 151: reliability audit (reliability_audit.py, notes/RELIABILITY_2026-12.md)
Shipped percentages are honest: pre-match ECE 0.023 (slope 0.95), live map ECE 0.006 (slope 1.05), Bo3 sweeps 58.3
vs 58.9%. Only clear miscalibration: MPL SG pre-match favourites overrated (slope 0.75, CI excl 1), known since round
21 (OOS rescaling failed then). Plain-language table for Frenx in notes/RELIABILITY_2026-12.md. Next: R152 decision
value (Kelly) of picks.

## 2026-12-07 — Round 150: season standings simulation (standings_sim.py)
Pre-season the model ranks a league only moderately (Spearman 0.43; PH 0.60 best), and beats equal strengths for
playoff qualification by ~8% Brier. At midseason, the results already in carry nearly all the information (ratings
add ~3%). Consistent with round 22: the season-start gap is where pre-match accuracy is lost. No change to tools.
Next: R151 reliability audit of the shipped tools.

## 2026-12-07 — Round 149: modern-era-only hero stats (modern_era.py)
All-history stats are as good or better (from-2022 +0.0008, from-2023 +0.0018; ~0 on 2024-26). Robustness check passed,
nothing changes.

Fresh deep queue R150-R157 (questions about how the model is USED, not new features):
- R150 Tournament-level outcomes: how well do pre-season simulations rank final standings (Spearman vs actual,
  playoff-qualification Brier) per league 2023-26; where do they miss?
- R151 Prediction-interval coverage: are "70% favourites" right 70% of the time per confidence band, per league,
  regular vs playoffs, after G1 - a full reliability audit of the shipped tools (pre-match, live, exact scores).
- R152 Decision value: if each pick were a unit bet against a fair coin or vs a simple rule (higher seed / G1 winner),
  what is the expected log-growth (Kelly) of model picks; does the confident-only rule beat all-pick?
- R153 Bracket simulation calibration on MPL playoffs (as round 58 did for M-series): are title odds overconfident?
- R154 Player-level Elo from per-map lineups (ID official pages, 725 matches) vs team Elo - with real lineups, does a
  player model help MPL ID at all (round 8 tested lineup changes, not a player rating model)?
- R155 Cross-game transfer: apply the LoL paired-comparison spec (round 139 paper) exactly to our data as a
  benchmark model; does its ridge strength beat our ensemble?
- R156 Uncertainty-aware picks: does the posterior variance of EB-Kalman ratings tell which predictions to trust?
- R157 Upset anatomy by draft: in upsets, did the underdog win the draft (form+counter) - share of upsets "explained"
  by draft vs unexplained.

## 2026-12-07 — Round 148: asymmetric K (asym_k.py)
Neither boosting nor damping updates after upsets helps out of sample (chosen a=-0.1: Elo +0.0018, ensemble +0.0008 on
2023-26). NULL. Symmetric Elo stays. Next: R149 hero stats from the modern era only.

## 2026-12-07 — Round 147: coach change and draft style (coach_draft_style.py)
New head coaches do not shift a kept core's hero pool beyond the meta (JS diff +0.002, CI spans 0), and early style
change says nothing about the season's strength change. NULL; closes the coach line with round 5. Next: R148
asymmetric K (do upsets carry more information than expected wins?).

## 2026-12-07 — Round 146: role-class hero shrinkage (role_shrink.py)
Role-class win rates are ~50% by construction (one hero per role per team), so shrinking toward them equals shrinking
toward 50%. NULL (-0.00004). A useful prior for new heroes would need outside information (e.g. ranked win rates from
the daily mlbb.io snapshots once months of history exist). Next: R147 coach change -> draft style shift.

## 2026-12-07 — Round 145: league offset drift (league_drift.py)
PH's offset lead keeps widening (+36 Elo/yr since 2022), but extrapolating drift (momentum) hurts. Slower offset
learning (k_off 8, chosen on 2019-21) beats k_off 16 on 2022-26 internationals by -0.0057 LL, CI spans 0 and the gain
is concentrated in 2024-25. Weak candidate, not adopted (second time k_off 8 shows up: round 24). Next: R146
role-class hero shrinkage.

## 2026-12-07 — Round 144: draft timing (draft_timing.py)
Draft edge accumulates about linearly in heroes known (1/2/3/4 of 5 per side -> 16/35/54/75% of the full gain).
Role slot 3 is the most informative (39% of the gain lost without it), slot 1 the least (12%). For live use: the
draft-aware odds are only worth showing once the draft is complete or nearly so. Next: R145 league offset drift.

## 2026-12-07 — Round 143: Shapley decomposition of the live map model (shapley_info.py)
Strength 69%, draft 17%, stomp 8%, score 3%, side 0% of the gain over a coin flip; draft share highest in MPL ID (28%).
The gain is 0.050 LL and perfect-hindsight oracles would add only 0.005 more: ~92% of the reachable signal is already in.
Implication for the queue: further gains must come from new information types, not better use of current ones.
Next: R144 draft timing (how much of the draft edge is known after bans / after the first picks).

## 2026-12-07 — Round 142: draft pace / map length (draft_pace.py)
Hero pace stats split drafts into ~16.0 vs ~17.8-minute fifths, but within a league-season r is only 0.085 (R2 0.7%):
the spread is mostly era drift. Pace interactions in the live win model add nothing (+0.0007 to +0.0013 LL). NULL.
Map length is noise given what we know before the map. Next: R143 Shapley error decomposition of the live map model.

## 2026-12-07 — Round 141: M8 readiness (notes/M8_RUNBOOK.md)
No newer snapshot; M8 rosters still blank. Full pipeline dry run passed (m8_model, m8_sim, m8_score on M7 72.1%,
score_preregistered pseudo). Runbook written for M8 days and the post-final scoring.

Fresh deep queue (R142-R149), reframed questions rather than more features:
- R142 Map-length target: can the model predict long vs short maps (pace) from drafts? A pace model could sharpen the
  stomp term and Bo exact scores. (Round 111 said length unpredictable from strength; test drafts.)
- R143 Error decomposition by information set: how much of live-map log loss is team strength vs draft vs side vs
  noise (Shapley over nested models) - tells where any remaining gain could live.
- R144 Draft "information value" timing: how much of the draft edge is known after bans only / after first 3 picks
  (role-order proxy) - for live use during the draft broadcast.
- R145 League-strength drift: are league offsets stable across years or trending (PH lead shrinking?) - season-start
  intl priors.
- R146 Small-sample hero stats: empirical-Bayes by hero role class (shrink new heroes toward role mean, not 50%).
- R147 Coach-draft identity: do teams that change coach change draft style (pick-set JS divergence), and does that
  predict a season-start shift? Uses staff data from round 5.
- R148 Rating update asymmetry: do upsets carry more information than expected wins (asymmetric K)?
- R149 Robustness: rerun the adopted live model with 2019-22 hero stats excluded (only modern-era stats).

## 2026-12-07 — Round 140: team-specific same-side form (team_side_form.py)
Idea from the literature dive (LoL pre-game model with same-side EWMA). Built each team's decayed, shrunk residual form
overall and on each side, past days only, and added it to the adopted live map model. Rolling 2023-26: side-specific
+0.00007 LL (CI spans 0), overall residual form +0.0005 (worse; coefficient negative, i.e. mild mean reversion),
internationals flat. NULL. The literature's one untested lead is closed. Next: round 141 M8 readiness (rerun
m8_model/m8_sim/m8_score if the Mac snapshot has M8 rosters, otherwise dry run), then a new deep queue.

## 2026-12-07 — Round 139: literature dive (notes/LITERATURE_DRAFT_2026-12.md)
- Published pro results match ours (draft-only ~56-62%, pre-game Brier ~0.22); nearly every feature already tested.
  One feasible untested idea: team-specific same-side form (round 140). Market odds, ranked mastery, in-game
  snapshots parked (no free data).

## 2026-12-07 — Round 138: side x meta concentration
- Blue side not worth more in concentrated metas; no side x counter effect. Null. Next R139 lower-tier meta lead.

## 2026-12-07 — Round 137: hero flex value
- Flexible (multi-role) heroes add nothing to the live model, alone or with counters (2023-26 LOYO; intl). Next R138.

## 2026-12-07 — Round 136: tier-weighted lower-tier hero stats
- Weighting 20k third-layer maps by tier (B/C/D down-weighted) changes live log loss by -0.0004 (n.s.) domestic and
  +0.0019 at internationals. Lower tiers add nothing, weighted or not (as round 73). Next R137 hero flex.

## 2026-12-07 — Round 135: series draft adaptation
- Swaps, adaptation gain and winner repeats add nothing beyond the new draft's form/counters (domestic and intl).
  Next R136 tier-weighted counters.

## 2026-12-07 — Round 134: evidence-dependent draft weights
- Form/counter weights varying with hero/pair sample size: no out-of-sample gain (+0.0003 to +0.0005; intl worse).
  Global shrinkage already handles thin evidence. Next R135: series draft adaptation.

## 2026-12-07 — Fresh idea queue R134-R141 (written at round 134)
Built from the round-122 lesson: only draft/live information has paid. Ranked by expected value / cost.
1. R134 uncertainty-aware draft term - let the form/counter weights depend on how much evidence each map's heroes and
   pairs have (interaction with log sample size). Extends the one family that keeps winning (shrinkage r72-73). EV
   medium, cost low.
2. R135 series draft adaptation - in game 2+, the previous loser's draft change (heroes swapped in, their form/counter
   gain vs its previous draft) and the winner's repeat picks, as live terms. EV medium, cost low.
3. R136 tier-weighted counters from all three layers (S-D tiers weighted, learned on 2021-22). Third layer added ~0
   unweighted (r73); tier weights untested. EV low-medium, cost medium.
4. R137 hero flex value - heroes seen in 2+ role slots (role-ordered picks from 2023) as an information-hiding term.
   EV low, cost low.
5. R138 side x draft by patch era - blue first-pick value as a function of meta concentration (top-hero pick share).
   EV low (side and first pick were null), cost low.
6. R139 lower-tier meta lead - heroes rising in MDL/third-layer events before MPL (lead-lag of hero form). R123 found
   other-league form adds nothing; this checks lower tiers specifically. EV low, cost low.
7. R140 literature dive: esports draft prediction 2024-26 (MOBA/LoL/Dota papers) for untested draft features. EV
   medium (ideas), cost medium.
8. R141 M8 readiness rerun (m8_model/m8_sim/m8_score) once the Mac snapshot has M8 rosters; otherwise a dry run on
   MSC 2026. EV high when data lands, cost low.
Blocked (need Frenx): Wayback ranked history and patch-note numbers (allowlist), per-map lineups PH/MY (permission).

## 2026-12-07 — Round 133: hero-pool depth under bans
- Pool cut by opponent bans, remaining depth and off-pool ('forced') picks all worsen the live model out of sample
  (domestic and internationals). The draft's information is fully in hero form + counters. Round-122 queue is now
  used up or blocked (Wayback/patch notes need allowlisting; lineups need permission): fresh 8-idea queue next.

## 2026-12-07 — Round 132: live-tool audit by league / map / draft strength
- Calibration fine in PH/ID/MY (slopes 0.96-1.05); SG, internationals and game 1 look underconfident in 2023-26 (slope
  1.2-1.3), but recalibrations fitted <=2022 all hurt out of sample (slopes unstable across eras). Stomp term same sign
  in every league. Shipped model unchanged.

## 2026-12-07 — Round 131: tournament format
- 38 segment tests (stage, league size, round-robin leg, elimination vs upper bracket, playoff round, season third):
  none pass BH; favourites win as expected across formats. Playoff-round-1 hint (+8.6 pts) is selection noise.

## 2026-12-07 — Round 130: comeback / late-game style (MPL ID official)
- Comeback wins rare (6.5%); long-map skill is not a trait; neither predicts series or the map after a long map. Null,
  same lesson as rounds 37/82/85.

## 2026-12-07 — Round 129: role-specific experience
- Roles on roster cards only from 2025 for junglers; within 2025-26 (LOTO CV) jungler/roamer experience and new-in-role
  terms are worse than nothing; average roster experience -0.0046 (p .07, first-5 -0.011 p .03) = same family as the
  frozen core index. Null for roles.

## 2026-12-06 — Round 128: confirmatory scoring pipeline
- score_preregistered.py scores all frozen items + live-tool items on post-freeze series without refitting; today 0 new
  series. Pseudo check (NOT A TEST) shows the code path works and that one season has power only for effects of about
  -0.004 or more, so small pre-match candidates may need S19+S20.

## 2026-12-06 — Round 127: exact-score output in the live tool
- live_model.py --exact prints the chance of each final score. Bo3 uses a Beta urn (kappa 10): sweep rate 58% vs 59%
  actual (independent maps 54%), exact-score log loss -0.0026 (CI excl 0). Bo5/Bo7 stay independent (urn worse, n.s.).
  Provisional until M8/S19. Next R129: S19/M8 scoring pipeline for the pre-registered candidates.

## 2026-12-06 — Rounds 125-126: archive access parked; headroom study
- R125 Wayback ranked history and R126 patch-note numbers blocked by the network allowlist (web.archive.org,
  mobilelegends.com); allowlist request open with Frenx.
- R126 run as the upper-bound study instead: hindsight oracles for hero and team strength add only ~0.005 map log loss
  over the live model; draft terms already take ~80% of the hero-meta headroom. More gains need different information.

## 2026-12-06 — Round 124: is pick order available anywhere free?
- No. Liquipedia wikitext (all layers), id-mpl.com match pages, MLBBHub (copies Liquipedia), mlbb.io, a Hugging Face
  dataset: picks without sequence. MY/SG official sites unreachable from the cloud. Only VODs show order (ruled out).
  Last-pick counter test parked. Next R125: ranked hero history via Wayback.

## 2026-12-06 — Round 123: leading meta from other leagues
- Other-league hero form (30/60-day) and a meta-trend term add nothing to the live map model (-0.0002, CI spans 0;
  internationals +0.0003). Correlation 0.87 with pooled form; pooled 90-day form already carries the meta. Next R124:
  pick-order source check.

## 2026-12-06 — Round 122: meta-review of what kinds of ideas worked
- 122 tests over 121 rounds: adopted 11, candidate 13, null 87, worse 11. Draft/heroes 21% adoption, live 17%, results
  remix 9% (none since round 58), roster/people 3%, context 0%, external text 0%. Gains live where new information
  appears (draft, game time); pre-match is saturated at ~65.5%. New queue R123-R130 in README 170: leading-meta transfer,
  pick-order source check, Wayback ranked hero history, patch-notes numbers, live tool v2, upper-bound study, S19/M8
  scoring pipeline, lineup data ask (low priority).

## 2026-12-06 — Round 121: venue/crowd
- PH no-crowd S5-S9, ID S5-S8 (sourced). No crowd effect on favourites, upsets or big-fanbase orgs. No change.
- Next: R122 meta-review (which kinds of ideas worked), then R123+ from that review.

## 2026-12-06 — Round 120: causal DAG audit
- Mermaid DAG in README 168; r106 (titles collider), r108 (retirement selection), r110/r117 (double counting) flagged.
- Experienced-core index survives org control (-0.0028, p .03 one-sided); org effect alone useless.
- Next: R121 venue/crowd; R122 meta-learning: which kinds of ideas worked (draft/live info) vs failed (pre-match results remix) - guide queue.

## 2026-12-06 — Round 119: ban phases
- Phase-1/phase-2 ban targets (comfort denial, meta denial) add nothing on top of picks. No change.
- Next: R120 causal DAG audit; R121 venue/crowd (arena vs studio seasons).

## 2026-12-06 — Round 118: network centrality
- Mean PageRank of the roster: -0.0015 all / -0.0033 first-5 series, both n.s.; same experience family. No change.
- Next: R119 ban phases; R120 causal DAG audit; R121 venue/crowd.

## 2026-12-06 — Round 117: streak survival analysis
- Streak lengths match independent-series simulation (PIT 0.497); no floodgates after a first loss; hot streaks slightly regress (n.s.).
- Video thread note: pick lists are not in pick order; ban lists keep phase order (3 then 2) - queue a ban-phase test (R119).
- Next: R118 transfer-network centrality; R119 ban phases; R120 causal DAG audit; R121 crowd/venue.

## 2026-12-06 — Round 116: experienced-core index, pre-registered
- Index (champion share + shared maps) 2024-26 -0.0030 (one-sided p .04, every year); frozen with 6 other candidates in notes/PREREGISTERED_S19.md.
- Next deep queue: R117 psychology of home crowds/venue (MPL PH arena vs studio seasons); R118 information-flow: do scrim-partner orgs (sister teams, shared bootcamps) share metas (draft similarity)?; R119 survival analysis of upsets within a season (hazard of a favourite's first loss); R120 Bayesian network / causal DAG audit of what we test (confounders such as budget/org size); R121 network centrality of players (transfer graph) as talent proxy.

## 2026-12-06 — Round 115: lane matchups
- Lane-vs-lane rates add nothing (+0.0004) and can't replace team-wide counters. Confirms round 14.
- Next: R116 experienced-core index (familiarity + champion share), pre-registered for S19.

## 2026-12-06 — Round 114: team familiarity
- Shared maps together (log) -0.0015 (CI just incl 0), same direction as champion share (r106). Borderline candidate; recheck with S19.
- Next: R115 player-hero / lane matchup units; R116 combined 'experienced core' index (familiarity + champion share) pre-registered for S19.

## 2026-12-06 — Round 113: forecasting-competition lessons
- Extremizing (factor <1 wanted, OOS null), 3-member mean/median n.s. Members too similar. No change.
- Next: R114 team science (maps the current five have played together).

## 2026-12-06 — Round 112: drafting game theory
- No pick order in data. Best-response gap = same info as form+counters (alone -0.0067, on top +0.0003). No change.
- Next: R113 forecasting-competition lessons; R114 team science; R115 player-hero/lane units.

## 2026-12-06 — Round 111: margins and map length
- Bo3 sweeps 58.7% vs 54.2% predicted; beta-mixed map chance (kappa 10) better for exact scores (-0.0041, n.s.). Map length unpredictable pre-draft (R2 0.01); pace no win info.
- Next: R112 game theory of drafting.

## 2026-12-06 — Round 110: error anatomy
- No newer data snapshot than r142 (M8 still empty). Upsets = 58% of log loss; only Bo1 tiebreakers pass BH (coin flips). SG favourites -4.6, hot underdogs +8 (n.s.). Biggest misses share no tag.
- Next: R111 margins (2-0 vs 2-1) and map length.

## 2026-12-06 — Round 109: team1 listing bias
- Team1 +2.8 pts over prediction (Bo3 regular season, all leagues); pooled earlier-years intercept -0.0013 (CI incl 0), acc +0.4 pt. Weak candidate, recheck S19; internationals small.
- Frenx (22:41Z): don't slow down when ideas thin; do deep research, reframe questions, think outside the box.
- Deep queue: R110 M8 readiness; R111 error anatomy (where the model is most wrong and why); R112 predict margins (2-0 vs 2-1, map length); R113 game theory of drafting (pick-order value, last-pick counters); R114 forecasting-competition lessons (M4/M5, Kaggle) applied; R115 team science (roster cohesion, shared history minutes); R116 player-hero unit / lane matchups as ratings.

## 2026-12-06 — Round 108: aging/decline (Frenx follow-up)
- Final two tournaments before leaving -4.8 pts vs earlier (active control -2.2): ~-2.6 extra decline, only visible afterwards. Veteran-share pre-match term hurts (+0.0062). Not adopted.
- Next: R109 team1 listing bias; R110 M8 readiness.

## 2026-12-06 — Round 107: broadcast heart rate (parked)
- No free published per-player BPM data (overlays only in streams/VODs). Literature: pre-match HRV doesn't separate winners; HR follows outcome/game state.
- Next: R108 team1 listing bias; R109 M8 readiness.

## 2026-12-06 — Round 106: veterans without titles (Frenx)
- Title-less veterans n.s. (coef negative); past-champion share -0.0021 LL (CI just excl 0) weak candidate; Chaknu S13 Omega 21% vs 35% expected.
- Next: R107 heart-rate data source search; R108 team1 listing bias; R109 M8 readiness.

## 2026-12-06 — Round 105: methods audit
- Only draft terms survive Holm/BH across ~150-300 tests; stomp/shrink/extra stats provisional until M8.
- Live map ECE 0.007, series after G1 0.018, pre-match 0.034 (team1 listing shift +2.8 pts). DM: draft t -4.8, stomp t -3.0.
- Frenx ideas queued (22:31Z): R106 veteran/career-stage effect (old players without titles, e.g. Chaknu, Edward, Phew); R107 broadcast heart-rate data source search (park if VOD-only).
- Queue after: R108 team1 listing bias re-check by tournament organiser/format; R109 M8 readiness check.

## 2026-12-06 — Round 104: draft entropy (null)
- Pick entropy pre-series +0.0006 n.s.; draft surprise (own/field) live +0.0010/+0.0002 n.s. Off-script drafts carry no edge.
- Frenx asked about the CS:GO pressure study: answered from round 98 (null; fav facing elimination 53.9% vs 59.5% expected, no gain once score known).
- Next (round 105): methods audit vs pro analytics practice.

## 2026-12-06 — Round 103: hierarchical Bayes season starts (null)
- Partial pooling (kappa 2 from 2019-21) + continuity predictor: first-5 series 2022-26 -0.0002 n.s.; rolling ensemble +0.0001. Continuity again useless; using 1-2 carried players a slight hint only.
- Next (round 104): draft entropy (information theory); 105 methods audit.

## 2026-12-06 — Round 102: stomp term robust -> optional live input (ADOPTED)
- With draft features: -0.0020 map LL (CI excl 0), adds on top of draft; internationals -0.0029 same sign (n.s.); series after G1 -0.0013 (borderline).
- Score-diff coefficient 0.147 -> 0.055 once dm is in: the map-winner bounce is mostly fast wins.
- picks/live_model.py: optional --prev-minutes/--last (coefs_*_prev_map); copied to frenx_vs_model. Re-check at M8.
- Next (round 103): hierarchical Bayes for season starts; 104 draft entropy; 105 methods audit.

## 2026-12-06 — Round 101: stomp losses (POSITIVE candidate) + Frenx's MDL case
- Previous-map stomp loser wins next map 33.6% vs 50.2% expected; term -0.0013 LL (CI excl 0), continuous -0.0017. Live-only.
- Frenx's case found: Lazy Esports (MDL S4 champ) players Der/Shizou -> AP.Bren MPL PH S15, 3-11.
- Next (round 102): stomp term with draft features in live map model + internationals + series-level live gain; if robust, add to live_model.json as candidate.

## 2026-12-06 — Round 100: MDL/promoted newcomers (Frenx)
- Unrated MPL newcomers won 38.1% vs 42.7% expected (2022-26); discount negative in every fold but -0.0003 LL n.s. Candidate (re-check with S19 newcomers).
- MDL below-.500 teams rebound ~+20 pts regardless (mean reversion); coach/mid changes too few to separate. Fuego S7 40% -> S8 75% (2nd) confirmed.
- Next (round 101): tilt after a stomp loss (map duration as margin), then hierarchical Bayes (102), draft entropy (103), methods audit (104).

## 2026-12-06 — Round 99: Whole-History Rating
- WHR worse than Elo (+0.0048 LL) and in ensemble (+0.0023). Null; within-season strength is ~flat.
- Next (round 100, Frenx): MDL/lower-tier -> MPL discount; promoted teams crushed. Frenx's case: the AP Bren-linked MDL PH champion (beat Lazy Esports in the MDL final) came up to MPL PH and finished ~9th. Also lower-tier jump after mid-laner + coach change (Fuego/Fire).

## 2026-12-06 — Round 98: pressure / choking at deciders
- Decider, match-point and late-season terms all null (|dLL| <= 0.0003). Favourites in deciders 59.2 vs 60.8 given (slight, n.s.).
- Next (round 99): Whole-History Rating (Coulom 2008), weekly past-only refit, vs Elo/ensemble in rolling setup.

## 2026-12-06 — Round 97: sister organisations (Frenx) + polymath idea queue
- Sister-org effect null (domestic +1.9 pt descriptive, no model gain; intl -2.8 pt).
- Frenx 22:02Z: go polymath (advanced math, psychology, how sports-analytics projects are run). Idea queue from literature:
  R98 pressure/choking at decider maps (CS:GO overtime study, Vasiliev et al. JEBO 2024: -2% rating, -7% accuracy under overtime pressure; favourite edge in deciders?)
  R99 Whole-History Rating (Coulom 2008) refit past-only each week vs Elo/Kalman
  R100 tilt after a stomp loss vs close loss (next-map performance, map duration as margin proxy); LoL momentum paper (arXiv 2001.11274) found only +0.1 pt
  R101 hierarchical Bayesian (team within league, partial pooling of season-start) via Laplace/EM
  R102 information theory: draft predictability (entropy of a team's picks) as a pressure/adaptability marker
  R103 how pro sports-analytics teams evaluate: proper scoring rules, CLV vs market (no free odds), backtest hygiene audit

## 2026-12-06 — Round 96: title-sim backtest with the name link
- sd log score flat 100-250 (150: 1.86); keep sd 150. MSC 2024/2026 upsets drive the noise.
- Pace: pre-match and international levers are again exhausted; switch to 6-hourly backup pace until new data (M8 rosters/results from Dec 17, ranked snapshots, S19).

## 2026-12-06 — Round 95: empty roster cards in domestic data
- 16 team-seasons (mostly MY/SG); name link ensemble -0.0002 n.s. Small because domestic seasons regress hard. Option kept.
- Next (round 96): pace check. Pre-match levers exhausted again; remaining: M8 prospective (Dec 17), S19 starts, ranked snapshots accumulating (patch-start test needs 2+ patches).

## 2026-12-06 — Round 94: name link in M8 scoreboard; intl candidates rechecked
- m8_score with NL: M7 dry run pre 72.1% (was 68.9%). Candidates sd75/KE unchanged in verdict (n.s.); group slope 0.64 vs KO 0.93 stands.
- Next (round 95): scan domestic data for the same empty-roster/name-mismatch bug (team keys starting unrated mid-history), then idea queue.

## 2026-12-06 — Round 93: unrated MPL teams at internationals (data fix)
- 11 intl team keys with empty roster cards were rated 0 (e.g. MSC24 Bren, M7 SRG.OG and ONIC ID). Name link fixes them: 2022-26 intl 66.0 -> 68.0%, LL -0.0042 (n.s. but correct by construction).
- Use NL (intl_name_link.py) in intl research engines and m8_score from now on.
- Next (round 94): add NL to picks/m8_score.py frozen engine; recheck rounds 59/84/85 international candidates with NL on.

## 2026-12-06 — Rounds 91-92: unrated debutants; Frenx's MSC-vs-M hypothesis
- R91 debut_prior.py: recent unrated teams calibrated at 0; no change.
- R92 msc_vs_m.py: PH MSC dip = MSC 2026 only; MSC champions match expectation at next M; full MSC weight best for M. Score PH-vs-other at M8 separately.
- Next (round 93): PH vs other-region calibration by year at internationals with home detection fixed (unknown homes for PH teams).

## 2026-12-06 — Round 91: prior for unrated international teams
- Pre-2024 debutants under-performed (21% vs 28% expected) but 2024-26 are calibrated at 0 (43.0% vs 43.2%). c=-50 n.s. No change.
- Next (round 92): idea queue check. Candidates: Bo1 coin-flip calibration at M8 Swiss (Bo1 slope), and whether map 1 side choice (team1 blue 61%) matters at internationals.

## 2026-12-06 — Round 90: M8 rosters from transfers
- Transfer rosters recall only ~1/3 of real players; worse than team-name fallback. Real rosters: 69.3% vs 64.1% fallback (153 intl series).
- Priority: rerun m8_model/m8_sim as soon as M8 player slots fill (data thread ping). DreamMax alt rating 127.
- Next (round 91): how fast do M8-style unknown teams (no rating) settle; prior for unrated wildcard teams by region (e.g. LATAM/CIS/TR past results in core layer).

## 2026-12-06 — Round 89: transfer fill in both ensemble halves
- Ensemble -0.0010 LL (CI incl 0), +0.06 pt; EB-only -0.0003. Not adopted; re-check after S19 season start.
- Also: round-by-round doc for Frenx (private doc) (add a row per round).
- Next (round 90): fill blank M8 rosters from dated transfers (players whose latest move is to each M8 team), re-rate M8 teams by player carry vs team-name fallback.

## 2026-12-06 — Round 88: transfer fill in the official rolling setup
- Elo -0.0019, ensemble -0.0009 LL (both CIs include 0), acc +0.1-0.3 pt; 2022 slightly worse. Matches audited, look correct.
- Not adopted. Next (round 89): same fill in EB-Kalman's season-start prior (season_start.rows_with_end), then rerun.

## 2026-12-06 — Round 87: transfers fill missing season-start priors (CANDIDATE)
- 48 team keys (24 in 2022-26) get a prior from dated transfers where roster cards had <3 rated players.
- Their first 5 series: -0.038 LL, 66.9 -> 71.0%; all 2022-26 domestic (pooled engine): -0.0025 LL, +0.3 pt.
- Next (round 88): same fill in the per-league SET engines + EB-Kalman ensemble, rolling 2019-26, tournament bootstrap.

## 2026-12-06 — Round 86: M8 scoreboard with stage split and in-event variants
- m8_score.py: p_roll, p_ke columns + group/knockout split. M7 dry run: roll/ke better LL (0.590/0.601 vs 0.614), worse acc (61-62% vs 69%).
- Next (round 87): S19 season-start prior from dated transfers (roster-weighted prior vs carry).

## 2026-12-06 — Round 85: in-event K + series noise combined
- KE 32/16 + sd75: -0.0078 LL on 2022-26 intl, CI incl 0. Nothing adopted; m8_model keeps --sd option only.
- 2022-26 calibration slope: group/Swiss 0.62, knockout 0.98. Practical: discount group-stage favourites at M8.
- Next (round 86): Swiss-stage M8 scoring plan (separate group vs KO in m8_score.py), then back to domestic ideas: S19 season-start prior from transfers.

## 2026-12-06 — Round 84: slower Elo inside an international event
- k_first/k_in split: tuned 48/8 gives -0.0017 LL on 2022-26 (CI wide); all k_in<32 cells beat default on test (32/16 -0.0040, 67.0%).
- Consistent direction with round 83 (in-event over-reaction). Candidate for M8 alongside sd75 and k16. No change.
- Next (round 85): combine k_in split with sd75 series noise and check calibration slope of intl group stage (round 64 found 0.85).

## 2026-12-06 — Round 83: in-tournament record at internationals
- Whole-tournament record/residual before each intl series: negative coefficient (over-performers regress) in both 2019-21 and 2022-26, -0.0024 LL n.s.
- Reads as intl Elo over-reacting within an event (k=32); same story as k16 alt and overconfidence. Re-check on M8. No change.
- Next (round 84): within-tournament k (separate k for updates inside the same event vs between events), tuned pre-2022.

## 2026-12-06 — Round 82: draft model at international Bo1 (M8 wildcard prep)
- Live map model applied unchanged to 2023-26 internationals. Bo1 (n 95): draft LL +0.0043 n.s., acc 61.1 -> 57.9%; confident picks only 60-63%.
- All intl maps: -0.0058 n.s. (consistent with round 51's -0.0077). Game 1 of Bo3+: -0.0088 n.s.
- Rule for M8 wildcard Bo1: near coin flips, draft as tiebreak only. No model change.
- Next (round 83): ranked vs pro hero meta with daily snapshots (needs more days), or Swiss-stage record effects (2-0 vs 0-2 teams).

## 2026-12-06 — Round 81: hero name aliases + M8 draft cheat sheet
- ~60 short-name aliases found; merging them is neutral for the model. Cheat sheet delivered for M8.
- Next (round 82): ranked vs pro hero meta, now with 2 daily snapshots: does mlbb.io ranked win rate predict next-month
  pro hero form? Too few snapshots for a test yet; instead set up the panel script and re-check weekly.

## 2026-12-06 — Round 80: learned hero matchup model (null) — back-to-back resumed (Frenx: "continue working")
- Factorisation model on 41k maps adds nothing over shrunk form/counter win rates.
- Next (round 81): M8 draft cheat sheet from the adopted model as of the latest data: top heroes by form (with game
  counts), strongest counters to the 20 most-picked heroes, international-only vs all, for Frenx's M8 picks.

## 2026-12-06 — Round 79: real M8 split in the simulator
- Wildcard Dec 17-20 (Bangkok), Swiss Jan 3-10, knockout Jan 14-19, final Jan 23. Sim rerun with real split.
- Waiting on: M8 player names (Mac updater), the 4 unconfirmed slots, results from Dec 17.

## 2026-12-06 — Round 78: unrated M8 teams from lower-tier results (null) — back-to-back paused
- Lower-tier Elo does not map onto the international scale (negative slope); worse for unrated teams. No change.
- Per round 77's pace call: no concrete M8 work left until data lands. Back-to-back chaining stops here; the 6-hourly
  task ((scheduled task)) continues with snapshots and checks for M8 names, wildcard split and results.

## 2026-12-06 — Round 77: audit + pace decision
- All headline numbers reproduce; notes/SCOREBOARD.md written. Live map LL -0.0078 vs baseline, series +0.7 pt.
- Honest pace call: rounds 59-76 on results-only data were nearly all null; pre-match is saturated. Keep chaining only
  while concrete, M8-relevant work remains; otherwise fall back to the 6-hourly task until new data lands (M8 names,
  M8 results from Dec 17, newer Mac snapshots, weeks of ranked snapshots).
- Bolder/useful queue: (78) rate the M8 teams that have no rating history (six at 0) from third-layer results of their
  regions' events, backtested on past M/MSC debutants; (79) M8 wildcard/main split once listed; (80) third layer at
  internationals for minor-region teams; later: ranked-vs-pro meta once 3-4 weeks of snapshots exist.

## 2026-12-06 — Round 76: outside results between MPL teams (null, too little overlap)
- Next (round 77): reproducibility audit on the r142 tree: rerun rolling_eval.py and the live model test end to end,
  confirm the scoreboard (pre-match 65.5%, live 71.7% + shrink 40/10) and record exact numbers for the final report.

## 2026-12-06 — Round 75: rolling side bias (null)
- Monthly blue rate moves within noise; fixed side term stays.
- Next (round 76): third layer for pre-match strength: results between MPL teams outside MPL (cups, S/A/B tier) by
  name match, added to the own-league Elo with weight w (k multiplier), tuned before each test year, test 2023-26.

## 2026-12-06 — Round 74: promotion prior (null)
- Lower-tier Elo for newly promoted MPL teams: worse out of sample (127 matched test series).
- Next (round 75): rolling side bias. Does the recent (last 30/60 days, all layers) blue-side win rate predict the
  side advantage on the next map better than a fixed side term? Live map model, tuned pre-2023, tested 2023-26.

## 2026-12-06 — Round 73: third layer in draft stats (small) + shrinkage ADOPTED
- Third layer adds ~nothing on top of core+extra; shrink 40/10 adopted in live tools (-0.0011, CI excl 0).
- Next (round 74): use the third layer elsewhere: team strength of tier-B/C teams that later reach MPL (promotion
  prior: new MPL teams' first series predicted from their lower-tier record once team keys can be matched by name).

## 2026-12-06 — Round 72: cold-start shrinkage (candidate, positive)
- Hero 40 / pair 10 pseudo-games beat adopted 5/3 by -0.0011 LL (CI excl 0). Work tree moved to
  /home/user/work/r142 (data thread's r142 adds liquipedia_more: 20,682 drafted maps, tiers S-D).
- Next (round 73): third layer in draft stats (by tier filters S/A/B, +C, all) x shrinkage, tuned 2021-22, test 2023-26.

## 2026-12-06 — Round 71: M8 scoreboard script
- picks/m8_score.py ready; M7 dry run works (pre 68.9%, sd75 LL better 0.6048 vs 0.6140).
- Next (round 72): cold-start heroes in the draft model: shrink a hero's form toward 50% with prior strength n0
  (and toward its role mean), tuned pre-2023, tested 2023-26 on the live draft model.

## 2026-12-06 — Round 70: summary doc update (rounds 41-69)
- Comfort-ban idea = round 30 targeted bans (null); skipped.
- Next (round 71): idea queue is thin for results-only data. Plan: (a) refresh M8 inputs when the data thread pings;
  (b) prepare an M8 scoring script that, per day, records model vs actual for pre-match, sd75 variant, openers flag,
  and draft-adjusted live p, so the prospective test runs itself from Dec 17.

## 2026-12-06 — Round 69: fatigue (null)
- More maps yesterday or a full-distance last series: no penalty out of sample.
- Next (round 70): rebuild the scoreboard section in the summary doc (rounds 41-69), then try an idea queue refresh:
  hero-pool depth vs bans received (teams banned out of comfort heroes) as a draft-time live feature.

## 2026-12-06 — Round 68: cross-league imports at season start (weak hint, n.s.)
- 4.8% of early-season series involve imports; offset-weighted -0.0021 (CI incl 0). No change.
- Next (round 69): fatigue from long previous series: maps played by each team in the last 24/48 h (and whether the
  previous series went the distance), domestic + intl, offset-logistic tuned pre-2023, test 2023-26.

## 2026-12-06 — Round 67: late-season form at carry-over (null)
- Late form overweighted hurts; underweighted a wash. Whole-season rating is the right carry value.
- Next (round 68): new data angle. Ranked snapshots are only 2 days old; instead check the data thread for a third
  draft layer / newer results; if none, test "roster continuity x player age/experience" interactions at season
  start using transfers.csv (players arriving from a stronger league vs weaker league).

## 2026-12-06 — Round 66: stakes in intl group games (unmeasurable) / openers (unstable)
- 2022-26 event openers: favourites 69.5% given, 59.3% won; pre-2022 the reverse. Hypothesis for M8 only.
- Next (round 67): change of angle. The intl thread is exhausted for now; go back to domestic pre-match: test
  whether MPL S18 final standings + playoff results predict S19 openers better than carried Elo (S19 not played yet:
  backtest on S12-S18 transitions with the 4 leagues), i.e. "end-of-season form" vs whole-season rating at carry-over.

## 2026-12-06 — Round 65: stage-specific scale and debutants (null)
- Group-stage miss is veteran-vs-veteran, not debutants. Stage-specific scale overfits.
- Next (round 66): low-stakes group games: is the favourite already qualified/eliminated (or the last group round) when
  it underperforms? Approximate stakes from group standings before each series.

## 2026-12-06 — Round 64: where intl overconfidence sits
- Map-level already (slope 0.85 in 2022-26); group/Swiss and Bo1 favourites disappoint, knockouts/Bo5 calibrated.
- Next (round 65): stage-specific shrink (group/Swiss only) tuned pre-2022; and whether teams' first international
  event (no intl history) drives the group-stage miss.

## 2026-12-06 — Round 63: offset by seed (null)
- Lower seeds of strong leagues are not over-credited (54.8% given, 57.2% won). Offsets stay league-wide.
- Next (round 64): where does the international overconfidence sit? Calibration by Bo (1/3/5/7), stage (group vs
  knockout) and favourite size, 2022-26; check whether the Bo formula is too steep at internationals.

## 2026-12-06 — Round 62: regions converging? (no)
- Offset decay/caps hurt 2022-26; calibration by year noisy, no trend. Keep full-memory offsets.
- Next (round 63): does a league offset fit all of its teams? Offset scaled by the team's domestic standing (top seed
  vs lower seeds at internationals), tuned pre-2022, tested 2022-26.

## 2026-12-06 — Round 61: overconfidence vs cross-region evidence (null, reversed)
- Thin-evidence matchups calibrated; rich-evidence ones overconfident (~69% vs 63%). Not missing evidence.
- Next (round 62): are regions converging? Year-by-year intl calibration; offsets decayed toward 0 between events
  (and/or cap on k_off history), tuned pre-2022, test 2022-26.

## 2026-12-06 — Round 60: season-start uncertainty domestically (null, worse)
- Domestic odds are not too sharp (LL +0.0010; PH/MY significantly worse). Overconfidence is an international thing:
  cross-region strength is the uncertain part. m8_matrix.csv now carries sd75 columns for M8.
- Next (round 61): international-only uncertainty source: is overconfidence larger for regions with few past
  cross-region series (offset uncertainty)? Test sd tied to region offset sample size.

## 2026-12-06 — Round 59: rating uncertainty in single international series
- sd 75 (chosen pre-2022): test LL -0.0046 (CI -0.013..+0.004), favourites 69% predicted vs 65% won. Candidate only;
  re-check on M8 (log sd 0 and sd 75 probabilities side by side).
- Next (round 60): M8 pick sheet with both probabilities; then domestic check of the same idea at season starts
  (where rating error is largest) with sd decaying over the first weeks.

## 2026-12-06 — Round 58: does the tournament simulation give honest title chances?
- Backtest on M4-M7, MSC 2023-26: raw sim overconfident (favourite avg 63%, won 2/8). Rating noise sd 150 per
  tournament fixes most of it (log 1.70 vs raw ~2.0, uniform 2.24). m8_sim default now --sd 150: Spirit 21%.
- Next (round 59): does the same rating uncertainty make single-series international odds too sharp? Integrate
  series p over rating noise (sd chosen on pre-2022) and test LL on 2022-26 internationals.

## 2026-12-06 — Audit after G1 + Round 57: M8 simulation
- After G1: model 79.2% vs pick-G1-winner 79.1% (2,577 series); only Bo5/Bo7 gain. No free odds archive.
- M8 sim (provisional): Spirit 43%, Aurora PH 22%, Aurora 21%, Falcons PH 9%.
- Next (round 58): check calibration of the international model for favourites at M-series specifically (is 43%
  for one team plausible? past M/MSC pre-event favourites' title rates vs simulated), possibly shrink ratings for sim.

## 2026-12-06 — Round 56: ranked vs pro meta (descriptive)
- Loose overlap (presence vs ranked ban 0.36; win rates 0.19). Keep collecting; test at patch starts later.
- Next (round 57): M8 tournament simulation.

## 2026-12-06 — Round 55: memory lengths (flat)
- Next (round 56): first look at ranked snapshot vs pro hero form today (alignment of ranked and pro meta);
  round 57: M8 tournament simulation (title / top-4 chances per team) from the frozen international model.

## 2026-12-06 — Round 54: draft data recovery
- Only 3 maps recoverable; asked data thread for more Liquipedia tournaments with drafts (third layer).
- Next (round 55): time decay check on the adopted live tool — does weighting recent patches more (shorter counter
  half-life now that there is more data) help with core+extra? (pair half-life 180/365/730 chosen on 2021-22).

## 2026-12-06 — Round 53: live tools upgraded
- draft_helper / live_model now use core+extra hero stats (refit). Scoreboard: pre-match 65.5%; live with draft
  ~71.7% + extra-data gain (≈ −0.0012 LL); confident picks 70%+ → 76.8% (domestic), 65%+ → 76.6% (intl).
- Next (round 54): even more draft data: the idmpl official per-map data and Liquipedia maps without dates (if any)
  — check how many drafts are dropped by load_maps filters (no date, <5 picks) and whether recovering them helps.

## 2026-12-06 — Round 52: draft at internationals; candidate adopted for live tools
- Draft −0.0077 at MSC/M. Extra-data candidate third consistent test (pooled z≈−2.4) -> adopt in live tools.
- Next (round 53): rebuild picks/draft_helper.py + draft_model.json and live_model.json with core+extra hero stats
  from the r78 snapshot; refresh copies in /mnt/project-files/frenx_vs_model/.

## 2026-12-06 — Round 51: selective picking at internationals
- 65%+ → 76.6% on 53% of intl series; no-hindsight rule 73.0% on 77%. M8 confident-pick threshold: 65%.
- Next (round 52): draft signal at internationals (live map model with intl pre-series p; core vs core+extra).

## 2026-12-06 — Round 50: selective picking
- Pick only at 70%+: 76.8% on 37.6% of series (pre-match, no hindsight); 80.3% on 35% after the G1 draft.
- Ranked hero snapshots (mlbb.io) started daily in /mnt/project-files/ranked_snapshots/ (Frenx approved).
- Next (round 51): the same selective curve for internationals (M-series/MSC with the frozen international model),
  since M8 is next; confident-pick threshold for M8.

## 2026-12-06 — Round 49: value of the game-1 draft
- After the G1 draft: 66.3% → 66.7%, LL −0.0044 (sig.). Confident (65%+) half of series right 76.3%.
- Next (round 50): selective picking curve (coverage vs accuracy) pre-match and after G1 draft, rolling; what
  threshold gives 75% accuracy and on how many series (for the Frenx-vs-model log and the 75% goal).

## 2026-12-06 — Round 48: draft signal out of region
- Holds in Cambodia/MENA/LATAM/Brazil with frozen coefs (−0.0044). Extra-data candidate −0.0012 (n.s.), pooled z≈−2.1.
- Crisis events (other thread): null, closed.
- Next (round 49): draft-informed series model: use the draft features of map 1 (known before map 1) to update the
  series chance, and quantify value of the draft at series start for Frenx's pick log (pick after the G1 draft).

## 2026-12-06 — Round 47: refinements of extra draft data
- Weighting, role-pair shrinkage, slot form: none helps. Candidate stays as round 46.
- Next (round 48): validate the draft signal and the round-46 candidate out of region (MPL Cambodia, MENA, Brazil,
  LATAM, Myanmar maps with own-league Elo pre-series p) for more test maps and a tighter CI.

## 2026-12-06 — Round 46: extra events feed the draft statistics (candidate)
- −0.0013 (CI −0.0026..+0.0001), consistent across years. Candidate, not adopted; re-check on M8.
- Next (round 47): push the same direction: more/older draft data and better use of it (e.g. weighting extra-layer maps
  lower, hero form by role, counters with hierarchical shrinkage toward hero-class pairs).

## 2026-12-06 — Rounds 44-45
- Preseason expert rankings (4 found) ~ model start ratings, no extra knowledge. Draft interactions in live model worse.
- Next (round 46): feed the extra event layer (MDL, Snapdragon, MCT, SEA Games... 6,977 maps) into hero form/counter
  statistics for the draft features (more draft data for the only positive signal).

## 2026-12-06 — Rounds 42-43 (Frenx: burn tokens, bolder ideas)
- Kitchen-sink boosting/logistic on all features: worse (+0.017 / +0.010). Duration-weighted Elo: null.
- Next (round 44): expert preseason power rankings (published articles, dated before season start) as a
  season-start prior for MPL PH, held out by season; aimed at the first-5-series gap.

## 2026-12-06 — Statements corpus result (other thread)
- Null: statements echo past results (README 87). Closed. Remaining new-data triggers: M8 names/results, S19 rosters,
  ranked snapshots (if approved).

## 2026-12-06 — Round 41: summary update, new-source search, pace
- Summary doc updated with rounds 19-40: (private doc)
- New source idea: daily ranked hero-stat snapshots (mlbb.io; blocked by allowlist, approval asked via coordinator;
  MLBBHub terms forbid scraping). No history -> value only after ~3 months.
- Pace: no testable idea left on current data; next rounds start when new data lands (statements table, M8 player
  names / results from Dec 17, S19 rosters, ranked snapshots) with the 6-hourly task as backup.

## 2026-12-06 — Round 40: map modes
- No mode where favourites clearly differ; team x mode specialists worse out of sample (+0.0022). Revisit 2027.
- Next (round 41): queue is thin -> write a compact scoreboard/summary of rounds 26-40 into the summary doc and
  then explore data that is not results: hero patch notes (buff/nerf, round 14 null), MPL standings incentives
  (done) ... consider pausing back-to-back pace until new data (M8 from Dec 17, statements table).

## 2026-12-06 — Round 39: style clashes
- Null (pace, fast-win share, interaction all ~0). Data thread: M8 page itself still has blank player slots.
- Next (round 40): map-mode specialists (maps.csv 'mapmode', e.g. Expanding Rivers): team x map-mode effects in
  the live map model.

## 2026-12-06 — Round 38: M8 refresh attempt
- M8 roster rows have no player names yet -> M8 model unchanged; asked data thread to check.
- Next (round 39): style clashes (team style x opponent style) from game durations and role-ordered picks.

## 2026-12-06 — Round 37: dated transfers (new data, r78 snapshot)
- 622 mid-season moves matched; no dip or bounce after player or coach moves beyond ratings; offsets null/worse.
- Next (round 38): refresh M8 model with the filled M8 rosters (r78) and rerun m8_model.py / pick-tool copies.

## 2026-12-05 — Round 36: bounce-back / closing traits
- Null (0.0000 both). Rounds 26-36 all null; scoreboard unchanged (pre 65.5%, live 71.7%).
- Next (round 37): style clashes: team style (game length, hero-role mix) x opponent style interaction.

## 2026-12-05 — Round 35: per-team volatility
- Null (+0.0005). Rating-dynamics variants are exhausted (fast start, volatility, shrink, two-season, retention).
- Next (round 36): live-model angle: is bounce-back after a lost map a team trait (past bounce-back rate predicts
  next one beyond rating, score, draft)?

## 2026-12-05 — Round 34: travel / time zones
- Null (weight 0 in-sample, LOEO worse). Context effects at internationals (host crowd, travel) both absent.
- Next (round 35): Glicko-2-style per-team volatility (teams in flux get bigger rating steps) in the rolling test.

## 2026-12-05 — Round 33: map MVPs
- Null (MVP rate −0.0003, star dependence worse). Statements corpus is being built by another thread
  (/mnt/project-files/statements_corpus/); it will send a dated feature table to run through the rolling test.
- Next (round 34): travel / time-zone shift at international events (teams far from home), residual vs the
  international model.

## 2026-12-05 — Round 32: hero-pool meta fit
- Null/worse (+0.0010). Pre-draft meta fit is not a pre-match signal.
- Next (round 33): series MVP field (Liquipedia) as a player-quality prior for reshuffled rosters, if coverage allows.

## 2026-12-05 — Round 31: "teams get figured out" (coach Ynot)
- No: first-half residual vs second-half r −0.01; top-quarter over-performers −2.4 pts later (n.s., bottom −1.9 too).
- Next (round 32): roster hero-pool fit to the current meta (players' past heroes vs in-form heroes) as pre-match prior.

## 2026-12-05 — Round 30: coach interviews (Frenx: understanding only, not model inputs)
- Read: Duckeyyy (bans on the opponent star's comfort heroes), Yeb (game-to-game draft adjustment, MSC 2023 final),
  Arcadia (roster unity, sub practice), Ynot (opponents adapt to a dominant team). Sources: tiebreakertimes.com.ph,
  spin.ph, esports.inquirer.net, gosugamers.net (free articles). YouTube videos cannot be watched from here.
- Tests: targeted bans = round 12 (null); "loser out-drafts next map" null; map-to-map draft adjustment not
  systematic. Still open from interviews: "teams get figured out" (late-season decay of dominant teams' edge) ->
  round 31 idea: does a team's edge over its rating shrink across a season as opponents adapt?

## 2026-12-05 — Round 29: roster experience
- Experience/rookie count adds nothing out of sample. Asked data thread for dated Liquipedia transfer pages.
- Next (round 30): opponent-quality-weighted form? (done as form, null) -> instead: hero-meta fit of a roster's
  past heroes vs current meta as a pre-match prior (draft signal is the only positive so far).

## 2026-12-05 — Rounds 27–28: two-season memory, early shrink (Frenx: run back to back, no 6 h wait)
- Two-season player memory: ensemble −0.0003 overall, −0.0011 first-5 (n.s.); candidate to re-check on S19.
- Shrinking early predictions: worse (+0.0021, CI excludes 0). Early calibration slope 0.915 ≈ later 0.895.
- Next (round 29): roster experience/age from cached player pages as a season-start prior; ask data thread for
  dated Liquipedia transfer pages.

## 2026-12-05 — Round 26: roster retention, home crowds (Frenx asked to continue now)
- No newer Mac snapshot (latest even ZIP still r22). Two new angles, both null:
  retention-aware season start (rookie value, weaker carry for rebuilt rosters) +0.0001 / ens +0.0002 n.s.;
  host-country teams at internationals −1.7 pts (CI −8.7..+4.2), no home advantage.
- Next ideas: data watch; M8 checks; S19 season-start prior when rosters appear; possibly Frenx's own ratings blended in.

## 2026-12-05 — Round 25: M8 dry run
- M7 replay: model 68.9% (frozen at start), scorer pipeline works end to end. Reference for M8 ~66–70%.
- Pace change: rounds now run from the 6-hourly scheduled task; ideas are thin until new data (Mac snapshot with M8
  rosters, M8 results, Frenx's picks). Candidate ideas queue: re-check intl k16/r0.9/off8 on M8; draft signal on M8
  drafts; season-start prior once MPL S19 rosters appear.

## 2026-12-05 — Round 24: international model
- Variants (domestic carry, offset decay) never selected; rolling grid +1.5 pts n.s. M8 model unchanged; candidate
  k16/r0.9/off8 to re-check on M8 results.
- Next (round 25): data watch (new even ZIP from the Mac-updater thread?) and, if none, an M8 dry run of the pick
  log (score_picks on the hypothetical M7 replay) so scoring works on day one.

## 2026-12-05 — Round 23: departures (undated), hero-pool variety
- Roster 'left' marks are undated: cannot time departures. Hero-pool variety/entropy: no pre-match gain.
- Next (round 24): upgrade the international model used for M8 (Kalman with league offsets, domestic EB carry,
  rolling 2022–26 internationals).

## 2026-12-05 — Round 22: learning speed
- 2/3 of the gap to the hindsight limit is in each team's first 5 series of a season (gap 4–7 pts vs 1.4 after).
- Faster early learning (bigger Elo steps) does not help: the problem is information, not step size.
- Asked the Mac-updater thread for a fresher snapshot (M8 rosters, results after Nov 15).
- Next (round 23): mid-season roster changes from Liquipedia roster 'left' dates (open since round 5).

## 2026-12-05 — Round 21: Bo format, upset patterns
- Bo formula fine; per-format rescale worse OOS. SG regular season overconfident (−7.3 pts); playoff favourites
  slightly underrated in PH/ID. Corrections do not survive out of sample.
- Next (round 22): newer data (ask data-expansion thread for a fresh Mac snapshot: M8 rosters, MDL/other results
  after Nov 15).

## 2026-12-05 — Round 20: stacking
- Learned weights do not beat the equal-weight Elo+EB ensemble (−0.0009 n.s.; per-league weights overfit).
- Next (round 21): series-format calibration (Bo3/Bo5/Bo7) and upset patterns by strength gap.

## 2026-12-05 — Round 19: draft-adjusted ratings
- Removing draft luck from rating updates: −0.0006 log loss vs plain Elo (n.s.), no accuracy gain. Not adopted.
- Scoreboard vs 2026-12-05 baseline: pre-match best still ensemble 65.5% (rolling); live 71.7% with draft (+0.7).
- Next (round 20): stacking all rating models (Elo, Kalman, EB-Kalman, player Elo, TrueSkill-like) with a rolling
  logistic stacker; then new data angles.

## 2026-12-05 — Round 18: summary report; plan extended to 6 months
- Plain-language summary of rounds 1–17: Claude Doc (private doc)
- Frenx: research runs 6 months (to 2027-06-06), no stopping at 75% or a dead end; scoreboard vs baseline
  (pre-match 65.1–65.6% rolling, live 71.0%).
- Next (round 19): draft-adjusted rating updates (credit a map win less when the draft explained it) as a way
  to cut noise in pre-match strength, since draft edge is not a team trait.

## 2026-12-05 — Round 17: packaged live model
- picks/live_model.py + live_model.json. Test 2023–26: series 71.0% → 71.7% with draft; calibration within ~2 pts.
- Next (round 18): plain-language summary of rounds 1–17 for Frenx. Then pause unless a strong idea or new data.

## 2026-12-05 — Round 16: player-hero records (MPL ID)
- Player win rate / games on the hero and first-time heroes add nothing beyond the draft; no first-time penalty.
- Next (round 17): package the live model (pre-series + score + side + draft) with a calibration check.

## 2026-12-05 — Round 15: draft skill as a team trait
- Draft edge is not a stable team trait (r 0.09 within, 0.04–0.07 next tournament); no pre-series gain (0.0000).
- Counter signal only appears from ~2023 (negative weight before). Next (round 16): player-hero proficiency
  from MPL ID official data.

## 2026-12-05 — Round 14: patch meta vs hero form; lanes
- Hero form = patch meta: since-patch win rate is interchangeable with decayed form; buff/nerf flags add nothing.
- Counters are team-wide: lane-only pairs are worse than all 25 pairs.
- Next (round 15): is draft quality a persistent team trait that helps before the series?

## 2026-12-05 — Round 13: draft tuning, synergy, draft helper
- Draft signal is robust to memory length (tuned 180/180 = round-11 90/365 on 2023–26). Synergy adds nothing.
- Built picks/draft_helper.py (form table, counter suggestions, map/series chance for a full draft) for M8 live use.
- Frenx asked for autonomous rounds: continue round after round without waiting; keep this journal current.

## 2026-12-05 — Round 12: draft in the live model, bans, first pick
- Live series chance after each draft: −0.0029 series log loss (CI excludes 0), 71.0% → 71.8% at draft-known states.
- Bans and first pick add nothing beyond the picked heroes.

## 2026-12-05 — Round 11: draft-time model
- Locked draft predicts the map beyond strength: hero form + hero-vs-hero counters −0.0055 log loss (CI −0.0077 to
  −0.0033), +0.7 pts map accuracy, every year and league, strict no-same-day leakage. First positive out-of-sample
  result since round 3. Team comfort picks hurt slightly.
- Next: put draft features into the live series model (after each draft), check calibration; try bans and
  draft order (first pick) when Liquipedia lists them.

## 2026-12-05 — Round 10: live in-series model, M8 pick log
- Live: score + pre-series strength ≈ everything (73.7% on mid-series states). Gold/kill/length margins of the last
  map (MPL ID official), blue/red side of the next map and team1 listing add < 0.001 log loss. Stomps don't carry over.
- Team1 bias is real (+2.4 pts, z 3.1), partly side (team1 blue in 61% of game 1s; blue wins 52%), but too small and
  unstable year to year to help out of sample.
- M8 pick log ready: picks/m8_model.py + m8_teams.csv + m8_matrix.csv (also in /mnt/project-files/frenx_vs_model/).
  M8 rosters on Liquipedia were still empty on the Dec 5 snapshot, so ratings use team-name matches for now.

## 2026-12-05 — Round 9: gold prior, playoffs, safe-seed games, patches
- Gold-margin season-start prior in MPL ID Kalman: −0.0007 log loss on S14–S18, n.s. Round-8 lead closed.
- Playoffs: favourites hold up (slope 1.16); the model is a bit overconfident late in the regular season
  (slope 0.79), but year-to-year variation makes out-of-sample rescaling worse (+0.0023).
- Top-2 favourites in the final regular-season week −5.9 pts (z −1.85), not distinct from the general late-season drift.
- Patches and big patches: no favourite slump.
- Learned: results, lineups, box scores, schedule, staff, meta and patches are exhausted for pre-match gains.
  Remaining independent signal: Frenx's own picks (M8 pick log), and live in-series state.

## 2026-12-05 — Round 8: official MPL ID pages (per-map lineups, gold)
- Polite fetch of id-mpl.com match pages (robots allows; Frenx approved allowlisting). 688 S9–S18 series linked to
  Liquipedia, map winners agree 687/688.
- Lineup changes: no effect (−1.5 pts, z −0.9). Gold-margin Elo: log loss −0.004 n.s., accuracy lower. Player ratings
  from real lineups: no gain. Individual box-score shares: no help.
- Lead: old team's gold margin per minute predicts next-season strength better than its win-based strength
  (CV R² 0.18 vs 0.09, borderline). Next: test as season-start prior in rolling Kalman once PH has gold data
  (needs a permitted PH source), or with more ID seasons.

## 2026-12-05 — Round 7: new data (MDL, off-season events, other MPL regions)
- r22 Mac snapshot: 7,552 dated main-stage series incl. extra layer. Fed into player carry several ways
  (overwrite, blend, rookies-only MDL). No variant improves the 3,492-series rolling test (best +0.0001 log loss).
- Learned: more results from other events do not add information about MPL seasons. Remaining levers are
  non-result information: per-map lineups, Frenx's picks.

## 2026-12-05 — Round 6: meta shifts from drafts
- Data-driven meta-shift detector (JS divergence of hero picks/bans). Favourites keep their edge through meta shifts;
  a Kalman uncertainty bump on shifts makes predictions worse. Asked the data-expansion thread (Mac updater) to add
  MDL leagues, off-season/third-party events and stats pages for the season-start prior.

## 2026-12-05 — Round 5: coaches and staff
- Staff already in the Liquipedia cache (no fetch). Coach history, coach persistence and coach changes show no
  measurable effect on team strength beyond players. Open: mid-season staff changes with dates (team-page history).

## 2026-12-05 — Round 4: preparation time (Frenx's hypothesis)
- Tested: rest days (favourite, underdog), league breaks, recent footage of the favourite, post-international slump.
- Learned: no sign that underdogs catch up after long gaps; if anything favourites do better after 8+ day breaks
  (not significant). Footage effect was a timing artefact. No post-MSC/M slump. Nothing helps out of sample.

## 2026-12-05 — Round 3: rolling-origin test over 3,492 series; features; live model
- Frenx asked not to wait for M8: built a rolling-origin backtest (every year 2019–26, 4 leagues).
- Learned: all rating models land at 65.1–65.6% pooled; only the Elo+EB-Kalman ensemble beats Elo after Holm (log loss),
  +0.2 pt accuracy. The rating family is saturated on results-only data.
- Learned: meta/hero, rest, form, experience features add nothing out of sample (3,500 series, Holm).
- Learned: live after game 1 ≈ 80% everywhere, equal to the game-1-winner rule.
- Next: new information sources only (lineups, preseason events, MDL rookies, Frenx's picks); candidate to lock:
  ensemble(Elo, EB-Kalman).

## 2026-12-05 — Round 2: season-start knowledge and lineup sources
- Learned: players' previous-team strength explains only 16–32% of next-season strength (R² 2023–26). Season start is
  mostly new information; results-only models cannot know it. Frenx's pick log targets exactly this.
- Empirical-Bayes Kalman: PH log loss 0.5809 vs Elo 0.5949 (p 0.035, Holm 0.14); MY/SG small gains, ID slightly worse.
- Lineup sources: Liquipedia has no per-map players; MLBBHub forbids scraping without permission; id-mpl.com allows
  crawling (needs allowlist); ph-mpl.com disallows.
- Next: (a) id-mpl.com import if allowlisted; (b) Liquipedia round 3 on Frenx's Mac: off-season/third-party events and
  MDL development leagues (rookie history) to improve season-start priors; (c) lock EB-Kalman for a prospective test
  at M8 (starts 2026-12-17) alongside Frenx's picks.

Purpose: keep the long research programme on track across sessions. Each entry: question, what was done, what was
learned (the why), and what comes next. Details live in the linked research folder; changes for Codex in WORK_LOG.md.

## 2026-12-05 — Round 1: what kind of randomness, and where the missing accuracy is
Folder: `research/2026-12-05_why_teams_win/` (README has numbers).
- Learned: given true strength, maps in a series are independent (no day-form factor); strength is nearly constant
  within a season; PH empirical ceiling 2023–26 ≈ 74% (per season 58–86%); the gap is mostly at season start.
- Learned: pooled leagues hurt PH because internationals overwrote carried ratings; fix = domestic-only carry (neutral).
- Learned: strength travels with players ~70%/season, alone or together; no measurable individual "lift" from results.
- Not significant: Kalman with player priors (PH −0.006 log loss), unusual-lineup effect (−8 pts, z −1.5).
- Started: Frenx vs model pick log (`picks/`).

### Open questions / next rounds (ranked)
1. Per-map lineups for more seasons (biggest untested info). PH S17–18 only today; check ph-mpl.com match pages
   policy, MLBB official stats, MPL ID/MY official sites, VOD-based community sheets. Free sources only.
2. Season-start priors: hierarchical model of next-season strength from roster continuity + previous strength +
   offseason international results (separately weighted), fitted on 2019–22, tested 2023–26.
3. Playoff/Bo5 phase: hindsight is worse than walk-forward late in seasons; test whether regular-season strength
   misjudges playoff matchups (stakes, preparation, meta shift at playoffs).
4. Patch dates as regime breaks (variance bump on patch day) once patch assignments exist.
5. Collect Frenx's picks for ~250 matches; study disagreements by reason tag.
6. Calibration: series probabilities from independent maps are well-founded (finding 1), so focus on map-level calibration.

## Round 245 (2026-12-07) data check + international key audit
Nothing new in data. intl_key_merge.py: 6 name-containment candidate pairs, zero shared-player pairs; known M7 duplicates
missed. Lesson: within-event key duplicates need a hand-checked alias table (to build when M7 tests are needed). Report only.

## Round 246 (2026-12-07) meta-review 9
0 adopted in R241-R245 (one weak watch item). Queue R247-R254 (grep-checked): R247 MSL Myanmar S4 fresh check of
live/draft tools, R248 intl alias table + M7 Swiss rerun, R249 lit dive 9 concept drift, R250 data/M8 roster check,
R251 live model at Bo5/Bo7 playoff states, R252 per-league reliability refresh with hub S18, R253 summary doc refresh,
R254 meta-review 10.

## Round 247 (2026-12-07) MSL Myanmar/Thailand holdout
mm_holdout.py: draft signal replicates out of region (-0.0059 LL on 721 MSL maps, CI just touches 0; same size as
R48). Accuracy flat. No change. Next R248 intl alias table + M7 Swiss rerun.

## Round 248 (2026-12-07) international alias table
intl_aliases.csv: 6 merges, 2 rejected false alarms (RRQ Akira, Aurora Gaming ID-side roster). M7 Swiss clean (16/8).
Swiss odds log loss 0.48-0.50 vs 0.69; lower noise slightly better here but n 32; sd 150 kept. Next R249 lit dive 9.

## Round 249 (2026-12-07) lit dive 9 concept drift
notes/LITERATURE_DRIFT_2026-12.md. Papers' gains small and already covered. Queued R255: per-team two-regime season
start (carry vs reset mixture updated by early results).

## Round 250 (2026-12-07) data check
Nothing new (no S19, no M8 teams/matches, no new snapshot). Hub has only 40 Bo5/Bo7 series; R251 uses core layer.

## Round 251 (2026-12-07) Bo5/Bo7 live states
bo57_live.py: 694 states, slope 0.98, comeback odds honest (Bo5 0-2 10.9 vs 11.2%). Bo7 level-state hint n 47, ignore.

## Round 252 (2026-12-07) hub reliability refresh
hub_reliability.py: S18 per-league ECE within noise before draft; after-draft slope 1.36 is in-sample (hero stats
include S18). No drift; clean check remains R151 + prospective M8/S19.

## Round 253 (2026-12-07) summary doc refresh
Summary doc: "Update, rounds 230-252" added.

## Round 254 (2026-12-07) meta-review 10
0 adopted R247-R253 (1 replication, 1 data fix). Queue R255-R262: two-regime season start, MSL holdout for stomp/urn,
intl candidates with aliases, data check, season-phase ensemble weights, inter-league hero-pool overlap (check R164/
R187), lit dive 10 forecast reconciliation, meta-review 11.

## Round 255 (2026-12-07) two-regime season start
two_regime.py: null (+0.0003 LL test; training prefers pure carry). Season-start family stays closed.

## Round 256 (2026-12-07) MSL holdout for stomp + Bo3 urn
Stomp term same sign, n.s. (-0.0006 all; -0.0074 on post-stomp states). Bo3 urn beats independent out of region
(1.197 vs 1.211). Sweeps 67.5% vs 57.5% urn. No change.

## Round 257 (2026-12-07) intl candidates with aliases
k_off 8 still -0.0076 n.s., KE -0.003 n.s.; alias fix changes nothing material (7 sides). No change.

## Round 258 (2026-12-07) data check
Nothing new. Phase tertiles available for R259 (~1,150 series each).

## Round 259 (2026-12-07) season-phase ensemble weights
Null (+0.0005 per phase, -0.0005 shared n.s.). Ensemble stays Elo+EB-Kalman equal pool.

## Round 260 (2026-12-07) intl league meta gap
Planned test duplicated R164/R187; league-level JS gap check on 64 series is unstable and worse OOS. Closed.

## Round 261 (2026-12-07) lit dive 10 reconciliation
notes/LITERATURE_RECONCILE_2026-12.md. Queued: TRPS scoring of m8_sim placements.

## Round 262 (2026-12-07) meta-review 11
0 adopted R255-R261. Queue R263-R270: TRPS for m8_sim, data check, accuracy drift by year, lit dive 11 new
entrants, showcase website refresh, data check, M8 pack refresh (or Bo5 exact sheet), meta-review 12.

## Round 263 (2026-12-07) TRPS for m8_sim
Full-placement TRPS: sd75 = sd150 = 0.1485 vs flat 0.180. sd 150 stays. Use sim_trps.py after M8.

## Round 264 (2026-12-07) data check + per-year accuracy
Nothing new. Accuracy by year shows no downward drift (2026 69.2%, best since 2020). R265: trend vs season balance.

## Round 265 (2026-12-07) drift by year
No year trend beyond noise (+0.4 pts/yr, SE 0.3, after balance). Balance explains the swings.

## Round 266 (2026-12-07) lit dive 11 new teams
notes/LITERATURE_NEWTEAMS_2026-12.md. All practices already tested; no player-value data for MLBB. Nothing queued.
