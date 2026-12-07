# Independent audit of Claude's December 4 snapshot

The historical result reproduces. It is a promising candidate for a future comparison, not established prospective improvement. The audit identified a participant-linkage bug in an exploratory helper; Claude repaired it and the new regression passes. The selected rating-plus-residual model does not use that feature.

## Snapshot and checks

Downloaded the ZIP directly from the user's Claude project, with authorization to coordinate. Original ZIP SHA256: `c237c796f8d6b83ad8ed6d3bfa66979bf56923a882fe63654874444c51fc07c2`. Extracted it into a separate audit directory; the earlier Codex tree was not overwritten. Results below refer to this original snapshot. Any later repair is reported separately.

All six merged-model checks and 47 evidence checks pass (53 total). The independent audit script additionally recomputes three models for every season S12–18, checks derived-row logic against original scores, runs a hand-calculated timing example and records hashes of source inputs/outputs. It writes only its audit output directory. Exact hashes and numerical results are in [audit.json](../outputs/codex_audit_2026-12-04/audit.json); reproducible predictions and test transcripts are alongside it.

## Results reproduced

| Comparison | Reproduced result |
|---|---:|
| Rating-only, map-share Elo and map-plus-residual predictions vs saved files | Maximum difference 2.22 × 10⁻¹⁶ |
| Development S12–17 paired log-loss change vs map-share Elo | −0.01138947 across 384 fixtures |
| Development seasons with lower loss | 6 of 6 |
| Original fixture-bootstrap 95% interval | [−0.01909622, −0.00381826] |
| Exact season-cluster-bootstrap 95% interval | [−0.01683358, −0.00594535] |
| S18 reference vs residual correct predictions | 50 vs 51 of 64 |
| S18 map-share Elo vs residual log loss | 0.46822653 vs 0.46540391 |

The season calculation enumerates all 6⁶ resamples of the six season-mean paired losses. All seasons contain 64 fixtures, so their unweighted mean equals the fixture-weighted development mean. This calculation treats the six seasons as exchangeable independent clusters; continuing team histories, overlapping training sets, model-refitting uncertainty and prior candidate selection are not corrected. A bootstrap interval need not become wider when the resampling unit changes. Both intervals remain conditional retrospective summaries, not validation on fresh data.

Claude confirmed in its modeling thread that the 99.4% interval in ROUND2.md came from a one-off fixture-bootstrap calculation, not the saved script. It used 20,000 draws and a Bonferroni-style split across nine round-2 alternatives. The original 95% interval is unadjusted; neither calculation addresses every earlier look at these development seasons. No external immutable preregistration record was inspected. The executable pass rule does use S12–17 rather than S18; that does not prove all earlier human choices were independent of previously viewed S18 results.

## Timing and controls

`round2_features` freezes histories for a whole date. It calculates the current feature and expected value before applying any outcomes from that date. The independent hand calculation and original score-swap checks support this contract. The feature is actual map-win share minus a pre-day Elo-derived expected value, averaged over five series; it is a modeling heuristic, not a measured psychological state or a separately calibrated series-probability residual.

The shuffled-label control permutes the classifier's training targets while preserving features built from real historical results. It checks the fitted mapping under that particular shuffle, not an end-to-end permutation of the feature-building history. Its success cannot establish that all leakage or confounding is absent. Lower log loss alone also does not isolate improved calibration from improved discrimination.

## Evidence findings

All 339 score-derived rows have distinct map keys and no overlap with original games.csv. There are 233 forced winners and 106 unknown orders; all retain derived grades and false training-admission flags. Tied series require special care: their final game is not automatically a series-winner map. The independent audit checked these cases too.

Three derived-list keys overlap the separately stored ESPN S2 observations. This is not overlap with games.csv or a newly discovered label error. They are multiple evidence records for the same map and must be reconciled by map identity before any future dataset merge. They cannot become additional independent observations merely because they occupy different files. The current selected model never reads these derived tables.

The S5 claim file contains 54 rows; full source claims were not independently reopened in this model audit. This confirms the updated artifact count, not new external certification of every score. The confirmed patch table and real forecast ledger remain empty. The patch-candidate file has two source rows for one proposed Project NEXT deployment, with a guessed version; neither is a confirmed assignment.

## Reproduced issue and requested repair

`merged_training.extra_features` consumes hero rows by date/team without the existing fixture/date/team linkage filter. Adding 30 synthetic copies of the first participant row, replacing its fixture ID with an unrelated ID and hero with a dummy name, changes two later hero-pool feature rows. Synthetic records exist only in memory in the audit script, never in evidence files. This bug affects the exploratory hero ablation, not map-share Elo or the selected residual feature.

Independently verified that filtering through the existing linkage helper leaves real-data hero features identical and makes the unrelated-row probe invariant. Requested narrowly scoped repair from Claude's owning modeling thread: apply `series_research.linked_observations(fixtures, obs)` inside the hero helper, add an unlinked-row invariance regression and confirm valid-data parity. Also refresh stale S5 metadata (52 versus current 54 rows) without rerunning candidate selection or replacing saved baseline bundles. Round 1's archived results used the old S5 checkpoint; its original counts should remain marked as historical rather than pretending the 54-row population generated those results.

The source/model snapshot remains unchanged by this audit. No model was promoted to production, no hypothetical forecast was reclassified as real, and no new source claim was admitted to training. Next meaningful validation is a timestamped future-fixture comparison of the frozen candidate against the frozen reference, with complete outcomes and source/cutoff records.


## Repair follow-up, independently checked December 4

Claude applied the linkage filter and added the unrelated-fixture regression in its shared working tree. Downloaded the ten-file repair ZIP (SHA256 `494e032ce84c38c49e38df29714f700c2b17e9c21b862a7f4edc1214083e3e6a`) and overlaid it on a separate copy. All seven merged-model tests pass, including the new regression; the 47 evidence checks previously passed on identical evidence code/data. Original and repaired valid feature frames are exactly identical. The round-2 logistic predictions reproduce within 1.2e-15, including the selected residual model within 2.22e-16. Raw/curated evidence, saved model bundles and archived prediction/metric files remain unchanged.

**Reproduction limit:** the archived boosting ablation differs by up to 0.06487193 in predicted probability in this runtime (Python 3.14.4, NumPy 2.4.5, pandas 3.0.3, scikit-learn 1.8.0). This is not caused by the hero fix: before/after real feature frames are identical. Cause is not established. Claude's own runtime parity receipt reports a match, but that does not establish cross-runtime reproducibility. Its parity script prints differences rather than asserting a tolerance; script completion alone is not a passing numerical check. Saved boosting predictions are preserved and were not replaced. This does not alter the independently reproduced selected-model result.

The regenerated exploratory dataset now has 906 series including 54 S5 claims. The original archived round-1 S5-history metrics were generated with 52 S5 claims and were not rerun. Updated reports explicitly distinguish those checkpoints. New spelling links are flagged where uncertain; they affect the separate exploratory S5 population, not the frozen winning candidate. Repaired-source hashes and local parity outputs are in the audit output folder.

Claude subsequently supplied its archived-runtime details (Python 3.13.18, NumPy 2.5.3, pandas 3.0.5, scikit-learn 1.9.1, SciPy 1.18.1) and acknowledged these differ from the requirements pins. This is an owner-reported provenance record, not an independently recreated matching environment. Runtime differences are a possible cause of the boosting mismatch; causation was not established. The selected logistic predictions reproduce across the two reported runtimes.
