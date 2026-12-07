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
- (R268) Bo5/Bo7 exact scores: Beta urn kappa 10 vs independent maps on M8 knockouts (MSL -0.038 LL n.s.; MPL R127 slightly worse n.s.).
