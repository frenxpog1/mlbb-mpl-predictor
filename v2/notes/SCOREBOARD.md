# Scoreboard: why-teams-win research (vs 2026-12-05 baseline)

Updated 2026-12-06 (round 77 audit; every number below re-run from scratch on the r142 tree, matching earlier output).

| Measure | Test set | Baseline 2026-12-05 | Now 2026-12-06 | Change |
| --- | --- | --- | --- | --- |
| Pre-match series accuracy | Rolling 2019-26, 4 MPLs, 3,492 series | 65.2% (Elo) | 65.5% (Elo + EB-Kalman ensemble) | +0.2 pt |
| Pre-match series log loss | same | 0.6252 | 0.6207 | -0.0045 |
| Live, series accuracy at draft-known states | 2023-26 rolling, 4,606 map states | 71.0% (no draft) | 71.7% (draft, core+extra stats, shrink 40/10) | +0.7 pt |
| Live, series log loss | same | 0.5571 | 0.5531 | -0.0040 |
| Live, map accuracy | same | 61.7% | 62.8% | +1.1 pt |
| Live, map log loss | same | 0.6529 | 0.6451 | -0.0078 |

Practical rules (no hindsight): domestic picks at 70%+ right 76.8% on 38% of series (80.3% after the G1 draft);
internationals 65%+ right 76.6% on 53%. After game 1: model 79.2% vs pick-the-G1-winner 79.1% (2,577 series).
Ceilings from luck (hindsight season strength): PH 73.8%, MY 73.6%, SG 67.3%, ID 64.1%.
Prospective test: M8 (2026-12-17 to 2027-01-23), scored by picks/m8_score.py.

Re-checked 2026-12-07 (round 204): `python3 tools/reproduce_scoreboard.py` rebuilds every number above from the
snapshots in this tree in ~21 s (rolling csv byte-identical, all numbers within 0.001). Since round 77 the stomp
term (round 102) adds a further -0.0020 live map log loss on its own rows (stomp_robust.py; accuracy 62.4 -> 62.6%
there); the table above stays the without-stomp reference. Rounds 78-203 adopted nothing else that moves these rows.
