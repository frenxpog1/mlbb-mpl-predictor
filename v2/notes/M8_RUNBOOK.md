# M8 runbook (written round 141, 2026-12-07)

M8 World Championship: wildcard Dec 17-20 (Bangkok), Swiss Jan 3-10, knockouts Jan 14-19 (first round Bo3), final
Jan 23. Everything below was dry-run on 2026-12-07 with snapshot mac_update_2026-12-06b and works end to end.

## When player names land on Liquipedia's M8 page (rosters are blank as of 2026-12-06)
1. Get a fresh Mac snapshot (data-expansion thread / weekly updater) into data/multi_league/mac_update_<date>/.
2. Refresh picks/m8_participants.csv wildcard rows to the MLBBHub events/m8 team names, then `python -I picks/m8_model.py --snapshot data/multi_league/mac_update_<date> --participants picks/m8_participants.csv` -> m8_teams.csv, m8_matrix.csv. Check every MLBBHub match has a matrix row (round 489).
   Check every team's `confidence`: today 6 teams are LOW (rating 0: Aurevia, DreamMax, FUT, LYON, Team Yandex,
   Titan AR) and the rest are team-name matches with 0 known players. Real rosters were worth ~5 pts at past
   internationals (round 90), so this rerun matters most.
3. `python -I picks/m8_sim.py --sims 20000` (default --sd 150) -> m8_sim.csv title/stage odds.
3a. `python3 -I tools/mlbbhub_fetch.py /mnt/project-files/mlbbhub && python3 -I tools/mlbbhub_flatten.py /mnt/project-files/mlbbhub/<date>` (MLBBHub: M8/S19 results, per-map lineups; credit "Data: MLBBHub (mpl.mlbbhub.com)").
3c. During M8 matches: `python -I picks/m8_live.py --interval 60` (polls MLBBHub /live at most once a minute; prints score, pre-series and live odds after each map, with the draft once locked). Offline check: `--replay <match.json>`; `--once` for a single poll.
3b. `python -I picks/m8_viewing_pack.py` -> picks/M8_VIEWING_PACK.md (top-8 matchup odds); copy to frenx_vs_model/.
4. Copy m8_*.csv to /mnt/project-files/frenx_vs_model/.

## During the event (after each match day, needs a snapshot with results)
5. `python -I picks/m8_score.py --out <dir>` -> scoreboard for p_pre / p_sd75 / p_roll / p_ke / after-G1,
   group vs knockout. M7 dry run: p_pre 72.1%, LL 0.585; after G1 85.4%.
6. Live in-series odds: `python -I picks/live_model.py ... [--prev-minutes M] [--exact]` (frenx_vs_model copy).
   Draft cheat sheet: frenx_vs_model/m8_draft_cheatsheet.md, draft_helper.py.

## After the final (Jan 23)
7. Score the frozen items: `cd research/2026-12-05_why_teams_win && python3 score_preregistered.py --after 2026-12-07`
7b. Score the watch items (round 326; MPL domestic maps, so S19 rather than M8): from v2/ `python3 -I tools/watch_score.py --after 2026-12-07` -> out_watch_score.json (adjusted hero stats automated; other watch items listed as manual).
   (rerun rolling_eval.py on the new snapshot first; see its docstring). Below 30 series / 60 maps it says
   "not enough data yet". International variants are judged by m8_score.py.
8. Score Frenx's title pick (Team Falcons PH, model 10.9% then) from frenx_vs_model/m8_title_picks.csv.
9. Record pass/fail per frozen item in the journal; adopt only passes (one-sided p < .05, no refit).

## Gotchas
- m8_sim.py overwrites picks/m8_sim.csv: use --sims 20000 for the shipped file.
- Wildcard Bo1s are ~61% predictable and draft does not help there (round 82).
- Group/Swiss favourites are overconfident (slope 0.62, round 85); knockout ~calibrated.

## Readiness re-check (round 195, 2026-12-07)
All steps re-run on snapshot mac_update_2026-12-06b: m8_model.py reproduces m8_teams/m8_matrix byte for byte (6 LOW
teams unchanged), m8_score.py says "no played series yet", score_preregistered.py runs (frozen items 1-6 wait for
data, 7 via m8_score), live_model.py --exact and draft_helper.py draft work; frenx_vs_model copies match picks/.
Watch items (S19_M8_watchlist.md) have no frozen scorer: score each by re-running its script with training years
<= 2026 and test = new series only (no refit on the new data):
- R171 slot counters: slot_draft.py · R173 champion hangover: hangover.py · R174 intl re-pick: repick.py
- R165 lower bracket: lower_bracket.py · R179 intl Bo1 blue side: bo1_side.py
Each needs a `--after 2026-12-07` test split added when the data lands (small edit; do it then).
New viewing aid: frenx_vs_model/exact_score_sheet.md (round 193).

## S19 pre-season (round 207)
When a snapshot has the MPL S19 pages (teams + rosters): `python3 picks/s19_preseason.py --season "MPL/Philippines/Season 19" --out s19_ph.csv`
(same for Indonesia/Malaysia). Dry run on S18 (data before S18 only): Spearman PH 0.95, MY 0.74, ID -0.03.
Off-season transfer view (round 439): from research/2026-12-05_why_teams_win/ run s19_prior_dryrun.py (S18 lineups + dated
transfers after S18 -> per-team prior, out_s19_prior_dryrun.json). Re-run after the Mac updater refreshes Player Transfers
(point transfer_prior.TR at the newest snapshot via a copy, not by editing frozen scripts).

S19 (when MLBBHub lists S19 before the Mac snapshot has it):
1. Fetch + flatten (step 3a).
2. `python3 -I tools/hub_to_score.py /mnt/project-files/mlbbhub/<date> --out /tmp/hubmerge --merge --after 2026-12-07`
   (core snapshot + hub series the core lacks; check 'unmapped_teams' is empty, else pass --alias region,hub_name,core_key CSV).
3. Copy /tmp/hubmerge/{series,maps,rosters}.csv over a COPY of data/multi_league/mac_update_2026-12-05/liquipedia_2026-12-05
   (keep the original), rerun rolling_eval.py, then score_preregistered.py. Hub picks keep hub spellings; loaders run
   hero_alias.canon_maps. Credit: Data: MLBBHub (mpl.mlbbhub.com).

See notes/M8_MONITORING_PLAN.md (round 275) for how to read the running M8 record: accuracy bands by checkpoint and the anytime-valid E >= 20 rule.


## S19 watch-item scorers (round 379)
After rolling_eval.py on the S19 snapshot: `python3 -I tools/watch_score.py --after 2026-12-07` (live-map items) and `python3 -I tools/watch_first5.py --after 2026-12-07` (R364 stacked first-5, pre-match). Frozen tests: `score_preregistered.py --after 2026-12-07`.
S4 season-start stack (round 412, key s4 in out_watch_first5.json): before watch_first5.py, from research/2026-12-05_why_teams_win/ run `python3 -I rolling_eval_transfer.py /tmp/r88 && cp /tmp/r88/out_rolling_predictions.csv out_rolling_predictions_transfer_r88.csv` (after rolling_eval.py). Two-season memory needs nothing extra.
A441 persistent prior anchor (round 443, key a441): scored by the same watch_first5.py run on late series (both teams >= 10 series), vs S4 and vs ensemble; needs the same S4 inputs, nothing extra. Expect a verdict only after S19 late weeks (~Apr 2027) and likely 2-3 seasons.

Smoke test (round 461, 2026-12-13): reproduce_scoreboard.py 20 s (no mismatches), watch_first5.py 6 s, watch_score.py 7 s, score_preregistered.py 5 s; all report "not enough data yet" after 2026-12-07. Note: research scripts import common.py from their folder, so run score_preregistered.py from research/2026-12-05_why_teams_win/ without -I (python3 score_preregistered.py --after 2026-12-07), or with -I via the sys.path wrapper; the tools/ scripts work with -I.

## Freeze predictions before every match day (round 476, audit P0-4)
After step 2/3 and BEFORE the first match of the day:
`python3 -I tools/freeze_predictions.py freeze --event "M8 <stage> day N" --first-match <UTC start of first match> --code picks/m8_model.py picks/m8_sim.py picks/live_model.py --files picks/m8_teams.csv picks/m8_matrix.csv picks/m8_sim.csv`
(ledger: /mnt/project-files/forecast_ledger/ledger.jsonl, hash-chained; refuses a freeze after the first match).
Check with `python3 -I tools/freeze_predictions.py verify`. Send the new ledger line to the GitHub mirror thread for an
outside timestamp. m8_score.py results count only for predictions frozen before each series' start.
Prospective scorers (watch_first5.py, watch_score.py, score_preregistered.py) print "interim" unless run with
--checkpoint C1-S19 / C2-S20 / C3-2028 (PREREGISTERED_S19.md "Evaluation schedule").

## Scoring from MLBBHub (round 490)
Liquipedia results reach this machine only with a new Mac snapshot. Score straight from MLBBHub instead:
`curl -s https://mpl.mlbbhub.com/api/v2/events/m8 > /mnt/project-files/mlbbhub/m8_<date>.json` then
`python3 -I picks/m8_score.py --ledger /mnt/project-files/forecast_ledger --event "M8 pre-tournament" --hub /mnt/project-files/mlbbhub/m8_<date>.json`.
Prints prospective rows only in the summary, plus a PH-team split. No after-game-1 column (the feed has no map order).
Data: MLBBHub (mpl.mlbbhub.com).
