# Data-quality improvements

December 4, 2026. This pass fixes how uncertain evidence is handled. It does not invent the missing facts or claim better accuracy.

## What changed

| Weakness | Implemented improvement | Remaining limit |
|---|---|---|
| Missing or disputed participant facts could contribute a partial hero pool | Default hero-history builder now requires a linked, complete map: two teams, five players per team, ten distinct player labels/heroes, valid map number and source URLs, with known source conflicts held out | Eligible historical observations still are not independently certified player identities or announced future lineups |
| Draft corruption was incompletely detected | Validate five unique heroes per team and uniqueness across both teams; also hold out two known raw-versus-source draft conflicts | Shape validity is not factual verification |
| Empty rosters and placeholder times might be mistaken for real inputs | Export separate field-eligibility flags; raw roster and exact-actual-time fields are ineligible without evidence | No original roster or actual event timestamp has been reconstructed |
| Derived maps, S2 regular-season observations and guessed patches were absent from the admission registry | Register all three layers, validate derived rows against parent raw scores, retain unknown order and flag overlapping map evidence | No automatic promotion into training |
| Fresh primary comparisons were separate from the admission report | Register the 715 comparisons as corroborations of existing fixtures, with consistency checks against the frozen baseline | No extra independent training matches; S8 remains not freshly rechecked |
| Remaining repairs had no single actionable list | Generate a 420-row priority queue with record IDs, reasons and required evidence | Queue creation is not evidence recovery; categories can concern the same event |

## Counts and reproducibility

The stricter draft checker finds **12 raw shape problems**, adding one across-team duplicate to the prior audit's 11 within-team/malformed cases. With two known source conflicts, **14 raw maps are ineligible for draft features**. Outcomes on those maps are preserved: an uncertain draft does not automatically invalidate a separately supported winner.

The separate participant source has 341 maps / 3,410 slots. The new policy excludes the whole two maps with blank heroes and the one conflicting map, leaving **338 complete maps / 3,380 slots**. Excluding whole maps avoids asymmetrically using a four-hero team when its opponent has five. It is a conservative missingness policy, not proof the retained records are true.

The admission report covers **16 layers / 6,555 mixed observation rows**: 779 retained baseline rows, 779 duplicate views, 3,870 reviews, seven quarantined records, 781 corroborations, 233 derived-not-observed rows and 106 unresolved-order rows. These are different units of evidence, not 6,555 matches. Three S2 map keys have both derived and observed evidence; the records are flagged rather than counted as independent maps.

The priority queue contains 14 draft reviews, 339 missing-original-map tasks, 64 fresh-fixture-source rechecks and three participant-map reviews. It is not an exhaustive queue for every missing historical roster, precise timestamp or patch assignment. Exact timing, confirmed patch deployments and direct psychological measurements remain unavailable for those features.

**Forty relevant tests pass:** ten new quality controls, 17 admission tests, seven merged-model checks and six source-comparison checks. The selected map-share-Elo-plus-residual model reproduces across S12–18 with maximum probability difference 2.22 × 10⁻¹⁶. Only a fixed-model parity check was run; there was no new model selection or accuracy experiment. Non-hero features are identical; the stricter hero policy changes three later exploratory hero-pool feature rows.

The 906-row exploratory feature table was refreshed without fitting models. Its dataset manifest records the quality policy and dependency/input hashes. Saved model bundles, archived predictions/metrics, original CSVs and curated evidence remain unchanged. The previous source, exploratory feature table and ledger are preserved under the quality-control output folder. Historical metrics for the old hero ablation remain results of its earlier evidence policy, not results of the new stricter policy.

## Use and inspect

```sh
python3 v2/evidence_quality.py
python3 v2/data_admission.py
python3 v2/quality_control_tests.py
python3 v2/merged_training.py --dataset-only
```

`merged_training.extra_features` and `build` now use complete map evidence by default. An explicit `hero_policy='legacy_reproduction'` option remains only for reproducing archived exploratory features; it does not certify their missingness assumptions. Outcomes and rating history do not depend on this hero-policy choice.

Inspect [field eligibility](../outputs/quality_controls_2026-12-04/raw_field_eligibility.csv), [usable legacy draft shapes](../outputs/quality_controls_2026-12-04/usable_legacy_draft_shapes.csv), [complete participant observations](../outputs/quality_controls_2026-12-04/complete_historical_hero_observations.csv), [participant map decisions](../outputs/quality_controls_2026-12-04/participant_map_decisions.csv), [repair queue](../outputs/quality_controls_2026-12-04/repair_queue.csv), [prediction parity](../outputs/quality_controls_2026-12-04/prediction_parity.json) and [admission report](../outputs/data_admission/REPORT.md).

Source recovery remains unfinished. Renewed searches did not supply a usable primary S8 match table. Read the preceding [dataset legitimacy audit](DATASET_LEGITIMACY_AUDIT_2026-12-04.md) for inspected sources and its precise scope. The registry omissions identified there are now closed; the raw field defects themselves remain preserved in source records and excluded from the relevant feature views.
