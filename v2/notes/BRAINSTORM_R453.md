# Brainstorm 10 (round 453, 2026-12-13)

Context: S4 (early) + A441 (late) beat the current ensemble by -0.0045 LL on 2022-26 (R449), with nothing in the 5-9
series window. Both are pre-registered and frozen; anything below is research only and cannot change them before S19.

| Idea | Why | Cost | Pick |
|---|---|---|---|
| A. The 5-9 window: is it noise? R447 buckets put the anchor weight at 0 there and .2 either side (a zigzag). Check with a smoothness prior: fit one w across 5-14 and look at the 5-9 slice alone, plus bootstrap the bucket weights | if the 5-9 hole is noise, nothing to do; if real, something specific happens mid-season (e.g. teams finding form) | low | **R455** |
| B. Better prior inside the anchor: TP engine rating (now) vs the EB-Kalman pre-season mean, vs a blend with the S2 two-season memory | the anchor is only as good as its prior; R442 showed transfers add nothing to it, so the player-carry part is what matters | medium | **R456** |
| C. Anchor and late-season playoff odds (R436-style standings sim from the halfway point) | season-level value for the website and for picks | low | R457 (diagnostic) |
| D. Anchor for SG / MDL | SG has almost no late series (n 3), MDL is outside the default scope | low value | no |
| E. January transfers refresh | data-side, runs when the Mac updater refreshes; already in the runbook (R439) | 0 now | scheduled with the January data check |

Order: R455, R456, R457, then R454 meta-review 35.
