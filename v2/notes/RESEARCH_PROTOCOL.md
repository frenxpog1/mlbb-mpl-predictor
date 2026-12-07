# Research protocol and learning notes

**Latest follow-up:** [FOLLOWUP_REPORT.md](FOLLOWUP_REPORT.md) records all 341 recovered secondary winner labels, 73 resolved S6 series, expanded patch extraction, stronger validation and the new forecast ledger. The original official observation layer and earlier experiment remain preserved.

Recorded November 29, 2026, after retrospective data inspection. This is a documented development protocol, not a preregistration made before seeing Seasons 17–18.

## Main question

Can information available before a series starts improve the predicted series-winner probability beyond a team-rating baseline? Map forecasting, post-draft forecasting and live forecasting are separate tasks with different legal inputs.

### Titanic analogy: what carries over

A model can learn a useful relationship without knowing its cause. Your example captures predictive association. But a column may also encode the outcome, a collection artifact, or a relationship that stops working in another population. Good retrospective accuracy alone cannot distinguish those possibilities.

For MLBB, a hero's past pick rate can be available before a fixture; the actual future draft is not. Post-game gold or the winning lineup cannot enter a pre-series model merely because those columns predict well. A patch may change an old relationship. Every feature needs an availability time, missingness definition and future-period evaluation.

Prediction answers “does this help forecast?” Causal explanation asks “would changing this factor change the result?” Historical correlations and model weights alone do not answer the second question. Psychological labels such as tilt, confidence or intelligence require direct, ethical measurement; losses cannot establish them.

## Controlled comparisons implemented

| Group | Inputs added | Hypothesis / limitation |
| --- | --- | --- |
| Rating | Earlier series Elo | Stable relative strength is a useful baseline |
| Form | Smoothed win rate, recent form, experience | Recent results add information; all overlap with rating |
| Head-to-head | Smoothed prior matchup results | Matchup history may help, but samples are small and rosters change |
| Rest | Days since last recorded fixture, capped at 30 | Proxy for scheduling, not measured fatigue or practice |
| Past roster | Stability of observed participants on last two active dates and coverage | Exploratory; only S17–18 have retrieved participant coverage |
| Patch | Not fitted; evidence gate | Exact tournament deployment and scoped changes are unresolved |

Recent form averages results on each active date, then uses the last five active dates. A day's predictions share frozen previous-day state; no arbitrary within-day ordering is used. The known conflicting map is excluded from historical roster features. Past rosters are not automatically the next starting lineup.

Logistic regression uses standardized differences, C=0.2, no intercept and mirrored team perspectives. Settings are fixed without a hyperparameter search. Seasons 12–18 each train on earlier seasons. Mirroring enforces a consistent team swap; it does not double independent sample size. Literal source team codes avoid speculative franchise merges, with a resulting limitation around rebrands.

## How to read weights, variance and results

A standardized coefficient is a conditional association in log odds per feature standard deviation, given the other included inputs. It is not a percentage of the victory caused by that factor. Correlated rating, form and win rate can share information and make coefficients unstable. Feature correlations and coefficient tables are saved for inspection.

Compare paired probabilities on the same fixtures using log loss and Brier score, calibration and accuracy. Accuracy throws away confidence: a model can predict more winners correctly while assigning worse probabilities. The present fixture bootstrap intervals are approximate and do not fully model serial team dependence. A larger confirmatory sample should use date/season blocks and report variation across seasons. Avoid declaring success from one season or searching many variants without accounting for selection.

Read `outputs/series_research/RESULTS.md` for actual results. Added features have not demonstrated a clear probability improvement over rating in the latest diagnostic. That negative result is useful evidence against adding complexity automatically. An ensemble is justified only when complementary earlier-period errors improve forward probabilities; averaging more algorithms is not proof of improvement.

## Confirmation and controls

Before the next experiment, record the target, eligible fixtures, feature groups, settings and success criterion. Keep every attempted configuration. Require improved forward log loss against the baseline across more than one period, with uncertainty and calibration, rather than an arbitrary high accuracy goal.

Implemented controls: future result/roster changes cannot alter past features; same-day outcomes do not enter earlier predictions; version ranges and release assumptions fail patch admission; unrelated modes and future-known patch changes are excluded; unknown map winners remain blank. The original pipeline also tests perspective symmetry and quarantine.

Completed after the initial protocol checkpoint: full shuffled-label replays, an isolated deliberate-leak control, week/season-block intervals, and S6/history-reset/missing-roster sensitivity checks are recorded in outputs/validation_controls/. They have limitations from small block counts and do not prove all biases absent. Verified cross-season identity/rebrand sensitivity, broader data completeness, exact patch evidence and genuinely prospective forecasts remain open. See STATUS.md for current completion claims.

## Prospective evidence

A future forecast must be recorded before the event with an actual UTC creation time, event time, information cutoff, model hash, data hash, teams, task and probability. Never backdate a historical replay as if it were a live forecast. Append outcomes later in a separate record keyed by forecast ID; preserve the original forecast. `data/prospective_forecasts.csv` and `data/prospective_outcomes.csv` provide empty schemas only: no prospective track record is claimed.

Check data freshness, confirmed lineups, side/format and tournament patch before issuing a real forecast. If unknown, label the forecast's scope explicitly or withhold the unsupported component. Match-winning probability cannot alone establish a tactical weakness. To study weaknesses, collect comparable phase-specific decisions, opponent strength, drafts and VOD evidence, then distinguish a descriptive pattern from a causal claim.


## Completed follow-up controls and live record infrastructure

The previously listed random-label negative control and isolated leakage positive control are now implemented in validation_controls.py. Forty complete replay shuffles produce chance-level predictions. Week/season block intervals and selected identity/roster-coverage sensitivity checks are saved. Broader causal identification and a validated historical identity graph remain outstanding.

`series_forecast.py train` saves the separate fixed rating baseline and hashes its input snapshot and prediction code. `scenario` computes an outcome-free query after the historical cutoff; reversing the teams complements its rating input. It rejects stale hashes. An ordinary scenario is explicitly hypothetical and writes no ledger record.

Use `scenario --record` only for a real sourced fixture with an explicit future event timestamp and source URL. The command records the actual UTC creation time, model/data hashes and probability. It rejects past events. `outcome` appends an attributable binary result separately after the event starts and preserves the forecast record; the caller must verify that the result is final. Duplicate IDs are rejected and writes are locked. The command does not verify that a supplied URL describes the fixture, so source confirmation remains part of collection.

No real forecast was recorded during this work. The future-evaluation declaration in data/next_evaluation_protocol.json fixes the scope and comparison before future forecasts exist; it does not reclassify past diagnostics as prospective evidence or schedule automatic work.
