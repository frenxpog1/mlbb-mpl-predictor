# MPL prediction v2

Start with [current research status](notes/STATUS.md), [the learning guide](notes/RESEARCH_GUIDE.md), and [the work log](notes/WORK_LOG.md). This is a runnable research project. V1 and original source CSVs are preserved.

## Latest code fixes

[Quality controls and remaining evidence work](notes/DATA_QUALITY_IMPROVEMENTS_2026-12-04.md): complete-map hero evidence is now the default; weak draft, roster and exact-time fields have explicit eligibility controls. The expanded admission report includes derived maps and patch candidates without admitting them to training. Forty relevant tests pass; selected model probabilities remain unchanged. Run `python3 v2/evidence_quality.py` to regenerate the views and repair queue.

[Dataset legitimacy verdict](notes/DATASET_LEGITIMACY_AUDIT_2026-12-04.md): 715 frozen fixtures freshly agree with league result displays; 64 S8 fixtures remain not freshly rechecked. Core historical series outcomes are supported; raw drafts, player rosters, exact timestamps and tournament patches have material limits. Run `python3 v2/dataset_legitimacy_audit.py` for the evidence audit, without model fitting.

[S5 opening review](notes/S5_OPENING_REVIEW.md): five existing map winners corroborated, one partial-draft conflict preserved, and announced weekend dates separated from actual timestamps. Seven opening-review and 17 admission tests pass. The three outstanding S5 series scores remain unresolved.

[Data admission](notes/DATA_ADMISSION.md): a report-only gate gives every observation a decision, reason and source while preserving the frozen sample. Run `python3 v2/data_admission.py`; inspect [the report](outputs/data_admission/REPORT.md) before planning an extension experiment. Seventeen new tests pass. The report does not merge data or replace training loaders.

[Ledger fixes and evaluation](notes/LEDGER_FIXES.md): validated CSV appends and read-only scoring of the first valid forecast per fixture. Pending, malformed and conflicting results stay visible. Thirty-five relevant tests pass; no new accuracy improvement or real prospective record is claimed.

[Runtime fixes and validation](notes/RUNTIME_FIXES.md): stricter fixture/score/roster checks, explicit patch-information times, Philippine-calendar forecast boundaries and complete series-model dependency checks. Thirty relevant tests pass. The refreshed historical series baseline preserves all existing probabilities and its October 25 cutoff.

## Current data and limits

The frozen pre-series experiment uses 779 reconciled S7–18 series. A separate extended file has 852 S6–18 series. The map supplement has 341 S17–18 secondary winner labels. New source-backed tables contain ten S2 playoff series and 26 primary narrative winners, plus a separate S4 grand-final observation with five secondary winners inferred from a reported reverse sweep. S5 score review covers 52/55 original series. These layers are not automatically combined into a training dataset.

The raw audit finds 339 absent map rows across 151 series against the original scores, excluding entirely missing fixtures. See [season coverage](outputs/evidence_inventory/COVERAGE.md) and [data catalog](outputs/evidence_inventory/data_catalog.csv). Exact tournament patches, full historical text, three S5 scores and several source conflicts remain unresolved. No genuine prospective track record exists.

## Read the research

| Report | Purpose |
|---|---|
| [STATUS.md](notes/STATUS.md) | Current coverage, limitations and next priorities |
| [RESEARCH_GUIDE.md](notes/RESEARCH_GUIDE.md) | Methods, strengths, weaknesses and implementation status |
| [RESEARCH_PROTOCOL.md](notes/RESEARCH_PROTOCOL.md) | Forecast task, chronological validation and causal limits |
| [S2_PLAYOFF_RECOVERY.md](notes/S2_PLAYOFF_RECOVERY.md) | Primary S2 outcome recovery and chronology limits |
| [BRACKET_AND_CONTEXT_REPORT.md](notes/BRACKET_AND_CONTEXT_REPORT.md) | Missing rounds and battlefield reveal timing |
| [PATCH_RESEARCH.md](notes/PATCH_RESEARCH.md) | Patch evidence, mixed changes and admission gates |
| [series results](outputs/series_research/RESULTS.md) | Frozen historical series comparisons |
| [control results](outputs/validation_controls/RESULTS.md) | Shuffled-label, leakage and uncertainty diagnostics |
| [sensitivity](outputs/validation_controls/SENSITIVITY.md) | Alternative historical assumptions |
| [team evidence](outputs/series_research/TEAM_EVIDENCE_S18.md) | Recorded patterns for all eight S18 teams, with limits |

Older checkpoint reports remain available. Current completion claims belong in STATUS.md. The preceding longer README is preserved in [the documentation archive](notes/archive/README_BEFORE_STATUS_CONSOLIDATION.md).

## Recover and inspect evidence

From the repository root, with the dependencies in v2/requirements.txt:

```sh
python3 v2/continue_research.py
python3 v2/bracket_completeness.py
python3 v2/recover_s2_playoffs.py
python3 v2/evidence_inventory.py
```

These commands write their own dated/source-scoped outputs and preserve raw files. `evidence_inventory.py` does not append new observations into a trained model. The S4 legacy round remains unresolved even though the reported final outcome is stored separately.

Relevant behavioral tests:

```sh
python3 v2/s5_opening_tests.py
python3 v2/admission_tests.py
python3 v2/ledger_tests.py
python3 v2/runtime_fix_tests.py
python3 v2/research_tests.py
python3 v2/continuation_tests.py
python3 v2/evidence_extension_tests.py
python3 v2/s2_recovery_tests.py
python3 v2/inventory_tests.py
```

Individual reports state which tests were run in each pass. Do not infer that every experiment was rerun when a report or evidence layer changed.

## Run model experiments

The original map experiment:

```sh
python3 v2/pipeline.py run
python3 v2/analyze.py
python3 v2/tests.py
```

The separate pre-series experiment and controls:

```sh
python3 v2/series_research.py
python3 v2/validation_controls.py --repeats 40
python3 v2/sensitivity_checks.py
python3 v2/team_evidence.py
```

These regenerate their experiment outputs. The latest-season data have been examined and are retrospective diagnostic data, not untouched or live tests. Added series feature groups have not shown a clear probability improvement over rating alone.

Map models include Elo, regularized logistic regression, shallow forest/boosting and a small neural network. Earlier chronological predictions choose convex blend weights. The series study uses fixed logistic feature ablations. Mirrored perspectives enforce symmetry but do not double independent evidence. Daily frozen history prevents arbitrary same-day cross-series result leakage. Draft, roster, patch and battlefield inputs require their own availability/source evidence.

## Historical inference and future logging

The separate historical series baseline is fitted through October 25, 2026. The original map bundle still ends May 17. A requested prediction date does not refresh either bundle's knowledge of matches, rosters or patches. Only load locally generated pickle files you trust.

A hypothetical query that does not create a prospective record:

```sh
python3 v2/series_forecast.py scenario --team-a tlph --team-b rora --event-start 2027-01-01T09:00:00+08:00
```

This is not an announced fixture. For an actual verified future fixture, supply its real timestamp/source and use the CLI's `--record --source-url URL` options. Results are appended separately using `outcome --forecast-id ID --outcome-a 1 --source-url URL`. Never backdate a forecast. There are currently no real prospective results.

Evaluate the ledgers without modifying them: `python3 v2/evaluate_forecasts.py --output v2/outputs/prospective_evaluation.json`. With no scored first forecasts, performance metrics are null.

The probability/game-theory and forecast-context helpers illustrate supplied scenarios; they are not calibrated current scouting or draft-recommendation systems. Missing psychology measurements, patch assignments or actual map reveals are never replaced with invented values.


Latest outcome-quality correction: default performance features exclude the known S9 no-play administrative award. The original standings record is preserved; archived reproduction requires an explicit policy option. See notes/ADMINISTRATIVE_OUTCOME_CORRECTION_2026-12-04.md.


Corrected rating reference bundle is now available under outputs/series_research/models/rating_played_only_v1_2026-12-04/ and is the default for series_forecast.py scenarios. It uses 778 series with the known no-play award excluded. See notes/CORRECTED_BASELINE_RETRAINING_2026-12-04.md for reproduction, evaluation and limits.
