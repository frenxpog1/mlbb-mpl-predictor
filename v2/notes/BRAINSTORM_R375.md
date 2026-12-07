# Brainstorm 5 (Round 375, 2026-12-07): what new information could still help?

Context: the model is simple (EB-Kalman alone is about equal to the ensemble), robust (data errors are negligible) and saturated (more history or leagues do not help). Results-only information is used up. Any gain must come from information that is not already in the results. The ceiling is the early-season oracle (+3 pts); experts reach about +0.4.

Already used: Liquipedia results, rosters, drafts, transfers and staff; id-mpl box scores; the MLBBHub API; mlbb.io ranked hero snapshots; expert pre-season rankings.
Ruled out by rule: VODs (platform terms), statements as model inputs, paid APIs.

| Source | Free and public? | Rules | Likely value | Verdict |
|---|---|---|---|---|
| Official patch-note text | Behind a signed API (R158/R160) | We don't bypass | Buff/nerf flags were null (R14); hero form already captures the meta | parked |
| Prize money / player earnings (Liquipedia) | Yes, in player pages fetched on the Mac | Mac-only fetching | Earnings are a function of past results, which ratings already hold | skip (redundant) |
| YouTube / Twitch views and followers | Only through APIs that need a developer key; scraping pages breaks terms | Key would need Frenx's own account | Popularity follows success; any lead over results is speculative and tiny | skip unless Frenx wants it |
| Team social-media activity | Platform terms forbid scraping | Not allowed | - | ruled out |
| Player solo-queue rank | No public API; only in-game | - | - | unavailable |
| Scrim results / bootcamps | Private | - | Probably most of the expert residual (R346) | unavailable |
| Player age / nationality | Birth dates in Liquipedia player pages (Mac); nationality partly in roster cards | Mac-only | Age: plausible small decline/rise effects. Imports are already handled | **queued: age coverage at next Mac session** |
| Org budget / sponsor tier | No systematic public source | - | Redundant with player quality | skip |

## Bottom line
No free, rule-respecting public source is left that plausibly carries early-season information beyond what the model already has. The remaining headroom is mostly private information (scrims, practice form) that experts partly see. The honest path forward is prospective:
- M8 and S19 scoring of the frozen tests and watch items;
- the pre-season ranking log;
- the age check when the Mac is next connected.

The research programme continues, but new rounds should focus on prospective evaluation and on write-ups and the public repo, not on more data hunting.
