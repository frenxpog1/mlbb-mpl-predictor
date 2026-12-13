# Brainstorm 7 (Round 402): non-strength angles

Duplicate check against README titles and text (grep: fatigue, same day, slot, patch, side, rest, stakes, seed).

| # | Hypothesis | Data in hand | Duplicate? |
|---|---|---|---|
| 1 | Double-header / previous-day load | series dates, maps | R69 fatigue.py null; same-day waves R201-207 null - skip |
| 2 | Rest asymmetry (one team idle 5+ days, other played yesterday) | series dates | R4 prep time + R69 - skip |
| 3 | Time of day / broadcast slot | series.csv minute times | R163 null - skip |
| 4 | Patch landing inside the tournament (favourite edge in days 0-7 after) | patches.csv | R6 meta-shift detector + R9/R160/R340 - skip |
| 5 | Side choice by seed / team1 listing | maps | R109/R179/R340 - skip |
| 6 | Locked seeds / tanking / stakes | standings | R178, stakes rounds - skip |
| 7 | Map number stamina in Bo5/Bo7 | maps | R251 state calibration - skip |
| 8 | Day of week (weekend crowd days vs weekdays) | series dates | crowd R121 null (no-crowd seasons); weekday split not tested - new but low prior |
| 9 | R384 asymmetry: does a positive surprise (upset win) carry differently from a negative one, and big surprises more than small? | rolling preds | new refinement of the only open candidate |
| 10 | Opponent-quality of the surprise: a surprise against a well-rated (low-uncertainty) opponent is more informative than against an uncertain one | rolling preds + EB-Kalman variance | new, but needs per-team variance (not in out_rolling_predictions.csv) - park |

Pick: R403 = #9 (asymmetric / magnitude-dependent R384, c's tuned 2019-21, diagnostic for the frozen item; any
variant would be a separate watch item, not a change to R384). R404 = #8 (day of week, upset rate and favourite edge,
domestic 2019-26).
