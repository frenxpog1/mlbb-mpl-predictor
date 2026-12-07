# Brainstorm 4 (Round 362, 2026-12-07): early-season strength

Context: early-season strength is the one remaining lever (R341, R354). A perfect oracle is worth about +3 pts and expert-level information about +0.4 pt (R349). The one live hint is R358: weighting fast wins in a team's first 6-12 maps gives -0.0015 LL on first-5 series, n.s. overall.

| # | Hypothesis (free public data) | Duplicate check | Expected size | Verdict |
|---|---|---|---|---|
| 1 | Week-1 opponent strength changes how fast ratings settle | R224 opening schedule (null) | - | duplicate |
| 2 | Weight playoffs vs regular season differently when forming last season's strength for the prior | R67 end-of-season form as start (null); R34 playoffs calibrated | <0.0005 LL | low |
| 3 | **Bought roster vs retained core:** an org that buys a whole core (3+ players from another org's team) vs a core that stays with its org. The prior's 'core' feature treats them the same | R120 org history null; R336 import split; the split is new | ~0.001 LL on ~40 bought-core team-seasons | **pick** |
| 4 | League-season intercept or regression to the league mean | league intercepts +0.0002 (line ~276), R103 | - | duplicate |
| 5 | Venue or home-crowd change early in the season | R26, R80 (no home advantage) | - | duplicate |
| 6 | Mid-season dated move as a second cold start: inflate the Kalman variance at the move instead of a mean offset | R37 offset null; variance bump untested. R359 shows extra variance freedom overfits | <0.0005 | low |
| 7 | Per-league prior slopes (core/mover/import) with partial pooling | R336 split overfit (+0.0074); R359 | risk of overfit | low |
| 8 | **Stack the two first-5 hints:** R27 two-season player blend (first-5 -0.0011) + R358 first-5 margin weighting (-0.0015), in one rolling run. Both are cheap and act on the same weeks | not tested together | maybe -0.002 on first-5 series, ~-0.0008 overall | **pick** |

Scrim, bootcamp and private-info proxies are not public, so they were skipped.

Queue: R364 = #8 (stacked first-5 hints, rolling 2019-26, compare_rolling plus a first-5 slice); R365 = #3 (bought-core flag in the EB prior, tuned <=2021, rolling).
