# Literature dive 5: what predicts off-season change in team strength (round 223, 2026-12-07)

| Source | Finding | Our equivalent |
|---|---|---|
| Aldous, "What can you predict about a team's performance next season?" (stat.berkeley.edu) | Regression to the mean is the main predictable part; top/bottom-3 teams regress in 53-85% of cases depending on sport/league | R1 persistence (PH/ID .97, MY .83, SG .64); per-league regress already tuned per year (R216) |
| SABR, "The Accuracy of Preseason Forecasts" | ESPN experts' preseason MLB standings (+0.56 rank index) did not beat last season's final standings (+0.62) | R44: preseason expert rankings ~ model; R150/R207: our pre-season Spearman 0.43 (PH 0.60, S18 PH 0.95) |
| Rotowire, preseason AP poll reliability (12 playoff-era years) | Preseason top teams usually stay good, but the poll mostly encodes last season + program | Same as above |
| Connelly / ESPN returning production (college football) | Share of last season's production (snaps, yards, tackles) that returns, weighted by production not headcount, is one of the better predictors of change vs last season | R26 retention share (headcount; null), R2/R87-90 player carry (strength travels ~0.7/season). NOT tested: production-weighted returning share |
| LoL off-season report cards, "Transfer season: blending synergy with skill" (Dot Esports) | Narrative: new rosters lack synergy early, then catch up | R114 familiarity (shared maps) -0.0015 borderline, frozen in the S19 pre-registration (core index) |

## Verdict
Published work agrees with ours: off-season change is mostly unpredictable beyond regression and roster carry;
experts do not beat last season's table. One untested idea: **production-weighted returning share** (Connelly) -
the share of last season's team gold/damage/kill participation that returns, instead of a headcount. It needs
per-player box scores across a season boundary. MLBBHub now gives them for PH/ID/MY S17-18, i.e. one boundary
(S17 -> S18, ~24 team-seasons): far too few (R210-style power: a 5-pt effect on the first 10 series needs ~570
team-series, ~60 team-seasons). It becomes testable cumulatively as S19 and S20 land; added to the watch list as a
data-dependent item, not a test now.

Sources: stat.berkeley.edu/~aldous/Real-World/regress_sports.html; sabr.org/journal/article/the-accuracy-of-preseason-forecasts/;
rotowire.com/cfootball/article/how-reliable-is-the-preseason-poll-126481; espn.com college-football returning production 2026;
dotesports.com/league-of-legends/news/transfer-season-blending-synergy-with-skill-7266.
