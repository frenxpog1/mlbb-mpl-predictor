# Literature dive 24: early-event form, momentum and rating lag (R410, 2026-12-13)

Question: does published work on esports/sports ratings find an in-event "form" signal beyond ratings, and does it
suggest anything for R384 (early-tournament last-series residual feedback, c .1) that we have not tested?

| Source | What it says | Overlap with our tests |
|---|---|---|
| [Score-driven rating system for sports (arXiv 2604.09143)](https://arxiv.org/html/2604.09143) | Generalises Elo: update = score (log-likelihood gradient) of a chosen outcome law (margins, draws, rankings); Elo is the logistic special case; claims a reversion property | Margin-based updates tested: map-share residual R388 (c=0), gold-margin Elo R8/R9, duration Elo R43/R358. Nothing new |
| [Adaptive Glicko-2 for football (arXiv 2607.01722)](https://arxiv.org/pdf/2607.01722) | RD/volatility raised at season starts and transfer windows; margin + dominance stats; "Form" extension improved Brier by ~0.005% (negligible); 4% better than plain Glicko-2, still behind market | Season-start variance = EB-Kalman prior variance (R2, R359 turnover/parity null); dominance stats = gold margin (R8/R9); form negligible matches our R29/R384-family finding that form is small |
| [Scalable psychological momentum forecasting in esports (arXiv 2001.11274)](https://arxiv.org/abs/2001.11274v2) | LoL, player-level momentum over last <=20 games; post-draft accuracy 72.0 -> 72.1%; signal "faint" | Our momentum tests (R117 streaks = independence, R100 tilt within series adopted as stomp term, R384 small) agree: across-match momentum is faint |
| [EsportsBench (Thorrez)](https://cthorrez.github.io/papers/esportsbench/EsportsBench_preprint.pdf) | Benchmark of rating systems across esports; simple Elo/Glicko variants close together | Covered in R189; our ensemble ranks with best simple systems |
| [Aldous, Elo and sports (Berkeley notes)](https://www.stat.berkeley.edu/~aldous/Papers/me-Elo-SS.pdf) | Elo as a noisy tracker; K trades lag against noise; under drift, errors are positively autocorrelated if K too small | Exactly R397/R400: residual lag-1 autocorrelation = K too small early; R384 is a cheap K-bump on the last result. Tested K-inflation variants (R22 faster early Elo, R309 trend Kalman, R408 variance-weighted) - R384 form best |
| [Elo rating histories / SDR for World Cup (arXiv 2606.24171)](https://arxiv.org/pdf/2606.24171) | Uses the shape of the Elo history (trend) as features | Trend/slope state tested in R309 (null) |

## Verdict

Nothing new to test. The literature agrees on three points we already found: (1) across-match form is faint once
ratings are good; (2) season-start uncertainty is the main lever (handled by prior variance); (3) positively
autocorrelated errors mean the update is too slow, and the fix is a larger early gain, which R384 is. No queue item
added. R384 stays the only open candidate, pre-registered for S19 (power note in WATCHLIST_READINESS_2026-12.md).
