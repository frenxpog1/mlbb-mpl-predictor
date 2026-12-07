# Forecast ledger reliability and evaluation

November 29, 2026. These are executable tracking fixes, not improved prediction accuracy.

CSV appends now check the entire header, row widths and unique IDs under an exclusive file lock. A missing final newline is repaired before appending; malformed existing files are rejected without rewriting them. Missing/extra row fields fail before creating a new file. Readers take a shared lock. Local files can still be manually edited: this is not a tamper-proof publication service.

Run from the repository root:

```sh
python3 v2/ledger_tests.py
python3 v2/evaluate_forecasts.py --output v2/outputs/prospective_evaluation.json
```

The evaluator is read-only. It requires explicit information times, eligible pre-event creation, finite probabilities, supported task, source URLs and provenance hash formats. It reports invalid records separately. Hash formats and URLs do not certify the underlying model or source. Outcomes before the scheduled start or after the evaluation time are rejected; scheduled start is not proof that the match finished.

For one exact UTC event-start, task and unordered team pair, only the earliest valid forecast counts. Later revisions cannot create additional independent matches or replace a missing first result. Reversed team perspectives are reconciled when detecting contradictory winners; conflicting groups are excluded. Changed start times and team aliases need manual adjudication because there is no stable official fixture ID in this ledger schema.

On scored first forecasts, the report gives accuracy, Brier score, explicitly clipped log loss and five calibration bins, plus constant-50% Brier/log-loss comparisons. Lower Brier/log loss is better; a single correct confident prediction proves little. Empty bins have null values. Missing outcomes can bias the scored subset, so pending, invalid and conflicting counts remain visible. No confidence intervals or model-superiority tests are claimed.

Validation: 12 new ledger tests, 13 runtime regressions and 10 research tests pass (35 total). New tests use only synthetic temporary records. The model fingerprint was refreshed using the same 779 historical fixtures/settings; probabilities are exactly unchanged from the archived previous bundle. No new accuracy experiment was run. Raw/frozen inputs and the original map bundle remain unchanged. The smoke scenario creates no record. Real forecast and outcome ledgers remain empty, so the real report contains no performance estimate.
