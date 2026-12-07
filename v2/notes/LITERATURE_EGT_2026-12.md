# Literature dive 14 (round 313, 2026-12-07): evolutionary game theory of game metas

## What is known
- Empirical game-theoretic analysis (EGTA): build a payoff table between strategies from observed play, then study it with replicator dynamics or alpha-rank to find stable mixtures and cycles (Tuyls et al. 2018, arXiv 1803.06376; Omidshafiei et al. alpha-rank, arXiv 1903.01373). Built for AI agents, also used on card-game archetypes.
- Card games: deck archetypes form rock-paper-scissors-like matchup tables, and the meta cycles as players move toward decks that beat the popular ones (HSReplay "Game Theory and Deck Choice", 2020; "Evolving the Hearthstone Meta", arXiv 1907.01623; information theory of archetype choice, arXiv 2008.07663). The cycle is driven by frequency-dependent payoff: a deck's edge shrinks as it gets popular because opponents adapt.
- MOBA drafts differ: 5 heroes per side plus 10 bans, picks are sequential with full information, and most hero-vs-hero edges are small. Published MOBA work uses matchup and synergy tables (see LITERATURE_DRAFT / MATCHUPS dives), not replicator dynamics.

## How it maps to our results
- R304 (predator-prey, lagged counter-pressure): null; the "rising counter" signal is 81% the same as hero form. Within one patch the meta adapts quickly enough that a 90-day form already absorbs it.
- R14: hero form = patch meta (since-patch rate interchangeable). R271: results are more transitive than the model's own odds; no blade-chest (cyclic) team strength. Together: no exploitable cycling at the team level and none at the hero level beyond form.

## One untested, testable idea
Frequency-dependent hero form: in replicator terms a hero's edge should shrink as its pick share rises (opponents prepare for it). Test: hero form term x recent pick share (team-sum of form-weighted shares) in the live map model, rolling 2023-26. If the edge of popular heroes is over-estimated, the interaction is negative. Queue as R316.
