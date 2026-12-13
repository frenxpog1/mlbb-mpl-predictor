# Literature dive 26: player-value priors (R428, 2026-12-13)

| Source | Point | Relevance |
|---|---|---|
| [Match forecasts in UEFA club competitions: Elo vs Transfermarkt valuations (arXiv 2609.21674)](https://arxiv.org/pdf/2609.21674) | Elo and lagged market values about equally accurate alone; equal-weight pool best, joint model significantly beats Elo; lagged values miss summer transfers | Same pattern as our ensemble (equal pool wins) and our transfer priors (the value is in updating for roster moves) |
| [PandaSkill: player performance and skill rating in esports, LoL (arXiv 2501.10049)](https://arxiv.org/html/2501.10049) | Player ratings from in-game performance, role-normalised, combined into team strength | Our player-level attempts (R8 box-score shares, R154/R235 player Elo, R226 hero box scores) found role effects dominate raw shares; role-normalised production not yet tried as a *continuity* weight |
| [HLTV rating (Wikipedia)](https://en.wikipedia.org/wiki/HLTV) | CS uses a per-player performance rating widely as a strength proxy | No MLBB equivalent is published freely |
| [Win prediction in multi-player esports (arXiv 2011.01324)](https://arxiv.org/pdf/2011.01324v2.pdf) | Player-history features help modestly pre-game | Consistent with our small player-level effects |

## Free MLBB proxies for player value
- Transfer fees and salaries: not public.
- Box scores: MLBBHub (PH/ID/MY S17-18; credit "Data: MLBBHub (mpl.mlbbhub.com)") and id-mpl.com (MPL ID S9-S18, 725 matches).
- Already used: individual box-score shares as strength (R8, useless: role), gold-margin prior (R9 null), box-score
  season-start prior (R32: CV R2 .18 vs .09, then R9 null in Kalman).

## Untested idea -> queued as R432
Production-weighted returning share (Connelly-style; watch item since R223): the share of last season's team
gold/damage (role-normalised: each player's share relative to his role's average) that returns on this season's roster,
as a complement to S4's headcount-based parts. Testable now for MPL ID only (id-mpl.com box scores S9-S18, ~70-80
team-season boundaries), on early series 2022-26 as a logit term next to S4, coefficient fit on ID 2022-23 seasons
only and scored on 2024-26 (or leave-one-season-out), tournament bootstrap. Expect small; skip adoption unless it
adds to S4 out of sample.
