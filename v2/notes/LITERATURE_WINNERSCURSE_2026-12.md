# Literature dive 25: winner's curse when stacking selected effects (R422, 2026-12-13)

| Source | Point | Use here |
|---|---|---|
| [Selection bias correction and effect size estimation under dependence (arXiv 1405.4251)](https://arxiv.org/abs/1405.4251) | Effects picked because they look large are biased upward; empirical-Bayes (Tweedie) shrinkage corrects it, also under dependence | Our ~300 tests are correlated (same data); shrink S4's parts |
| [On estimating many means, selection bias, and the bootstrap (arXiv 1311.3709)](https://arxiv.org/pdf/1311.3709) | Bootstrap/EB corrections for the selected maximum among many estimates | Same idea; a per-test result list would allow a full EB fit (we lack one) |
| [The winner's curse under dependence (bioRxiv 2023.09.22.558978)](https://www.biorxiv.org/content/10.1101/2023.09.22.558978.full.pdf) | Repairs EB when test statistics are correlated | Our tests share data; correction should be at least as strong as the independent case |
| [McCracken/Clark, forecast combination and data snooping (NBER SI 2006)](https://conference.nber.org/confer/2006/si2006/efww\mccracken.pdf), [Timmermann subset regression](https://rady.ucsd.edu/_files/faculty-research/timmermann/subsetregression_november-7-2012.pdf) | In-sample-selected predictors lose much of their edge out of sample; combining many weak predictors with shrinkage is more robust than picking | Supports frozen, equal-weight stacking (no re-tuning) and prospective scoring |

## Applied correction (winners_curse.py)
Conditional (truncated-normal) MLE of each part's true early-series z given it was kept because z > c:
- c = 1.0 (mild selection): stack -0.0052 (raw -0.0077); power 1 year .33, 2 years .56, 3 years .73
- c = 1.5: stack -0.0020; power ~.11-.17
- c = 2.0: conditional MLE collapses to <= 0 (known instability near the threshold): treat as "could be ~0"
Caveats: S1/S2 were selected on other slices (filled teams' first 5 series, all series), not on this early-series z,
so c = 1.0-1.5 is the realistic range; 2019-21 showed ~0 (R418). Realistic expectation for S4 early series:
-0.002 to -0.005 LL, i.e. 30-70% of the raw -0.0077, with one-year power ~.1-.33 rather than .64.
Decision: keep S4 frozen and scored cumulatively; do not adopt early; say "expected true gain about half the raw".
