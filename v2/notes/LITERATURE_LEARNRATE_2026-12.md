# Literature dive 21: in-season learning rates (Round 368, 2026-12-07)

Question: are there step-size or learning-rate ideas for rating models that we have not tried, aimed at the early-season gap?

## Sources
- Score-Driven Rating System for Sports (arXiv 2604.09143, 2026). Ratings move by K times the gradient of the log-likelihood. With a win/loss outcome and a logistic link this is exactly Elo, the only case where the two coincide. The paper is about fairness properties, not forecast gains. https://arxiv.org/html/2604.09143
- Koopman & Lit (2019), score-driven models for football forecasting (IJF 35(2)). https://econpapers.repec.org/RePEc:eee:intfor:v:35:y:2019:i:2:p:797-809 , working paper https://papers.tinbergen.nl/17062.pdf
- Adaptive Glicko-2 for football (arXiv 2607.01722): season shocks to rating deviation. https://arxiv.org/pdf/2607.01722
- Glicko (overview): https://en.wikipedia.org/wiki/Glicko_rating_system
- Rating-system evaluation (Dehpanah et al.): https://arxiv.org/pdf/2105.14069

## Mapping
| Idea | Status here |
|---|---|
| Score-driven (GAS) update, binary map outcome | Identical to Elo with a logistic link: nothing new |
| GAS with inverse-Fisher scaling (step grows with uncertainty) | What the Kalman half already does (gain = v*h/S) |
| GAS on a richer outcome (gold or duration margin) | R8 gold-margin Elo, R43 duration Elo, R358/R364 early duration weighting |
| Glicko RD, variance decaying with games | Kalman variance; R28/R157 early shrink; R359 team-specific start variance (null) |
| Glicko-2 volatility | R35 (null) |
| Season shocks to RD | Kalman season bump (adopted family), R249 lit dive 9 |
| K as a function of games played | R22b step version (k x m for the first n maps, null); Kalman gives a smooth version automatically |
| Bayesian online changepoint / two-regime start | R249 queue, R255 two-regime start |
| Whole-history smoothing | R99 WHR (null) |
| Learned process or observation variance | q tuned per league and year in EBGRID; trend_kalman slope state (null) |

## Conclusion
Nothing untested and cheap is left on the step-size axis. The ensemble's Kalman half already implements the principled version (uncertainty-scaled steps). Elo-side tweaks only help in the first five series (R364), and that is already a watch item. No R370 test is queued from this dive.
