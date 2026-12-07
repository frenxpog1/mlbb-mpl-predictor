# Offline progress, December 4, 2026: missing maps and the candidate bundle

Work done after the disputed-draft sources turned out to be unreachable without paid or blocked access. Only new files were added. No existing data, code, queue or model file changed.

## 1. Missing original maps (priority item 3)

`missing_map_reconciliation.py` joins the 339 score-derived S1–S3 map rows to every stored map observation. One map identity is (legacy match ID, game number), so a map that appears in two files is never counted twice. Outputs are in `outputs/missing_maps_2026-12-04/`.

| Result | Maps |
|---|---:|
| Observation agrees with the score-forced winner | 16 |
| Observation supplies a previously unknown order | 11 |
| Order completed from one observed game plus the series score (marked derived, not observed) | 1 |
| Observation conflicts with the score | **0** |
| Still no observation | 311 |

So **28 of the 339 open tasks now have observed outcome or order evidence.** The original `repair_queue.csv` is untouched; `repair_queue_progress.csv` lists the 28. Participants, drafts, sides and times for these maps are still unknown.

What was new:
- The audit had flagged 3 overlapping S2 keys. The full join finds **25 already-stored observations** covering missing maps: 3 regular-season and 22 S2 playoff maps from the league's own narratives. All of them agree with the score where the score forces a winner, and 10 of them fix a previously unknown order.
- **One new source claim.** An ESPN week-5 recap (Dec 7, 2018) states that Aether Main dropped game 1 against Finesse Solid on Dec 2, 2018. Saved in `data/evidence/s2_espn_map_claims_2026-12-04.csv` with its quote. A second claim (Bren closing out game 1 against HappyFeet) is saved with a **date concern**: the article's reported publication date is earlier than the stored match date.
- The **S2 grand final** (4 observed maps) is missing from the legacy match table altogether. It is listed separately in `observed_events_absent_from_legacy.csv` and not merged.
- Label comparison needed one same-season alias: the S2 narrative's "Bren Esports" is the legacy table's "AP.Bren". This is a display alias for comparison only, not a franchise identity claim.

**Triage of the 311 still open** (`open_missing_map_triage.csv`): 205 maps are winner-forced by a sweep or deciding game, so only an independent check is missing. The other 106 sit in 47 series whose game order is unknown; that is where new evidence adds the most. ESPN's week 4–6 recaps covered only one of the 12 open S2 series at game level. Inquirer's Season 6 recaps had no hero detail for the three S6 disputed drafts.

## 2. Versioned candidate bundle (priority item 7)

`candidate_bundle.py` saves the fixed map-share Elo + five-series residual candidate as its own version, **`map_share_residual_v1_2026-12-04`**, under `outputs/series_research/models/`. It sits alongside the default reference model and does not replace it.

- Same played-only history as the reference: 778 series, cutoff October 25, 2026. Same C=0.2 mirrored logistic. Nothing was tuned or reselected.
- The bundle includes code and input snapshots, training features, SHA-256 fingerprints for every file, the recorded runtime, and the end-of-history team state needed for scenarios. `train` refuses to overwrite an existing version, and loading refuses changed code or data.
- `verify` (all passed, output saved alongside):

| Check | Result |
|---|---|
| Saved model vs fresh refit | max difference 0.0 |
| Team-order symmetry | max error 0.0 |
| Walk-forward vs the archived fixed-candidate predictions | max difference 2.2e-16 |
| S12–17 reused development | 68.2%, log loss 0.5866 |
| S18 reused diagnostic | 51/64, log loss 0.4656 |

- `scenario` gives hypothetical probabilities only and never writes to the forecast ledger. Example: TLPH vs RORA = 0.678 for TLPH, with roster, patch, side and draft missing.

Seven new tests pass (`offline_progress_tests.py`). They check that the end-of-history state reproduces the builders' next-day features, that overwrites are refused, that scenarios never touch the ledger, that reconciliation is read-only, conflict-free and duplicate-free, and that the one-game order completion is labelled as derived.

**Limits.** Both models are evaluated retrospectively on reused seasons. The candidate is ready to sit next to the reference in **prospective** logging, but neither has a real track record. Exact reproduction is only established in the recorded runtime.
