# Brainstorm 9 (round 444, 2026-12-13)

Context: A441 (R441-443) shows that late in a season, mixing 10% of the roster-based pre-season prior back into the
forecast helps (-0.0068 LL on late series, every league and year), on S4 and on the plain ensemble alike. S4 helps
early. Why would in-season ratings drift too far from the roster prior, and what else follows?

| Idea | What it would tell us | Cost | Pick |
|---|---|---|---|
| A. Is it just a too-high late learning rate? Lower k / smaller Kalman process noise after 10 series, tuned 2019-21, vs the anchor | If lower late k matches the anchor, the anchor is a learning-rate fix (simpler); if the anchor still adds on top, the prior carries information the results don't | medium (rolling re-run of Elo leg only) | **R446** |
| B. One prior-weight schedule w(n) over the whole season (S4 early + anchor late as one curve) | tidier single item; checks whether the gap between 5 and 10 series is lost value | low | **R447** |
| C. Anchor in the live map model (late series) | live gain is usually the pre-match gain passed through; R420 showed S4 passes through | low | R448 (only if B holds) |
| D. Anchor strength by roster stability / league | stack anatomy showed parts split by team type; could show where the prior is most informative | low | fold into R447 as a diagnostic |
| E. Anchor at internationals (domestic-season prior at MSC/M) | internationals use different ratings (R425: S4 not applicable); the domestic prior is already the main input there | low value | no |
| F. Mean-reversion of the season standings (does the anchor improve the table forecasts of R436?) | season-level view | low | diagnostic in R447 |

Chosen: R445 meta-review 34 stays next in order? No: run R446 (A) first because it decides what A441 means; R447 (B+D+F);
R448 (C) conditional; R445 meta-review 34 after R447/448 (numbering kept for the queue position).
