# M8 World Championship: frozen pre-tournament forecasts

Frozen 2026-12-16 00:31:14 UTC, before the first M8 match (2026-12-17 05:00 UTC, per MLBBHub's schedule).
This commit is the outside timestamp. These files will not be edited; any later version gets a new ledger entry.

- `m8_teams.csv`: starting rating per team (`LOW` = unrated, rating 0, team-name fallback because M8 rosters were empty).
- `m8_matrix.csv`: every pairing's chance for team_a in a single map (Bo1), Bo3, Bo5 and Bo7.
- `m8_sim.csv`: tournament simulation (20,000 runs): chance to reach each stage and to win the title.
- `ledger_entry_1.jsonl`: the ledger line with each file's SHA-256 and the code hashes.

Scoring after each match day is descriptive (one event is too small for a pass/fail test), with PH teams reported apart.
Schedule data: MLBBHub (mpl.mlbbhub.com).
