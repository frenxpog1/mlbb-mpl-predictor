# Corrected baseline retraining

December 4, 2026. Completed a versioned retrain of the historical rating reference baseline and verified the saved model.

## Outcome

Model version: `rating_played_only_v1_2026-12-04`.

The final fit uses **778 historical performance series** through October 25, 2026, from the original 779-row outcome table. It excludes the known March 13, 2022 ECHO–NXPE administrative default award. The raw standings result remains unchanged. Mirrored training expands the estimator matrix to 1,556 perspective rows, not 1,556 independent matches.

This is the existing one-feature Elo rating reference baseline. It is distinct from the map-share Elo plus residual research candidate. No new architecture, hyperparameter search or model selection was introduced.

Saved model: `outputs/series_research/models/rating_played_only_v1_2026-12-04/series_model_bundle.pkl`.

The model directory contains metadata, exact training membership/features, input CSV snapshots, relevant source-code snapshots, observed runtime versions and artifact hashes. The default `series_forecast.py scenario` command now uses this corrected version. The `train` command refuses to overwrite an existing version; another run needs a new output directory.

## Reproduction and inference

- Independently rebuilt features match the saved training-feature hash.
- An independent estimator refit gives a maximum probability difference of **0.0** from the saved/reloaded model on the same inputs.
- Two internal hypothetical inference checks passed through the public scenario command, including code/data fingerprint verification. Reversing the team order sums to probability 1, with numerical error 0.0.
- 49 pre-existing protected files, including raw/curated data, old model bundles, archived metrics/predictions and real ledgers, are unchanged.
- **55 relevant checks pass**: 48 training/runtime/ledger/administrative/research checks plus seven merged-model behavioral checks.
- The real prospective forecast ledger still contains **0 records**. Internal scenarios were not logged as real fixtures.

Exact reproduction was tested in the recorded local runtime. It is not a guarantee of bitwise equality across different Python or numerical-library versions.

## Historical evaluation

The final full-history model is for scenarios after its historical cutoff. It includes S18 history and is not evaluated on its own training rows as a test. Separate walk-forward fits train only on earlier seasons and evaluate the same 448 fixtures as before.

| Window | Policy | Fixtures | Accuracy | Log loss |
|---|---|---:|---:|---:|
| S12–17 reused development | Legacy includes award | 384 | 66.93% | 0.607412 |
| S12–17 reused development | Corrected excludes award | 384 | 66.93% | 0.607455 |
| S18 reused diagnostic | Legacy includes award | 64 | 78.13% (50/64) | 0.479505 |
| S18 reused diagnostic | Corrected excludes award | 64 | 78.13% (50/64) | 0.479614 |

This retrain fixes outcome semantics and supplies a usable reproducible reference model. It does not show an accuracy gain. S18 remains reused diagnostic data, not a new untouched test; no prospective validation is claimed. The separately evaluated map-share-plus-residual candidate's results must not be attributed to this rating-only bundle.

## How to use and review

```sh
# Confirm saved-model reproduction and fixed historical splits; no ledger writes.
python3 v2/verify_retrained_baseline.py

# Re-run training contracts in temporary test folders.
python3 v2/baseline_retraining_tests.py
```

To train another version, provide a new directory with `python3 v2/series_forecast.py train --output NEW_DIRECTORY/series_model_bundle.pkl`. Never use hypothetical pairings as evidence of real scheduled matches. A real prospective forecast requires a confirmed fixture source and must be logged before its start.

## Remaining limits and next work

354 evidence tasks remain open: 339 missing-original-map tasks, 12 draft reviews and three participant-map reviews. Exact patch assignments, broader actual-roster/time coverage and historical team-identity assumptions remain limited. The model does not use current rosters, confirmed patches, side or drafts. No missing fact was filled in during training.

Next research step: audit the remaining disputed draft/participant records, preserving any unresolved exclusions. Next evaluation step: collect attributable future fixtures and record predictions before matches start; only then evaluate real prospective probabilities.

Learning point: retraining, historical evaluation and future validation are separate actions. A reproducible saved model can be technically correct while its evidence and prediction accuracy remain limited.
