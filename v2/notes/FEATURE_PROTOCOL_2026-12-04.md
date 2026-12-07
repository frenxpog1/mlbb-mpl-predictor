# Fixed protocol for one-at-a-time feature tests (written December 4, 2026, before any run)

This page was written and hashed before the runner existed. The hash and UTC time are in
`outputs/feature_protocol_2026-12-04/protocol_lock.json`. Any change after that point needs a new dated protocol;
results under this one are kept even if they are disappointing.

## Why a fixed protocol

S12–S17 and S18 have already been looked at many times. Every extra feature tried on them raises the chance that
one "wins" by luck. This protocol limits that by fixing, in advance, the exact list of features, the comparison,
the settings and the pass rule, and by correcting for the number of features tried. Even a pass here is **not**
evidence of a better model: it only makes a feature eligible for a frozen, genuinely prospective test (S19 onward).

## Fixed setup

- **Population:** frozen S7–S18, played-only (778 performance series). Same rows as `map_share_residual_v1_2026-12-04`.
- **Base model:** that candidate: `map_elo_diff + residual_diff`, mirrored standardized logistic, C=0.2, no intercept.
- **Test model:** base plus exactly one new feature. Nothing else changes.
- **Walk-forward:** for each season S12–S18, train on all earlier seasons, predict that season.
- **Chronology:** daily-frozen, like every existing builder: a feature for date D uses only series before D.
- **No constants are tuned.** Every constant below is fixed now.

## The three features (the complete list)

| Feature | Definition (team A minus team B) | Hypothesis |
|---|---|---|
| `resid_volatility_diff` | Standard deviation of the team's last five residuals (maps-won share minus Elo expectation); 0 with fewer than two | Inconsistent teams are less predictable than their average suggests |
| `season_share_diff` | Maps won ÷ maps played in the current season so far, shrunk toward 0.5 with 6 pseudo-maps (3 won, 3 lost) | Within-season results catch roster changes that a long-memory Elo carries over |
| `recent_opp_strength_diff` | Mean pre-series map-share Elo of the opponents in the team's last five series, minus 1500; 0 with none | Recent results against strong opponents should count for more than the residual already credits |

## Pass rule (all must hold, decided on S12–S17 only)

1. Pooled S12–S17 paired log-loss difference (test minus base) is below zero.
2. Fixture-bootstrap interval for that difference, at 1 − 0.05/3 (Bonferroni for three features), lies entirely below zero.
3. Season-block bootstrap (resampling whole seasons) 95% interval lies entirely below zero.
4. Log loss improves in at least 5 of the 6 seasons.

S18 is reported and never used to decide. Accuracy, Brier score and calibration are reported but are not part of the rule.

## What a pass or fail means

- **Pass:** the feature is frozen into a new, separately versioned candidate and is eligible for prospective logging. The default model does not change.
- **Fail:** the feature is not added. It may be retried only under a new dated protocol with a stated reason, and this attempt counts toward the total tried.

## Also reported (not a decision)

The reference `rating_played_only` model against the base candidate on the same fixtures, so the two saved models are compared under one table.
