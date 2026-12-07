# Literature dive 12: matchup cycles and draft order (round 278, 2026-12-07)

## Multidimensional ratings (intransitivity)
- Balduzzi et al. 2018, "Re-evaluating Evaluation" (NeurIPS, arXiv 1806.02643): Elo is exactly right only when the
  win-probability logit matrix has no cyclic ("curl") part. mElo adds a low-rank (rank 2k) cyclic term and should help
  only when that cyclic part is large. Nash averaging addresses a different problem (redundant or easy opponents biasing
  evaluation), not prediction.
- Chen & Joachims 2016 (blade-chest) is the same idea fitted directly.
- Our R271 is a direct test: MLBB results have FEWER cycles than the model's own odds imply (321 vs 442), and a rolling
  rank-2 cyclic term shrank to zero. In this literature's terms, MLBB team results are essentially transitive (curl ~ 0),
  so mElo has nothing to add. Nash averaging is not a forecasting tool; skip.

## Draft order / first pick
- Dota 2 (choice of first pick is separate from side): TI 2024 playoffs, first-pick teams won 58.8% of 51 games (63.6%
  of 22 arena games) (GosuGamers). Small samples; Noxville's "Selection Priority" analysis finds only a weak link with
  winning once side and pick combinations are offset.
- MLBB: blue side always picks first. Our side effect is ~0 (R10/R138; blue 52% raw), and R277 found that on the 1,810
  pre-2023 maps with likely real draft order, first-pick hero strength and last-pick counters add nothing beyond the full
  draft (+0.0009 LL) and late picks do not counter better. Consistent with Noxville's weak link; the Dota 59% is within
  noise of ~52% for n=51.

## Testable ideas not yet in README
- None new. Possible small follow-ups from R277 (for meta-review 13): ban order vs phases on draft-order maps (bans
  already keep phase order); whether the extra/more Liquipedia layers also have pre-2023 draft-order lists (more maps
  for the same null-leaning test).

Sources: https://arxiv.org/abs/1806.02643 ;
https://gosugamers.net/dota2/features/73236-analyzing-the-first-pick-advantage-at-the-international-2024 ;
https://medium.com/@Noxville/piercing-the-veil-selection-priority-21cc2edbfae9
