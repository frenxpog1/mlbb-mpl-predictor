# M8 monitoring plan: how to read the model's M8 record without over-reading luck (round 275, 2026-12-07)

Source: research/2026-12-05_why_teams_win/m8_monitor_plan.py (out_m8_monitor_plan.json). Forecasts for M8 are
assumed to look like the M7 dry run (average favourite chance 69.5%); about 20 wildcard, 33 Swiss and 14 knockout
series (67 in all).

## What "normal" looks like (if the model is honest)
| Checkpoint | Series so far | Expected accuracy | 80% of outcomes | 95% of outcomes |
| --- | --- | --- | --- | --- |
| After wildcard (Dec 20) | ~20 | 69.5% | 55-80% | 50-90% |
| After Swiss (Jan 10) | ~53 | 69.5% | 62-77% | 57-81% |
| After knockouts (Jan 23) | ~67 | 69.5% | 63-76% | 58-81% |

So a 55% wildcard or an 80% Swiss is normal luck, not proof of anything. If the model is 30% overconfident, accuracy
would centre near 63.6% instead (final 95% range 52-75%): only a final number below ~58% clearly says "worse than
promised".

## The rule (anytime-valid, so checking after every match day is allowed)
Keep a running score E = product over series of (model's chance for the actual winner / 0.5).
- E >= 20: the model beats a coin flip (5% false-alarm rate, no matter how often we look).
- If the model is honest, that happens by the end of the wildcard 57% of the time, by the end of Swiss 96%, by the
  final 98.5%. If it is 30% overconfident: 28%, 60% and 67%.
- E falling below 0.05 would be strong evidence the model is worse than a coin at M8 (report it if it happens).
m8_score.py's running log loss gives log E directly: log E = n*log 2 - n*(mean log loss).

## What M8 cannot tell us
- Model vs a variant (e.g. the sd 75 rating noise): on M7 the difference was 0.009 log loss with sd 0.093 per
  series, needing ~630 series for 80% power. M8 alone cannot separate model versions; only cumulative scoring across
  S19, M8 and later events can (PREREGISTERED_S19.md addendum).
- Frenx's title pick (Team Falcons PH, model 10.9%) is one yes/no event: it scores the pick, not the method.
