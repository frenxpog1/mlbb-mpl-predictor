# Multi-league layer, step 1 (2026-12-04)

Built by `v2/multi_league_import.py` from the MLBBDex mirror already in `data/external/dex/` (Liquipedia lineage, CC BY-SA 3.0). Not independent of Liquipedia. Nothing here is admitted to training.

| Tournament | Played series | Maps (all with winner, side, duration, picks, bans) |
|---|---|---|
| MPL ID S18 | 80 | 215 |
| MPL MY S18 | 64 | 170 |
| MPL PH S18 | 64 | 172 |
| MSC 2026 | 50 | 110 |
| M7 | 61 | 137 |

Files: `series.csv`, `maps.csv`, `rosters.csv` (registered rosters, not lineups), `substitutions.csv`, `teams.csv` (team id + names seen + home league), `player_links.csv` (players registered in 2+ tournaments), `checks.csv` (every check, pass or FLAG), `summary.json`.

Checks: 3,542 run, 3 flagged and left as found:
- MPL PH S18: 43/64 series have no date in the mirror; M7: 12/61. Their order is known only by week or bracket. The PH ones were matched to the official ph-mpl.com set by team pair + score (all 64 agree; 29 of 36 pairings have a unique official date).
- MSC 2026: the dex summary counts 54 series, the pages hold 50 played series. Map totals agree (110). Unexplained until the Liquipedia pages are fetched.

Known limits: player links are by name only (the mirror has no player page links), so same-name players in different regions could be merged wrongly; Liquipedia player pages will settle this. Teams outside MPL ID/MY/PH (e.g. Team Spirit, Team Falcons) have no home league yet.
