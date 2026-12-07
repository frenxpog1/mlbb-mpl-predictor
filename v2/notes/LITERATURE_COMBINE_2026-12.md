# Literature dive 16: forecast combination with few data (round 329, 2026-12-07)

## What the literature says
- **Forecast combination puzzle** (Stock & Watson 2004; Smith & Wallis 2009; Claeskens, Magnus, Vasnev & Wang 2016 "The forecast combination puzzle: a simple theoretical explanation"; Frazier et al. 2023 "On the forecast combination puzzle", arXiv 1505.00475). A simple average often beats "optimal" estimated weights out of sample. The reason: estimated weights are random. Their sampling variance adds error that is bigger than the bias that equal weights cause, unless the members differ a lot in quality *and* there is plenty of data. Claeskens et al. show that, once weight estimation is accounted for, the "optimal" combination is biased and noisier, so the puzzle is no puzzle.
- **Shrinkage to equal weights** (Diebold & Shin 2019 "egalitarian LASSO"; Elliott's combination notes, UCSD). If you estimate weights at all, shrink them hard towards 1/k. Gains over 1/k are usually small.
- **Bayesian model averaging** (Moral-Benito 2015; Steel 2020 "Model averaging and its use in economics", arXiv 1709.08221). Posterior model weights concentrate on one model when the sample is large, even if every model is wrong ("BMA picks a winner"). For prediction under misspecification, stacking or equal pools do better than BMA weights.
- **Sports ratings.** Comparisons of Elo, Glicko and Bradley-Terry variants (Szczecinski & Djebbi; Kovalchik 2016 tennis; Constantinou's football models; Wunderlich & Memmert on betting-odds ensembles) find the rating engines are highly correlated (r > 0.95). Ensembles give small, consistent log-loss gains, and averaging works about as well as fitted stacking.

## Mapping to our results
| Our round | Result | Literature reading |
|---|---|---|
| R20 stacking | no gain over the equal pool | the puzzle: weights estimated on ~3k series are too noisy |
| R113 extremizing / median pooling | null | extremizing helps when members share information *partially*; our members share nearly all of it |
| R218 averaging an Elo K/home grid | null | the members are nearly identical (r > 0.98), so diversity is about zero |
| R259 phase-specific weights | null | more weights means more estimation noise, the classic failure mode |
| Adopted: equal logit pool of Elo + EB-Kalman | only ensemble to beat Elo after Holm (+0.2 pt) | what the literature recommends: equal weights over diverse members |

The equal 50/50 logit pool is already the textbook answer. The literature says the only way to gain more is a **member with different information**, not better weights. Every other engine we tried (Glicko, trend Kalman R309, gold-margin Elo, player Elo) is built from the same results, so it correlates above 0.95 with the pool.

## One testable idea (queued, cheap)
**Diversity check before any new member.** Before testing a new pool member, compute the correlation of its out-of-sample logits with the pool and the "ambiguity" term (the mean squared spread of members around the pool, Krogh & Vedelsby 1995). Only test members whose ambiguity is at least about 2x the Elo/Kalman pair's. This is a screening rule, not a new model. It would have saved the R218, R309 and gold-margin rounds. Expected effect on accuracy: none directly; it saves test budget and Holm penalties.

Status: notes only. Nothing tested and nothing adopted.

Sources: arXiv 1505.00475; research.vu.nl "The forecast combination puzzle: a simple theoretical explanation"; econweb.ucsd.edu/~gelliott/Combination.pdf; arXiv 1709.08221; arXiv 1701.08055.

## Outcome (round 332)
Screen run in ensemble_ambiguity.py. Only trend Kalman passes on ambiguity, and its disagreement has no signal. Rule revised to ambiguity >= 2x pair AND signal corr >= 0.05. No results-only member passes.
