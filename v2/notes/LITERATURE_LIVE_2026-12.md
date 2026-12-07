# Literature dive 3: live and pre-game win probability (round 205, 2026-12-07)

## What we found
- **Pre-game paired-comparison modeling of pro LoL map outcomes** (arXiv 2609.08060, 2026): 5,135 maps 2024-26,
  six leagues + internationals. Best = one-stage logistic with ridge-shrunk team strength + side-specific EWMA form
  + first-pick flag; holdout log loss 0.637 (ours, live map without draft: 0.653; with draft + strength: 0.645).
  Adding end-of-game margins (gold, kills, towers) made held-out accuracy WORSE - same as our rounds 8-9.
  Against Polymarket prices on 928 maps the models tie the market; the market's small edge sits in cross-region
  Worlds maps and series-deciders. Our matching checks: side-specific form (round 140, null), margins (null),
  deciders (round 199: favourites slightly overpriced on deciders, n.s.).
- **Rethinking evaluation metrics for esports probabilities** (arXiv 2309.06248): accuracy and Brier depend on the
  match mix; proposes a "balance score" (binning-free calibration proxy, not a proper score). We already report log
  loss + calibration slope + ECE (round 151); nothing to change.
- In-game models (LoL/CS round-level WP, e.g. arXiv 2011.01324) need live gold/economy feeds we do not have for MLBB.

## Untested ideas
1. **Market benchmark (Polymarket MLBB markets exist: M7 Jan 2026, MSC Jul 2026, MPL ID/MY/PH series).** Public
   price-history API (clob.polymarket.com/prices-history, no auth). BUT Polymarket's Terms bar "data mining tools,
   robots, crawlers ... to scrape" and copying material without written consent, while allowing access via their
   builder program / on-chain infrastructure. Not clearly rule-respecting for us -> NOT used. Route if Frenx wants
   it: Polymarket builder program sign-up (his account), then a one-off pull of resolved MLBB markets as a
   benchmark (never a model input before the match: prices move with news).
2. Side-specific EWMA form - already null (round 140).
3. Decider-map pricing - already checked (round 199).

Sources: https://arxiv.org/pdf/2609.08060 · https://ar5iv.labs.arxiv.org/html/2309.06248 · https://arxiv.org/pdf/2011.01324v2.pdf ·
https://polymarket.com/predictions/mobile-legends-bang-bang · https://docs.polymarket.com/api-reference/markets/get-prices-history.md · https://polymarket.com/tos
