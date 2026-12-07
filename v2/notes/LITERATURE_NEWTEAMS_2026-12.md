# Literature dive 11: priors for new, promoted and expansion teams (round 266, 2026-12-07)

## Sources read
- "How to project newly promoted teams" (Unexpected Goals, football): start from the team's lower-league underlying
  numbers and apply a league-wide haircut (promoted teams' xG for -33%, xG against +72% on average since 2017-18), then
  blend 80% performance / 20% squad value (Transfermarkt). No team-specific dominance term.
- Lower-league English football with crowd-sourced player valuations (arXiv 2411.09085): Transfermarkt-weighted Massey
  improves Brier only by 0.001-0.002 and pre-season rank order (Kendall tau +0.05-0.06); valuations alone are not better
  than results-based ratings.
- FiveThirtyEight NFL/NHL Elo, expansion-team histories (Vegas vs Seattle): expansion teams start at a fixed below-average
  rating with heavy regression; outliers (Vegas) are not predictable from the setup.

## Compared with ours
| Practice | Ours | Result |
|---|---|---|
| Fixed below-average start for newcomers | R100 newcomer discount (won 38.1% vs 42.7% expected) | -0.0003 n.s., candidate for S19 |
| Lower-league numbers x league-wide haircut | R74-78 lower-tier results mapped to MPL (slope negative) | null |
| Player talent / value prior | R1/R2 player carry, R87-89 transfer prior, R106/R116 experience | small, n.s. or candidates |
| Heavy regression of returning teams | regress 0.7-0.9 tuned per league (R216) | in model |

## Queued
Nothing new: MLBB has no public player-value data (salary/market value) to play the Transfermarkt role, and the other
practices are already tested. The literature's gains are small even where valuations exist.
