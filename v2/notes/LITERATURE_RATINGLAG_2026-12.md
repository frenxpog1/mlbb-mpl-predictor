# Literature dive 23 (Round 397): rating lag vs genuine form

Question: R384 found positive lag-1 autocorrelation of early-tournament residuals (+0.064) and a small gain from feeding
the last residual back (c = 0.1). What does the literature say this means, and is there a principled fix we have not
tried?

## What we read (web search, 2026-12-13)
- Kalman-filter tuning by innovation whiteness (Mehra-style tests; tutorial arXiv 1503.04313; adaptive noise
  identification notes): an optimal filter's innovations are white. Positive lag-1 innovation autocorrelation means the
  filter adapts too slowly: process noise (Q) too small relative to measurement noise, or noise that is coloured.
- "An Adaptive Kalman Filter that Learns the Coloring Dynamics of the Process Noise" (arXiv 2604.21644): when process
  noise is autocorrelated (coloured), raising Q is the wrong fix; augment the state with an AR term for the noise.
- Score-driven (GAS) rating systems for sports (arXiv 2604.09143; Koopman & Lit football papers, Tinbergen 17062):
  the score-driven update is Elo-like; momentum variants exist but gains in football are small.
- Hot-hand / anti-persistence in sports scoring (arXiv 1504.05872; Wharton "Beyond the Hot Hand"; NBA studies): most
  apparent streaks are rating lag or regression; genuine hot hand is small and context-specific.
- Weighted Elo in tennis (Bologna) and adaptive Glicko-2 (arXiv 2607.01722): faster/variable K helps mostly when form
  is measured on margin-weighted results.

## Mapping to what we tested
- Raise Q / faster learning early: R22 (faster early Elo), R359 (team-specific start variance), EB-Kalman season bump,
  R388 (cumulative series-level k bump). All null or worse.
- Coloured-noise AR(1) correction on the innovation: this is exactly R384 (c * last residual). Literature agrees it
  is the right form when the autocorrelation is short-lived (lag-1 only, R386) rather than a level shift.
- Margin-weighted form: R358/R364 (first-5 margin) and R388 (map-share residual) - nothing beyond R384.

## Conclusion
Nothing genuinely new to test. One cheap diagnostic: whiteness check after R384 - does the early lag-1 residual
autocorrelation of the adjusted predictions drop to ~0 at c = 0.1 (the literature's tuning criterion) or does it need
c ~ 0.3 (what 2022-26 hints)? Diagnostic only; c stays frozen at 0.1. Queued into the R399 meta-review queue as R400.
