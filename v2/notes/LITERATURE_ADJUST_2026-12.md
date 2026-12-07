# Literature dive 15 (round 321, 2026-12-07): adjusting hero/player stats for who uses them

## What is known
- Adjusted plus-minus (APM) and its ridge version (RAPM) come from basketball: regress the outcome on indicators for everyone on the floor at once, so a player's credit is net of teammates and opponents. The ridge penalty is what makes it stable with few observations.
- Esports versions: a Bayesian adjusted plus-minus for Dota 2 players and heroes (Journal of Quantitative Analysis in Sports 16(4), 2020, pp. 325-341) shows hero effects shrink a lot once player skill is in the model. The newer arXiv 2403.04873 (2024) studies hero and player contributions in pro MOBA play the same way. Older class projects (UCSD CSE158, 2015) and the AIIDE draft papers use raw hero win rates and find most of the signal is in matchups and synergies.
- The common lesson is that raw hero win rates are inflated by who picks them. Adjusting matters most where skill gaps are large, as in public ranked play with mixed MMR. It matters least where everyone is pro and the gaps are small.

## How it maps to our results
- R317-R320 (hero stats credited with result minus expected): rolling 2023-26 -0.0006 (n.s.), tuning 2021-22 worse, MSL holdout -0.0025 (borderline). This fits the literature: in pro MPL the skill gaps between the teams picking a hero are modest, so raw and adjusted stats correlate 0.96-0.99.
- R272 hero Bradley-Terry (joint hero ratings, no team term) was worse than form plus counters.

## One untested, testable idea
A RAPM-style joint model: walk-forward ridge logistic regression of the map result on the team-strength logit (fixed offset) plus +1/-1 hero indicators. Hero coefficients are then net of team strength in one fit, rather than credited after the fact. It is R272 with a strength offset and a ridge penalty in place of SGD. Queued as R325. Expectation: about the same as R317-R318, since raw and adjusted stats already agree.
