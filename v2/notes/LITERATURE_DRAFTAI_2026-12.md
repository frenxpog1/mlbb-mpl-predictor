# Lit dive 13: draft AI and pick evaluation (round 296, 2026-12-07)

Sources (read: abstract or summary level)
- Chen et al. 2018, "The Art of Drafting" (arXiv 1806.10130): MCTS over a win-rate predictor to recommend picks (Dota 2).
- Chen et al. 2020, "Which Heroes to Pick?" JueWu-Draft (arXiv 2012.10171): neural value net + MCTS, Honor of Kings; multi-game series with no hero reuse.
- Lee et al. 2022, DraftRec (arXiv 2204.12750): transformer, personalised (player-hero history) pick recommendation + outcome prediction.
- BPCoach (arXiv 2311.05912): visual analytics for 1,182 KPL 2022 pro games; RF draft win predictor accuracy 0.564 / AUC 0.572; MCTS + Markov chain for next pick; first pick / pick-position value not quantified; counter-picking shown by anecdote (final pick).
- Summerville et al. 2016, "Draft-Analysis of the Ancients" (AIIDE): predicting the next pick, not the winner.
- Bao & Vu 2021, "Lost in Draft" (UiA thesis): game balance in drafting.
- MSC 2025 MLBB RF/XGBoost (J. Applied Informatics and Computing, Polibatam): draft-phase accuracy up to 57%, in-game snapshots 84-88% (in-game = same-game stats, not a pre-map forecast). Train qualifiers, test main event.

What it says for us
- Draft-only outcome accuracy in pro play sits at 55-57% everywhere (KPL 56.4%, MSC 2025 57%); ours: draft-only 55.1% on 2020-22 draft-order maps (R282), live map 62.8% with strength. Consistent: the draft is a small edge on top of strength.
- Draft AI papers optimise picks against a win predictor; their predictors are no better than ours, so they give no new signal for forecasting. Next-pick prediction (Markov / DraftRec) = our R104 draft surprise (null) and R286 adherence (null).
- No paper quantifies pick-position value with team strength controlled; our R282/R288 (draft-only) vs R294 (with strength, 343 maps, not confirmed) is already beyond what is published.
- Personalised player-hero history (DraftRec) = our R16 / R236 player-hero comfort (null).
- Global BP (no hero reuse within a series, Honor of Kings) does not apply to MPL.
Nothing new to test. In-game same-game stats (88%) are leakage for pre-map forecasting (cf. R156).
