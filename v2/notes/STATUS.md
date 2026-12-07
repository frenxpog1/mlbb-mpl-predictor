# Current research status

Consolidated December 4, 2026 from the Codex handoff snapshot (ZIP SHA-256 `aa981ae9…aec5d`, 391 files, all per-file hashes verified). This page states what is true **now**. The dated, append-style status it replaces is preserved unchanged in [archive/STATUS_BEFORE_CONSOLIDATION_2026-12-04.md](archive/STATUS_BEFORE_CONSOLIDATION_2026-12-04.md). Individual reports keep their own checkpoint dates; where they disagree with this page, this page wins.

This is a research pipeline, not a certified live forecasting service. There is no prospective track record.

## Snapshot check (December 4)

| Check | Result |
|---|---|
| Archive and per-file SHA-256 | Archive matches; 391/391 files match `CODEX_HANDOFF_MANIFEST.json`; no extra or missing files |
| Runtime | Recreated the recorded runtime exactly: Python 3.14.4, NumPy 2.4.5, pandas 3.0.3, scikit-learn 1.8.0, SciPy 1.17.1 (plus beautifulsoup4 4.15.0, which `recovery_review_tests.py` imports but the model's observed-requirements file omits) |
| Reference bundle hash | `series_model_bundle.pkl` = `4253ad8e…e9042`, matching its manifest |
| `verify_retrained_baseline.py` | Passes its own fingerprint, membership and refit checks. `verification.json` and `walkforward_metrics.csv` regenerate byte-identically; `walkforward_predictions.csv` differs by at most 2.2e-16 (float formatting). The archived file was kept. |
| Behavioral test files | All 16 pass in that runtime |

## Models — three, kept separate

| Model | Status | S12–17 reused development | S18 reused diagnostic |
|---|---|---|---|
| `kalman_map_v1_2026-12-04` (Kalman map ratings, `kalman_candidate.py`) | **Research candidate** (not default), verified | 68.75% series under rolling tuning; frozen config 73.0% on S15–18 | 53/64 |
| `rating_played_only_v1_2026-12-04` (rating-only reference) | **Saved default** for scenario inference; 778 performance series; overwrite refused | 66.93%, log loss 0.607455 | 50/64, log loss 0.479614 |
| Map-share Elo + five-series residual | **Research candidate**, bundled as `map_share_residual_v1_2026-12-04` (not the default) | log loss 0.5861 (paired Δ vs map-share Elo −0.0114) | 51/64, log loss 0.465648 under the corrected policy |

Both columns are retrospective. S12–17 and S18 have been looked at repeatedly; neither is an untouched test. The candidate's interval is below zero under fixture and whole-season bootstraps, but neither corrects for candidate selection, team dependence or refitting (see [CODEX_CLAUDE_AUDIT_2026-12-04.md](CODEX_CLAUDE_AUDIT_2026-12-04.md)). The archived gradient-boosting ablation reproduces only in its original runtime.

## Data that exists now

| Layer | Current state | Limit |
|---|---|---|
| Frozen S7–18 outcomes | 779 records; **778 performance series** after excluding the March 13, 2022 ECHO–NXPE no-show award | The 2–0 standings record is preserved in `administrative_series_results.csv` |
| S7, S9–18 official results | 715/715 freshly matched to official displayed results | Supports team, month/day and score, not every field |
| S8 | 64/64 score/date claims backed by contemporary reports, including 8 playoffs | Two conflicting summary-table scores retained; no fresh full official-table extraction |
| S6 extended | 73 series (67 agree with the official schedule, 6 archive errors resolved by contemporary reports) | History only |
| S5 score review | 54/55 corroborated | BSB–Omega unresolved; Feb 29 vs Mar 1 date concern on two opening fixtures |
| S4 | Separately stored 3–2 grand final (games 1, 2, 4, 5 reported; game 3 inferred) | Original 2–1 row's round still unidentified; quarantined |
| S1–S3 maps | 339 missing original maps: 233 winners forced by the series score, 106 order unknown | Derived, not observed; never admitted. Three keys overlap the separate S2 observation layer |
| Participant/hero history | 338 complete maps / 3,380 slots under the complete-map policy | S17–18 only; two blank RORA–TWIS heroes and the disputed TNC–TWIS game 1 excluded |
| Exploratory merged table | 905 rows (778 + 73 S6 + 54 S5) | S5/S6 dates and some identities are flagged guesses |
| Admission registry | 18 layers, 6,622 mixed evidence rows, zero newly admitted training labels | Rows of different units cannot be summed as fixtures |
| Patches | Confirmed assignments: **0**. Candidates: 2 rows for one S6 Project NEXT deployment (version is a guess) | Patch features stay disabled |
| Prospective ledger | 0 forecasts, 0 outcomes | No real track record |

## Open work, in the order agreed with Frenx

| # | Work | State on December 4 |
|---|---|---|
| 1 | Verify snapshot, consolidate documentation | **Done** in this pass (this page) |
| 2 | 12 disputed drafts + 3 participant maps | **Reviewed, none resolved.** All 15 stay excluded. TNC–TWIS game 1 now has stronger grounds for exclusion. Blocked: `ph-mpl.com` disallows season pages in robots.txt; Liquipedia blocks this cloud IP, so `liquipedia_slow_fetch.py` (free API, slow) is ready to run on Frenx's computer; MLBBHub captures added no resolving data; see [DRAFT_PARTICIPANT_REVIEW_2026-12-04.md](DRAFT_PARTICIPANT_REVIEW_2026-12-04.md) |
| 3 | 339 missing original maps | **28 now have observed outcome/order evidence**, 0 conflicts; 311 open (205 winner-forced, 106 order-unknown). See [OFFLINE_PROGRESS_2026-12-04.md](OFFLINE_PROGRESS_2026-12-04.md) |
| 4 | S4 round/final; S5 BSB–Omega and opening dates | Open |
| 5 | Team, player and substitution identity policy | Open. No validated identity graph; renamed teams are not assumed to keep rosters |
| 6 | Tournament patch assignments | Open. Zero confirmed |
| 7 | Versioned bundle for the map-share + residual candidate | **Done**: `map_share_residual_v1_2026-12-04`, verified (refit 0.0, walk-forward parity 2.2e-16). Research candidate, not the default |
| 8 | Controlled one-at-a-time feature experiments | **Protocol fixed and first round run**: 3 features tried, none passed. See [FEATURE_PROTOCOL_RESULTS_2026-12-04.md](FEATURE_PROTOCOL_RESULTS_2026-12-04.md) |
| 9 | Advanced methods (Bayesian ratings, ensembles, neural, draft models) | **First round run** (Dec 4 evening): 13 candidates; Kalman map ratings best (S12–17 68.8%, log loss 0.5889) but not significant after Holm. Estimated pre-match ceiling ≈71%. See [research/2026-12-04_ambitious/README.md](../research/2026-12-04_ambitious/README.md) |
| 10 | Genuine prospective forecasting | **Ready, nothing recorded yet.** Both models can log; see [FORECAST_READINESS_2026-12-04.md](FORECAST_READINESS_2026-12-04.md). Only rora–flcn at M8 (from Jan 3, 2027) or MPL PH S19 are forecastable |
| 11 | Readable reports and learning notes | Ongoing |

The priority evidence queue (`outputs/quality_controls_2026-12-04/repair_queue.csv`) has 420 tasks: 66 resolved, **354 open** (339 missing maps, 12 drafts, 3 participant maps). It does not list every roster, timing, patch or event-coverage gap.

## Superseded statements in older notes

Older paragraphs in this folder were accurate when written but are now out of date. In particular:

- "S5 remains 52/55": now 54/55.
- "779 series train the baseline": the default now trains on 778 performance series.
- "S8 not freshly rechecked / 64 open S8 tasks": all 64 now have contemporary-report support (still no fresh official table).
- "Exploratory merged set has 904/906 rows": now 905 after the administrative exclusion.
- "Default inference uses the October 25 series bundle": it now uses `rating_played_only_v1_2026-12-04`.
- RESEARCH_GUIDE.md sections describing items as "planned" may predate later implementation; check this page first.

## Reading and running

Start with [CLAUDE_HANDOFF_2026-12-04.md](CLAUDE_HANDOFF_2026-12-04.md), then this page, [WORK_LOG.md](WORK_LOG.md), [RESEARCH_GUIDE.md](RESEARCH_GUIDE.md) and [RESEARCH_PROTOCOL.md](RESEARCH_PROTOCOL.md). Run from the repository root in the recorded runtime. `python3 v2/verify_retrained_baseline.py` checks the saved reference bundle before inference. Only load pickle files you trust.
