# What to check when M8 and MPL S19 are played (watch list, 2026-12-07, round 180)

No new data has arrived yet (latest Liquipedia snapshot is from Dec 6). When M8 (Dec 17 - Jan 23) and S19 results land,
these are scored once, without re-tuning. Only items that pass on the new data get adopted.

## Frozen tests (pre-registered in notes/PREREGISTERED_S19.md, round 116)
1. Experienced-core index (title winners on the roster + how long the core has played together) - domestic S19.
2. Stomp term in the live model (a team that loses a map in under ~16 min does worse next map) - M8 + S19.
3. Team listed first gets a small bonus in domestic regular season - S19.
4. Unrated newcomer teams discounted in their first season - S19.
5. Hot underdog (won last 3 series) - favourite's edge shrunk - S19.
6. Exact-score model with extra variance (more 2-0s) - S19 + M8.
7. International settings: group-stage discount, rating noise sd 75, slower in-event updates - M8.

## Watch items (found after the freeze; reported, not adopted unless they hold)
- Round 171: separate counter weights per role (mid-lane matchups matter most) - live map model, S19.
- Round 173: MSC/M champions start their next domestic season badly (-16 pts in first 3 weeks, n 47).
- Round 174: at internationals, re-picking a hero you just lost with does slightly better than expected - M8.
- Round 165: lower-bracket teams vs unbeaten teams in playoffs (+2.9 pts, only 36 cases) - S19 playoffs.
- Round 179: blue side in international Bo1 (54.8% vs 51.7% expected, only 93 maps) - M8 wildcard/Swiss Bo1s.

## Expected accuracy ranges for S19 (round 167, 68% bands)
PH 62-76% (about 69%), ID 58-73%, MY 59-73%, SG 58-72%. A season outside these is about league balance, not a broken model.

## M8 viewing aids
- draft_agreement_cheatsheet.md (how often favourites win by draft agreement)
- m8_draft_cheatsheet.md, draft_helper.py, live_model.py
- Your title pick: Team Falcons PH (scored after Jan 23).

- R241 underdog hero-uncertainty term (riskier underdog drafts beat form slightly): -0.0010 LL 2025-26 test, 1 of 2 variants. Recheck on M8/S19 maps.
- R317-R320 strength-adjusted hero stats (credit 0.5 + result - expected; hero_adjusted_all.py variant B, mm_adjusted.py): rolling -0.0006 n.s., MSL holdout -0.0025 borderline, 2021-22 worse. Score raw vs adjusted on M8/S19 maps, no refit.
- R334 ranked-meta hero strength (mlbb.io daily snapshots since 2026-12-06): add ranked hero WR to the live-map draft features once 30+ snapshots exist (~2027-01-05); screen first (ambiguity >= 2x, signal >= 0.05), then score on M8/S19 maps.
- R343-344 expert pre-season power rankings: residual over EB prior Spearman 0.22 (season-block CI -0.03..0.46, 69 team-seasons PH/ID/MY). Log the S19 pre-season ranking (before week 1) prospectively and score vs prior after the season. Research only, opinion data.
- R358 first-5 margin speed (first5_margin.py): duration-weighted Elo steps only in a team's first 6-12 maps of the tournament. Rolling first-5 ensemble -0.0015 LL (CI -0.0028..-0.0002) but 2023-26 -0.0007 n.s., overall n.s., grid-sensitive. In S19 weeks 1-2, score the first-5 ensemble LL with vs without the weight (cumulative); adopt only if it holds over 2+ league-seasons.
- R364 stacked first-5 hints (first5_stack.py: R27 two-season start blend + R358 early duration weighting): rolling ensemble -0.0009 LL (CI -0.0020..+0.0004), first-5 -0.0025 (CI -0.0047..-0.0002), 2023-26 weak. Supersedes the R358 line for S19 scoring (weeks 1-2, cumulative, adopt only if overall holds over 2+ league-seasons).
- R384 early residual feedback (residual_feedback.py): ensemble logit + 0.1 x (team A last residual - team B last residual) when either team has < 5 series this tournament. Rolling 2022-26 (tuned 2019-21): -0.0008 LL (CI -0.0016..-0.0000), early -0.0021. PRE-REGISTERED for S19 with c = 0.1 frozen: first-5 slice dLL < 0, one-sided p < .05, >= 30 series (scorer: tools/watch_first5.py item 2, R385).
