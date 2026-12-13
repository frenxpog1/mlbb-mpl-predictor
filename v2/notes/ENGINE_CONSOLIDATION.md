# Consolidating the prediction engines (round 478, audit P1; plan + first step)

Audit finding (confirmed): 447 Python files; 36 contain exec(); ~20 rating-engine classes (Engine, Kalman, EBKalman,
StackElo, TwoElo, FastElo x3, MapElo, SeriesElo, PlayerElo, ...); several scripts read another script's source, cut it
with split/replace and exec it (e.g. season_view.py, watch_first5.py).

## What is canonical (used by the scoreboard and the shipped tools)
- Loader: research/2026-12-05_all_leagues/backtest.load (+ league_patterns/build.load).
- Elo: backtest.Engine. Kalman: kalman_ml.Kalman. EB-Kalman: season_start.EBKalman. Ensemble: rolling_eval.py.
- Live: picks/live_model.py (+ draft_features.State). M8: picks/m8_model.py, m8_sim.py, m8_score.py, m8_live.py.
- Prospective: tools/prospective_test.py, tools/freeze_predictions.py, watch_first5.py, watch_score.py,
  score_preregistered.py. Frozen candidate scripts (md5 in PREREGISTERED_S19.md) stay byte-frozen on purpose.

## Plan (in order; each step must keep tools/reproduce_scoreboard.py byte-identical)
1. New package v2/mlbbpred/ with loader.py, engines.py (Engine, Kalman, EBKalman), ensemble.py, live.py; the old
   modules re-export from it, so existing scripts keep working.
2. Turn the frozen candidates' needed pieces into importable functions in a new module (frozen files untouched;
   md5 tests prove the function equals the frozen script's output on 2019-26).
3. Replace exec-of-source in the live tools (watch_first5.py, watch_score.py, season_view.py) with those imports.
4. Tests: tests/test_reproduce.py (scoreboard), tests/test_prospective.py (one-tournament case -> insufficient),
   tests/test_freeze.py (tamper detection), tests/test_loader.py (maps_known, bo_inferred, home cutoff).
5. Mark research/ scripts as archive (read-only history); new research imports mlbbpred only.
Status: step 0 done (this inventory); steps 1-5 queued after the P1 checks, before any new research round.
