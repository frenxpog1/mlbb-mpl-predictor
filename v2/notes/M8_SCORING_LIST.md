# What M8 can score (round 469, 2026-12-13)

M8: wildcard Dec 17-20 (Bangkok), Swiss Jan 3-10, knockouts Jan 14-19, final Jan 23 (Istanbul). Expect ~67 series
(~20 wildcard, ~33 Swiss, ~14 knockout). Every script below was checked to exist on 2026-12-13. Commands run from v2/.
Data needs: a Mac snapshot with M8 results (Liquipedia), and/or MLBBHub (`tools/mlbbhub_fetch.py` +
`tools/mlbbhub_flatten.py`, credit "Data: MLBBHub (mpl.mlbbhub.com)").

## Scorable at M8
| Item | What is scored | Command | Min n / what M8 can show |
| --- | --- | --- | --- |
| Pre-match model (p_pre) | Series accuracy, log loss, running E-value vs coin | `python -I picks/m8_score.py --out <dir>` | Calibration bands in M8_MONITORING_PLAN.md (final 80% band 63-76%); E >= 20 = beats a coin |
| Variants p_sd75 / p_roll / p_ke | Same, side by side | m8_score.py (same run) | Cannot separate versions (~630 series needed); log for cumulative scoring only |
| Group vs knockout discount (R85) | Calibration slope, Swiss vs knockout | m8_score.py group/KO split | Descriptive (33 vs 14 series) |
| After-G1 call vs G1-winner rule | Live accuracy after map 1 | m8_score.py after-G1 column | Descriptive; gain expected only in Bo5/Bo7 |
| Live series model (+draft, stomp, exact) | Map and series log loss during series | `python -I picks/live_model.py ...` / `picks/m8_live.py --replay` | Stomp term needs fast-map cases (~a few dozen); cumulative with S19 |
| Exact-score urn (R127, R268 Bo5) | Final-score chances | live_model.py `--exact`; research/.../bo5_exact_msl.py style check | Knockouts give ~14 Bo5/Bo7, watch only |
| Draft signal at internationals (R52) | Map LL with vs without draft features | `tools/watch_score.py --after 2026-12-17` (domestic by default; run the draft part on M8 maps by hand) | ~150-180 maps: enough to see a -0.005 effect roughly half the time |
| Title / stage odds (m8_sim, sd 150) | TRPS of final placements | `research/2026-12-05_why_teams_win/sim_trps.py` after the final | One event: descriptive |
| Re-pick after loss (R174), Bo1 blue side (R179) | Watch items | by hand from M8 maps | Retired as untestable alone (R210); log for cumulative |
| Frenx's title pick (Team Falcons PH, model 10.9%) | Yes/no | frenx_vs_model/m8_title_picks.csv | Scores the pick, not the method |

## Not applicable at M8 (domestic-only items)
- S4 season-start stack and S4-live (R425: teams arrive with ~17 domestic series, so the season-start part is over).
- A441 / A441-live / a441b anchor (needs a team's series count inside a domestic tournament; also R467: no MDL replication).
- R384 residual feedback (R393: null at internationals).
- Frozen PREREGISTERED_S19 pre-match items (experience core, champion share, familiarity...): S19 domestic.
These are scored on MPL S19 (from ~Feb 2027) with `tools/watch_first5.py` and `score_preregistered.py` (see M8_RUNBOOK.md).

## Order on M8 days
1. Roster names land -> `picks/m8_model.py --snapshot ...`, `picks/m8_sim.py --sims 20000`, `picks/m8_viewing_pack.py`.
2. During matches -> `picks/m8_live.py --interval 60` (MLBBHub /live, at most once a minute).
3. After each match day -> new snapshot or MLBBHub fetch, then `picks/m8_score.py`.
4. After the final -> sim_trps.py, title pick, M8 section in the journal; carry variant logs into the cumulative file.
