# Work log

## 2026-11-29 — Rebuild and research pass

### Question

Does the existing project contain useful predictive information after fixing event ordering and simplifying its implementation? How can probability, statistics, ML, neural networks, game theory and psychology contribute without turning assumptions into facts?

### Data and evidence

- Preserved all original source files and CSVs.
- V2 reads raw matches/games, not v1's generated features or saved models.
- 906 series and 2,340 maps pass structural consistency checks. 153 other series summaries have no maps; 18 of those are tied/unfinished locally.
- Playable snapshot cutoff: May 17, 2026. Season 17 playoffs are missing from the map data.
- All eight teams' regular-season series/map totals match https://ph-mpl.com/s17/data checked November 29, 2026.
- Fine-grained map observations remain externally unverified; all per-map starting lineups are missing.

### Changes

- Built v2/pipeline.py with daily state boundaries, explicit feature inputs and shared replay/inference logic.
- Added five model candidates: team Elo, logistic regression, forest, boosting and small MLP neural network.
- Added convex blending fitted only on earlier-season forward predictions.
- Added version/hash metadata, per-fixture probabilities, metrics, calibration bins and series bootstrap intervals.
- Added historical team and hero-pattern reports with uncertainty and interpretation limits.
- Added tested mathematical helpers for series probability and a supplied zero-sum payoff matrix.
- Added research and data evidence notes, plus future note-maintenance instructions in v2/AGENTS.md.

### Evaluation design

Rolling seasons 10–16 develop the blend. Each model trains on earlier seasons and remains fixed during its evaluation season; historical features incorporate outcomes after each date completes. Season 17 is a reused diagnostic because v1 already examined it. No latest-season parameter or weight search was performed. A deployment fit uses all available maps after scoring, but is not used for reported historical scores.

### Results

On 134 Season 17 regular-season maps:

| Model | Accuracy | Log loss |
| --- | ---: | ---: |
| Elo | 67.16% | 0.6230 |
| Logistic | 70.15% | 0.6067 |
| Forest | 68.66% | 0.6131 |
| Boosting | 67.91% | 0.6131 |
| Small neural network | 69.40% | 0.6178 |
| Ensemble | 69.40% | 0.6105 |

Ensemble series-bootstrap accuracy interval: approximately 61.1%–77.1%. This is uncertainty conditional on the available fixtures, not a forecast of next-season accuracy.

Across seasons 10–16, unweighted mean season accuracy is 58.87% for the sequential ensemble versus 61.12% logistic and 61.04% neural. Mean season log losses are 0.6603 ensemble and 0.6581 neural. Therefore the ensemble has not established superiority. The component settings and weights remain recorded rather than altered to hide this result. See metrics.csv for each season.

### Verification

Seven behavioral tests passed: quarantine of inconsistent series, future-outcome invariance, input-order invariance, same-day cross-series isolation, live series-state validation, model symmetry/convex blending, and mathematical helper correctness. See tests.py for exact assertions. V1 models were not loaded. Python, package versions and input hashes are recorded in outputs/run.json.

### Interpretation and limits

There is useful historical predictive signal. The current data does not support claims about individual player psychology, true starting-lineup strength, current team weaknesses, or optimal drafting. The small neural network is an actual trained candidate; LSTM, transformer, graph network, MCTS, CFR and RL are documented research extensions, not completed predictors. Psychology is a measurement/research design layer, not a made-up probability adjustment.

### Next falsifiable questions

1. Does a fresh dated fixture set preserve the observed logistic/ensemble performance?
2. Does verified roster continuity improve forward log loss beyond team history?
3. Does post-loss draft predictability explain errors after adjusting for opponent and side?
4. Does a draft model trained only on earlier patches improve post-draft forecasts?
5. Does any extra model improve a predeclared future evaluation enough to justify its complexity?

No source data was silently repaired, no deployment was published and nothing was pushed to GitHub.

### Final checks

Game 1 and later-map inference both ran successfully from the saved full-data bundle. Later-map inputs now reject missing or contradictory previous-winner information. The behavioral suite was rerun after this validation change; its transcript is saved in outputs/TEST_RESULTS.txt. No evaluation settings were changed in response to the latest-season score. Source-code and note hashes are saved in outputs/rebuild_manifest.json.


## 2026-11-29 — Source recovery, patch audit and controlled series experiment

Question: Can more complete source data and historical form, matchup, rest and roster information improve pre-series probabilities? How should patch changes be represented without inventing deployment dates or weights?

Changes: preserved raw CSVs; recovered 779 source-reconciled series S7–18, 341 observed scoreboards and 3,410 participant slots through October 25. Stored provenance, checksums and all draft conflicts. Excluded unresolved Season 6 and the known conflicting roster map. Map winners stay unknown. Reviewed all 109 legacy patch rows and ten full official articles; retained secondary transcription conflicts and a 111-version coverage index. Exact tournament assignments remain zero. Added scoped patch admission/exposure functions, a separate series ablation pipeline, six behavioral tests and learning reports.

Design: fixed mirrored standardized logistic regression, C=.2, rolling Seasons 12–18 trained only on earlier seasons; daily frozen feature state, recent form over five active dates. Added factor groups sequentially with saved probabilities, correlations, coefficients and paired bootstrap log-loss comparisons. S18 is retrospective development evidence, not an untouched or prospective test. No test-season weight or parameter search.

Result: see outputs/series_research/RESULTS.md for regenerated exact scores. Added factors do not establish a clear log-loss improvement over rating. The initial patch gate test exposed a DataFrame column/method name collision (`mode`); bracket-based column access fixes it, with the test retained. Original seven map tests passed previously; six new source/timeline/patch tests are recorded separately. No verified patch feature or invented lineup was fitted.

Limits: one-source reconciliation is not independent certification; old branding and franchise continuity remain imperfect; 341 map winners unresolved; source discrepancies retained; full historical patch coverage incomplete; no measured psychology; bootstrap does not fully model team serial dependence; no prospective forecast has been made. The original May 17 map bundle remains unchanged. New notes include explicit unfinished controls and next collection priorities.


## 2026-11-29 — Finish recoverable gaps and strengthen confirmation

Question: Can the 341 missing map labels, older archive disagreements, partial patch records and unfinished controls be resolved with attributable evidence?

Data: recovered 166 explicit S17 sequences from MLBB Meta Advisor and three March 22 labels from agreeing press/result reports; recovered all 172 S18 labels, sides, bans and durations from attributed Liquipedia-derived MLBBDex cache. All 341 sequences reconcile to official fixture scores. All 344 S18 team-map pick sets match by formatting (311) or explicit alias candidates (33). Preserved source lineage and exact Git blob hashes. Retrieved 340 patch index entries, 18 detailed records, 134 sections and 1,029 hero-change rows. Collected 51 registered S18 roster slots with roles/status, distinct from actual starting participants.

Season 6: recaptured all 73 official schedule rows and preserved the transfer checksum. Sixty-seven agree with legacy results; six archive errors/nonstandard scores resolve to original results using contemporary reports. Saved all observations, disagreements and resolutions separately. The extended dataset has 852 series; the main experiment remains the frozen 779 S7–18 fixtures.

Methods/results: ran 40 full winner-shuffle replays across rolling S12–18 for all five fixed feature groups. Mean shuffled accuracy is approximately 50%. An isolated outcome-leak positive control reaches 100% and is excluded from actual models. Added latest-season week and earlier-season block bootstrap intervals; extra factors still have no clear log-loss improvement. Added S6-history, history-reset and missing-roster sensitivity variants with no latest-season selection. Generated an eight-team S18 evidence report. Fitted a separate current-historical series rating model through October 25 with hash checks, outcome-free scenario queries and actual-time append-only forecast/outcome commands. No real prospective forecast was manufactured.

Validation: ten research tests pass, including transfer hashes, winner/series reconciliation, S6 resolution preservation, assignment known-time gates, future information isolation, query perspective reversal and ledger backdating/duplicate protection. Existing map pipeline and its original May 17 bundle remain preserved. A hypothetical CLI scenario verified inference without creating a forecast record.

Remaining blocks: zero exact tournament-confirmed patch assignments; one contradictory secondary patch claim; most historical patch versions still index-only; two official hero placeholders and one conflicting source map; comprehensive S1–5 verification unavailable; real prospective performance requires future events. Sources and retrieval limits are documented in FOLLOWUP_REPORT.md and external/dex/NOTICE.md. No source values were silently overwritten and no current mental-state claims were invented.


## 2026-11-29 — Restore continuation and corroborate S5 scores

Question: Can the restored broadcast evidence be linked to original v2 observations, and can contemporary reporting narrow the S1–5 gap without hiding date or source errors?

Changes: restored the exact prior continuation ZIP (SHA256 598cba12b34dc998fc2cb74b188d8a1c3f093366b011cac56f5aefeed732e3f1). Added 52 scoped S5 report claims, five date disagreements, a read-only review command and eight integration tests. Linked two Khaleed candidates to the actual raw Tracyy blank slots; retained April 18 map quarantine and all nine team-level hero observations. Added a report and updated the research guide.

Split/results: no model was fitted or evaluated. All 52 distinct S5 score claims agree with original oriented scores, covering 42 regular-season series and ten playoffs. Three opening-week scores remain unreviewed. Exact event dates remain uncertified by this pass; Esports Charts disagrees with all five original opening-week dates. Eleven caption consistency checks pass. Protected raw/training/patch-input hashes are unchanged. Eight integration tests and ten existing research tests pass.

Limits: score corroboration is not full map, lineup, date or patch certification. Some score claims derive from complete BO3 game narratives and are marked. Weekly recaps contain wording/order mistakes, so exact days are not inferred from prose order. Two hero candidates are caption-grade, not visually certified; no pre-series mental-state measurement or known-at time is invented. No rows or patch features were added to training; no prospective result was created.


## 2026-11-29 — Primary S2 bracket recovery and battlefield context gate

Question: Are early playoff fixtures missing entirely, and can patch research account for system/terrain changes without leaking a later battlefield reveal?

Data/code: read both official S2 playoff reports and saved ten round-level claims, corroborating all nine existing scores and exposing the missing Cignal 3–1 Bren grand final. Added an S4 contemporary 3–2 final claim with unresolved missing-versus-misrecorded status. Preserved raw records. Added primary developer and league announcements about 2025 battlefield variants, keeping scope, exact patch and fixture availability separate. Added bracket_completeness.py, forecast_context.py and seven tests. Updated report and guide with source links and limitations.

Split/result: no model fitted or evaluated. Two claimed grand-final scores have no original score representation; S2 source round count confirms one missing series. S5 remains 52/55. Seven new tests pass; no existing pipeline path changed, so the previous eighteen tests were not repeated. No exact tournament patch assignment or map-context training row was admitted.

Limits: S4 original round is not certified, so no automatic correction or insertion. Primary general announcements cannot identify a PH fixture's build/variant or a known-at timestamp. Random selection is not evidence of uniform probabilities. Conditional scenario calculations are illustrative mathematical helpers, not measured model improvement. The three S5 opening scores, primary dates, most S1–4 fixtures, disputed VOD frames and prospective performance remain incomplete.


## 2026-11-29 — Materialize the source-backed S2 playoff repair

Question: Can the verified S2 reports yield actual reusable repaired series/map tables rather than only a missing-fixture warning?

Changes: saved ten manually read primary winner sequences and recover_s2_playoffs.py. Generated ten curated series and 26 ordered map outcomes with distinct source-round keys, nine original series links and one missing-final recovery. The original games.csv contains no S2 maps, so no existing raw map winners were independently confirmed. Unknown sides, drafts, players, duration, patch and exact availability times remain blank. Season-specific identity keys keep competing Aether Main and Bren distinct. Added S4 retrospective round support and a rejected snippet interpretation to a separate source decision file.

Design/results: no model fit or new train/test split. The outcome-only S2 playoff subset is complete relative to the two official reports, while regular-season coverage remains incomplete. All reported sequences reconcile to final scores and valid BO3/BO5 stopping rules. Eight new recovery tests pass, including synthetic conflicting-original preservation, lineage, rematches, deterministic recovery and untouched inputs. Raw/frozen data hashes remain unchanged.

Limitations: narrative-source verification is not video-frame certification. Playoff selection is not representative of the whole season. Local source-round keys are not official IDs; event dates are not exact end/known-at times. No automatically merged cross-season identity, new benchmark score, exact tournament patch assignment or prospective track record is claimed.


## 2026-11-29 — S4 graded supplement and consolidated evidence inventory

Question: Can the attributed S4 final be saved as inspectable outcome observations without falsely repairing an unresolved original row, and how broad is the original map shortfall?

Changes: saved one contemporary-reported S4 3–2 final and five map-winner observations inferred from its reverse sweep, explicitly retaining secondary/inferred grade and no automatic legacy merge. Added evidence_inventory.py, canonical data_catalog.csv, season-level raw coverage and eight behavioral tests. Consolidated current status in STATUS.md, streamlined README while archiving the preceding version, and corrected the protocol's stale statement that already completed controls were unfinished.

Results/split: no model fitted or evaluated. Original score totals imply 339 absent map rows across 151 series (S1 106, S2 125, S3 108); this excludes entirely absent fixtures and is conditional on raw score labels. Existing S4 rows are internally count-consistent despite the absent grand-final score. Combined source-scoped map observations now number 372 with separate grades, not a new training sample. Eight new tests pass. Original/frozen inputs remain unchanged; no old final row was replaced.

Limits: reverse-sweep order is an inference from a contemporary report, not individually inspected frames. Source repetitions may share prose/lineage. Raw shortfall counts do not certify tournament completeness or equal the remaining gap after supplements. S4's original 2–1 row still needs round adjudication; S5 scores/dates, historical patch coverage and genuine prospective performance remain incomplete.


## 2026-11-29 — Fix runtime contracts and Philippine-day forecast boundary

Question: Does the executable pipeline reject malformed targets, unrelated roster evidence and ambiguous information times, and do forecast cutoffs use the league's calendar?

Changes: added shared validation for finite integer scores, ISO event days, timezone-aware timestamps and usable source URLs. Series construction now rejects tied/unfinished binary targets, duplicate canonical/source fixture keys, nonboolean query flags and malformed dates; participant history requires fixture/date/team linkage. Patch admission rejects missing source URLs and timezone-naive known-at values. Forecasts reject invalid event inputs and same-team ledger records before writing, normalize timestamps to Philippine dates, and fingerprint the shared helper. Map/probability helpers reject fractional state inputs. Archived old source modules and the series bundle; refreshed the series baseline on the same data/settings.

Validation: thirteen new runtime regressions, ten research tests and seven original map tests pass (30 total). Full feature-frame parity against the old implementation holds for all 779 valid fixtures; all 3,410 existing participants remain correctly linked. Refreshed versus archived model probabilities have maximum absolute difference 0.0 across all 779 rows. A hypothetical inference call succeeded without ledger writes. Original/frozen CSV hashes unchanged; real ledgers remain empty.

Limits: no new train/test experiment or measured accuracy improvement. Guarding invalid inputs does not certify source claims or resolve the remaining missing fixtures/patches. Exact known-at evidence remains a collection requirement. Old malformed or naive-time API inputs now fail and callers must supply valid contracts. The historical cutoff is still October 25, not a live update.


## 2026-11-29 — Reliable ledger appends and prospective scoring

Question: Can ordinary CSV formatting damage saved predictions, and can repeated forecasts or unresolved outcomes inflate an apparent track record?

Changes: validate full CSV schemas, row widths and unique IDs under file locks; repair missing trailing newline before append; reject malformed content without rewriting it. Added read-only evaluation with explicit time/provenance checks, earliest-forecast selection per exact fixture group, perspective-aware contradictory-result exclusion, pending/invalid counts, Brier/clipped log loss, accuracy, calibration bins and a constant-50% baseline. Added a visible legacy warning to the root README because its absolute leakage and real-world accuracy claims are not established.

Validation/design: 12 synthetic ledger regressions, 13 runtime tests and 10 research tests pass (35 total). No new split or accuracy experiment. Refreshed only the series baseline dependency manifest on the same 779 fixtures/settings; maximum probability difference from the archived previous bundle is 0.0. Protected CSV hashes and original map bundle are unchanged. A hypothetical inference smoke check succeeds without ledger writes. Real ledgers remain empty and evaluation reports null performance metrics.

Limits: local timestamps, URL strings and hash formats are not independent source/publication verification. Stable official fixture IDs, reschedule/alias adjudication, independently captured information times and complete future outcomes remain necessary. No uncertainty interval or causal, psychological, betting or model-superiority conclusion is established.


## 2026-11-29 — Unified report-only data-admission gate

Question: Which source-scoped observations are already counted, contradictory or incomplete, and can all admission decisions be inspected without silently changing the frozen experiment?

Changes: added data_admission.py, row-level decisions/source lists, complete layer counts and pinned baseline fingerprint. Checks series identities/labels, map-to-series sequence consistency, season/date/team participant linkage and output isolation. Supplemental and patch evidence have no automatic promotion path. Preserved semicolon-separated source attributions as separate parsed URLs and original fields. Updated learning guide, README and current status.

Results/design: 5,476 mixed observation rows across 11 layers: 779 retained baseline, 779 duplicate views, 3,860 review-required, six S4 quarantined and 52 corroborating S5 claims. These are different units, not independent match counts. Both registered patch layers have zero rows. Seventeen new behavioral tests pass, including deterministic inventory, frozen-file drift rejection and untouched input bytes. No new split, model fit or accuracy experiment; no prospective record. Both saved model bundles and protected raw/frozen inputs remain unchanged.

Limits: report-only means existing training loaders do not automatically consume the report. Registered layers are not complete tournament history; structural consistency and valid URL formats do not independently verify sources. No actual missing-score, identity, date, patch or psychological evidence was resolved by this coding pass. Historical baseline retention is not prospective feature certification.


## 2026-11-30 — S5 opening source comparisons and draft disagreement

Question: Can contemporary result narratives and announcements resolve the outstanding S5 scores/dates, and do their map/draft details agree with raw rows?

Evidence/change: reread two Dugout opening-day narratives and the Gadgets Magazine February 21 announcement. Saved manually scoped winner sequences and eight partial team-draft mentions; added review_s5_opening.py, 18 comparison rows and admission-layer integration. Located two third-party video leads, but direct opens failed and no frames were decoded. Saved source URLs, metadata-only limitations and inaccessible-page outcomes; no unsupported score/date repair.

Results/design: five existing map winners corroborated, seven partial draft comparisons agree, one Geek Fam game-1 Granger-versus-raw-Claude disagreement. Two raw dates fall outside the announced opening weekend; three additional exact dates remain disputed. Announced plans/publication dates are not actual starts. S5 contemporary score coverage remains 52/55 with three scores unresolved. Seven new tests and 17 admission tests pass (24 total); protected CSV hashes and both model bundles unchanged. Admission now covers 5,494 mixed rows across 12 layers: 779 retained, 779 duplicates, 3,865 reviews, seven quarantined and 64 corroborations. No model fit, new split, accuracy experiment, exact patch assignment or prospective result.

Limits: contemporary reporting remains secondary and can contain mistakes. Existing maps are corroborated rather than newly recovered; partial draft agreement is not full lineup/side verification. Cannot decide whether the reporter or scraper caused the draft conflict. Source-dependent repetitions and inaccessible video metadata do not close the three result gaps.

## 2026-12-02 — Data gap fill: S4 final order, S5 opening scores, S1–S3 derived maps, S6 patch lead

Question: Can the open STATUS data items (S4 final conflict, three S5 scores, 339 S1–S3 maps, tournament patches) be closed or narrowed with attributable sources?

Evidence/change: web sources via a fetch tool (Liquipedia and escharts were unreachable). Appended two S5 claims to data/evidence/s5_contemporary_score_claims.csv (Dugout 2020-03-01 for Blacklist–STI; GosuGamers match page for ONIC–Execration), both with date concerns. Added per_game_support and corroborating_sources to the S4 claim JSON (ungeek, arkadymac) without changing its grade or merge status; full notes in data/evidence/s4_grand_final_followup.json. New derive_s1_s3_map_winners.py writes data/curated/s1_s3_score_derived_map_winners.csv by enumerating every map sequence consistent with the declared score and existing maps. New s2_regular_season_map_observations.csv (ESPN 2018 week 4) and data/patches/tournament_assignment_candidates.csv. Catalog entries added in evidence_inventory.py; continuation test count updated from 52 to 54.

Results/design: S5 54/55 scores corroborated; 233 of 339 S1–S3 map winners forced by score; S4 games 1, 2, 4, 5 now stated; one S6 patch candidate. 47 tests pass across continuation, inventory, S5 opening, admission and extension suites. No model fit, no training admission, no raw CSV change.

Limits: score-derived maps inherit any error in the legacy series score and add no draft or side information. GosuGamers is a secondary database. Contemporary S4 reports may share a press release. The candidate patch version is a guess. BSB–Omega and the S4 2–1 upper final remain open.


## 2026-12-02 — Merged pre-series training set, round 1: map-share Elo

Question: Do the newer evidence layers or new pre-series features beat the rating-only logistic baseline (S18 78.1%, log loss 0.4795) without selecting on S18?

Changes: added v2/merged_training.py and v2/merged_training_tests.py (new files only; no existing data, loader or bundle changed). Built outputs/merged_training/merged_training_set.csv (904 series): 779 frozen S7–18, 73 extended S6 (history only, review-required, six contemporary-report scores flagged) and, in one variant, the then-52 S5 score-review rows (history only). Guesses are flagged per row: S5 dates are legacy dates, not certified; Blacklist International→blck, Bren Esports→bren and SGD Omega→omg are name-variant links. S2 playoffs (season-scoped keys), the quarantined S4 final, S17–18 map-order labels and the empty patch layers were not used; reasons are in layer_ledger.csv. Candidates: map-share Elo (K=24, updates on share of maps won), cumulative map share, hero-pool breadth (S17–18 only), form, and S5/S6 history.

Split/protocol (fixed before results): same C=0.2 mirrored logistic; train on earlier seasons, test S12–S18; decide on pooled S12–S17 log loss (384 fixtures); S18 reported as a reused diagnostic only. Fixture bootstrap 95% intervals.

Result: map-share Elo alone beat series Elo in all seven seasons: S12–17 0.5975 vs 0.6074 (Δ −0.0099, interval −0.0178 to −0.0017); S18 0.4682 vs 0.4795, accuracy unchanged at 78.1%. Map share, hero pool, form and S5/S6 history showed no clear development-season gain. Five tests passed.

Limits: retrospective; S18 reused; five candidates compared. The hero-pool feature cannot be judged (training coverage only in S17). After this run, the "Fill v2 data gaps" thread extended s5_score_review.csv to 54 rows; the round-1 S5 variant reflects 52 rows and the S5 row-count test now follows the file.


## 2026-12-02 — Merged pre-series training set, round 2: recent over/under-performance

Question: Following Frenx's point that "pick the higher-rated team" is too simple, can any feature add to map-share Elo on development seasons?

Changes: added v2/merged_training_round2.py and one leakage test (six tests pass). Outputs are in outputs/merged_training/round2/ (ROUND2.md, summary.csv, metrics_by_season.csv, predictions.csv, shuffled_label_control.csv).

Pre-registered rule: frozen S7–18 history; reference is map-share Elo; pass requires lower pooled S12–17 log loss, a bootstrap 95% interval below zero and at least 5/6 seasons improved. Constants fixed in advance: last 5 series, 25% season regression, boosting depth 2, learning rate 0.05, 150 iterations, minimum leaf 30. Nine candidates.

Result: only "recent over/under-performance" passed. This is the mean of actual map share minus the rating's expected share over each team's last five series. Map-share Elo plus this residual gave S12–17 0.5861 vs 0.5975 (Δ −0.0114, 95% −0.0191 to −0.0038; 99.4% interval for nine candidates −0.0223 to −0.0007), 6/6 seasons better. S18 diagnostic: 79.7% and 0.4654. Its correlation with rating is 0.24; plain form correlates 0.64 and did not pass. Season regression, form, head-to-head, rest, early-season uncertainty, all-feature logistic and all-feature gradient boosting failed; boosting was worse in 4/6 seasons. Shuffled-label control (20 repeats) gave log loss 0.66–0.69 against 0.598 real. Shuffled accuracy averaging 61% reflects the alphabetical matchup ordering base rate (team a won 54%), not leakage.

Limits: retrospective; two rounds have searched 14 candidates on the same seasons; the multiplicity adjustment covers round 2 only. The gain is mostly in probability quality rather than accuracy. Needs genuine prospective logging alongside the old rating.


## 2026-12-04 — Audit fixes to merged training (no selection rerun)

Question: An external audit (Codex, with Frenx's permission, on snapshot SHA256 c237c796…07c2) reproduced the round-1/2 results and found that `extra_features()` accepted hero observations not linked to an admitted fixture. Does fixing that change any valid historical result?

Changes: `extra_features()` now applies `series_research.linked_observations()`. Added `test_unlinked_observations_change_nothing`, which fails on the old code and passes now. The ledger reads row counts from the files. Added `--dataset-only` to rebuild the merged set and ledger without fitting. Added S5 links for the two gap-fill rows: "Blacklist Intl." → blck (exact S6 name) and "STI e-Olympians" → S5 "STI" (flagged guess). Added `audit_parity_check.py`.

Results: all 3,410 real observations link, so features and predictions match saved outputs within 1.2e-16 for every round-1 frozen/+S6 model and every round-2 model, including boosting. The merged set now has 906 series (S5 54 rows; 60 flagged). Seven tests pass. No model selection was rerun; summary, metrics and prediction outputs and the saved bundles are unchanged, so the "+S5 & S6" round-1 metrics still reflect 52 S5 rows.

Audit note (from the auditor, not rerun here): an exact whole-season bootstrap over all 6^6 resamples gives a round-2 development interval of −0.0168 to −0.0059. That is still conditional on six exchangeable seasons and not adjusted for selection.


## 2026-12-04 — Codex independently verified the scoped owner repair

Downloaded the original snapshot and reproduced three models across S12–18. Development paired loss delta -0.01138947; all six development seasons lower, conditional season-bootstrap interval [-0.01683358,-0.00594535]. S18 is 51 versus 50 correct, reused diagnostic. Original six model plus 47 evidence tests pass. Verified 339 derived rows and found three keys shared with the separate S2 observation layer; no raw overlap or training admission.

A synthetic unrelated-fixture probe exposed exploratory hero linkage contamination. Claude supplied a ten-file repair; seven model tests now pass and real features remain exactly identical. Independently verified all round-2 logistic probabilities to 1.2e-15. The saved boosting ablation differs by up to .06487193 under this runtime; cause unresolved, not a repair regression, and archived predictions preserved. The parity helper does not assert tolerances, so its successful exit is not itself numerical proof. Raw/curated evidence and saved model bundles unchanged. The new 906-row exploratory dataset is distinct from archived S5-history metrics built with 52 S5 rows. See CODEX_CLAUDE_AUDIT_2026-12-04.md and the JSON receipts for checkpoint hashes, test results and limits. No candidate re-selection or prospective claim.


Owner runtime clarification: Claude reports original fits used Python 3.13.18, NumPy 2.5.3, pandas 3.0.5, scikit-learn 1.9.1 and SciPy 1.18.1, not the requirements.txt pins. Cross-runtime boosting parity is unestablished; source runtime details are in the owner RUNTIME.txt.


## 2026-12-04 — Audit whether the dataset is factually supported

Question: Are the labels and fields legitimate evidence for the intended prediction task, independently of model metrics?

Changes: reread official displayed match results for eleven seasons and saved 715 structured source observations with URLs/retrieval references. Added a score-blind source comparator, full raw/frozen structural audit, draft-anomaly list, input fingerprints and a field-by-field legitimacy report. Tried S8 archive and schedule; no usable fresh match table, so its 64 fixtures remain not rechecked. Reopened Blacklist–STI contemporary report, supporting its score without repairing its date.

Results/design: 715/715 retrieved primary displays agree with frozen team codes, month/day and scores, covering 715/779 frozen fixtures. No duplicate frozen/raw fixture or map identities, orphan raw maps, or completed map/parent-score conflicts. Raw data have 339 missing map rows across 151 series, 11 malformed/non-unique hero sets, empty roster evidence on all 2,340 maps, and midnight timestamps on all 1,059 raw series. Separate participants have two blank heroes and one map with conflicting source drafts. Confirmed patch assignments remain empty. Three new candidate layers are not registered in the report-only admission inventory. Six audit-behavior tests pass. Input files and saved models unchanged; no fitting, new accuracy claim or data repair.

Limits: primary agreement covers displayed month/day/team codes/score, not systematic original-year, actual time, roster/player identity, draft, patch or historical known-at certification. Archive presentation may mix current labels/standings with historical matches; source errors remain possible. Stored checksums and software tests are not factual certification. Core series outcomes are credible for bounded retrospective research; the whole project is not a complete verified dataset.


## 2026-12-04 — Enforce field-quality controls without inventing repairs

Question: Can the dataset audit's weaknesses be prevented from silently influencing new features while preserving legitimate outcome history?

Changes: added evidence_quality.py with strict draft shapes, source-conflict holds, actual-roster/exact-time ineligibility views, complete-map participant filtering and an evidence-based priority queue. The merged hero helper now uses complete maps by default, with explicit legacy-reproduction mode. Registered three omitted candidate layers and the 715 primary comparisons in data_admission.py. Parent-score validation keeps 233 forced maps derived-only and 106 orders unknown; overlapping observed/derived evidence is flagged. Archived the preceding helper/table/ledger and refreshed the 906-row exploratory feature table only, with a new policy/dependency manifest.

Results/design: 14 raw draft feature exclusions (12 structural, two disputed); 338 complete historical maps / 3,380 participant slots. Admission now includes 16 layers / 6,555 mixed records, with no new training admission. The 420 priority tasks describe required evidence, not completed repairs. Ten new quality tests, 17 admission tests, seven merged-model tests and six source-comparison tests pass (40). Non-hero features identical; selected candidate probabilities differ from saved predictions by at most 2.22e-16 across S12–18. Three exploratory hero-pool rows change; no model-selection or new accuracy experiment. Raw/curated inputs, saved bundles and archived prediction/metric outputs are preserved.

Limits: source recovery, actual rosters/timestamps, 64 S8 fresh rechecks and exact patches remain unfinished. Structural eligibility does not certify factual truth. The old exploratory hero metrics remain tied to their old policy; no improvement is claimed for the new filter until a separately designed evaluation.


## December 4, 2026 — Evidence-recovery follow-up
Question: corroborate S8 and recover blank S17 heroes. Added offline source parser, source captures, narrative-claim follow-up and queue progress view; no model split or fitting. S8: 54/56 secondary-table agreements; two conflicts have reporting supporting existing scores. Eight playoffs outside table scope. S17 original page still has two blank Tracyy hero cells. Four behavioral tests pass; protected source hashes unchanged. Primary-result rechecks and missing-hero tasks remain open. See EVIDENCE_RECOVERY_2026-12-04.md.


## December 4, 2026 — S8 resolution update

Question: resolve uncovered S8 playoffs. Added ten source-captured narrative claims (eight playoffs + two regular-season follow-ups), source-anchor/date validation, a 64-series corroboration ledger, admission of claims as corroborations only, and scoped queue resolutions. Split: no model experiment. Result: 8/8 playoffs agree; 64/64 series have contemporary support, 64 result tasks closed through the queue's stated alternative-evidence route. Two contradictory table claims quarantined, baseline untouched. 48 checks pass. Limits: official full results-table retrieval still unavailable; 356 other priority tasks open. See S8_RESULT_RESOLUTION_2026-12-04.md.


## December 4, 2026 — Administrative-outcome correction

Question: are empty S9 drafts missing data or unplayed games? Contemporary sources support a no-show default award. Added administrative-result evidence, default competitive-history filtering, raw-map exclusion, source/fingerprint guards and explicit archived reproduction mode; refreshed the dataset only. Fixed existing candidate comparison on identical S12–17 development and S18 reused-diagnostic fixtures: max probability change 0.00700187, two winner calls changed; development log-loss change +0.000506. No candidate/hyperparameter selection. 88 relevant checks pass; original inputs, archived metrics and bundles preserved. Two tasks close as not applicable; 354 remain. Known-outcome-only review, not a universal forfeit census. See ADMINISTRATIVE_OUTCOME_CORRECTION_2026-12-04.md.


## December 4, 2026 — Corrected baseline retrain

Question: can the corrected baseline be retrained and reloaded reproducibly? Added versioned no-overwrite training, accurate used/source row counts, exact training-feature membership/hash and runtime metadata. Trained the fixed Elo reference on 778 series; excluded one no-play award. Independently rebuilt features/refitted estimator: prediction delta 0.0. Historical evaluation uses earlier-season fits on S12–17 reused development and S18 reused diagnostic, unchanged fixtures: S18 50/64, log loss 0.479614. No hyperparameter/model selection; selected map-plus-residual candidate is a separate artifact. 55 targeted checks pass; 49 pre-existing protected files and real ledgers unchanged. Source/input snapshots accompany the version. Limits: not a new untouched test, no prospective results, remaining data tasks unchanged. See CORRECTED_BASELINE_RETRAINING_2026-12-04.md.


## 2026-12-04 — Handoff verification, status consolidation and disputed-draft review

Question: does the Codex handoff snapshot verify, what is its current state, and can the 12 open draft reviews and three participant-map reviews be resolved from original sources?

Verification: archive SHA-256 aa981ae9…aec5d matched, and 391/391 files matched the handoff manifest. Recreated the recorded runtime exactly (Python 3.14.4, NumPy 2.4.5, pandas 3.0.3, scikit-learn 1.8.0, SciPy 1.17.1; beautifulsoup4 4.15.0 added because recovery_review_tests imports it). Reference bundle hash matched. verify_retrained_baseline.py passed; its JSON and metrics regenerated byte-identically, and predictions differed by ≤2.2e-16, so the archived file was kept. All 16 behavioral test files passed. No retrain was repeated.

Changes: STATUS.md rewritten as a single current-state page. The previous append-style version is preserved in notes/archive/STATUS_BEFORE_CONSOLIDATION_2026-12-04.md. Added DRAFT_PARTICIPANT_REVIEW_2026-12-04.md and outputs/draft_review_2026-12-04/review_register.csv (15 items, sources tried, decisions). No raw, curated, queue or model file changed.

Result: 0 of 15 resolved; all remain excluded. ph-mpl.com refused automated fetching via robots.txt, which was not bypassed. Liquipedia regular-season pages failed, and its main pages show playoffs only. For TNC–TWIS 2026-04-18 game 1, the official scoreboard's ten players appear on no other S17–S18 map, and two of them were listed on an MDL PH development roster in 2024. This suggests a misattributed scoreboard but does not corroborate the legacy draft. RORA–TWIS blanks remain unresolved; the Khaleed caption candidates stay candidates.

Limits: internal roster consistency is not source proof. The 2024 roster article is not dated evidence about April 2026. Next evidence: official match pages saved by a person, Liquipedia match details, or decoded broadcast frames.

Follow-up (same day): with Frenx's approval, ph-mpl.com, liquipedia.net and mlbbhub.com were added to the environment's allowed hosts. ph-mpl.com season pages are disallowed by its robots.txt and were not fetched. Liquipedia page requests were rate-limited (429/403) from the cloud IP; it requires API access for automation. MLBBHub S17 captures were saved with hashes in data/evidence/captures_2026-12-04/, with an offline parser in parse_mlbbhub_capture.py. They add no resolving evidence: TNC–TWIS game 1 and RORA–TWIS games 2–3 lack the Liquipedia draft data that MLBBHub attaches to neighbouring games. Still 0/15 resolved. Next: Liquipedia API with a registered client, or pages saved by a person.


## 2026-12-04 — Missing-map reconciliation and versioned candidate bundle

Question: (1) Which of the 339 missing-map tasks already have observed evidence, without double-counting? (2) Can the fixed map-share + residual candidate get its own reproducible bundle?

Changes (new files only): missing_map_reconciliation.py; outputs/missing_maps_2026-12-04/; data/evidence/s2_espn_map_claims_2026-12-04.csv (one ESPN game-1 claim plus one with a date concern); candidate_bundle.py; outputs/series_research/models/map_share_residual_v1_2026-12-04/; offline_progress_tests.py; notes/OFFLINE_PROGRESS_2026-12-04.md.

Results: 28/339 tasks now have observed outcome or order evidence (16 agree with forced winners, 11 supply order, 1 order completed from one observed game plus the score), with 0 conflicts. The S2 grand final is absent from the legacy table and was kept separate. The candidate bundle trains on 778 played-only series. Refit difference is 0.0, symmetry error 0.0, and walk-forward parity with the archived fixed-candidate predictions is 2.2e-16 (S12–17 log loss 0.5866; S18 51/64, 0.4656). Seven new tests pass in the recorded runtime. No selection, no training-label admission, and the reference default is unchanged.

Limits: narrative observations are secondary or league-narrative grade, without participants or drafts. ESPN and Inquirer recaps covered few of the open series. All metrics are retrospective on reused seasons; no prospective validation exists.

## December 4, 2026 (afternoon) — fixed feature protocol and Liquipedia fetcher

- Wrote and hash-locked `notes/FEATURE_PROTOCOL_2026-12-04.md` (sha 24b53d67…) before writing `feature_protocol_run.py`. It tested three pre-listed features one at a time against `map_share_residual_v1`, with a Bonferroni fixture bootstrap, a season-block bootstrap and a 5-of-6-seasons rule. **None passed.** The results file refuses reruns.
- Added `liquipedia_slow_fetch.py`, which uses Liquipedia's free api.php with an identified User-Agent, a 15-second delay, 50-title batches, resumable state, and an hour-long back-off that stops after 3 blocks. A single test request from the cloud returned 429 (Liquipedia blocks datacenter IPs), so the script is meant to run on Frenx's computer. No proxy or IP rotation.

## 2026-12-04 (evening) — ambitious-methods round, ceiling and pattern tests

Question: Frenx asked to stop treating ~67% as a ceiling and try different methods, including team play-style/matchup patterns and roster events. All new files are in `research/2026-12-04_ambitious/` (README there has the full table). No existing file, bundle, raw or curated layer was changed; the default model is unchanged.

Data: built map-level history for all 778 series (2,053 maps) by linking legacy `games.csv` maps to verified series with exact score agreement (650/650 S7–S16 linked series, 0 mismatches) plus curated S17–S18 map results. Legacy drafts and registered rosters are secondary, used for research only, not admitted as training labels in the main pipeline.

Method: one pass over matchdays; each model sees only earlier days. Rolling-origin nested tuning on S9…s−1; calibration on seasons before s. Baseline reproduced exactly. 13 candidates vs baseline with fixture and season-block bootstraps plus Holm correction.

Results (S12–17): Kalman map ratings with a season-start uncertainty bump 68.8%, log loss 0.5889 (Δ −0.0185; season-block CI excludes 0, Holm p 0.57). Player roster carry-over, meta/draft, style-matchup and how-they-win features, blade-chest intransitive matchups, ensembles and an MLP did not beat Kalman. Ceiling from a luck-vs-skill decomposition: ≈71% series / 65% maps on S12–17. Pair-specific matchup residuals do not persist (next season r −0.007; within season r 0.008). Winning a map predicts the next map +3.6 points beyond pre-series ratings. Post-draft model adds nothing beyond ratings.

Limits: S12–17 and S18 are reused windows; no correction was significant after Holm; legacy data secondary. Suggested next: make Kalman map ratings a versioned research candidate under the fixed protocol, and build an in-series (after game 1) live model.

Follow-up (same evening): Frenx's game-duration ideas (average win/loss time, fast-win share, late-game win rate, early×late interaction) tested one at a time on top of Kalman in `research/2026-12-04_ambitious/duration_test.py`. S12–17: all within ±0.004 log loss, no gain. S18 hints (loss time −0.020) not supported by S12–17; not adopted. Fast wins correlate with strength (r −0.45) but ratings already capture it.

## 2026-12-04 (late evening) — Kalman research candidate, live model, forecast readiness

Frenx said to proceed with the suggested next steps.

- `kalman_candidate.py` + `kalman_candidate_tests.py` (new): versioned research candidate `kalman_map_v1_2026-12-04` (JSON bundle, no pickle) under `outputs/series_research/models/`. Frozen settings q=0, bump=0.4, v0=0.8 (the rolling-tuning choice for S15–S18), calibrator trained on S7–S18 walk-forward scores. `verify`: refit diff 0.0, state diff 0.0, parity with the research run on S15–18 3.3e-16, passed. Refuses to run if code, inputs or bundle hashes change. Default model unchanged.
- Live model: `research/2026-12-04_ambitious/live_backtest.py`. Updating ratings after each map helps slightly on S12–17 log loss (0.4927 → 0.4867) but not on S15–18. Momentum term ~0 after updating; not used (fixed at 0 in the candidate).
- Forecast readiness: `notes/FORECAST_READINESS_2026-12-04.md`. Kalman candidate has its own ledgers (pre-match and live), duplicate-fixture refusal, future-only timestamps, https sources. Tested only against temporary ledgers; no real ledger row was written. No PH team plays the M8 Wild Card (Dec 17–20); Aurora and Falcons start in the Main Stage Jan 3, so only rora–flcn meetings are forecastable before S19.

Clarification (same night): the live "≈75%" is pooled over all in-series states. Right after game 1 it is 79.7% on all 384 S12–17 series (vs 68.8% pre-match on the same series); at open states after game 2 it is 64.8%. Added to the research README. Research summary doc written for Frenx (Claude Doc, not in the repo).

## 2026-12-04 (night) — multi-league import, step 1 (MLBBDex mirror)

Question: Frenx agreed to expand beyond MPL PH (MPL ID/MY/SG, MSC, M-series) for cross-league player ratings and league offsets learned from international matches. First step: a parser and checks on the data we already have, while the full Liquipedia fetch waits for Frenx's go on his Mac.

Changes (new files only): `multi_league_import.py`, `multi_league_tests.py`, `data/multi_league/dex_2026-12-04/` (README there). Reads the hash-checked dex mirror; no existing file, curated layer, ledger or bundle changed.

Results: 319 played series and 804 maps across MPL ID S18, MY S18, PH S18, MSC 2026 and M7, every map with winner, side, duration, 5 picks and bans per team. 3,542 checks; series score equals map wins in 319/319; all teams are registered participants; no unknown hero names; dex bracket scores all found in the pages. Independent check: MPL PH S18 matches our official fixture set on all 64 results (21 dated rows on the official date; 43 undated rows by pair+score). 87 players are registered in 2+ of these tournaments (name match only). 7 tests pass.

Flags left as found: undated series (PH S18 43, M7 12); MSC 2026 summary says 54 series vs 50 in pages (maps agree at 110).

Limits: one season per league; mirror shares Liquipedia lineage; player identity by name only. Next: a Liquipedia api.php wikitext adapter producing the same schema, then compare it row by row with this layer.

## 2026-12-05 — multi-league import, step 2 (Liquipedia api.php cache)

Question: turn the Liquipedia pages fetched on Frenx's Mac (Frenx said go) into the same series/map layer as step 1, and measure how complete and correct it is.

Fetch: `liquipedia_slow_fetch.py` on Frenx's Mac via Remote Control, 15 s delay, identified User-Agent; 582 titles discovered (ID 97, MY 71, MY/SG 35, SG 66, PH 104, MSC 113, M1–M7 96), 568 saved, 19 redirects, 1 not returned (M6 Showmatch), no 429/403. Mac Python needed SSL_CERT_FILE pointed at certifi. One connection reset crashed a run; fixed in the script (ConnectionError now waits and retries like other network errors). Cache stored as `data/external/liquipedia/liquipedia_cache_2026-12-04.zip`.

Changes (new files only, plus that one-line fetcher fix): `liquipedia_wikitext.py` (Match2 parser), `liquipedia_import.py`, `liquipedia_import_tests.py`, `data/multi_league/liquipedia_2026-12-05/` (README there). No curated layer, ledger or bundle changed; nothing admitted to training.

Results: 5,180 played series and 11,460 maps (all stages). Main stages: MPL ID 1,262 series, PH 1,131, MY 751, MY/SG 340, SG 428, internationals 602. Independent check: MPL PH S6–S18 vs official — all 846 series found both ways (843 exact, 3 day+score with team-key ambiguity). Parser check vs the MLBBDex layer: exact on 4 tournaments; MSC 2026 +1 (third-place match missing from the mirror). Flags kept for review are listed in the README. 6 + 7 tests pass.

Limits: team identity across seasons is by Liquipedia key and still unresolved; PH S1–S3 and MY/SG S1–S5 are score-only; ambiguous timezones affect only within-day order. Next: fetch team templates and player pages to resolve identity, then build the cross-league rating and the PH-backtest gate (keep extra data only if PH accuracy stays equal or better).

## 2026-12-05 — multi-league import, step 3 (player and team identity)

Frenx said to go ahead with the identity fetch. Fetched on his Mac via Remote Control: 2,690 player titles (55 requests at 15 s; 1,001 pages, 348 redirects, 1,469 missing, 5 not returned, 0 HTTP errors). Team-template probe found 0 pages for `Template:Team/...` and `Template:TeamShort/...`, so templates were not queued. Slip: the three probe commands were separate runs, so the second and third requests went out about 7 s and <2 s after the previous one (3 requests, none blocked). Fixed in `liquipedia_slow_fetch.py`: the last-request time now persists across runs in the output folder, and API errors/warnings are logged and stop the run instead of reading as empty results. Also added `--namespace` and `enqueue --titles-file`.

Changes (new files only, plus the fetcher fixes): `liquipedia_identity.py`, `liquipedia_identity_tests.py`, `data/multi_league/identity_2026-12-05/` (README there), `data/external/liquipedia/liquipedia_identity_2026-12-05.zip`.

Results: 3,350 of 4,514 main-stage series now have registered rosters for both teams; 645 players appear in 2+ competitions. Team-key links checked against the PH official key->code mapping: consistent apart from the 3 known S6/S12 same-day ambiguities; a scattered-letter rule was rejected after it linked S7 'lpe' to ONIC Philippines. 4 tests pass (plus earlier suites).

Limits: rosters are registered squads, not lineups; 1,508 players have no Liquipedia page (name-only identity); cross-season team identity not claimed. Next: player-based cross-league rating, evaluated with the PH backtest gate.

Correction (2026-12-05, r12): the identity README's per-league counts for ID, PH and internationals were copied from an earlier run, before the "starts at a later word" rule. summary.json was right (ID 969, PH 907, internationals 428; total 3,350); README fixed.

## 2026-12-05 — multi-league gate test (player ratings across leagues)

Question: do player ratings that carry across leagues (league offsets learned only from international maps) improve MPL PH predictions? Gate agreed with Frenx: keep the extra data only if PH stays equal or better.

Changes: `liquipedia_import.py` now also reads rosters from the newer `{{TeamParticipants}}` format (recent pages had no TeamCard; both-roster coverage 3,350 -> 4,175 of 4,514 series); `liquipedia_identity.py` handles players never fetched (name identity, or the single page with that name). New: `research/2026-12-05_multileague/` (player_rating_test.py, player_rating_tests.py, results.json, blend_results.json, README).

Results (same 384 PH S12–S17 series as earlier work; settings from S8–S11): team Elo reference 68.2% / 0.5866 (matches the earlier map-share residual log loss); PH-only player Elo 66.9% / 0.5960; all-league player Elo 66.7% / 0.5982 (paired Δ log loss +0.0116, CI −0.010 to +0.031); pre-chosen blend 68.5% / 0.5911. Gate not passed; nothing adopted; default model unchanged. 4 + 4 + 3 tests pass.

Limits: retrospective windows; registered rosters not lineups; simple Elo family only.

## 2026-12-05 — league patterns and PH international dominance (descriptive)

Frenx asked for patterns in how each MPL wins and why PH dominates internationals. New: `research/2026-12-05_league_patterns/` (build.py, analyze.py, findings.json, README); Claude Doc for Frenx. Nothing feeds the model; no existing file changed apart from this log.

Results: PH 77.6% series vs other regions (CI 70.8–83.3%), ID 61.9%, MY 52.1%, SG 43.3%, others 27.6%; M2–M7 PH. PH domestic median game 16:31 vs 15:37 elsewhere (+54 s, bootstrap CI 31–70 s), 36.5% of games under 15 min vs 43.5%; ~91 heroes/season vs 97–101. At internationals PH next-map win after a loss 62.6% (n 107) vs 46.8% (n 252) for ID/MY/SG (diff CI 5–27 pts); deciders 76% (n 33). Hero "ahead of meta" share 20% vs 16–18% (weak). League parity similar across leagues.

Limits: descriptive, not strength-adjusted except as noted; 455 of 1,204 international team slots lack a region; registered rosters; no gold/objective data. Candidate tests (protocol as before): region-aware live model after a lost map; decider adjustment for international Bo5/Bo7.

## 2026-12-05 — predictors for every league + internationals; cross-league patterns; PH gate

Frenx: scale to all MLBB tournaments. New `research/2026-12-05_all_leagues/` (backtest.py, patterns.py, tests, README, results.json, patterns.json); `research/2026-12-05_league_patterns/build.py` now also returns each side's roster players. Nothing adopted; default unchanged.

Results (tune 2021–22, test 2023–26): PH 69.5% (ceiling 72.4%), ID 63.0% (65.7%), MY 67.2% (72.6%), SG 61.5–62.6% (70.9%). Internationals 2022–26: league offsets learned only from internationals 66.0% / 0.619 vs 64.5% / 0.631 without; cross-region series 71.4%. A single 'Other' bucket made offsets swing (MSC 2026); fixed by keeping each non-MPL country separate. Momentum after a map win holds in all leagues (+3 to +5 pts beyond strength). PH gate: pooled data not passed; pooled-chosen settings on the PH reference give a log-loss tie (0.5858 vs 0.5866) with −0.8 pt accuracy, not adopted. 4 tests pass.

Limits: retrospective; approximate ceiling; 'unknown' region mixes non-SEA teams; registered rosters.

## 2026-12-05 — why teams win: randomness, ceilings, portability, pooled-data diagnosis (research round 1)

Frenx: keep researching why teams win, why more leagues lowered accuracy, IGN changes/moves (Kairi, Kelra), think beyond standard ML, measure his own picks. New `research/2026-12-05_why_teams_win/` (13 scripts, outputs, README, why_tests.py: 3 pass), `notes/RESEARCH_JOURNAL.md` (running journal), `picks/` (Frenx vs model pick log: frenx_picks.csv template, score_picks.py, README). No existing file changed apart from this log. Nothing adopted; default unchanged.

Results (tune 2021–22, test 2023–26): within-series map correlation PH 0.15 (4 SE) vanishes with hindsight strength (0.03 ± 0.04) in all leagues; half-season persistence PH/ID 0.97, MY 0.83, SG 0.64; time-local hindsight never beats season hindsight. Empirical ceilings (LOO season BT): PH 73.8%, MY 73.6%, SG 67.3%, ID 64.1%; PH per season 58–86%. Gap mainly first third of the season (PH 6.8 pts). Pooled harm explained: internationals overwrote players' carried ratings; domestic-only carry: PH 69.1%/0.5937 (pooled 68.0%/0.5995, own 69.5%/0.5949). Portability: core 0.71, mover 0.74, import 0.59 (wide CI); no persistent individual lift (r 0.06). Kalman with player priors: PH −0.006 log loss (p 0.07), SG −0.016 (p 0.02), ID/MY slightly worse; none survives Holm. Unusual lineup (PH S17–18): −8.4 pts, z −1.5.

Limits: registered rosters; retrospective; hindsight ceilings are estimates.

## 2026-12-05 — why teams win, round 2: season-start prior and lineup sources

New `research/2026-12-05_why_teams_win/season_start.py` (+ out_season_start.json); README and RESEARCH_JOURNAL updated. Nothing adopted.
Prior from players' previous-team strength (fitted 2017–22) explains R² 0.32 PH, 0.22 SG, 0.18 ID, 0.16 MY of 2023–26 season strength. EB-Kalman (prior mean/variance from that fit; scale and drift tuned 2021–22): PH 69.9%/0.5809 vs Elo 0.5949 (p 0.035, Holm 0.14), MY −0.009, SG −0.008, ID +0.004 log loss. Leakage guard: previous tournaments must end before the new one starts.
Lineup sources: Liquipedia has no per-map players; MLBBHub terms forbid automated scraping (not used); id-mpl.com robots allows all but the cloud proxy blocks it.

## 2026-12-05 — why teams win, round 3: rolling-origin backtest, beyond-rating features, live model

New in `research/2026-12-05_why_teams_win/`: rolling_eval.py, features_test.py, live_model.py and outputs. Nothing adopted.
Rolling origin 2019–26, 4 leagues, 3,492 series (settings for Y from Y-2..Y-1; EB prior refitted before Y): Elo 65.2%/0.6252, Kalman 65.1%/0.6232, EB-Kalman 65.6%/0.6224, ensemble 65.5%/0.6207 (vs Elo −0.0046 log loss, Holm p 0.028), EB calibrated 65.6%/0.6241. Tournament-block bootstrap.
Offset-logistic features (fit on previous 3 years): meta_fit, meta_wr, pool, rest, b2b, form, intl_exp, all: none helps (all +0.006). Live: after G1 in Bo3 79–82% = game-1-winner rule; at 1-1 54–62%.

## 2026-12-05 — why teams win, round 4: preparation time / schedule density

New prep_time.py, prep_time_oos.py (+ outputs). On 3,492 rolling-origin series: rest/league-break interactions with the favourite's edge not significant (p 0.19–0.26; long-break favourites 72.8% vs 64.9% expected, opposite to the hypothesis); footage interaction (Holm p 0.012) vanishes jointly with early/break flags; post-international favourites 72.7% vs 71.9% (n 44). Out of sample none helps (+0.001 to +0.002 log loss). Nothing adopted.

## 2026-12-05 — why teams win, round 5: coaches and staff

New coaches.py, coach_change.py (+ outputs). Staff from cached Liquipedia roster cards (group 'staff'). Season-start prior + coach features: test R² 0.207 vs 0.210 (gain CI −0.037 to +0.026); coach residual persistence r 0.02 (p 0.72), after team change r 0.07 (p 0.48); coach change with same core −0.02 (CI −0.19 to 0.17). Nothing adopted.

## 2026-12-05 — why teams win, round 6: data-driven meta-shift detector

New meta_shift.py (+ out_meta_shift.json). Turnover = JS divergence of 7-day vs prior 28-day hero pick/ban shares. Favourite-edge interaction −0.008 (CI −0.13 to 0.20); Kalman variance bump (rolling-chosen size) worse in all leagues (PH 0.6066 vs 0.6039). Nothing adopted.

## 2026-12-05 (r22) - automatic data updater + extra events (Claude, thread "Expand data to other MLBB leagues")
- `liquipedia_slow_fetch.py refresh`: re-queues saved pages whose Liquipedia revision changed (1 request / 50 titles).
- `update_all.py`: one command = discover (all prefixes) -> refresh -> fetch -> parse core + extra -> queue new
  roster players -> refresh/fetch players -> identity -> append `data/multi_league/update_log.jsonl`.
  Runs on Frenx's Mac from ~/mlbb_data via launchd: daily 09:00 quick (--skip-discover), Sunday 10:00 full.
- `liquipedia_import.classify`: accepts every MPL region (season blank when not "Season N"); Latam/LATAM -> MPL LATAM.
  `research/2026-12-05_league_patterns/build.py` league dict made generic to match.
- New `liquipedia_extra_import.py` (+ tests): MDL, ESL/Snapdragon, MCT, SEA Games, SIBOL -> separate layer.
- Snapshot of two Mac runs: `data/multi_league/mac_update_2026-12-05/` (README there). Earlier layers untouched.
- Default model unchanged; nothing admitted to training.

## 2026-12-05 — why teams win, round 7: r22 Mac data (MDL, third-party, national, other MPL regions)

New load_all.py, extra_data_test.py, extra_data_test2.py (+ outputs). Rolling-origin Kalman, 3,492 PH/ID/MY/SG series 2019–26, vs core-only carry: other MPL regions +0.0001, off-season events +0.0004 (CI −0.0015 to 0.0023), + MDL (offset) +0.0011, gentle blend/rookie-only +0.0002. Nothing adopted. Extra team keys linked with liquipedia_identity.team_links; undated series dropped.

## 2026-12-05 — why teams win, round 8: official MPL ID per-game data (Claude, ZIP r25)

New v2/idmpl_import.py (id-mpl.com match pages -> data/multi_league/idmpl_2026-12-05/{games,players,links}.csv; 725 matches, 688 linked to Liquipedia S9–S18, map-winner agreement 687/688). Raw HTML not shipped (re-fetch with ids 331–1130, 2 s delay). New research scripts idmpl_tests.py, player_stats_prior.py (+ out_*.json). Results: lineup changes no effect; gold-margin Elo and lineup-based player Elo no significant gain; old team gold margin borderline better season-start predictor (CV R² 0.18 vs 0.09). Nothing adopted; default model unchanged.

## 2026-12-05 — why teams win, round 9 (Claude, ZIP r27)

New research scripts gold_prior.py, playoffs.py, dead_rubber.py, patches.py (+ out_*.json) in research/2026-12-05_why_teams_win. Gold-margin prior in MPL ID Kalman −0.0007 LL n.s.; playoff/phase recalibration out of sample +0.0023 (worse); no safe-seed or patch effect. Nothing adopted; default model unchanged.

## 2026-12-05 — why teams win, round 10 (Claude, ZIP r29)

New research scripts live_margin.py, live_states.py, team1_bias.py, blue_side.py (+ out_*.json). New picks/m8_model.py (frozen international Elo with offsets, k32/r0.9/k_off16; reads M8 rosters from the Mac snapshot, falls back to same-name team rating; writes picks/m8_teams.csv, picks/m8_matrix.csv; --fill fills empty model_prob_a). picks/README.md has an M8 section. Nothing adopted; default model unchanged.

## 2026-12-05 — why teams win, round 11 (Claude, ZIP r31)

New research/2026-12-05_why_teams_win/draft_test.py (+ out_draft_test.json): walk-forward hero form, team comfort, team-hero and hero-pair counter features from the r22 snapshot maps.csv; rolling logistic on top of pre-series ensemble + score + side. Form+counter −0.0055 LL (CI excludes 0), consistent across years/leagues. Research candidate for the live model only; default model unchanged.

## 2026-12-05 — why teams win, round 12 (Claude, ZIP r33)

New research/2026-12-05_why_teams_win/draft_live.py (+ out_draft_live.json): ban features, side x draft interaction, live series probability with next-map draft. Draft live: series LL −0.0029 (CI excludes 0); bans/first pick nothing. Default model unchanged.

## 2026-12-05 — why teams win, round 13 (Claude, ZIP r35)

New research/2026-12-05_why_teams_win/draft_features.py (shared, case-folds hero names), draft_tune.py (+ out_draft_tune.json, writes picks/draft_model.json), picks/draft_helper.py (CLI: form / counter / draft). Synergy and tuned memory lengths add nothing. Default model unchanged.

## 2026-12-05 — why teams win, round 14 (Claude, ZIP r37)

New research/2026-12-05_why_teams_win/draft_round14.py (+ out_draft_round14.json): since-patch hero form, buff/nerf flags, lane-pair counters. Nothing beyond round-11 form+counter. Default model unchanged.

## 2026-12-05 — why teams win, round 15 (Claude, ZIP r39)

New research/2026-12-05_why_teams_win/draft_skill.py (+ 3 out_draft_skill_*.json): team draft-edge persistence and pre-series test. No persistence, no gain. Default model unchanged.

## 2026-12-05 — why teams win, round 16 (Claude, ZIP r41)

New research/2026-12-05_why_teams_win/player_hero.py (+ out_player_hero.json): walk-forward player x hero records from MPL ID official data. No gain. Default model unchanged.

## 2026-12-05 — why teams win, round 17 (Claude, ZIP r43)

New research/2026-12-05_why_teams_win/live_calibration.py (+ out_live_calibration.json), picks/live_model.json, picks/live_model.py (CLI). Live model packaged; default pre-match model unchanged.

## 2026-12-05 — why teams win, round 19 (Claude, ZIP r45)

New research/2026-12-05_why_teams_win/draft_adjusted.py (+ out_draft_adjusted.json): Elo with draft-adjusted map updates, rolling 2019–26. No gain. Default model unchanged.

## 2026-12-05 — why teams win, round 20 (Claude, ZIP r47)

New research/2026-12-05_why_teams_win/stacking.py (+ out_stacking.json). No gain over the ensemble. Default model unchanged.

## 2026-12-05 — why teams win, round 21 (Claude, ZIP r49)

New research/2026-12-05_why_teams_win/format_upsets.py (+ out_format_upsets.json). Calibration by Bo format, strength gap, league x stage. Nothing adopted.

## 2026-12-05 — why teams win, round 22 (Claude, ZIP r51)

New research/2026-12-05_why_teams_win/learning_speed.py, fast_start.py (+ outputs). Season-start gap located; faster Elo steps do not help. Nothing adopted.

## 2026-12-05 — why teams win, round 23 (Claude, ZIP r53)

New research/2026-12-05_why_teams_win/hero_pool.py (+ out_hero_pool.json). Hero-pool variety/entropy no gain; roster 'left' marks undated. Nothing adopted.

## 2026-12-05 — why teams win, round 24 (Claude, ZIP r55)

New research/2026-12-05_why_teams_win/intl_model.py (+ out_intl_model.json). International variants not better; picks/m8_model.py unchanged.

## 2026-12-05 — why teams win, round 25 (Claude, ZIP r57)

New picks/dryrun_m7.py: M7 replay through the pick-log scorer (copies in frenx_vs_model/dryrun_m7/). Model 68.9% on M7. No model change.
- 2026-12-05 round 26: retention.py, host_advantage.py (README 70-71), both null; ZIP r59.
- 2026-12-05 rounds 27-28: two_season.py, early_shrink.py (README 72-73); ZIP r61.
- 2026-12-05 round 29: experience.py (README 74), null; ZIP r63.
- 2026-12-05 round 30: coach-interview ideas, loser_adapts.py (README 75-76), null; ZIP r65.
- 2026-12-05 round 31: figured_out.py (README 77), null; ZIP r67.
- 2026-12-05 round 32: meta_fit.py (README 78), null; ZIP r69.
- 2026-12-05 round 33: mvp_prior.py (README 79), null; ZIP r71.
- 2026-12-05 round 34: travel_tz.py (README 80), null; ZIP r73.
- 2026-12-05 round 35: volatility.py (README 81), null; ZIP r75.
- 2026-12-05 round 36: bounce_trait.py (README 82), null; ZIP r77.

## 2026-12-06 (r78) - dated transfers + fresh Mac snapshot (Claude, thread "Expand data to other MLBB leagues")
- New `liquipedia_transfers_import.py` (+ tests): "Player Transfers/" pages -> data/multi_league/transfers/.
  `update_all.py` discovers that prefix and runs the parser each time (daily/weekly on the Mac).
- Snapshot `data/multi_league/mac_update_2026-12-06/` (README there): 8,950 transfers 2017-07 to 2026-12-04,
  M8 rosters filled (no M8 results yet), no results newer than 2026-11-15 on Liquipedia at fetch time.
- Revision numbering: this thread uses even numbers; based on r77.
- 2026-12-06 round 37: transfers_midseason.py on r78 transfers (README 83), null; ZIP r79.
- 2026-12-06 round 38: M8 refresh attempt, rosters still nameless (README 84); ZIP r81.
- 2026-12-06 round 39: style_clash.py (README 85), null; ZIP r83.
- 2026-12-06 round 40: map_modes.py (README 86), null; ZIP r85.
- 2026-12-06 round 41: summary doc update, source search, pace change.
- 2026-12-06 round 42: gbm_kitchen.py (README 88), worse.
- 2026-12-06 round 43: duration_elo.py (README 89), null.
- 2026-12-06 round 44: preseason_rankings.py (README 90), experts ~ model.
- 2026-12-06 round 45: draft_interactions.py (README 91), worse.
- 2026-12-06 round 46: draft_extra.py (README 92), candidate -0.0013 n.s. but consistent.
- 2026-12-06 round 47: draft_extra2.py (README 93), no refinement helps.
- 2026-12-06 round 48: draft_other_regions.py (README 94-95).
- 2026-12-06 round 49: g1_draft_value.py (README 96).
- 2026-12-06 round 50: selective.py (README 97).
- 2026-12-06 round 51: selective_intl.py (README 98).
- 2026-12-06 round 52: draft_intl.py (README 99); decision to adopt core+extra draft stats in live tools (round 53).
- 2026-12-06 round 53: live tools switched to core+extra hero stats (README 100).
- 2026-12-06 round 54: dropped-map count (README 101), nothing recoverable; asked data thread for more tournaments with drafts.
- 2026-12-06 round 55: draft_extra_tune.py (README 102), flat.
- 2026-12-06 round 56: ranked_vs_pro.py (README 103).
- 2026-12-06 after_g1_audit.py (README 104) for Frenx's questions.
- 2026-12-06 round 57: picks/m8_sim.py (README 105).
- 2026-12-06 round 58: sim_backtest.py (README 106); picks/m8_sim.py --sd/--shrink, default sd 150.
- 2026-12-06 round 59: series_uncertainty.py (README 107), candidate.
- 2026-12-06 round 60: season_start_noise.py (README 108); picks/m8_model.py --sd (sd75 columns).
- 2026-12-06 round 61: region_evidence.py (README 109), null.
- 2026-12-06 round 62: region_convergence.py (README 110), null.
- 2026-12-06 round 63: offset_by_seed.py (README 111), null.
- 2026-12-06 round 64: intl_calibration_where.py (README 112).
- 2026-12-06 round 65: stage_debut.py (README 113), null.
- 2026-12-06 round 66: group_stakes.py (README 114), null/unstable.
- 2026-12-06 round 67: late_form_carry.py (README 115), null.
- 2026-12-06 round 68: imports_start.py (README 116), n.s.
- 2026-12-06 round 69: fatigue.py (README 117), null.
- 2026-12-06 round 70: summary doc section rounds 41-69 (README 118).
- 2026-12-06 round 71: picks/m8_score.py (README 119), M7 dry run in picks/dryrun_m7/.

## 2026-12-06 (r142) - third data layer: every other Liquipedia MLBB tournament (Claude, "Expand data to other MLBB leagues")
- `liquipedia_slow_fetch.py list-titles` (categorymembers / allpages -> JSON, no queueing).
- New `liquipedia_more_import.py` (+ tests): tier-category roots + subpages, minus core/extra/stats -> liquipedia_more/.
  `update_all.py` runs the listing + selection on full (weekly) runs and parses the layer on every run.
- Snapshot `data/multi_league/mac_update_2026-12-06b/` (README): 22,915 played series, 32,902 maps, 20,682 with drafts.
- Based on r141. Default model unchanged; nothing admitted to training.
- 2026-12-06 round 72: cold_start.py / cold_start_wide.py (README 120), candidate. Work tree now r142.
- 2026-12-06 round 73: draft_more.py, refit_draft_model_r73.py (README 121); live tools use shrink 40/10.
- 2026-12-06 round 74: promotion_prior.py (README 122), null.
- 2026-12-06 round 75: side_bias.py (README 123), null.
- 2026-12-06 round 76: outside_results.py (README 124), null.
- 2026-12-06 round 77: audit, live_audit.py, notes/SCOREBOARD.md (README 125).
- 2026-12-06 round 78: unrated_from_lower.py (README 126), null; back-to-back chaining paused until new data.
- 2026-12-06 round 79: picks/m8_participants.csv, m8_sim --ko-first-bo (README 127).
- 2026-12-06 round 80: hero_fm.py (README 128), null.
- 2026-12-06 round 81: hero_alias.py, alias_test.py, m8_cheatsheet.py (README 129).
- 2026-12-06 round 82: intl_bo1_draft.py (README 130), Bo1 draft null; practical M8 wildcard rule.
- 2026-12-06 round 83: tourney_record.py (README 131), negative in-event residual, n.s.
- 2026-12-06 round 84: intl_k_in_event.py (README 132), k_in<32 consistently better, n.s.; M8 candidate.
- 2026-12-06 round 85: intl_combo.py (README 133), combos n.s.; group slope 0.62 vs KO 0.98.
- 2026-12-06 round 86: m8_score.py stage split + p_roll/p_ke (README 134).
- 2026-12-06 round 87: transfer_prior.py (README 135), candidate -0.0025 LL domestic 2022-26.
- 2026-12-06 round 88: rolling_eval_transfer.py + compare_rolling.py (README 136), ensemble -0.0009 n.s.
- 2026-12-06 round 89: rolling_eval_transfer2.py (README 137), ensemble -0.0010 n.s.
- 2026-12-06 round 90: m8_rosters_transfers.py (README 138), real rosters +5 pts; transfers no substitute.
- 2026-12-06 round 91: debut_prior.py (README 139), null; recent debutants calibrated.
- 2026-12-06 round 92: msc_vs_m.py (README 140), Frenx hypothesis mostly MSC 2026; MSC weight 1 best.
- 2026-12-06 round 93: intl_name_link.py (README 141), data fix +2.0 pts intl 2022-26.
- 2026-12-06 round 94: m8_score NL + intl_recheck_nl.py (README 142).
- 2026-12-06 round 95: domestic_name_link.py (README 143), ensemble -0.0002 n.s.
- 2026-12-06 round 96: sim_backtest_nl.py (README 144), sd 150 kept.
- 2026-12-06 round 97: sister_orgs.py (README 145), null; polymath queue R98-R103 in journal.
- 2026-12-06 round 98: pressure.py (README 146), null.
- 2026-12-06 round 99: whr.py (README 147), null.
- 2026-12-06 round 100: newcomers_mdl.py (README 148), newcomers overrated ~4.6 pts; discount candidate.
- 2026-12-06 round 101: tilt.py (README 149), stomp term -0.0013/-0.0017 LL CI excl 0 (candidate).
- 2026-12-06 round 102: stomp_robust.py, stomp_coefs.py (README 150), stomp term robust with draft (-0.0020, CI excl 0); live_model.py --prev-minutes/--last added.
- 2026-12-06 round 103: hier_bayes.py, rolling_eval_hb.py (README 151), null.
- 2026-12-06 round 104: draft_entropy.py (README 152), null.
- 2026-12-06 round 105: methods_audit.py (README 153), audit.
- 2026-12-06 round 106: veterans.py (README 154), champion share weak candidate.
- 2026-12-06 round 107: heart-rate source search (README 155), parked.
- 2026-12-06 round 108: aging.py (README 156), decline in final seasons only in hindsight; not adopted.
- 2026-12-06 round 109: team1_bias.py (README 157), weak candidate.
- 2026-12-06 round 110: error_anatomy.py (README 158).
- 2026-12-06 round 111: margins.py (README 159).
- 2026-12-06 round 112: draft_game.py (README 160), null on top of draft.
- 2026-12-06 round 113: forecast_lessons.py (README 161), null.
- 2026-12-06 round 114: familiarity.py (README 162), borderline.
- 2026-12-06 round 115: lanes.py (README 163), null.
- 2026-12-06 round 116: core_index.py, notes/PREREGISTERED_S19.md (README 164).
- 2026-12-06 round 117: streaks.py (README 165), null.
- 2026-12-06 round 118: network_centrality.py (README 166), n.s.
- 2026-12-06 round 119: ban_phases.py (README 167), null.
- 2026-12-06 round 120: core_index_org.py + DAG (README 168).
- 2026-12-06 round 121: venue_crowd.py (README 169), null.
- 2026-12-06 round 122: meta_review.py (README 170), meta-review + new queue R123-R130.
- 2026-12-06 round 123: leading_meta.py (README 171), null.
- 2026-12-06 round 124: pick-order source check (README 172), parked - no free source.
- 2026-12-06 rounds 125-126: Wayback/patch notes parked (allowlist); upper_bound.py (README 173-174).
- 2026-12-06 round 127: exact_score_live.py; picks/live_model.py --exact + live_model.json exact_kappa_bo3 (README 175).
- 2026-12-06 round 128: score_preregistered.py (+ pseudo NOT-A-TEST output), PREREGISTERED_S19.md pointer (README 176).
- 2026-12-07 round 129: role_experience.py (README 177), null for roles.
- 2026-12-07 round 130: comebacks.py (README 178), null.
- 2026-12-07 round 131: formats.py (README 179), null.
- 2026-12-07 round 132: live_audit_league.py (README 180), audit, no change.
- 2026-12-07 round 133: pool_depth.py (README 181), null.
- 2026-12-07 round 134: fresh queue R134-R141 (journal); draft_uncertainty.py (README 182), null.
- 2026-12-07 round 135: draft_adaptation.py (README 183), null.
- 2026-12-07 round 136: tier_weights.py (README 184), null.
- 2026-12-07 round 137: hero_flex.py (README 185), null.
- 2026-12-07 round 138: side_meta.py (README 186), null.
- 2026-12-07 round 139: notes/LITERATURE_DRAFT_2026-12.md (README 187).
- 2026-12-07 round 140: team_side_form.py (README 188), null.
- 2026-12-07 round 141: notes/M8_RUNBOOK.md (README 189), M8 dry run ok; new queue R142-R149 in journal.
- 2026-12-07 round 142: draft_pace.py (README 190), null.
- 2026-12-07 round 143: shapley_info.py (README 191), diagnostic.
- 2026-12-07 round 144: draft_timing.py (README 192), diagnostic.
- 2026-12-07 round 145: league_drift.py (README 193), weak candidate k_off 8, not adopted.
- 2026-12-07 round 146: role_shrink.py (README 194), null.
- 2026-12-07 round 147: coach_draft_style.py (README 195), null.
- 2026-12-07 round 148: asym_k.py (README 196), null.
- 2026-12-07 round 149: modern_era.py (README 197), robustness ok; new queue R150-R157 in journal.
- 2026-12-07 round 150: standings_sim.py (README 198), diagnostic.
- 2026-12-07 round 151: reliability_audit.py + notes/RELIABILITY_2026-12.md (README 199).
- 2026-12-07 round 152: decision_value.py (README 200).
- 2026-12-07 round 153: playoff_title_odds.py (README 201).
- 2026-12-07 round 154: id_player_elo.py (README 202), weak candidate.
- 2026-12-07 round 155: lol_benchmark.py (README 203).
- 2026-12-07 round 156: box_score_leakage.py (README 204), Frenx's 90%+ study check.
- 2026-12-07 round 157: uncertainty_trust.py (README 205), null.
- 2026-12-07 round 158: patch-notes source check (README 206), parked pending api.gms.moontontech.com.
- 2026-12-07 round 159: nn_pretrain.py (README 207), null.
- 2026-12-07 round 160: patch_discount.py (README 208), null; official patch API signed, not used.
- 2026-12-07 round 161: upset_draft.py (README 209), descriptive.
- 2026-12-07 round 162: revenge.py (README 210), null.
- 2026-12-07 round 163: day_slot.py (README 211), null.
- 2026-12-07 round 164: home_meta.py (README 212), null.
- 2026-12-07 round 165: lower_bracket.py (README 213), null (underpowered).
- 2026-12-07 round 166: new_heroes.py (README 214), null.
- 2026-12-07 round 167: balance.py (README 215), descriptive (S19 accuracy bands).
- 2026-12-07 round 168: early_balance.py (README 216), null.
- 2026-12-07 round 169: rivalry.py (README 217), null.
- 2026-12-07 round 170: meta_review2.py (README 218), review + queue R171-R180.
- 2026-12-07 round 171: slot_draft.py (README 219), weak candidate (slot counters).
- 2026-12-07 round 172: duration_kernel.py (README 220), null.
- 2026-12-07 round 173: hangover.py (README 221), null with hint.
- 2026-12-07 round 174: repick.py (README 222), weak candidate intl.
- 2026-12-07 round 175: data_audit.py (README 223), audit; zx alias added.
- 2026-12-07 round 176: rebrand.py (README 224), null.
- 2026-12-07 round 177: draft_tiers.py (README 225), M8 cheat sheet.
- 2026-12-07 round 178: tanking.py (README 226), null.
- 2026-12-07 round 179: bo1_side.py (README 227), null.
- 2026-12-07 round 180: readiness check (README 228), watch list, queue R181-R190.
- 2026-12-07 round 181: pyth_luck.py (README 229), null.
- 2026-12-07 round 182: final_pedigree.py (README 230), null.
- 2026-12-07 round 183: import_coach.py (README 231), null.
- 2026-12-07 round 184: pool_depth.py (README 232), null.
- 2026-12-07 round 185: lineup_variation_check.py (README 233), not testable.
- 2026-12-07 round 186: msc_bound.py (README 234), leakage artefact, not adopted.
- 2026-12-07 round 187: pool_overlap.py (README 235), null.
- 2026-12-07 round 188: giant_killer.py (README 236), null.
- 2026-12-07 round 189: massey_temporal.py + LITERATURE_LUCK_2026-12.md (README 237), null.
- 2026-12-07 round 190: meta-review 3 (README 238), queue R191-R200.
- 2026-12-07 rounds 191-192: skipped as duplicates of R111/R142 (README 239).
- 2026-12-07 round 193: exact_sheet.py (README 240), exact-score sheet product.
- 2026-12-07 round 194: data_quality2.py + DATA_COVERAGE.md (README 241), alias matilda added.
- 2026-12-07 round 195: M8 readiness re-run (README 242), runbook updated.
- 2026-12-07 round 196: SOURCE_SCAN_3.md (README 243), no new source.
- 2026-12-07 round 197: call_bands.py + CALL_BANDS.md (README 244), descriptive, term null.
- 2026-12-07 round 198: ranked snapshots are duplicates; mlbbio_snapshot.py skips unchanged data (README 245).
- 2026-12-07 round 199: live_anatomy2.py (README 246), null.
- 2026-12-07 round 200: milestone meta-review 4 (README 247), queue R201-R208.
- 2026-12-07 round 201: matchday_shock.py (README 248), null.
- 2026-12-07 round 202: upset_regime.py (README 249), null.
- 2026-12-07 round 203: summary doc updated to round 202 (README 250).
- 2026-12-07 round 204: tools/reproduce_scoreboard.py (README 251), all reproduce.
- 2026-12-07 round 205: LITERATURE_LIVE_2026-12.md (README 252); Polymarket noted, not used.
- 2026-12-07 round 206: LEARNING_PATH_DRAFT.md (README 253), held for January.
- 2026-12-07 round 207: picks/s19_preseason.py (README 254), S18 dry run.
- 2026-12-07 round 208: meta-review 5 (README 255); back-to-back paused for 6-hourly deep items, decision card to Frenx.
- 2026-12-07 round 209: ceiling_ci.py (README 256), ID at ceiling, PH/MY/SG 4-6 pts headroom; back-to-back resumed.
- 2026-12-07 round 210: power_table.py (README 257); S19+M8 power 7-35%, cumulative-scoring addendum in PREREGISTERED_S19.md.
- 2026-12-07 round 211: LITERATURE_CARRY_2026-12.md (README 258); one new idea (coach change x strength) queued R217.
- 2026-12-07 round 212: picks/m8_viewing_pack.py + M8_VIEWING_PACK.md (README 259), runbook step 3b.
- 2026-12-07 round 213: gap_anatomy.py (README 260), headroom = returning teams' first 5-10 series.
- 2026-12-07 round 214: opening_schedule.py (README 261), null (consistent sign, -0.0005).
- 2026-12-07 round 215: role_change.py (README 262), null.
- 2026-12-07 round 216: league_regress.py (README 263), duplicate of default tuning + R22; wider grid/window worse.
- 2026-12-07 round 217: coach_strength.py (README 264), null; queue R218-R224 in journal.
- 2026-12-07 round 218: model_averaging.py (README 265), null in ensemble.
- 2026-12-07 round 219: offseason_activity.py (README 266), null (idle -2 pts descriptive only).
- 2026-12-07 round 220: s19_preseason.py 80% bands + --calibrate (README 267), default sd 140.
- 2026-12-07 rounds 221-222: MLBBHub fetch/flatten/check (README 268), notes/CREDITS.md, runbook step 3a.
- 2026-12-07 round 223: LITERATURE_OFFSEASON_2026-12.md (README 269), watch item added.
- 2026-12-07 round 224: meta-review 6 (README 270), queue R225-R232.
- 2026-12-07 round 225: objectives_live.py (README 271), MLBBHub PH summary orientation fix, weak (stomp family).
- 2026-12-07 round 226: hero_boxscore.py (README 272), null.
- 2026-12-07 round 227: picks/m8_live.py M8 live poller (README 273), runbook step 3c, copy in frenx_vs_model.
- 2026-12-07 round 228: m8_live_replay.py (README 274); m8_live.py orientation + bestOf fixes, re-copied to frenx_vs_model.
- 2026-12-07 round 229: lit dive 6 notes/LITERATURE_INPLAY_2026-12.md (README 275).
- 2026-12-07 round 230: summary doc update section R203-R229 (README 276).
- 2026-12-07 round 231: data freshness check, nothing new (README 277).
- 2026-12-07 round 232: meta-review 7 (README 278), queue R233-R240.
- 2026-12-07 round 233: lineup_hub.py (README 279), null.
- 2026-12-07 round 234: subs_hub.py (README 280), not testable (14 subs).
- 2026-12-07 round 235: player_elo_hub.py (README 281), null.
- 2026-12-07 round 236: comfort_hub.py (README 282), null.
- 2026-12-07 round 237: hub_audit.py (README 283), hub data clean.
- 2026-12-07 round 238: lit dive 7 notes/LITERATURE_PLAYER_RATINGS_2026-12.md (README 284).
- 2026-12-07 round 239: tools/hub_to_score.py (README 285), runbook S19 steps.
- 2026-12-07 round 240: meta-review 8 (README 286), queue R241-R246.
- 2026-12-07 round 241: underdog_risk.py (README 287), mostly null, weak watch item.
- 2026-12-07 round 242: swiss_backtest.py (README 288); M7 duplicate team keys flagged.
- 2026-12-07 round 243: information_arrival.py (README 289), frenx_vs_model/INFO_ARRIVAL.md.
- 2026-12-07 round 244: lit dive 8 notes/LITERATURE_FORMATS_2026-12.md (README 290).
- 2026-12-07 round 245: data check (nothing new); intl_key_merge.py report (README 291).
- 2026-12-07 round 246: meta-review 9, queue R247-R254 (README 292).
- 2026-12-07 round 247: mm_holdout.py MSL Myanmar/Thailand holdout (README 293).
- 2026-12-07 round 248: intl_aliases.csv + swiss_backtest_alias.py (README 294).
- 2026-12-07 round 249: lit dive 9 notes/LITERATURE_DRIFT_2026-12.md (README 295).
- 2026-12-07 round 250: data check, nothing new (README 296).
- 2026-12-07 round 251: bo57_live.py Bo5/Bo7 state calibration (README 297).
- 2026-12-07 round 252: hub_reliability.py (README 298).
- 2026-12-07 round 253: summary doc update rounds 230-252 (README 299).
- 2026-12-07 round 254: meta-review 10, queue R255-R262 (README 300).
- 2026-12-07 round 255: two_regime.py null (README 301).
- 2026-12-07 round 256: mm_holdout2.py stomp + urn out of region (README 302).
- 2026-12-07 round 257: intl_alias_rerun.py (README 303).
- 2026-12-07 round 258: data check, nothing new (README 304).
- 2026-12-07 round 259: phase_weights.py null (README 305).
- 2026-12-07 round 260: intl_meta_gap.py null/too small (README 306).
- 2026-12-07 round 261: lit dive 10 notes/LITERATURE_RECONCILE_2026-12.md (README 307).
- 2026-12-07 round 262: meta-review 11, queue R263-R270 (README 308).
- 2026-12-07 round 263: sim_trps.py (README 309).
- 2026-12-07 round 264: data check + per-year accuracy table (README 310).
- 2026-12-07 round 265: drift_by_year.py (README 311).
- 2026-12-07 round 266: lit dive 11 notes/LITERATURE_NEWTEAMS_2026-12.md (README 312).
- 2026-12-07 R267: showcase website refresh (scoreboard KPIs, research status, adopted list, MLBBHub credit); ZIP r527.
- 2026-12-07 R268: Bo5/Bo7 exact-score check on MSL (bo5_exact_msl.py), urn n.s., watch item; ZIP r529.
- 2026-12-07 R270: meta-review 12, queue R271-R278; ZIP r531.
- 2026-12-07 R271: intransitivity (triangles + blade-chest) null; ZIP r533.
- 2026-12-07 R272: hero Bradley-Terry ratings worse than form+counter; ZIP r535.
- 2026-12-07 R273: Murphy decomposition (skill = resolution, calibration ~perfect); ZIP r537.
- 2026-12-07 R274: forfeit/walkover/remake audit, flags documented, no fix; ZIP r539.
- 2026-12-07 R275: M8 monitoring plan (notes/M8_MONITORING_PLAN.md); ZIP r541.
- 2026-12-07 R276: OpenDota not used (robots disallows Anthropic agents); literature comparison notes/LITERATURE_DOTA_2026-12.md; ZIP r543.
- 2026-12-07 R277: pick order in pre-2023 Liquipedia (13 tournaments), order adds nothing; ZIP r545.
- 2026-12-07 R278: data check + lit dive 12 (matchups, draft order); ZIP r547.
- 2026-12-07 R279: meta-review 13, queue R280-R285; ZIP r549.
- 2026-12-07 R280: pick-order check extra/more layers, 19 more draft-order tournaments (1,555 maps); ZIP r551.
- 2026-12-07 R281: phase-2 bans target opponent's open roles 75% vs 42% placebo (draft order confirmed); ZIP r553.
- 2026-12-07 R282: draft edge along the real pick sequence (B1 37%, R5 last 28%); ZIP r555.
- 2026-12-07 R283: S19/M8 readiness + data check, all tools run, no new data; ZIP r557.
- 2026-12-07 R284: summary doc update rounds 253-283; ZIP r559.
- 2026-12-07 R285: meta-review 14, queue R286-R292; ZIP r561.
- 2026-12-07 R286: draft discipline (meta-priority adherence) = team style, no win effect; ZIP r563.
- 2026-12-07 R287: flex-pick timing null; ZIP r565.
- 2026-12-07 R288: last-pick counter ~2.5x per pair, no prediction gain; ZIP r567.
- 2026-12-07 R289: pick denial null after strength control (raw effect = strength proxy); ZIP r569.
- 2026-12-07 R290: data check (nothing new) + R282 era split (pattern holds in 2022+); ZIP r571.
- 2026-12-07 R291: showcase site research_status -> round 290 / 256 tests / 12 adopted; ZIP r573.
- 2026-12-07 R292: meta-review 15, queue R293-R299; ZIP r575.
- 2026-12-07 R293: strength-control audit, R286/R287 nulls hold with strength proxy; ZIP r577.
- 2026-12-07 R294: pick-sequence weights with strength not confirmed (343 maps); istlesports not useful; ZIP r579.
- 2026-12-07 R295: S19 season-start pre-registration addendum (S1-S3); ZIP r581.
- 2026-12-07 R296: lit dive 13 draft AI (nothing new); ZIP r583.
- 2026-12-07 R297: M8 viewing pack 'Reading a draft' section; ZIP r585.
- 2026-12-07 R298: data check, nothing new; mlbb.io only 1 distinct update so far; ZIP r587.
- 2026-12-07 R299: meta-review 16, queue R300-R307; ZIP r589.
- 2026-12-07 R300: milestone review (notes/MILESTONE_R300.md), scoreboard reproduced; ZIP r591.
- 2026-12-07 R301: summary doc rounds 295-300; rows 299-301 to GitHub thread; ZIP r593.
- 2026-12-07 R302: M8 Swiss draw not published (expect ~Dec 12-16); data unchanged; ZIP r595.
- 2026-12-07 R303: brainstorm (notes/BRAINSTORM_R303.md), picks R304 predator-prey hero form, R305 meta diversity; ZIP r597.
2026-12-07 R304 hero meta predator-prey (meta_predator_prey.py): null, dLL +0.00001, corr with form 0.81. ZIP r599.
2026-12-07 R305 meta diversity x favourite edge (meta_diversity.py): null/worse, slopes flat, interaction +0.0074 LL. ZIP r601.
2026-12-07 R306 data check: nothing new (hub 17-18, M8 schedule only, snapshot 06b, no Swiss draw). ZIP r603.
2026-12-07 R307 meta-review 17; queue R308-R315; GitHub rows 302-307 sent. ZIP r605.
2026-12-07 R308 meta speed x stomp (meta_speed_stomp.py): null, +0.00014 LL. ZIP r607.
2026-12-07 R309 trend Kalman (trend_kalman.py): null, tuned +0.00024 LL. ZIP r609.
2026-12-07 R310 rookie learning (rookie_learning.py): share -0.0017 LL but = experience family, adds -0.0003 beyond frozen index. ZIP r611.
2026-12-07 R311 summary doc update rounds 301-310. ZIP r613.
2026-12-07 R312 data check nothing new; reproduce_scoreboard 0 mismatches. ZIP r615.
2026-12-07 R313 lit dive 14 EGT (notes/LITERATURE_EGT_2026-12.md); queued R316 form x share. ZIP r617.
2026-12-07 R314 GitHub rows 308-313; site research_status v3. ZIP r619.
2026-12-07 R315 meta-review 18; queue R316-R323. ZIP r621.
2026-12-07 R316 form x popularity (form_share.py): null. ZIP r623.
2026-12-07 R317 strength-adjusted hero stats (hero_adjusted.py): -0.0003 n.s., all years negative; R324 queued. ZIP r625.
2026-12-07 R318 hero stats adjusted on all layers (hero_adjusted_all.py): -0.0006 n.s., tuning worse; watch only. ZIP r627.
2026-12-07 R319 league draft weights (league_draft_weights.py): null, pooled best. ZIP r629.
2026-12-07 R320 data check nothing new; mm_adjusted.py adjusted hero stats MSL holdout -0.0025 borderline; watch. ZIP r631.
2026-12-07 R321 lit dive 15 adjusted plus-minus (notes/LITERATURE_ADJUST_2026-12.md); queued R325. ZIP r633.
2026-12-07 R322 biggest misses 2025-26 (biggest_misses.py, BIGGEST_MISSES_2025_26.md). ZIP r635.
2026-12-07 R323 meta-review 19; queue R324-R331; GitHub rows 314-323 sent. ZIP r637.
2026-12-07 R324 Ramadan league-level (ramadan.py): null; map length DiD +1.0 min n.s. ZIP r639.
2026-12-07 R325 RAPM-style hero ratings (hero_rapm.py): worse +0.0015. ZIP r641.
2026-12-07 R326 tools/watch_score.py + runbook 7b. ZIP r643.
2026-12-07 R327 MY upset audit: genuine, SRG calibrated. ZIP r645.
2026-12-07 R328 data check nothing new; site research_status v4. ZIP r647.
2026-12-07 R329 lit dive 16 forecast combination (notes only). ZIP r649.
2026-12-07 R330 summary doc refresh rounds 311-329. ZIP r651.
2026-12-07 R331 meta-review 20; GitHub rows 324-331 sent. ZIP r653.
2026-12-07 R332 ensemble ambiguity screen: no member passes (trend Kalman diverse but no signal). ZIP r655.
2026-12-07 R333 data check nothing new. ZIP r657.
2026-12-07 R334 lit dive esports prediction; ranked-meta prior on watch list. ZIP r659.
2026-12-07 R335 brainstorm non-results signals; chose PH-import level shift. ZIP r661.
2026-12-07 R336 PH-import level shift null (split overfit; ph_n-only n.s.). ZIP r663.
2026-12-07 R337 data check nothing new; site research_status v5. ZIP r665.
2026-12-07 R338 summary doc 330-337; player-age feasibility note. ZIP r667.
2026-12-07 R339 meta-review 21; queue R340-347. ZIP r669.
2026-12-07 R340 side x patch null (no overdispersion). ZIP r671.
2026-12-07 R341 gap decomposition: early x lopsided = 53% of gap; late ~0. ZIP r673.
2026-12-07 R342 lit dive crowds/experts; R343 = pre-season power rankings test. ZIP r675.
2026-12-07 R343 pre-season power rankings: residual rho .28 n.s. (n 24); S19 watch item. ZIP r677.
2026-12-07 R344 pre-season rankings ID/MY added: residual .22, CI touches 0. ZIP r679.
2026-12-07 R345 data check nothing new; brainstorm 2 -> expert-rank decomposition. ZIP r681.
2026-12-07 R346 expert decomposition: public proxies explain part of experts but not truth; leftover private signal .20 (CI .007-.345). ZIP r683.
2026-12-07 R347 GitHub rows 332-347; site research_status v6. ZIP r685.
2026-12-07 R348 meta-review 22; queue R349-356. ZIP r687.
2026-12-07 R349 VOI pre-season: expert-level ~+0.4pt, ceiling ~+3pt. ZIP r689.
2026-12-07 R350 PRESEASON_RANKING_LOG + preseason_rank.py --season. ZIP r691.
2026-12-07 R351 watch-list readiness table; 6 pass rules added. ZIP r693.
2026-12-07 R352 summary doc 338-351. ZIP r695.
2026-12-07 R353 brainstorm 3 -> live gap decomposition. ZIP r697.
2026-12-07 R354 live gap: carried season-start strength error; draft orthogonal. ZIP r699.
- 2026-12-07 R355 meta-review 23: one lever = early-season strength; queue R356-363.
- 2026-12-07 R356 lit dive 20 cold-start priors: new idea = turnover-scaled start variance (R359).
- 2026-12-07 R357 off-season draft prior: NULL by prior evidence (R15/R32/R219), no script.
- 2026-12-07 R358 first-5 margin speed: first-5 -0.0015 LL (CI excl 0) but fades 2023-26, n.s. overall; watch item.
- 2026-12-07 R359 start variance by turnover/parity: NULL (+0.0003 LL).
- 2026-12-07 R360 data check nothing new; R361 GitHub rows 348-361 + site status.
- 2026-12-07 R362 brainstorm 4: picks R364 stacked first-5 hints, R365 bought-core prior flag.
- 2026-12-07 R363 meta-review 24: queue R364-369.
- 2026-12-07 R364 stacked first-5 hints: -0.0009 overall n.s., first-5 -0.0025 (CI excl 0); watch item replaces R358's.
- 2026-12-07 R365 bought vs retained core: NULL (coefs .707/.688, ensemble +0.0018).
- 2026-12-07 R366 data check nothing new; R367 summary doc 352-366 (next anchor mpy6dzx40n6.28233).
- 2026-12-07 R368 lit dive 21 learning rates: all covered; nothing queued.
- 2026-12-07 R369 meta-review 25: reframe to simplicity/robustness/learning curve (R370-377).
- 2026-12-07 R370 simplicity ladder: EB-Kalman alone within 0.002 LL of ensemble; plain Elo = 80% of gain.
- 2026-12-07 R371 label noise: ~0.0015 LL per 1% wrong map winners; measured error rate ~0.0002 LL; roster noise mostly absorbed by ensemble.
- 2026-12-07 R372 learning curve: flat (half the prior data +0.0005 LL; 2-3y prior = all); data saturated.
- 2026-12-07 R373 data check nothing; R374 lit 22 formats: all covered.
- 2026-12-07 R375 brainstorm 5: no new free source with value; shift to prospective + learning material.
- 2026-12-07 R376 housekeeping: GitHub rows 362-376, site v8.
- 2026-12-07 R377 meta-review 26: queue R378-383 (prospective tooling).
- 2026-12-07 R378 M8 pipeline re-check: all pass, copies identical.
- 2026-12-07 R379 tools/watch_first5.py (R364 scorer); S18-era pseudo check +0.0006 (fading).
- 2026-12-07 R380 data check nothing; R381 learning-path module map (internal).
- 2026-12-07 R382 summary doc 367-381 (anchor mpy6dzx40n6.29628).
- 2026-12-07 R383 meta-review 27: queue R384-390.
- 2026-12-07 R384 residual autocorr: early lag-1 +0.064 (p .001); residual feedback c=0.1 test 2022-26 -0.0008 LL (CI excl 0 barely), early -0.0021; pre-registered for S19.
- 2026-12-07 22:2xZ R385: watch_first5.py r384 item (pseudo 2026 first-5 -0.0036 p .057; live not enough data); reproduce_scoreboard no mismatches; ZIP r753.
- 2026-12-07 22:3xZ R386: residual_feedback_robust.py - R384 holds (EB-K similar, lag-1 only, early only; ID/MY carry, SG opposite); R364 adds nothing beyond R384; ZIP r755.
- 2026-12-07 22:3xZ R387: brainstorm 6 (notes/BRAINSTORM_R387.md), queue R388-R391; ZIP r757.
- 2026-12-07 22:3xZ R388: residual_margin.py - map-share residual c=0, cross-tournament carry worse, cumulative n.s.; R384 unchanged; ZIP r759.
- 2026-12-07 22:3xZ R389: residual_turnover.py - turnover interaction c1=0; gain largest for stable rosters; SG negative autocorr; ZIP r761.
- 2026-12-07 22:3xZ R390: data check, nothing new; ZIP r763.
- 2026-12-07 22:4xZ R391: meta-review 28, queue R392-399; GitHub rows 377-391 sent; ZIP r765.
- 2026-12-07 22:4xZ R392: residual_sg.py - SG sign unstable, no train years; ID c .2 hint; keep c .1; ZIP r767.
- 2026-12-13 14:0xZ R393: intl_r384.py - R384 null at internationals; ZIP r769. (Gap Dec 8-13: session cut off by API errors.)
- 2026-12-13 14:1xZ R394: live_r384.py - R384 in live map model -0.00046 n.s.; ZIP r771.
- 2026-12-13 14:1xZ R395: summary doc section rounds 382-394; ZIP r773.
- 2026-12-13 14:1xZ R396: site research_status v9 (396/296/12); ZIP r775.
- 2026-12-13 14:2xZ R397: lit dive 23 rating lag (notes/LITERATURE_RATINGLAG_2026-12.md); ZIP r777.
- 2026-12-13 14:2xZ R398: data check, nothing new; ZIP r779.
- 2026-12-13 14:2xZ R399: meta-review 29, queue R400-R407; ZIP r781.
- 2026-12-13 14:3xZ R400: whiteness_r384.py - 2022-26 needs c ~.3 to whiten, 2019-21 c .1-.2; frozen c .1 kept; ZIP r783.
- 2026-12-13 14:3xZ R401: M8 readiness re-run all pass; ZIP r785.
- 2026-12-13 14:3xZ R402: brainstorm 7 (notes/BRAINSTORM_R402.md); ZIP r787.
- 2026-12-13 14:3xZ R403: residual_asym.py - no variant beats R384 (k=2 hint n.s.); ZIP r789.
- 2026-12-13 14:3xZ R404: day_of_week.py null (96% Fri-Sun); ZIP r791.
- 2026-12-13 14:3xZ R405-406: data check nothing new; GitHub rows 392-405 sent; ZIP r793.
- 2026-12-13 14:4xZ R407: meta-review 30, queue R408-R415; ZIP r795.
- 2026-12-13 14:5xZ R408: residual_var.py null (variance weighting hurts, opponent certainty 0); rolling_eval_var.py exact; ZIP r797.
- 2026-12-13 14:5xZ R409: r384_power.py, power .33 (1y) to .57 (4y) at observed effect; watchlist note; ZIP r799.
- 2026-12-13 14:5xZ R410: lit dive 24 early-event form, nothing new; ZIP r801.
- 2026-12-13 14:5xZ R411: season_start_stack.py, stack early -0.0077 all -0.0027 (CI excl 0), pre-registered S4; ZIP r803.
- 2026-12-13 15:0xZ R412: watch_first5.py key s4, runbook/watchlist; ZIP r805.
- 2026-12-13 15:0xZ R414: summary doc 395-413; ZIP r807.
- 2026-12-13 15:0xZ R415: meta-review 31, GitHub rows 406-415 sent, queue R417-R424; ZIP r809.
- 2026-12-13 15:1xZ R417: stack_anatomy.py, parts divide by turnover; MY/SG carry; ZIP r811.
- 2026-12-13 15:1xZ R418: stack_stability.py broad 2022-26, ~0 2019-21; ZIP r813.
- 2026-12-13 15:1xZ R419: stack_core.py, core index no early gain; S4 unchanged; ZIP r815.
- 2026-12-13 15:2xZ R420: live_stack.py, stack prior early maps -0.0041; S4-live prereg; ZIP r817.
- 2026-12-13 15:2xZ R421: stack_gap.py 27.5% early gap closed; s4_live scorer; ZIP r819.
- 2026-12-13 15:2xZ R422: winners_curse.py, S4 expected gain ~half raw, power 1y .1-.33; ZIP r821.
- 2026-12-13 15:2xZ R423: site research_status v10, GitHub rows 417-423; ZIP r823.
- 2026-12-13 15:3xZ R424: meta-review 32, queue R425-R431; ZIP r825.
- 2026-12-13 15:3xZ R425: intl_stack.py, S4 not applicable at internationals; ZIP r827.
- 2026-12-13 15:3xZ R426: stack_weights.py equal weights stay; ZIP r829.
- 2026-12-13 15:3xZ R427: notes/CASE_STUDY_S4.md (internal); ZIP r831.
- 2026-12-13 15:4xZ R428: lit dive 26 player value; queued R432 production-weighted continuity (ID); ZIP r833.
- 2026-12-13 15:4xZ R429: summary doc 414-428; ZIP r835.
- 2026-12-13 15:5xZ R432: prod_continuity.py null (ID); ZIP r837.
- 2026-12-13 15:5xZ R433: brainstorm 8; ZIP r839.
- 2026-12-13 15:5xZ R434: stack_calibration.py S4 calibrated; ZIP r841.
- 2026-12-13 16:0xZ R435: stack_decisions.py S4 flips rare, gain in regular Bo3; ZIP r843.
- 2026-12-13 16:1xZ R436: standings_s4.py S4 table forecasts n.s.; ZIP r845.
- 2026-12-13 16:0xZ R431: meta-review 33; ZIP r847.
- 2026-12-13 16:0xZ R437: GitHub rows 424-436 sent; ZIP r849.
- 2026-12-13 16:0xZ R438: summary doc 429-437; ZIP r851.
- 2026-12-13 16:1xZ R439: s19_prior_dryrun.py works end-to-end; runbook line; ZIP r853.
- 2026-12-13 16:1xZ R440: lit dive 27 (LITERATURE_DYNPC); R441 anchor queued; ZIP r855.
- 2026-12-13 16:2xZ R441: persistent_anchor.py CANDIDATE late -0.0068; ZIP r857.
- 2026-12-13 16:2xZ R442: anchor_robust.py holds; A441 pre-registered; ZIP r859.
- 2026-12-13 16:3xZ R443: watch_first5.py key a441; ZIP r861.
- 2026-12-13 16:2xZ R444: brainstorm 9; ZIP r863.
- 2026-12-13 16:3xZ R446: late_k_vs_anchor.py, anchor not a k fix; ZIP r865.
- 2026-12-13 16:3xZ R447: anchor_curve.py, A441 stays; ZIP r867.
- 2026-12-13 16:3xZ R448: live_anchor.py passes; A441-live prereg + key; ZIP r869.
- 2026-12-13 16:3xZ R445: meta-review 34; ZIP r871.
- 2026-12-13 16:4xZ R449: season_view.py combined -0.0045; ZIP r873.
- 2026-12-13 16:4xZ R450: GitHub rows 437-449; ZIP r875.
- 2026-12-13 16:4xZ R451: summary doc 438-450; ZIP r877.
- 2026-12-13 16:5xZ R452: site research_status v11; ZIP r879.
- 2026-12-13 16:5xZ R453: brainstorm 10; ZIP r881.
- 2026-12-13 16:5xZ R455: gap_5_9.py hole is real; R458 queued; ZIP r883.
- 2026-12-13 17:0xZ R456: anchor_prior.py, A441 prior best/tied; ZIP r885.
- 2026-12-13 17:0xZ R457: anchor_playoff_odds.py null; ZIP r887.
- 2026-12-13 17:0xZ R458: anchor_why.py no tag explains 10-14; ZIP r889.
- 2026-12-13 17:0xZ R454: meta-review 35; ZIP r891.
- 2026-12-13 17:1xZ R465: nothing_at_stake.py null (Frenx idea); ZIP r893.
- 2026-12-13 17:1xZ R459: lit dive 28 drift; R466 queued; ZIP r895.
- 2026-12-13 17:1xZ R461: scorer smoke test ok; ZIP r897.
- 2026-12-13 17:2xZ R466: anchor_continuity.py null; ZIP r899.
- 2026-12-13 17:2xZ R462: CASE_STUDY_A441.md (internal); ZIP r901.
- 2026-12-13 17:2xZ R463: brainstorm 11 (notes/BRAINSTORM_R463.md); next R467-469; ZIP r903.
- 2026-12-13 17:3xZ R467: mdl_anchor.py - anchor does not replicate on MDL (+0.0029 LL late, n 193); ZIP r905.
- 2026-12-13 17:3xZ R468: watch_first5 key a441b (exploratory w .25); ZIP r907.
- 2026-12-13 17:3xZ R469: notes/M8_SCORING_LIST.md; ZIP r909.
- 2026-12-13 17:3xZ R464: meta-review 36; GitHub rows 450-469 sent; ZIP r911.
- 2026-12-13 19:0xZ R470: summary doc 451-469 (resumed after usage limit); ZIP r913.
- 2026-12-13 19:4xZ R476: audit P0 fixes (home-league leakage, map order, prospective test, freeze ledger, 2027 years, reporting); ZIP r915.
- 2026-12-13 20:xxZ R477-478: exact/series reconciled, best-of inference, cutoff+draft-order notes, tests; ZIP r917.
- 2026-12-13 20:xxZ R479: mlbbpred package, exec removed from live tools, 9 tests; ZIP r919.
- 2026-12-13 19:5xZ R480: P2 lineups (tools/p2_lineups.py), viewing-pack exact fix, published 8f46878 verified, scheduled tasks moved to P2 checkpoint mode; ZIP r921.
- 2026-12-13 20:2xZ R481: new priorities preregistered, availability audit, H-P1 player model negative; ZIP r923.
- 2026-12-14 00:xxZ R482: audit 2 fixes (10 bugs, 20 tests, CI workflow); ZIP r925.
- 2026-12-14 00:5xZ R483: REL-1 M8 dry run + 3 tests; ZIP r927.
- 2026-12-14 06:5xZ R484: REL-2 CI green; H-P2 familiarity negative; p2_player_model crash fix + test; ZIP r929.
- 2026-12-14 12:5xZ R485: NEW-2 step A style profiles, gate failed; ZIP r931.
- 2026-12-14 18:5xZ R486: NEW-2B style differences negative; ZIP r933.
- 2026-12-15 00:5xZ R487: NEW-3 step A masked-hero (tools/p3_masked_hero.py), quarterly 2023-26, gate passed (embedding 3.359 vs PMI 3.764 masked LL); limitation: intrinsic only, no win evidence yet; ZIP r935.
- 2026-12-15 06:5xZ R488: NEW-3B draft-fit score (tools/p3_draft_fit.py) in live map model, 4,785 rows 2023-26: +0.0001 LL (CI -0.0002..+0.0004), negative; priority 3 closed; limitation: unordered drafts only, 15% maps with unseen hero set to 0; ZIP r937.
- 2026-12-15 18:4xZ R489: M8 freeze rehearsal (temp ledger) found wildcard coverage 6/20; m8_model --participants + MLBBHub wildcard names -> 20/20; test added (29 pass); limitation: Saigon Phantom/Tenacity/LYON/etc. unrated (rating 0, LOW); ZIP r939.
- 2026-12-16 00:3xZ M8 pre-tournament freeze (ledger entry 1, first match 2026-12-17T05:00Z per MLBBHub), wildcard coverage 20/20, verify clean; ZIP r941.
- 2026-12-16 00:5xZ R490: m8_score --hub (MLBBHub results), normalised/prefix name lookup, PH split; e2e test (30 pass); M7 rows identical; ZIP r943.
- 2026-12-22 06:5xZ R491: fixed MLBBHub PH team kills (148 games, 2 of them with all totals reversed) in tools/mlbbhub_flatten.py; games.csv rebuilt; 31 tests pass; ZIP r945.
