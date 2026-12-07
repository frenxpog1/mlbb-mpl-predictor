# Simplicity ladder (Round 370, 2026-12-07)

How much does each layer of the model add? The test covers 3,492 domestic MPL series (PH, ID, MY, SG) from 2019-26. Each model is walk-forward and uses only past data, with settings chosen on earlier years.

Log loss: lower is better; 0.693 is a coin flip. Gap = log loss minus the full ensemble's. The CI is a tournament bootstrap.

| Rung | What it knows | Accuracy | Log loss | Gap to ensemble (95% CI) |
|---|---|---|---|---|
| Coin flip | nothing | 50% | 0.693 | +0.073 (0.056..0.091) |
| Pre-season prior only | last-season strength of each team's players, never updated | 58.8% | 0.666 | +0.046 (0.030..0.062) |
| In-season map win % | this tournament's results only, shrunk | 64.9% | 0.656 | +0.036 (0.026..0.044) |
| Plain Elo | k=32, every team starts at 0 | 64.6% | 0.636 | +0.015 (0.008..0.022) |
| Tuned Elo + player carry | ratings follow players between seasons | 65.3% | 0.625 | +0.005 (0.002..0.008) |
| EB-Kalman alone | prior from players' past teams plus uncertainty-aware updates | **65.6%** | 0.622 | +0.002 (-0.001..+0.005) |
| Ensemble (official) | mean of Elo and EB-Kalman (logit) | 65.5% | 0.621 | 0 |

First-5 series of a tournament vs later series:
- **Win % alone** is very poor early (0.687, almost a coin flip) but decent later (0.636).
- **The pre-season prior alone** is better than win % early (0.659 vs 0.687), and much worse later.
- **The ensemble** gains most early: Elo is 0.0064 behind it in the first 5 series and 0.0034 after.

## Reading
- **Where the gains come from:** about 80% of the total gain over a coin flip (0.058 of 0.073) comes from just counting results in-season with a rating update (plain Elo). Carrying ratings with players across seasons adds another 0.010. Uncertainty-aware updates (Kalman) add 0.003. The ensemble adds the last 0.002.
- **The smallest model within 0.002 LL of the ensemble is EB-Kalman alone.** It has slightly higher accuracy (65.6% vs 65.5%) and its CI includes 0. For a minimal repo or teaching version, EB-Kalman alone loses almost nothing.
- **The pre-season prior is weak on its own** (58.8%): last season tells you something, but most of what matters is learned in the first few weeks. This is the "early-season lever" from R341-R368.

## Live ladder (from earlier rounds)
- Score only after game 1: about 80% (game-1 winner rule).
- Score plus pre-series strength: 71.0% at draft-known states.
- Plus draft (hero form and counters): 71.7%.

## Robustness to data errors (Round 371)
Each 1% of wrong map results in the history costs about 0.0015 log loss (about 0.4 accuracy points). Our cross-checks found about 0.1% wrong results, which is worth about 0.0002: negligible. Roster errors hurt the EB-Kalman prior, but the Elo half covers for it, so the ensemble barely moves. A good argument for keeping both halves even though EB-Kalman alone is almost as accurate.

## Would more data help? (Round 372)
No. Fitting the season-start prior on half the teams costs only about 0.0005 log loss, and using just the last 2-3 years works as well as using everything. The model is limited by how much results can tell you, not by how many results we have.
