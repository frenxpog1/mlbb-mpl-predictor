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
Status (round 479, 2026-12-13):
- Step 1 DONE: v2/mlbbpred/ (loader, engines, probability, prospective, frozen). Re-exports are the same objects as the
  research modules (tested), so results are identical. StackElo and DUR now live in mlbbpred.engines (first5_stack.py
  imports them); StackElo handles unknown map order like Engine.
- Step 2/3 DONE for the live tools: tools/watch_first5.py and tools/watch_score.py no longer read/cut/exec research
  sources themselves. Byte-frozen scripts (season_start_stack, persistent_anchor, live_anchor, transfer_prior_rolling)
  and the pinned watch item hero_adjusted_all run only through mlbbpred.run_frozen, which checks their md5 first
  (refuses if a frozen file changed). Output of both tools is identical to before except 10 live maps in 2026 with
  unknown map order, which are now skipped (intended).
- Step 4 DONE: tests/test_audit_fixes.py (9 tests: prospective test, freeze ledger, loader flags, order-independent
  updates, home-league cutoff, re-export identity, run_frozen refusal, frozen md5s). reproduce_scoreboard.py checks
  every headline number (fixed and MLBB_LEGACY=1).
- Step 5 (policy): research/ is history; ~33 research scripts still exec other research scripts. They are not used by
  the scoreboard or the shipped tools and are left as written (rewriting them would change history). New work
  imports mlbbpred.
