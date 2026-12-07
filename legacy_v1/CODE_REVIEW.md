# FrenzPredictionModel code review

Reviewed 29 November 2026. Source revision: `462a7247e0e115cabc85ebe8bf2262d7f77f6fcd`.

## Verdict

Rebuild the data, feature, evaluation and inference pipeline in a separate v2 directory. Preserve the original CSVs and existing implementation as reference. There is useful predictive signal, but the current implementation does not justify its claims of complete leakage resistance or production reliability.

The normal git clone failed because the terminal could not resolve github.com. All 41 tracked files were retrieved through the GitHub connection instead, including four binary model artifacts. This is a source snapshot, without Git history. Binary models were downloaded but not unpickled or executed.

## Confirmed findings, ordered by impact

### 1. Series processing does not respect series boundaries

`generate_features.py:351` sorts by timestamp and game number; line 551 decides a series ended when the next row has another match ID. Every game timestamp is midnight: there is no within-day chronology. This sort interleaves 893 of the 906 series with game records. The end condition fires prematurely on 1,304 rows whose game number is below that series' maximum. Consequently, deferred Elo changes are flushed while series are still running. The notebook separately recomputes Elo with a different timestamp-only sort and one global pending-update dictionary, which also assumes contiguous series.

This demonstrates broken event ordering and update semantics. It does not by itself establish the exact amount or direction of score inflation. Recover actual match times where possible. Otherwise use conservative day batches: freeze cross-series history for a whole date, permit earlier maps within the same series, and apply cross-series updates after the date ends.

### 2. The advertised SVD signal is absent from the committed matrix

`draft_style_sim` equals 1.0 on all 2,340 rows; all 48 embedding coordinates are constant. They cannot explain any predictive improvement on this dataset.

`draft_embeddings.py:23` queries `games.season`, but the Game schema in `models.py` has no season column: season belongs to Match. The exceptions are swallowed, and missing history returns zero embeddings; `generate_features.py:998` turns a zero norm into similarity 1.0. This is a concrete schema mismatch that can silently disable embeddings in a database built from the repository schema. The original local database is absent, so its exact schema cannot be verified. The `season <= max_season` fallback also permits current-season drafts when prior history is empty, contradicting the strict prior-season promise.

### 3. Championship features count playoff series wins as titles

`generate_features.py:1250` updates championship history and increments player championship counts after every completed playoff series, not just the grand final. Rename this to playoff series wins or gate title updates using a verified final fixture identifier. Sorting issues compound this problem.

### 4. The live prediction simulator does not reproduce training features

`create_prediction_v1_tuned.py`, cell6_simulator: latest historical feature rows are reused as current state, although those rows describe the state before the last recorded map. Opponent-specific historical values are reused against a new opponent. Non-side-prefixed values default to zero, and playoffs is forced to 1. Several derived feature names do not match their stored source names. For example, `diff_g3_clutch` looks for `g3_clutch` while history contains `g3_clutch_wr`; the difference silently becomes zero. Current side advantage and draft similarity default to zero too. The trained models only saw the earlier 85% of series; there is no final refit or persisted feature-state bundle for deployment.

Use one shared feature function for historical replay and future predictions, backed by explicit current state and requested prediction time.

### 5. Scraper deduplication loses real fixtures

`scraper.py:123` identifies a match using season and ordered team names. The committed matches CSV contains 170 such keys with multiple fixtures. A legitimate later meeting can therefore be skipped. Within one scrape, newly collected keys are not inserted into the deduplication dictionary either. Use a stable source fixture ID; verify dates, stage and teams as fallback. The scraper collects series summaries and rosters, but does not reconstruct the per-map dataset needed for a full rebuild.

### 6. Reported results contradict one another

| Source | Game 1 | Game 2+ | Combined |
| --- | ---: | ---: | ---: |
| README | 73.72% | 57.87% | 64.52% |
| MODEL_TRACKER | 79.56% | 65.53% | 70.70% |
| Stored notebook output | 75.91% | 57.87% | 64.52% |

The stored notebook's 75.91% on 137 games means 104 correct. Combined with 136 correct Game 2+ predictions, that would be 240/372 = 64.52%. README instead claims 237/372 = 64.52%; actually 237/372 is 63.71%. The notebook's combined number can be arithmetically consistent while README's counts are not.

A fresh local execution of setup, Elo reconstruction, feature selection and Game 1 XGBoost training reproduced **104/137 = 75.91%**. It did not reproduce README's Game 1 figure or the tracker's result. Stored rolling-season outputs average 63.87%, but were not rerun during this review. None of these historical scores establishes future accuracy.

### 7. The leakage checker is too weak to substantiate its assurances

`feature_registry.py:86` defaults unknown features to pre-match. There are 44 unregistered active Game 2+ features. `sentinel.py` audits names and coarse dimensions, not the information used to compute values. It checks whether a numeric feature exactly equals the target, but cannot catch lookahead transformations or ordering errors. It checks model existence and file size rather than evaluating model predictions. Passing these checks is not a proof of leakage safety.

Replace unknown-feature defaults with rejection. Add future-data perturbation checks, event-order checks, series-boundary checks and train/inference parity checks.

### 8. Raw data limitations undermine player-level claims

There are 1,059 series summaries but only 906 series with maps, totaling 2,340 maps. Season 2 has no maps; Seasons 1 and 3 have only 16 and 28. All 2,340 blue and red per-map rosters are empty lists, so ratings fall back to season-wide rosters. Those are proxies for participation, not verified lineups; substitutes can receive updates for maps they did not play. Zero invalid winner names and zero duplicate map keys were found, which are useful strengths. Two maps have empty blue drafts and three have missing or zero duration.

### 9. Multiple implementations have diverged

`features.py` is a separate Glicko feature engine with a different output schema; `generate_features.py` is the active CSV/Elo implementation; notebook generation then overwrites Elo again. Team/player aliases and stage definitions differ. In the older Glicko engine, synergy/counter updates depend on the loop variable `won` left over from the red-side iteration, so blue wins skip those updates. Its ORM game relationship has no explicit game-number ordering. `model_zoo.py` selects all numeric columns except a short denylist, bypassing the lifecycle registry, and tunes on the latest season without a separate untouched test. It is experimental, not the active notebook pipeline.

### 10. Reproduction and dashboard gaps

The ignored SQLite database is absent and there is no complete CSV-to-database restore command. `requirements.txt` is unpinned and omits `nbconvert`, which the documented notebook execution command imports. CatBoost and nbconvert were unavailable locally, so the full ensemble/backtest was not rerun. No dependency installation was attempted.

`main.py` exposes historical dashboard pages, not a prediction API, and queries database data that the templates do not use: templates render the separately exported static/data.js instead. `export_data.py` performs one game query per series and truncates timestamps to dates. `templates/items.html` contains hardcoded item information. Frontend render paths insert source strings through innerHTML without escaping; use text nodes or escaping when supporting untrusted imports. `export_to_csv.py`, the schema and dashboard are reusable concepts, but the SQLite and static exports need one explicit source of truth.

## What the measured baseline says

The existing grouped split has 1,968 training maps / 372 test maps and 769 / 137 series, with no series crossing the split. These are useful design choices to retain.

| Existing holdout subset | Always predict blue | Existing notebook Elo rule | Fresh Game 1 XGBoost |
| --- | ---: | ---: | ---: |
| Game 1, 137 maps | 55.47% | 67.15% | 75.91% |
| Game 2+, 235 maps | 49.79% | 57.45% | Not rerun |
| All 372 maps | 51.88% | 61.02% | Not applicable |

The Elo rule uses the repository's current Elo reconstruction, including its ordering limitations. These are diagnostic comparisons on existing features, not corrected performance estimates. The observed Game 1 improvement supports continuing the project; it does not validate the whole current pipeline. The Game 2+ stored ensemble accuracy is only 0.42 percentage points above this Elo rule, which argues for proving the extra complexity helps before keeping it.

## Recommended v2 scope

1. Archive v1, preserve raw CSVs, and record source URLs, snapshot dates, checksums and missing-data flags.
2. Define prediction contracts separately: before a series, before a later map, and after a draft. Do not combine these scores as if they were the same task.
3. Validate fixture IDs, results, series completeness, roster participation and patch chronology. Implement conservative handling of date-only events.
4. Build one chronological state engine with explicit snapshot, feature and update steps. Start with team Elo difference, historical win-rate difference, recent form, stage and known series score.
5. Compare majority, team Elo and logistic regression; introduce one boosting model only after the baseline works.
6. Tune on earlier rolling validation seasons and reserve a later untouched season. Evaluate log loss, Brier score and accuracy with uncertainty grouped by series, and report missing-data coverage.
7. Persist the trained model together with feature names, aliases, state snapshot, training cutoff, dependency versions and dataset hash. Refit for deployment only after evaluation choices are frozen.
8. Add draft/roster features incrementally through ablations. Retain them only if they improve forward validation and are available at the intended prediction time.
9. Generate the report and dashboard metrics from one run artifact. Add the UI after prediction parity is verified.

## Review limits

All tracked Python modules, notebook code/output, templates, CSS, static data and CSV schemas/data were inspected. All Python modules parsed successfully. The four saved pickle files were preserved without loading. A fresh Game 1 training run and dataset/baseline diagnostics were executed; the full ensemble, browser UI and external scraping were not exercised. No original source code or model was changed, and nothing was pushed. This review identifies concrete defects, not a quantified corrected accuracy or evidence of intentional fabrication.
