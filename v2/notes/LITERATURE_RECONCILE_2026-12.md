# Literature dive 10: keeping map, series and tournament odds consistent (round 261, 2026-12-07)

Question: how do other sports keep game-, match- and tournament-level probabilities coherent, and do we miss anything?

## Sources read
- Forecasting the winner of a live tennis match (arXiv 2609.07617). Point -> game -> set -> match Markov recursion;
  points independent; the best simple variant shrinks the in-match serve rate toward the pre-match (Elo) prior in
  proportion to evidence (77.7% vs 77.6% for fixed Elo-based rates; boosted "Trace" 77.8%). No momentum term.
- Tournament rank probability score (arXiv 1912.07364; Ekstrom et al.): tournament forecasts are simulated from a
  match model and scored with a proper score over the whole placement distribution (TRPS), not only the winner.
  Confident-but-wrong tournament forecasts are punished; averaging the two best models helps slightly.

## Compared with ours
| Idea | Ours | Status |
|---|---|---|
| Lower level -> higher level by exact recursion | Bo formula from map chance (live_states.win_from; R62 holds for Bo3/5/7) | same |
| Independence between units | Map independence holds except Bo3 sweeps -> Beta urn kappa 10 (R111, R127; replicated out of region R256) | ours goes further |
| In-match evidence shrunk toward the prior | Per-map rating updates = score-only (R7, R10); results carry ~98% of in-series learning (R243) | same conclusion |
| Tournament odds from simulated matches + parameter noise | m8_sim.py, sd 150 noise (R58, R242) | same |
| Proper score over the full placement distribution | We score champion odds (R58) and Swiss advance (R242) only | gap |

## Queued (1)
- Score m8_sim's whole finishing-position distribution with TRPS on M4-M7/MSC backtests (and on M8 when it ends),
  to check sd 150 for every placement, not just title/Swiss odds. Evaluation addition, not a new model term.
  Queue after meta-review 11.
