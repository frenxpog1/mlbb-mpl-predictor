# Literature dive 20: cold-start priors (Round 356, 2026-12-07)

Question: what do rating and recommender systems do for a "new" entity, and does any of it map to MPL season starts that we have not already tried?

## Sources
- Herbrich, Minka, Graepel (2006), TrueSkill (NIPS): new players start at a wide prior variance, so early games move them faster. https://papers.nips.cc/paper_files/paper/2006/file/f44ee263952e65b3610b8ba51229d1f9-Paper.pdf
- Stern et al., Matchbox / feature-based priors (ICML 2011, ECML 2012): the prior mean comes from side features, learned by regression. https://icml.cc/imls/conferences/2011/papers/371_icmlpaper.pdf
- Dehpanah et al. (2021), evaluation of rating systems: cold-start accuracy is dominated by the prior and the early update speed. https://arxiv.org/pdf/2105.14069v1
- CS:GO rating-system analysis (2024): the same point for team esports. https://arxiv.org/pdf/2410.02831
- Connelly's preseason SP+ (ESPN): a weighted mix of recent seasons, returning production (weighted by contribution, not headcount) and recruiting. https://www.espn.com/college-football/story/_/id/49593338/final-preseason-college-football-sp+-rankings-takeaways-2026
- TeamRankings preseason components: the same three parts plus regression to the mean. https://www.teamrankings.com/blog/help/2012-college-football-preseason-rankings-ranking-components

## Mapping to our work
| Idea | Status here |
|---|---|
| Prior mean from side features (Matchbox) | Done: R2 player carry (R2 0.16-0.32), R103 hierarchical prior, R336 import split. Null. |
| Weighted mix of past seasons | Done: R27 two-season memory. Null. |
| Regression to the mean | Built into EB-Kalman (tuned shrink). |
| Headcount roster continuity | Done: R26 and R103. Hurt in tuning. |
| Production-weighted continuity | Watch item (R223): MLBBHub box scores cover only one season boundary. |
| Global early shrink | Done: R28 and R157. Already priced. |
| **Team-specific prior variance from turnover** (TrueSkill: wider variance for "newer" entities, so faster learning) | **Not tested.** R103 and R157 changed the mean or the overall shrink, not a per-team start variance. |
| **Prior variance from league-season parity** | Not tested (queued as R359). |
| Recruiting proxy (quality of incoming players) | Partly R2 (carried player ratings) and R336. Nothing new to add. |

## Feed into the queue
- R359 is widened: EB-Kalman start variance P0 = base x (1 + b * turnover_share) x (parity factor). Tune b and the parity factor on 2019-21, roll 2022-26, and compare the ensemble with compare_rolling. The mechanism: a churned team's rating moves faster in weeks 1-3, which is exactly where R341 put 53% of the gap.
- R357 (off-season draft-quality prior) and R358 (first-5 box-score speed) stay as planned.
