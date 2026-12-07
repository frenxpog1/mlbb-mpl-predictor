# Runtime fixes: input integrity and forecast timing

Updated November 29, 2026. This pass fixes executable code. It does not add source data or claim improved predictive accuracy.

## Fixed behavior

| Previously accepted or unsafe behavior | Current behavior |
|---|---|
| Tied completed series became a binary loss for one team | Reject ties/unfinished scores for this binary target; legitimate draws need a different target definition |
| Duplicate source fixture under different keys could update history twice | Reject duplicate completed fixture identity and duplicate canonical keys |
| Fractional, negative or nonfinite scores could enter some helper paths | Require finite nonnegative integers; numeric string scores are interpreted numerically |
| Participant rows could enter roster history merely by sharing a date | Require an admitted fixture ID, exact event date and participating team; unrelated rows are excluded |
| A naive patch availability timestamp could silently be interpreted as UTC | Reject ambiguous availability times; require an explicit timezone and valid HTTPS source |
| Patch changes without source URLs could pass the gate | Missing/invalid source evidence fails admission |
| Forecast cutoff day followed the input timezone | Convert timestamp inputs to Asia/Manila before applying the historical day boundary |
| Invalid scenario times or same-team ledger entries could be accepted | Validate event time before inference and reject equal/empty team codes before writing |
| New shared helper could change without appearing in the series model manifest | Include its hash and require the complete dependency manifest |

The forecast-date bug matters near midnight. A UTC timestamp of October 25 at 20:00 is already October 26 in the Philippines. Conversely, October 26 at 00:30 in UTC+14 is still October 25 in the Philippines. A model fitted through the Philippine day October 25 must reject the latter as a future scenario. Dates supplied without a time remain explicitly interpreted as Philippine calendar days; event timestamps used by the forecast CLI require a timezone.

## Files changed

`input_validation.py` contains shared date, timezone, numeric and source-URL contracts. `series_research.py` validates fixtures and participant linkage before building history. `patch_features.py` enforces explicit information times and source fields. `series_forecast.py` validates event inputs and fingerprints its dependencies. `pipeline.py` rejects fractional map/series states and uses the same league calendar for inference. `research_tests.py` now gives its admitted synthetic patch example the source URL required by the stronger contract.

Participant filtering does not treat missing evidence as a fabricated lineup. It leaves unlinked records out of the roster history and keeps raw source tables unchanged. A primary label or valid URL is still metadata requiring source review; this code does not automatically certify external evidence.

## Verification

Thirty tests passed: thirteen runtime regressions, ten research tests and seven original map-pipeline tests. The runtime tests cover corruption cases, valid roster history, patch timezone/source admission, model dependency drift and the Philippine calendar boundary. The existing chronology, probability symmetry, source reconciliation and ledger tests still pass.

Compared against the archived previous implementation, every feature value on all 779 current series is unchanged. All 3,410 existing participant rows satisfy the new fixture/date/team linkage. The archived and refreshed rating models produce exactly the same probabilities on all 779 feature rows: maximum absolute difference 0.0. This is a regression/parity check, not a new holdout accuracy evaluation.

The series baseline was refitted on the same data and fixed settings to refresh its code manifest. It still has an October 25, 2026 historical cutoff. The old model, metadata and source modules are preserved under outputs/model_archive/before_runtime_fixes/. The original map model is unchanged. Original/frozen input CSV hashes are unchanged. A hypothetical scenario command succeeded without recording anything; the real forecast and outcome ledgers each still have zero rows.

Evidence: outputs/runtime_fixes/feature_parity.json and refresh_verification.json. This report does not supersede the data limitations in STATUS.md: exact patches remain unconfirmed, several historical sources remain incomplete, and there is no prospective track record.

## Reproduce

```sh
python3 v2/runtime_fix_tests.py
python3 v2/research_tests.py
python3 v2/tests.py
python3 v2/series_forecast.py train
```

Training refreshes only the separate historical series baseline. It does not collect current matches or update patch/roster knowledge. Do not compare its full-data probabilities with their own training outcomes and call that a test result.
