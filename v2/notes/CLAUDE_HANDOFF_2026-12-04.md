# Claude handoff — December 4, 2026

Continue the FrenzPredictionModel MLBB research project from this attached snapshot. Audit its files before changing anything. The local Mac project and Claude's shared project folder have previously contained different versions; a path name or old chat claim is not proof they match.

## Current verified implementation state

- Original frozen S7–18 outcome table: 779 records. Default competitive-history policy excludes the March 13, 2022 S9 ECHO–NXPE no-show administrative award, leaving 778 performance series. Its official 2–0 standings result is preserved; raw map IDs 955/956 are no-play placeholders.
- Exploratory merged feature table: 905 rows. S5/S6 supplementary rows still have documented date/team-identity limits and are not a newly verified independent sample.
- Corrected rating-only reference baseline is already retrained as rating_played_only_v1_2026-12-04. Default scenario inference points to that version. Training overwrite is refused; its runtime, code/input snapshots, training membership and hashes are saved.
- Independent feature reconstruction and refit match saved model predictions exactly in the tested local runtime. 55 targeted checks passed in the latest retrain pass; tests do not certify factual source truth or prospective accuracy.
- Separate corrected rating-baseline historical evaluation: S18 reused diagnostic 50/64, log loss 0.479613512. S12–17 reused development accuracy 66.93%, log loss 0.607454906.
- Separate map-share-Elo plus five-series residual research candidate: fixed corrected-policy S18 reused diagnostic 51/64, log loss 0.465647609. It is NOT the newly saved rating-only default bundle. The difference of one S18 match is not persuasive evidence of improvement. Do not attribute its metrics to the reference bundle or silently replace the model.
- S8: all 64 historical score/date records have contemporary corroboration, including eight playoffs. Two conflicting regular-season summary-table scores are retained/quarantined; event-specific narratives support the stored outcomes. This closes the queue's allowed contemporary-result route, not a fresh full official-results-table extraction.
- Complete-map hero-history policy retains 338 maps / 3,380 participant slots. Two missing heroes and the disputed S17 TNC–TWIS map remain excluded. Candidate caption/hero leads are not admitted observations without source adjudication.
- Priority queue: 420 original tasks, 66 resolved, 354 open: 339 missing-original-map tasks, 12 draft reviews, three participant-map reviews. This is not an exhaustive inventory of every roster/time/patch or event-coverage gap.
- Derived early maps: 233 forced winner rows and 106 unknown-order rows among 339 derived records. They are not observed games, not independent verification and not automatically admitted to training. Watch overlapping S2 observed/derived evidence.
- Admission registry: 18 layers / 6,622 mixed evidence rows, zero newly admitted training labels. One administrative record is exclusion_policy_only. Rows across evidence units cannot be summed as independent fixtures.
- Exact confirmed tournament patch assignment table remains empty. Project NEXT deployment/version records are candidates; a guessed version cannot be used as an exact fixture patch.
- S4 existing 2–1 round vs separately reported 3–2 final, S5 BSB–Omega corroboration and opening-week date concerns remain unresolved.
- Real prospective forecast ledger remains empty. Internal hypothetical scenarios are not real fixture forecasts.
- Original raw/curated data, archived predictions/metrics and prior model bundles are preserved. The latest verified retrain protected 49 pre-existing files by SHA-256.

## Read first

1. v2/AGENTS.md
2. v2/notes/CORRECTED_BASELINE_RETRAINING_2026-12-04.md
3. v2/notes/ADMINISTRATIVE_OUTCOME_CORRECTION_2026-12-04.md
4. v2/notes/S8_RESULT_RESOLUTION_2026-12-04.md
5. v2/notes/DATA_QUALITY_IMPROVEMENTS_2026-12-04.md
6. v2/notes/CODEX_CLAUDE_AUDIT_2026-12-04.md
7. v2/notes/STATUS.md, WORK_LOG.md, RESEARCH_GUIDE.md and RESEARCH_PROTOCOL.md

Some older paragraphs in STATUS.md and RESEARCH_GUIDE.md describe earlier states and conflict with newer appended updates. Verify current manifests and code; consolidate a clear current status while preserving dated historical notes. Do not treat every earlier “unresolved” paragraph as still unresolved.

Important implementation/output paths:
- v2/outcome_semantics.py
- v2/evidence_quality.py
- v2/data_admission.py
- v2/recovery_review.py
- v2/series_forecast.py
- v2/verify_retrained_baseline.py
- v2/merged_training.py and merged_training_round2.py
- v2/data/curated/administrative_series_results.csv
- v2/outputs/quality_controls_2026-12-04/repair_queue.csv
- v2/outputs/baseline_retraining_2026-12-04/verification.json
- v2/outputs/administrative_results_2026-12-04/
- v2/outputs/series_research/models/rating_played_only_v1_2026-12-04/

## Work in this order

1. Validate the snapshot and consolidate current documentation. Do not redo the already completed reference-baseline retrain just to recreate an old milestone. Check model/input/code hashes and runtime compatibility before inference. Updating hashed model dependencies requires a new version; never disable the fingerprint check to make an old bundle run.
2. Audit the 12 remaining draft and three participant-map reviews using original league scorecards, attributable contemporary reports or inspectable broadcast frames. Save exact event/map identity, relevant source location/frame time, retrieval time, claim grade and conflicting versions. Keep missing fields excluded when no adequate evidence exists.
3. Triage the 339 missing-original-map tasks by season, available evidence and likely usefulness. Recover source-backed map order/outcomes where possible, but keep observed and score-derived information distinct. Inspect existing S2 supplements first; don't count the same map twice. Audit entire-event/bracket completeness as well as missing rows within known series.
4. Resolve the named S4/S5 score/round/date issues independently. A supported score does not automatically verify its date or tournament round. Extend the issue register for important gaps outside the 354-row open priority subset.
5. Establish team/franchise/player identity policies, actual map lineups/substitutions and source availability times. Do not assume a renamed team has an unchanged roster. Unknown exact time stays unknown; use date-frozen chronology where appropriate.
6. Confirm fixture-level tournament builds before patch features. Match release notes to tournament adoption and actual hero/item/system changes; separate release time, tournament application and when evidence became available. Keep version guesses in a candidate table. Use official developer/league sources where available.
7. Write a fixed next-experiment protocol, then evaluate evidence-supported features one at a time. Compare the corrected rating reference and fixed map-share-plus-residual candidate on identical chronological fixtures. Version any newly trained candidate separately. Use log loss, Brier score, calibration, accuracy and season-wise uncertainty with a justified dependence-aware resampling unit. S12–17 and S18 are already reused; do not call S18 untouched or tune on it while claiming an independent test. Keep an honest experiment register.
8. Research stronger methods only after the data/target supports them: dynamic/Bayesian ratings, roster effects, patch-aware hero familiarity and draft models. Add ensembles only if their inputs demonstrate complementary chronological validation performance. Neural networks need adequate representative observations and should earn their place by comparison. Game-theory helpers need defensible payoffs and observed legal drafts. Do not infer human psychology, tilt or confidence from unexplained wins/losses; use attributable observable events/measurements and distinguish association from causation.
9. For confirmed future fixtures, verify event/team/time/source details, freeze the selected model, and log probabilities before the match. Do not backfill them as prospective. Later append verified outcomes and assess calibration/log loss over a meaningful sample. If no suitable confirmed fixture is available, report that and retain hypothetical scenarios as hypothetical.
10. Maintain readable learning notes and an evidence-aware report/interface showing model version, historical cutoff, available inputs, missing factors and uncertainty. Separate factual evidence, modeling assumptions, retrospective diagnostics and prospective results.

## Working rules

Preserve raw data, old experiments and model bundles. Never invent a result, map order, patch, lineup, date, mental-state measurement or source verification. Preserve differing evidence grades. Avoid joining on the target score to hide conflicts. If code changes chronology/history/inference, run the relevant behavioral tests. Save exact source-backed corrections separately and require the admission rules before merging. A source URL or checksum alone is not proof of a claim.

For each meaningful change update WORK_LOG.md with date, question, code/data changes, split, result and limitations; explain methods in RESEARCH_GUIDE.md with strengths, weaknesses, data needs, source links and implemented/planned status.

Proceed with concrete work, starting with snapshot validation/documentation and the disputed draft/participant records. Do not stop at a plan or ask me to repeat existing context. Report precisely what was resolved, what is still unsupported, what was tested and the next blocker. Explain any missing-source limitation without promoting guesses into verified facts.
