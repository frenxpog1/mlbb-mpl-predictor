# Dota 2 / CS:GO comparison, literature only (round 276, 2026-12-07)

Planned: replicate our main findings on Dota 2 pro matches from the OpenDota API. Not done: api.opendota.com
robots.txt (checked 2026-12-07) disallows ClaudeBot, Claude-Web and anthropic-ai, and its Content-Signal says
ai-train=no, use=reference. Under our rule (respect robots/terms, never bypass) an Anthropic agent should not collect
from it. One test request (/api/proMatches, first page) was made before the full robots.txt was read; nothing was
saved, and the host was removed from the environment allowlist again. No other free Dota source was tried.

## What published work says, against our MLBB results
- Series games are not independent given pre-match strength (Sportradar/datdota analysis, SBC News 2020): winning map 1
  raised the chance of winning map 2 by ~34% (Dota 2) and ~28% (CS:GO) after controlling for side and pre-match
  probability; the 2-0 share rises with skill. MLBB agrees: Bo3 sweeps 58-59% vs 54% under independence (R111/R127),
  Beta urn kappa 10 adopted for Bo3 exact scores; on MSL the urn helps Bo5 too (R268, n.s.). Our extra finding: in MLBB
  this "momentum" disappears once ratings update per map (R7) - it is information about the day's strength, not
  psychology; the stomp term (R102) is the part that survives.
- Hero picks alone predict pro Dota maps weakly (Kiev Major 2017, 113 maps: best 55.8% from hero vectors, arXiv
  1711.06498). MLBB agrees: draft adds about +0.7 points of map accuracy on top of team strength (61.7 -> 62.4%,
  R11), the only family that passed every gate.
- Pre-match skill measures (Elo vs betting odds) predict about equally well in Dota/CS:GO (same source); our rating
  models all land at 65.1-65.6% and only the Elo + EB-Kalman blend beats Elo after correction.

Nothing to test from this; no queue change. Sources: https://sbcnews.co.uk/features/2020/12/18/match-momentum-esports-really-exist/ ,
https://arxiv.org/abs/1711.06498 .
