# Draft order and information cutoff (round 478, audit P1)

## Pick and ban order: unverified, and no adopted model depends on it
- Verified in code: the adopted draft features (research/2026-12-05_why_teams_win/draft_features.py, `State.features`)
  are sums over the five heroes of each side (hero form, 25 cross-side counter pairs, 10 synergy pairs). Shuffling the
  order of picks or bans cannot change them. The live model (picks/live_model.py) uses only these features.
- Order-based findings (rounds 276-282: pre-2023 Liquipedia pick lists seem to follow the 1-2-2-2-2-1 snake in ~3,365
  maps; phase-2 bans hit open roles) are INFERRED from list positions. No independent source with real pick order
  was found (round 124/276: Liquipedia, MLBBHub (wiki slot order), id-mpl.com, mlbb.io; VODs are off-limits by
  terms). They stay descriptive and labelled "inferred, unverified"; nothing adopted uses them. If a source with
  timestamped pick order appears (e.g. an official API), re-check those rounds first.

## Same-day information cutoff (what a prediction may know)
| Prediction | Cutoff in code | Where |
| --- | --- | --- |
| Pre-match series (Elo, Kalman, EB-Kalman, ensemble) | ratings use only results from EARLIER UTC days; all series of a day are predicted before any of that day is used | backtest.run (groupby day), common.walk_map_probs |
| Settings (k, regress, priors) | chosen on the two previous calendar years only | rolling_eval.py, two_season.py |
| Hero form / counters | only maps from earlier days | draft_features.walk ("a day's maps see only earlier days") |
| Live in-series | pre-series p (as above) + maps already finished in this series + this map's locked draft | live_audit.py, picks/live_model.py |
| International home league | only domestic tournaments that started before the event (round 476) | league_patterns/build.py |
| Map order | used only when every map winner is observed (round 476) | backtest.load maps_known |
| Series format | listed best_of, else the format the final score proves (1-0 Bo1, 3-x Bo5, 4-x Bo7; 2-x Bo3) (round 478) | backtest.load bo_inferred |
Dates: 3,162 of 3,492 evaluated series have minute UTC times; 330 have local dates only. MPL matches are played in
local afternoons/evenings (UTC morning/afternoon), so local and UTC dates agree; no evaluated series is undated.
Reporting-only labels that use the whole tournament (e.g. rolling_eval 'phase' early/mid/late) never feed a
prediction. Same-day earlier results are NOT used even though they are public by match time (conservative).
