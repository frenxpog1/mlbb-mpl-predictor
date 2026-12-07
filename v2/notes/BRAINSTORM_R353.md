# Brainstorm R353: beyond the season-start gap (2026-12-07)

| # | Question | Duplicate check | Data | Expected gain | Verdict |
|---|---|---|---|---|---|
| 1 | **Live-model headroom.** Where does the live map model's error sit compared with a hindsight-map oracle (map 1 vs later maps; draft known or not)? | R10/R12 measured live gains, R341 measured the pre-match gap. No live gap decomposition exists. | yes | directs effort (descriptive) | **chosen for R355** |
| 2 | Bo1 volatility at internationals | R82 intl Bo1 draft; R105 sim; R65 Bo1 calibration | yes | low | closed |
| 3 | Cross-region calibration by region pair | R59/R62 region convergence; R113 cross-region calibration | yes | low | closed |
| 4 | Is the early gap smaller for stable rosters? | R213 (returning teams hold 67-86% of the gap) | yes | low (known answer: no) | closed |
| 5 | Roster-conditional learning speed | R22 unconditional fast start null; EB-Kalman already uses a larger start variance (faster learning) for low-continuity rosters (v_lo vs v_hi) | yes | low (built in) | closed |

## R355 design: live gap decomposition
**Model.** The live map model z = [map prior, score diff, side, form, counter, stomp], walk-forward 2023-26 (meta_speed_stomp head).

**Oracle.** Hindsight map probability from a leave-one-series-out BT on the tournament (R341 method), with the same side and draft terms refit on the oracle prior.

**Report.**
- Gap per map, by:
  - map number (G1, G2, G3+);
  - series score state;
  - phase (early, mid, late);
  - draft-known flag.
- Share of the total gap in each cell.

**Question it answers.** Is the live headroom mainly the pre-match strength error carried into each map (the same season-start problem), or map-specific (draft/side), where better draft data could still help?
