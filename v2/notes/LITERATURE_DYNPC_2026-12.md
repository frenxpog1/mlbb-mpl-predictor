# Literature dive 27 (round 440, 2026-12-13): dynamic paired-comparison models with covariates at season starts

Question: does the literature on dynamic Bradley-Terry / state-space ratings with team covariates suggest a season-start
idea this project has not already tested?

| Source | Idea | Already covered by | Status |
|---|---|---|---|
| Glickman (1993 thesis; Glicko), Glickman & Stern (1998) state-space NFL model | team strength random walk with season-break variance inflation and regression to mean | EB-Kalman with season variance bump (R7-R10), R359 start variance by turnover | covered |
| Cattelan, Varin & Firth (2013) dynamic BT with exponentially weighted past | weight decay of old results | R2/R372 learning-rate and memory tests, S2 two-season memory | covered |
| Koopman & Lit (2015, 2019) score-driven football models | GAS updates (score as innovation) | literature dive 23 / R384 (AR(1) innovation) | covered |
| Spectral dynamic BT (arXiv 2307.16642), BT with time-varying covariates (arXiv 2003.00083) | kernel-smoothed strengths, covariates in the strength equation | R419 core index, R432 production share, R365 bought core (covariates null beyond S4) | covered |
| KenPom / TeamRankings / EvanMiya preseason ratings | preseason rating from program baseline + returning minutes + recruits, regressed to mean | S1 transfer priors (R87-90), R223/R432 production share, lit dives 21/26 | covered |
| KenPom preseason-ratings posts (kenpom.com/blog/?p=1167 and later) | the preseason rating keeps predictive value late into the season: blending it back in beats using only in-season ratings | not tested: our Kalman/Elo use the prior only as the starting state, which random-walk drift then forgets | **new -> R441** |
| Manner (NBA state-space, uni-graz) | home advantage + team strength state space for NBA | rating-model comparisons R1-R3 | covered |

## Queued
- **R441 persistent prior anchor.** Pull each team's in-season S4 rating toward its pre-season S4 prior every series
  (mean-reverting state around the prior instead of a pure random walk), strength a in {0.02, 0.05, 0.1}, tuned
  2019-21, tested 2022-26 rolling, early and all series vs S4. If null, the KenPom finding is a college-basketball
  feature (big roster churn, few games) that MLBB's tighter seasons do not share.

Sources: https://kenpom.com/blog/preseason-ratings-2015/ , https://kenpom.com/blog/?p=1167 ,
https://www.teamrankings.com/blog/help/new-pre-season-ratings-methodology ,
https://blog.evanmiya.com/p/team-preseason-projection-notes-and , https://arxiv.org/pdf/2307.16642 ,
https://arxiv.org/pdf/2003.00083.pdf , https://eprints.lancs.ac.uk/226018/1/RSS_Football_paper_final.pdf ,
https://static.uni-graz.at/fileadmin/_Persoenliche_Webseite/manner_hans/Publikationen/NBA_revision2.pdf ,
https://fivethirtyeight.com/features/how-our-nba-predictions-work
