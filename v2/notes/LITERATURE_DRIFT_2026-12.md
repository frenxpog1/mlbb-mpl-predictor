# Literature dive 9: forecasting under concept drift (round 249, 2026-12-07)

Question: do sports/esports methods for non-stationary strength suggest anything we have not tested?

## Sources read
- Bayesian weighted discrete-time dynamic models for football (arXiv 2508.05891). Each team and period gets its own
  precision for borrowing from the previous period (commensurate prior, spike-and-slab hyperprior), so a team
  "carries" last period only as far as the data justify. Gains vs fixed random-walk dynamics are small and mixed
  (Brier usually within 0.01, RPS a few thousandths), one season of evaluation.
- Adaptive Glicko-2 for football (arXiv 2607.01722). Fixed "structural shocks" to rating/RD/volatility at season starts
  and transfer windows: shocks alone improve Brier by 0.33%; most of the 4% gain is home advantage and margin.
  Market still better. Same idea as our Kalman season-variance bump (adopted in research candidate, R7) and
  EB-Kalman (R2).
- Changepoint detection in player metrics (arXiv 2510.25961). Likelihood-ratio changepoint + split-sample check;
  controls false alarms but shows no forecasting gain.
- Late patches in LoL Worlds (arXiv 2610.07427), Nerfs/buffs impact (WPI LoL crawler): patches move hero win rates,
  which our hero-form term already follows (R14, R160).

## Compared with what we tested
| Idea | Our test | Result |
|---|---|---|
| Season-start variance bump / structural shock | Kalman bump (2026-12-04), EB-Kalman R2, ensemble R3 | adopted as ensemble member; small gain |
| Fixed exponential forgetting / decay | A2, R2, R54 memory lengths, R218 grid averaging | flat |
| Meta/patch change detection | R6 JS-divergence detector, R9/R160 patches | null |
| Uncertainty-scaled updates | R157 | null |
| Transfer-informed priors | R87-R89 | n.s. |

## Untested (queued)
1. Per-team two-regime season start: each team-season starts as a mixture of "same team" (carried rating) and "new
   team" (league-mean prior); the mixture weight is updated by the team's first results (and roster retention as a
   prior). This is the discrete version of the per-team commensurate prior. It targets the gap found in R213 (returning
   teams' first 5-10 series). Queue as R255.

Nothing else is new: the literature's gains come from shocks/home advantage/margin, all already tested here.
