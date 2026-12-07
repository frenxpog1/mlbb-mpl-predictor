# Literature dive 4: carrying player value across rosters (round 211, 2026-12-07)

Question: do sports that rate players and carry them across team changes do anything we have not tried
(rounds 1-2, 26-29, 60, 87-90, 103, 120, 154 in research/2026-12-05_why_teams_win/README.md)?

| Source | What it does | Our equivalent | Status |
|---|---|---|---|
| KenPom preseason ratings (college basketball, kenpom.com/blog/preseason-ratings-2015) | team = program baseline (5 seasons, recent weighted, budget) + personnel (returning players weighted by minutes and role, 2-year window); recruits small credit; "conference gravity" pulls outliers to league mean; coaching change lowers rating, more for strong baselines | R1-2 player carry (~0.7/season), R27 two-season memory, R120 org history (null OOS), R103 hierarchical shrink | Mostly tested. Untested: coach-change penalty that scales with the team's previous strength (we only tested a flat effect, R5/R147). Minutes weighting not possible outside MPL ID (roster cards have no per-player maps). |
| EvanMiya / TeamRankings preseason projections | player-level projections aggregated by projected minutes; regression to mean by data volume | R87-90 transfer prior, R60 season-start noise | Tested (null/weak). |
| PandaSkill (LoL, arXiv 2501.10049) | per-role ML performance score from in-game stats feeds OpenSkill player ratings; region meta-rating for cross-region | R8 box-score shares (useless, role-driven), league offsets (R13-15) | Tested where data exists (ID only). Performance-based ratings need per-player stats we lack for PH/MY/SG. |
| Player Kernel (arXiv 1609.01176), Markov random field team strength (1305.1998) | team strength as a learned kernel over implicit player contributions | R2/R154 player Elo, R159 embeddings | Tested in spirit (player Elo, embeddings): no gain over team ratings. |
| Transfer Portal (soccer, arXiv 2201.11533) | hierarchical Elo (continent > league > team); regression prior for low-data players/promoted clubs, heavily weighted at first and replaced by data as minutes accumulate; team context matters most | league offsets; R60 decaying season-start noise; R87 transfer prior; R100 newcomer discount | Tested (weak/null). Their finding that team context dominates individual carry matches our R2 (past-team strength explains R2 0.16-0.32). |
| Elo vs Transfermarkt in UEFA (arXiv 2609.21674) | market values as a strength prior | none: no free MLBB market-value/salary source | Not possible. |

## Verdict
The literature's player-carry tools are things we already ran; their reported gains come from data we do not
have (minutes per player, per-player event stats, market values). One genuinely untested idea:

- **Coach change x previous strength (KenPom):** a new head coach costs strong teams more than weak ones (strong
  teams have more system to lose; weak teams may even gain). Our coach tests (R5, R147, R183) were flat effects.
  Data: staff rows in cached roster cards. Rough power (power_table.py method): if strong-team coach changes
  cost ~5 pts in the first 5 series, ~570 series are needed; 2019-26 has roughly 100-150 coach-change team-seasons
  x 5 = 500-750 series, so borderline but testable. Queued as round 217.

Sources: kenpom.com/blog/preseason-ratings-2015, blog.evanmiya.com/p/team-preseason-projection-notes-and,
teamrankings.com/blog/help/new-pre-season-ratings-methodology, arxiv.org/abs/2501.10049, arxiv.org/pdf/1609.01176,
arxiv.org/pdf/1305.1998, arxiv.org/pdf/2201.11533, arxiv.org/pdf/2609.21674.
