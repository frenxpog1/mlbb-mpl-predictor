# Literature dive 22: series formats in other esports (Round 374, 2026-12-07)

Question: do Bo1/Bo3/Bo5 findings from Dota 2, LoL and CS suggest anything untested for MLBB?

## Sources
- Bayes Esports analysis, reported by SBC News (2020). CS:GO and Dota 2 Bo3s, controlling for strength with betting odds or datdota Elo. Winning map 1 raises the map-2 win chance (marginal effect +28% CS, +34% Dota, p < .05). In CS, overtime on map 1 matters but the round margin does not. https://sbcnews.co.uk/europe/2020/12/18/match-momentum-esports-really-exist/
- Kokkinakis et al. (2021), "Metagaming and metagames in esports", IJE: conceptual, no format numbers. https://eprints.whiterose.ac.uk/179913/1/51_1_486_1_10_20210808.pdf
- Practitioner pieces on Bo1/Bo3 volatility and CS2 underdogs: https://abiosgaming.com/press/cs2-underdog-upsets/ , https://bo3.gg/news/predicting-cs2-series-lengths-1xbit-odds-for-best-of-series , https://tl.net/blogs/340134-best-of-x

## Mapping
| Idea | Status here |
|---|---|
| Momentum: map-1 winner more likely to win map 2, given pre-match strength | Seen here too: +3.6 pts next map (R7-era). It disappears once ratings update per map, so it is strength information, not a streak. Our live model uses the score, which is the same information. |
| Margin of the previous map (CS overtime / round margin) | R101-102: MLBB "stomp" (fast win) term, adopted in the live model |
| Bo1 more volatile than Bo3 | R65, R82, R105 (Bo1 calibration and internationals) |
| Maps independent given strength | R1 (rho about 0 given season strength); R127 Bo3 urn: sweep rate 59.0% vs 53.8% independent, urn 58.0% (this is the same momentum/updating effect) |
| Series-length (exact-score) prediction | R111 margins, R127 beta exact-score in live_model |
| Map veto / map pool | Not applicable: MLBB has one map. Side choice R340 (blue 51.7%, no patch effect) |
| Format design (Swiss, double elimination) | Descriptive only; M8 Swiss simulation exists (m8_sim) |

## Conclusion
Everything maps to earlier work. The Bayes Esports momentum result agrees with ours once you note that their pre-match skill estimates are not updated after map 1. No new test is queued.
