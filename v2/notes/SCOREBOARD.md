# Scoreboard: why-teams-win research (vs 2026-12-05 baseline)

Updated 2026-12-13 (rounds 476-482; round 482 = Frenx's second audit: Bo1 series = the map, Bo2 = decided 2-0 chance, one impossible map order quarantined). All numbers are from
`python3 tools/reproduce_scoreboard.py` on the FIXED pipeline (no future roster years in international home leagues;
order-independent rating updates when map order is unknown; round 478: 869 series with no listed best-of now use the
format their final score proves (1-0 Bo1, 3-x Bo5, 4-x Bo7; 2-x stays Bo3) instead of always Bo3). `MLBB_LEGACY=1` reproduces the pre-audit numbers exactly.

**Status of these numbers:** 2019-2026 is DEVELOPMENT data. It has been reused in hundreds of experiments, so small
gains on it are optimistic. Only prospective data (M8, MPL Season 19 onward, frozen predictions; see
PREREGISTERED_S19.md "Evaluation schedule") can confirm an improvement.

## Pre-match, accuracy and log loss reported separately
Rolling 2019-26, settings chosen on the two previous years only. Accuracy = winner picked right; log loss = quality of
the probabilities (lower is better). They can disagree: in PH the ensemble has better probabilities but picks fewer
winners than Elo.

| League | Series | Elo correct | Ensemble correct | Net | Elo log loss | Ensemble log loss | Change |
| --- | --- | --- | --- | --- | --- | --- | --- |
| All 4 MPLs | 3,492 | 2275 (65.15%) | 2289 (65.55%) | +14 | 0.6254 | 0.6205 | -0.0049 |
| MPL PH | 1,027 | 694 (67.58%) | 687 (66.89%) | -7 | 0.6077 | 0.6024 | -0.0053 |
| MPL ID | 1,148 | 737 (64.20%) | 749 (65.24%) | +12 | 0.6348 | 0.6325 | -0.0023 |
| MPL MY | 971 | 622 (64.06%) | 632 (65.09%) | +10 | 0.6337 | 0.6250 | -0.0087 |
| MPL SG | 346 | 222 (64.16%) | 221 (63.87%) | -1 | 0.6239 | 0.6217 | -0.0022 |

Before round 482 (r923) the table read: all 65.12% vs 65.52%, log loss 0.6257 vs 0.6207; PH 67.48% vs 66.89%, 0.6069 vs 0.6018. Pre-audit (r913): all 65.23% vs 65.46% (+8), log loss 0.6252 vs 0.6207; PH 67.67% vs 66.70% (-10).
The accuracy gain over Elo is small (+13 series of 3,492); the defensible gain is in log loss.

## Live (in-series), 2023-26 rolling, 4,795 draft-known map states
(Was 4,606 states before round 478: series with no listed format used to be skipped by the live evaluation.)
| Measure | Without draft | With draft | Change |
| --- | --- | --- | --- |
| Series accuracy | 71.35% | 71.95% | +0.6 pt |
| Series log loss | 0.5551 | 0.5519 | -0.0032 |
| Map accuracy | 61.69% | 62.38% | +0.7 pt |
| Map log loss | 0.6527 | 0.6463 | -0.0064 |

## Selective picks (abstaining on close games) - NOT accuracy on all matches
- Fixed 70% threshold, every domestic series 2019-26: 77.9% right on the 35.4% of series where the model is 70%+ sure
  (1,237 picks). On all series the model is 65.5%.
- Adaptive rule (lowest threshold that reached 75% in earlier years; it settles on 70% from 2022): 76.8% right on
  37.6% of 2021-26 series (1,037 picks). The earlier README mixed the fixed-threshold wording with this adaptive
  result (then 76.8%); both are now stated separately.

## Experimental, not adopted (waiting for prospective data)
S4 + A441 (round 449): 2022-26 retrospective log loss -0.0045 vs the ensemble. Pre-registered; scored only at the
checkpoints in PREREGISTERED_S19.md.

---
## Earlier version (2026-12-06, round 77; pre-audit pipeline)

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
