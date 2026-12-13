# Audit 2 (Frenx, 2026-12-13 23:36Z, on round 481): all 10 findings confirmed and fixed in round 482

| # | Finding | Fix | Regression test |
|---|---|---|---|
| 1 | backtest.series_p treated Bo1 (and Bo2) as Bo3 | canonical mlbbpred/probability.series_p: Bo1 = p, Bo2 = decided 2-0 chance p^2/(p^2+(1-p)^2), only 1/2/3/5/7 accepted, p must be in (0,1); backtest.series_p delegates (MLBB_LEGACY=1 keeps the old helper) | test_bug1 |
| 2 | picks/m8_live.py looked up bo1_p_a -> 50% for every Bo1 (342/342) | Bo1 reads map_p_a; a pair in the matrix without the column is an error, not 50% | test_bug2 (all 342 pairs, both orientations) |
| 3 | any --checkpoint name (e.g. 'banana') could print PASS, also on development data | prospective_test.validate_checkpoint: only C1-S19 / C2-S20 / C3-2028; C0-M8 descriptive; window fixed from 2026-12-07; pseudo or earlier --after refused; C1/C2 need finished S19/S20 playoffs in PH, ID and MY, C3 needs 2029; label() refuses an unvalidated checkpoint. Runs with --after before 2026-12-07 are always PSEUDO | test_bug3 (incl. the 'banana' command) |
| 4 | m8_score.py read frozen files without checking hashes or event | freeze_predictions.verified_files: whole ledger must verify, same --event (default M8), file hash unchanged, frozen before first match; else the scorer refuses | test_bug4 |
| 5 | MPL SG S11 2026-05-24 (Absolute Zero vs Sindicate, 1-2, recorded B,B,A) counted as known order | mlbbpred.probability.legal_sequence in the loader; illegal orders -> maps_known False, map_order_flag 'illegal_sequence' (1 series in the data) | test_bug5 |
| 6 | not-frozen fallback rows entered the M8 aggregates | prospective summary uses frozen rows only; fallback rows printed as RETROSPECTIVE (not evidence) | test_bug6 |
| 7 | live tools accepted pre 1.4 and Bo4 (printed 100%), one-sided drafts | draft_helper.check_live: pre in (0,1), Bo 1/3/5/7, valid undecided score; live_model refuses a one-sided draft; m8_live ignores incomplete drafts | test_bug7 |
| 8 | p2 player scripts hard-coded /mnt/project-files paths | MLBB_HUB_DIR, MLBB_IDMPL_DIR, MLBB_LINEUPS(_DIR) and --lineups/--out; clear message on how to build the inputs (data is not redistributable) | test_bug8 |
| 9 | verify passed with no ledger | a missing or empty ledger is a verification problem | test_bug9 |
| 10 | direct runner sat above the tenth test | runner moved to the end, lists/runs every test_ function, exits non-zero on failure | test_bug10 |

Effect on the development scoreboard (tools/reproduce_scoreboard.py, fixed mode; 179 of 3,492 series probabilities
change, 7 picks flip): ensemble 65.52% -> 65.55%, log loss 0.6207 -> 0.6205; Elo 65.12% -> 65.15%, 0.6257 -> 0.6254.
PH: ensemble 66.89% (same), log loss 0.6018 -> 0.6024; Elo 67.48% -> 67.58%, 0.6069 -> 0.6077. Live states 4,797 ->
4,795 (the quarantined SG series). MLBB_LEGACY=1 still reproduces the r913 CSV byte for byte.
Frozen research scripts (season_start_stack, persistent_anchor, live_anchor, ...) keep their md5 but call the shared
series_p, so their Bo1/Bo2 rows now use the correct maths; this is a bug fix in a shared helper, not a protocol change.

20 tests pass (pytest and `python3 tests/test_audit_fixes.py`). CI: .github/workflows/tests.yml (for the public repo)
runs the tests on every push. Not fixed here (P2 in the audit): consolidating the remaining archived research copies
of series maths (kalman_candidate.py, player_rating_test.py, id_player_elo.py) - history only, not used by live tools.
