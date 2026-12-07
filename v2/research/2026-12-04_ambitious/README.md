# Ambitious-methods round, December 4, 2026 (evening)

Question: can genuinely different methods push pre-match series accuracy past the 66.9% rating-only reference on S12–S17, and how high could any pre-match model go?

**Status: exploratory research.** S12–S17 and S18 have been looked at in earlier rounds, so none of this is an untouched test. Nothing here changes the default model, the bundles, raw data or curated layers. All files in this folder are new.

## How to rerun (recorded runtime: Python 3.14.4, NumPy 2.4.5, pandas 3.0.3, scikit-learn 1.8.0, SciPy 1.17.1)

Run from this folder, in order: `data.py` → `ceiling.py` → `run_models.py` → `evaluate.py` → `draft_model.py` → `patterns.py`. Everything is deterministic (fixed seeds); a clean rerun reproduced `out_metrics.csv` exactly.

## Data built (`data/`)

- `series.csv`: the 778 played-only series (same set and policy as the default model).
- `maps.csv`: 2,053 maps covering **all 778 series**. S7–S16 (and most S17 durations) come from legacy `csv_data/games.csv`, linked to verified series by date (±1 day) and team names, kept **only** when the legacy map winners reproduce the verified series score exactly (650/650 linked S7–S16 series matched; 0 mismatches). S17–S18 winners come from `curated/map_results.csv`, picks from `player_hero_observations.csv`, S18 sides/bans/durations from `s18_draft_crosscheck.csv`. Legacy drafts are secondary data (lineage: Liquipedia via the old scraper) and were not independently certified. The S9 no-show award's placeholder maps are excluded.
- `rosters.csv`: legacy registered rosters S1–S17 (`csv_data/season_rosters.csv`, unverified) plus curated S18. Registered rosters, not starting lineups.

## Information boundary

Every pre-match number for a series on day *d* uses only maps from days before *d*. Calibration/stacking for season *s* is trained on seasons before *s*. Hyperparameters for season *s* are chosen by log loss on S9…*s*−1 (rolling origin, nested), so no setting was picked by looking at the season it is scored on. The baseline reproduces exactly (S12–17: 66.93%, log loss 0.6075; S18: 50/64, 0.4796).

## Results (S12–S17, 384 series; S18, 64 series)

See `out_metrics.csv`. Accuracy standard error on 384 series is about ±2.4 points. 13 candidates were compared against the baseline; `p_holm` corrects for that.

| Model | S12–17 acc | S12–17 log loss | Δ vs baseline | Holm p | S18 acc |
|---|---|---|---|---|---|
| Baseline series Elo | 66.9% | 0.6075 | 0 | – | 78.1% |
| **Kalman map ratings (season uncertainty bump)** | **68.8%** | **0.5889** | −0.0185 | 0.57 | 82.8% |
| Kalman + player roster carry-over | 68.0% | 0.5885 | −0.0189 | 0.62 | 79.7% |
| Kalman + meta/draft features | 69.5% | 0.5901 | −0.0173 | 0.65 | 78.1% |
| Kalman + style matchup | 67.4% | 0.5899 | −0.0175 | 0.45 | 82.8% |
| Kalman + how-they-win | 67.7% | 0.5944 | −0.0131 | 0.94 | 81.3% |
| Blade-chest latent matchup | 67.7% | 0.5939 | −0.0135 | 0.94 | 82.8% |
| Map Elo / map Elo + margin / decay BT | 66.7–67.7% | 0.595–0.597 | ≈ −0.011 | 0.94 | 79.7–82.8% |
| Ensemble of rating models | 67.2% | 0.5934 | −0.0140 | 0.94 | 82.8% |
| All features / small MLP | 66.2% / 65.9% | 0.606 / 0.605 | ≈ 0 | 0.94 | 81.3% |

Every map-based rating beats the series-level baseline on log loss. The Kalman model's season-block bootstrap interval excludes zero ([−0.031, −0.006]), but the fixture bootstrap does not, and after the Holm correction no candidate is significant.

## Ceiling (`out_ceiling.csv`)

Luck-vs-skill decomposition on the real schedule: per season, find the spread of true team strength that reproduces the observed spread of map win rates, then compute the accuracy a model would get if it knew every team's true season strength exactly. S12–17 ceiling ≈ **71.1% series / 65.1% maps** (by season, 61–76%). The baseline is 66.9%, so about 4 points of headroom existed and Kalman recovers ~1.8. The ceiling assumes fixed strengths within a season and is itself noisy (S18's 82.8% exceeds its estimated 78.6%).

## Patterns (`out_patterns.json`)

- Pair-specific "A beats B beyond ratings" residuals: correlation with the next season −0.007 (p=0.91); between halves of the same season 0.008 (p=0.89). **No persistent head-to-head matchup effect is detectable.**
- Late-game vs early-game identity: correlation season to season 0.17 (p=0.14). Weak, not established.
- After a team wins a map, it wins the next map 58.2% vs 54.6% expected from pre-series ratings (+3.6 points, 656 maps, about 1.9 SE). This is consistent with game 1 revealing current form; it matters for in-series (live) prediction, not pre-match.

## Post-draft model (`out_draft_model.csv`)

Once both drafts are locked: rating only 62.3% maps (S12–17), draft only 58.7%, rating + draft 61.3%. Draft carries signal on its own but adds nothing beyond ratings here (it mostly reflects that strong teams draft well). Blue side wins 50.2% of 1,884 side-known maps.

## Limits

Legacy maps/drafts and rosters are secondary. 384 series detect only ~0.02 log-loss gains reliably. Coach/staff data is incomplete (no S18 staff), so coach changes were not tested. No prospective forecasts were made.

## Follow-up: game-duration style (`duration_test.py`, `out_duration_test.csv`, `out_duration_persistence.json`)

Frenx asked whether game length was used (fast-closing dominant teams vs late-game teams). The first round already had duration features (late-vs-early residual, tempo, a margin Elo where short wins count more); none helped. This follow-up tests his exact ideas one at a time on top of the tuned Kalman model (training from S9 so every feature has history; durations relative to each season's median): average win time, average loss time, fast-win share, late-game win rate, and an early-team × late-team interaction.

S12–17: every change is within ±0.004 log loss of Kalman alone (all intervals include 0); none improves accuracy beyond one series. S18 shows lower loss for loss time (−0.020) and the interaction (−0.015), but S18 is 64 reused series, 6 additions were tried, and the same features were neutral or worse on S12–17, so this is not treated as evidence. Descriptively, fast wins mark strong teams (team-season average win time vs map win rate r = −0.45) and fast-win share carries over to the next season (r = 0.29), but the rating already captures that strength.

## Follow-up 2: live in-series model (`live_backtest.py`, `out_live_backtest.csv`, `out_live_summary.json`)

After each map, predict the next map and the series winner. A = pre-series ratings with the current score; B = Kalman ratings also updated after each map of the series; C = B plus a momentum term fitted on earlier seasons only. Kalman settings are the frozen candidate's (chosen before S15), so S15–18 is the clean window.

| Window | A series acc / log loss | B | C | Next-map acc A / B / C |
|---|---|---|---|---|
| S12–17 (629 live states) | 75.4% / 0.4927 | 75.5% / 0.4867 | 75.8% / 0.4876 | 60.4% / 60.9% / 61.1% |
| S15–18 (435) | 74.3% / 0.4986 | 73.8% / 0.4990 | 74.3% / 0.4998 | 63.0% / 63.5% / 63.0% |

Once ratings update after each map, momentum disappears: the fitted term falls from +0.25 (fit through S8) to about 0 (−0.03 on all of S8–S18), and C is not better than B (next-map Δ log loss +0.0019, CI [−0.0017, 0.0053]). The +3.6-point "momentum" seen earlier was game 1 revealing current strength, not a psychological streak. Knowing the score after game 1 lifts series accuracy from ~69% (pre-match) to ~75%, almost all of it from the scoreline itself. The candidate's live command uses B (momentum fixed at 0).

Breakdown (same S12–17 run): right after game 1, on all 384 series, series accuracy is 79.7% with per-map updates (79.4% without) vs 68.8% pre-match for the same series. At open states after game 2 (179 states) it is 64.8%. The pooled ~75% above averages all live states. The game-1 winner wins the series 79.2% of the time; the pre-match favourite wins game 1 66.7% of the time.
