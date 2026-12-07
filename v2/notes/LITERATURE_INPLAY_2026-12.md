# Literature dive 6: in-play win probability from objectives (round 229, 2026-12-07)

Question: what do published in-play MOBA models (Dota 2, LoL, MLBB) use, and what could our live *series* model borrow?

Sources skimmed (2026-12-07):
- Hodge et al., "Win Prediction in Multi-Player Esports: Live Professional Match Prediction" (IEEE ToG; eprints.whiterose.ac.uk/152931)
- "Predicting Events in MOBA Games: Prediction, Attribution, and Evaluation" (arXiv 2012.09424)
- arXiv 2008.06313, 1711.06498, 2108.02799, 2309.02449 (Dota/LoL in-game outcome models)
- Aalto MSc thesis tjal24a (in-game win probability)
- MLBB student papers (jurnal.polibatam.ac.id, scholarhub.unimas.my, garuda.kemdikbud.go.id)

What they agree on:
1. Inside a map, gold/XP difference and objectives (towers, lords/Roshan/Baron, turtles/dragons) at minute t
   dominate; accuracy rises from near-coin at minute 0 to 90%+ late. Pre-game/draft features matter only early.
2. Most MLBB papers use end-of-match totals (same-game leakage, as R156 found for the 96.5% MY thesis).
3. The pro-level papers that are honest about time report modest early-game accuracy and stress calibration.
4. Objective events are mostly *consequences* of the gold lead; once gold diff is known they add little,
   except late-game lord/Baron (a big swing event).

What this means for us:
- Our live model works between maps (series level), and MLBBHub gives only end-of-map totals, no timeline.
  In-map minute-by-minute models need a timeline feed (none free and allowed; VODs off-limits).
- Between maps, the literature's "dominance" signal = our stomp term (R101/R102) and the R225 objective-share
  test (weak, -0.010 LL n.s.). Consistent with point 4: towers/gold share mostly re-measure map length/stomp.
- Nothing new to test now. Watch item stays: R225 previous-map objective share, re-check cumulatively on
  S19/M8 MLBBHub data (runbook 3a). If MLBBHub ever exposes a per-minute timeline, revisit (in-map model for M8 viewing).
