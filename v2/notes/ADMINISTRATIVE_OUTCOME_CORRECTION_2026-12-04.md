# Administrative-outcome correction

December 4, 2026. A real semantic data problem was identified and corrected in the default performance feature builders.

## Finding

The ECHO–Nexplay EVOS fixture on March 13, 2022 was awarded to ECHO 2–0 after Nexplay did not arrive. The standings score is valid. The raw file's rows 955 and 956 are administrative placeholders, not evidence that two maps were played. Their empty drafts are not recoverable drafts.

The contemporary match report and follow-up state the default/no-show; the follow-up explicitly supplies the automatic 2–0 award. A league-hosted syndicated version repeats the report, with a later publication date. These three pages are not three independent confirmations. No actual map start time, played roster or hero selection is inferred from a default win.

Sources:
- https://tiebreakertimes.com.ph/tbt/mpl-ph-echo-takes-sixth-win-as-nexplay-fails-to-arrive/234002
- https://tiebreakertimes.com.ph/tbt/nexplay-cites-traffic-as-reason-for-non-appearance-vs-echo/234015
- https://ph-mpl.com/news/mpl-ph-echo-takes-sixth-win-as-nexplay-fails-to-arrive

## Implemented correction

Added `data/curated/administrative_series_results.csv` with an attributable exclusion record. Preserved all raw and original curated series/participant rows. The new policy excludes this known no-play award before rating, form, rest, head-to-head, exposure and residual history are accumulated. The legacy raw-map pipeline also excludes its two placeholder rows from played-map performance. Complete hero-history linkage rejects participant evidence attached to this known no-play fixture.

The default frozen performance population is now 778 series instead of 779. The exploratory merged feature table is now 905 rows instead of 906. The remaining population still has its previously documented evidence limits; this was not a comprehensive audit for all possible administrative outcomes. The known award remains a factual standings record in the original tables.

`outcome_policy='legacy_reproduction'` is an explicit opt-in for reproducing archived experiments. It deliberately includes the administrative award. It is not the default for new performance feature builds. Archived predictions, metrics and model bundles remain unchanged. The preceding source and exploratory dataset are backed up under `outputs/administrative_results_2026-12-04/`.

Saved-forecast fingerprints now include both `outcome_semantics.py` and the administrative-result table. A bundle trained under the previous policy must be retrained before the updated forecast command will accept it. No saved forecasting bundle was overwritten or silently retrained in this pass. The fixed-candidate sensitivity fitted temporary models for comparison, not a new deployed bundle.

## Queue and admission status

The two draft-review tasks close as `no_play_award;actual_draft_not_applicable`; no draft was filled in. With the prior 64 S8 score/date resolutions, 66 of the 420 priority tasks are closed and **354 remain open**: 339 missing-original-map tasks, 12 draft reviews and three participant-map reviews. Other historical roster, exact-time and patch gaps remain outside this non-exhaustive priority queue.

The admission registry now covers 18 layers / 6,622 mixed evidence rows. The new administrative record is `exclusion_policy_only`, not an extra training label. The original frozen baseline remains 779 historical outcome records in that audit; the performance builder applies the exclusion separately. This distinction preserves the original experiment and the factual standings award.

## Fixed-candidate sensitivity

Compared the same existing map-share-Elo + five-series residual candidate, with the same constants and daily-frozen chronology, under the two outcome policies. No feature search, hyperparameter search or model selection was performed.

- Training history: 779 original versus 778 after removing the known default award.
- Evaluation: the same 448 S12–18 fixtures, with 64 per season.
- Maximum probability change: 0.00700187, about 0.70 percentage points.
- Winner calls changed: 2 of 448; one additional correct call in S12 and one fewer in S14.
- Pooled S12–17 development log loss changed from 0.586133 to 0.586639 (change +0.000506; slightly worse).
- S18 reused-diagnostic accuracy remains 51/64. Log loss changes from 0.465404 to 0.465648.

The correction is justified by what happened, not by whether it improves the model score. These are reused development/diagnostic fixtures, not a fresh test or evidence of prospective accuracy.

## Validation and limits

88 relevant checks passed: 80 unit/integration checks across administrative, field-quality, admission, source-recovery, runtime, research and raw-pipeline behavior; seven merged-model behavioral checks; and one additional administrative-admission regression. Tests verify equivalence to physically deleting the default award from history, reversed team orientation, changed fixture IDs, conflicting metadata, duplicate DataFrame indices, raw-map exclusion and forecast dependency fingerprints. The original archived baseline still reproduces under explicit legacy mode.

Original raw matches/maps, curated series/participants, archived predictions/metrics and saved model bundles match their protected SHA-256 values after the work. Source captures and the reviewed semantics table are retained. Unit tests verify behavior; the cited reports provide the factual support.

Still unresolved: missing historical map evidence, remaining disputed drafts and participants, exact tournament patch assignments and other previously logged date/identity concerns. No mental-state measurements or player rosters were invented.

## Reproduce

```sh
python3 v2/evidence_quality.py
python3 v2/data_admission.py
python3 v2/merged_training.py --dataset-only
python3 v2/administrative_sensitivity.py
python3 v2/administrative_result_tests.py
```

Learning point: a correct label can measure a different process. A 2–0 administrative award measures enforcement of a no-show rule; it does not measure two in-game wins. Separating those semantics prevents a supported standings score from becoming unsupported performance evidence.
