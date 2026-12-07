# Does multi-league data help MPL PH predictions? (2026-12-05)

Gate agreed with Frenx: keep the extra leagues only if PH accuracy stays equal or better. **Result: the gate is not passed; the default model is unchanged.**

`player_rating_test.py` (tests: `player_rating_tests.py`). Walk-forward by day; settings chosen by log loss on PH S8–S11 only; reported on the same 384 PH S12–S17 series earlier PH research used, and S18 (64). Retrospective: these windows were used before.

| Model | Settings (from S8–S11) | S12–S17 accuracy | S12–S17 log loss | S18 accuracy | S18 log loss |
|---|---|---|---|---|---|
| A team Elo, PH only (reference) | K 16, season regress 0.75 | 68.2% | 0.5866 | 82.8% | 0.4693 |
| B player Elo, PH only | K 12 | 66.9% | 0.5960 | 81.3% | 0.4888 |
| C player Elo, all leagues + international-only league offsets | K 12, offset K 64 | 66.7% | 0.5982 | 81.3% | 0.4689 |
| A+C blend (weight on C 0.75, chosen on S8–S11) | | 68.5% | 0.5911 | 84.4% | 0.4681 |

Paired on the 384 series vs A: C log loss +0.0116 (95% bootstrap CI −0.010 to +0.031), accuracy −1.6 pts. Multi-league data made the player model better in tuning (S8–S11 0.6481 vs 0.6503 PH-only) but not in the test window. The blend gains 0.3 pts accuracy (1 series) but loses log loss, so it does not pass either.

Reading: PH teams play few international maps, so cross-league information reaches PH mostly through imports and season starts, where the reference model is already decent. Team strength in PH is captured well by team results; registered rosters (not per-map lineups) add noise.

Limits: registered rosters, not lineups; 298 recent players identified by name only; offset grid best at its edge (64); one simple player model family tried. Not tried: lineups per map, Glicko/Kalman player variant, using the extra data only at season starts.
