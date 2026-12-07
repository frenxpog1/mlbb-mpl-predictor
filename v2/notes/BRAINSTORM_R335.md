# Brainstorm R335: signals not derived from match results (2026-12-07)

Screen (R332): a new member must add ambiguity >= 2x the Elo/EB-Kalman pair and signal corr >= 0.05. Results-only engines all fail, so each idea below must bring information the ratings cannot see.

| # | Signal | Data now? | Expected new info | Prior evidence | Verdict |
|---|---|---|---|---|---|
| 1 | Ranked hero win rates (mlbb.io) as a draft prior | 2 days only | medium (meta, not pro results) | ranked vs pro hero rate corr 0.19 (earlier round) | watch, ~Jan 5 |
| 2 | id-mpl box scores (gold, damage shares) | ID S9-S18 | low | R8 gold Elo n.s.; shares = role | closed |
| 3 | Transfer dates / roster continuity | yes (8,950 moves) | low | R88-89 transfer prior; core index adopted | covered |
| 4 | Staff/coach changes | yes | low | R5 null | closed |
| 5 | Schedule, rest, travel, time zone | yes | low | R4 prep time null; R34 travel null | closed |
| 6 | Patch notes text | partial | low | R9 patches null; R14 buff/nerf null | closed |
| 7 | Player age (birth dates on player pages) | not cached here; Mac only | medium for season-start changes | none | needs a Mac fetch of birth dates, later |
| 8 | **Cross-region imports (player nationality vs league)** | **yes, roster_flag in player_identity.csv** | **medium: imports' strength is invisible to domestic-only carry** | pooled carry hurt (round 1); PH dominates internationals (77.6%) | **test now** |
| 9 | Prize pool / stakes | sparse | low | R66 stakes not measurable | closed |
| 10 | Team experience / rookie share | yes | already in the core index | R310 duplicates the index | closed |

## Chosen for R336: Filipino imports in non-PH leagues
Since round 1, player ratings carry over only from domestic leagues, because international carry hurt. A PH player joining an MPL MY, SG or ID team therefore arrives as an "unknown" mover, even though PH players are the strongest region on average. Hypothesis: at season start, the number of new PH-flagged players on a non-PH roster predicts the team's season strength beyond the EB prior.

Test design:
- rolling origin 2023-26 on MY/SG/ID series;
- feature = count (0-5) of PH-flagged players new to the team that season, plus the share of foreign-flagged players overall;
- add it to the EB prior regression (core, mover, imp, 1) as a 5th column, refit before each year;
- compare LL with compare_rolling-style tournament bootstrap;
- run the R332 screen on the new eb_kalman column first.

Expect it to help mostly in the early phase. A small n is likely: count how many team-seasons have 1+ PH imports.

## Correction after reading season_start.py
The EB prior already has an 'imp' column: the previous-team strength of players coming from another league. But that strength is *league-relative* (0 = average in the old league), so a PH-average import counts as an MY-average one. The refined R336 test: split imp into imp_from_PH (strength sum) + n_from_PH (count share, a level shift for the league gap) and imp_other. The level shift is the part the ratings cannot see. The rest of the design is unchanged (rolling 2023-26, refit the prior before each year, screen first).
