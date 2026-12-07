# Feature protocol results, December 4, 2026

Protocol: [FEATURE_PROTOCOL_2026-12-04.md](FEATURE_PROTOCOL_2026-12-04.md) (unchanged since locking).

## Result (run once, December 4, 2026, after locking)

Before the run, a leak check confirmed that features computed from history up to day 300 match the full-history values exactly. None of the three features passed. All three made S12–S17 log loss slightly worse:

| Added to base | S12–S17 Δ log loss | Seasons better (of 6) | Pass |
|---|---|---|---|
| `resid_volatility_diff` | +0.0001 | 2 | No |
| `season_share_diff` | +0.0067 | 2 | No |
| `recent_opp_strength_diff` | +0.0032 | 1 | No |

S18 is shown only for reference: two features had a lower S18 loss (−0.0028 and −0.0051). Under the rule above, that does not count. For comparison, the base candidate beats the rating-only reference on S12–S17 by −0.0208, improving in all 6 seasons. This repeats an already-known finding and is not new evidence. The full results are in `outputs/feature_protocol_2026-12-04/results.json`; it refuses reruns. Three features have now been tried under this protocol.
