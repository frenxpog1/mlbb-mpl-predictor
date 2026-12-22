# Research log: why MLBB teams win

One row per research round, newest at the bottom. Started 5 Dec 2026; the research keeps running and this log grows as rounds finish.

## How to read this

After 295 rounds since 5 Dec 2026, the model calls pre-match series 65.5% right (from 65.2%) and mid-series with the draft 71.7% (from 71.0%). Most rounds found nothing, and that is useful too: each null result rules out a reason teams win that the ratings don't already capture. A review at round 122 found every solid gain came from draft or in-game information; pre-match ideas built from past results, rosters or schedule keep landing near zero.

Each round tests one idea the same way: predict every series using only information from before it, then check if the idea beats the current model on 3,492 MPL series (PH, ID, MY, SG, 2019-26) or on international events. An idea counts only if the gain holds across years and is bigger than chance. Each row below says what was tried, what came out, and what it changed.

| Measure | Start (5 Dec) | Now (re-run after the 13-14 Dec audits, round 482) |
| --- | --- | --- |
| Pre-match series accuracy | 65.1% (Elo) | 65.55% (Elo + Kalman ensemble; log loss 0.6205 vs 0.6254) |
| Live series accuracy, once the draft is known | 71.3% (no draft) | 71.9% |
| Live single-map accuracy | 61.7% (no draft) | 62.4% |
| Confident pre-match picks (model 70%+, 35% of series) | not measured | 77.9% (selective, not all matches) |
| After game 1, draft-aware | 79.1% (game-1-winner rule) | 79.2% |

The hard ceiling: even knowing each team's true season strength in hindsight, series are only about 64-74% predictable depending on the league, so pre-match accuracy can't go much higher with results-only data.

## Rounds 1-20: foundations and the draft breakthrough

The first 20 rounds found that results-only prediction is near its limit, and that the locked draft is the one new signal that helps.

| Round | What we tried | What we got | What it changed |
| --- | --- | --- | --- |
| 1 | Mapped where wins come from: are maps in a series independent, is there day-to-day form, how stable is strength in a season | Maps are independent once strength is known; no day form; strength is near-constant within a season. Ceilings: PH 73.8%, MY 73.6%, SG 67.3%, ID 64.1% | Showed most misses come at season start, not mid-season |
| 2 | Better season-start ratings from players' previous teams; an empirical-Bayes Kalman model | Old-team strength explains only 16-32% of next season. EB-Kalman beat Elo in PH (log loss 0.581 vs 0.595) | EB-Kalman became a candidate |
| 3 | Rolling test over all 4 leagues 2019-26 (3,492 series); meta, hero, rest and form features | All rating models land at 65.1-65.6%; only the Elo + EB-Kalman ensemble wins (+0.2 pt). Extra features add nothing. After game 1, \~80% | Ensemble is the pre-match model; results-only data is saturated |
| 4 | Frenx's idea: long breaks let underdogs catch up | Not supported; favourites do slightly better after 8+ day breaks | Ruled out |
| 5 | Coaches and staff history | No effect beyond the players | Ruled out |
| 6 | Detecting meta shifts from hero-pick changes | Favourites keep their edge through meta shifts | Ruled out |
| 7 | New leagues from the Mac updater: MDL, Snapdragon, MCT, SEA Games, other MPLs | Adds about nothing to ratings | Kept as data, not in the model |
| 8 | Official MPL ID match pages: per-map lineups, gold, kills | Lineup changes, gold margins and box scores add nothing | Ruled out |
| 9 | Gold-margin priors, playoffs, safe-seed games, patches | All null; model slightly overconfident late in the regular season but fixes didn't hold | Ruled out |
| 10 | Live in-series model; M8 pick tool | Score + pre-match chance already gives \~74% mid-series; side, gold, kills add under 0.1 pt | Built the M8 pick log and tool |
| 11 | Does the locked draft predict the map? | **First positive.** Hero form + hero counters: map accuracy 61.7% to 62.4%, every year and league | Draft became a live-only signal |
| 12 | Draft inside the live series model; bans, first pick | Live series 71.0% to 71.8%; bans and first pick add nothing | Draft added to the live model |
| 13 | Draft memory length, hero synergy | Signal robust; synergy adds nothing | Built the draft helper tool |
| 14 | What drives the draft signal | It is the patch meta, and counters work team-wide, not lane vs lane | Explained the signal |
| 15 | Is drafting well a team skill? | No (correlation \~0.05 next event) | Draft can't help pre-match |
| 16 | Player-hero records | Add nothing | Ruled out |
| 17 | Packaged live model + calibration | 71.0% to 71.7%, calibrated within \~2 pts | Shipped live\_model.py |
| 18 | First summary doc | Summary of rounds 1-17 | Summary doc |
| 19 | Rating updates adjusted for draft quality | No gain | Ruled out |
| 20 | Stacking models with learned weights | No gain over the simple average | Kept equal-weight ensemble |

## Rounds 21-45: season starts, M8 tools and bolder ideas

This stretch tested many popular explanations for why teams win, and almost all came out null; it also built the M8 tools.

| Round | What we tried | What we got | What it changed |
| --- | --- | --- | --- |
| 21 | Bo3/Bo5 conversion formula; upset patterns | Formula fine; Singapore regular season overconfident by \~7 pts, but corrections fail out of sample | No change |
| 22 | Where the remaining misses are | Two thirds of the gap is in each team's first 5 series of a season; faster early learning doesn't help | Focus moved to season starts |
| 23 | Mid-season departures; hero-pool variety | Departure marks are undated; variety adds nothing | Ruled out |
| 24 | International model settings for M8 | No clear winner; alternative settings saved | M8 model kept |
| 25 | M8 dry run on M7 | Model 68.9% on M7; pick scorer works | Pick tools tested |
| 26 | Roster retention at season start; home crowd at internationals | Both null | Ruled out |
| 27-29 | Two-season player memory; shrinking early predictions; rookie vs veteran rosters | All null | Ruled out |
| 30 | Ideas from coach interviews (Bon Chan, Duckeyyy and others), ideas only: targeted bans, losers adapting their draft | Both null | Interviews stay idea-only, never model inputs |
| 31 | Do teams get "figured out" late in a season? | No late-season decay | Ruled out |
| 32 | Does a team's hero pool fit the current meta? | Null | Ruled out |
| 33 | Map MVP awards as player quality | Null | Ruled out |
| 34 | Travel and time-zone shift at internationals | Null | Ruled out |
| 35 | Some teams more volatile than others | Null | Ruled out |
| 36 | Bounce-back and closing-out as team traits | Not persistent | Ruled out |
| 37 | Dated mid-season player and coach moves (8,950 Liquipedia transfers) | No effect | Ruled out |
| 38 | M8 refresh | M8 roster slots still blank on Liquipedia | Team-name fallback kept |
| 39 | Style clashes (early-game vs late-game teams) | Null | Ruled out |
| 40 | Map modes | Null | Ruled out |
| 41 | Summary doc update; asked for mlbb.io ranked data | Frenx approved mlbb.io; daily ranked hero snapshots started | New data source |
| 42 | Kitchen-sink machine learning (gradient boosting on every feature) | Worse than the simple ensemble | Ruled out |
| 43 | Elo weighted by game duration | Null | Ruled out |
| 44 | Published preseason power rankings | About as good as the model, nothing extra | Ruled out |
| 45 | Draft interactions (hero combos) | Worse | Ruled out |

## Rounds 46-69: more draft data, confident picks, internationals

The second real gain came here: hero statistics from extra events make the draft signal stronger. Picking only confident matches lifts hit rates to about 77%.

| Round | What we tried | What we got | What it changed |
| --- | --- | --- | --- |
| 46 | Hero form and counters learned from extra events (MDL, Snapdragon, etc.), not just MPL | Small gain in every year | Candidate |
| 47 | Refining that extra draft data | Null | No change |
| 48 | Does the draft signal work outside the 4 MPLs? | Yes, similar strength in other regions | Signal confirmed |
| 49 | Waiting to see the game-1 draft before picking | 66.3% to 66.7%; the confident half hits 76% | Practical pick tip |
| 50 | Selective picking: only call series where the model is 70%+ | 76.8% right on 38% of domestic series; 80% once the game-1 draft is in | Practical pick tip |
| 51 | Same at internationals | 65%+ calls hit 76.6% on 53% of series | M8 threshold set at 65% |
| 52 | Draft signal at internationals | Works (log-loss gain about twice the domestic one) | Confirmed for M8 |
| 53 | Adopt extra-event hero stats in the live tools | Third consistent test | **Adopted** in draft\_helper and live\_model |
| 54 | Recoverable draft data | Only 3 more maps recoverable | Asked data thread for more events |
| 55 | Memory length with the new data | Doesn't matter | Kept 90/365 days |
| 56 | Ranked (mlbb.io) vs pro meta | Overlap is loose: pro staples are often average in ranked | Snapshots continue |
| Audit | Frenx's question: model vs "pick the game-1 winner" | 79.2% vs 79.1% on 2,577 series; model only adds value in Bo5/Bo7 | Answered |
| 57 | M8 full-format simulation | Title odds per team | Built m8\_sim.py |
| 58 | Backtest that simulation on M4-M7 and MSCs | Raw title odds too confident (favourite won 2 of 8) | Added rating noise: Spirit 43% to 21% |
| 59 | Rating noise for single international series | Small gain, not significant | M8 re-check candidate |
| 60 | Same noise for domestic series | Worse | Ruled out |
| 61-63 | Is international overconfidence due to thin cross-region evidence, regions converging, or seed-level offsets? | No to all three | Ruled out |
| 64 | Where the international overconfidence sits | In group/Swiss and Bo1; knockouts and Bo5 are calibrated | Logged for M8 |
| 65 | Separate stage scales; debutant teams | Scales don't carry forward; debutants are not the problem | Ruled out |
| 66 | Stakes in group games | Openers were upset-prone 2022-26, but the reverse before 2022 | Hypothesis for M8 |
| 67 | Late-season form as next season's start | No extra signal | Ruled out |
| 68 | Cross-league imports at season start | Small, not significant | Ruled out |
| 69 | Fatigue from playing a lot the day before | None at pro level | Ruled out |

## Rounds 70-491: shrinkage, lower tiers, heroes, in-event Elo, transfers

This stretch adopted one more live-model fix (shrinking hero stats for rarely played heroes), found a practical M8 rule about group-stage favourites, and turned up a small transfer-data gain still being tested.

| Round | What we tried | What we got | What it changed |
| --- | --- | --- | --- |
| 70 | Summary doc update for rounds 41-69 | Updated | Summary doc |
| 71 | M8 scoreboard tool | Scores the model and Frenx's picks daily during M8 | Built m8\_score.py |
| 72 | Trust rarely played heroes' stats less (stronger shrinkage) | Small gain, confidence interval excludes zero | Candidate |
| 73 | Third data layer (20,682 lower-tier drafted maps); adopt the shrinkage | Lower tiers add about nothing; shrinkage confirmed | **Adopted** shrinkage in live tools |
| 74 | Promoted teams rated from lower-tier results | Null | Ruled out |
| 75 | Does blue/red side advantage drift over time? | Null | Ruled out |
| 76 | MPL teams' results in non-MPL events | Too few, adds nothing | Ruled out |
| 77 | Full audit: rerun everything | Every number reproduces | Scoreboard file written |
| 78 | Rate unknown M8 teams from lower-tier results | Mapping goes the wrong way | Ruled out |
| 79 | Real M8 stage split (11 main, 8 wildcard) | Spirit 22%, Aurora PH 15%, Aurora 15%, Falcons PH 11% | M8 sim updated |
| 80 | Learned hero-strength + matchup model | Null | Ruled out |
| 81 | Merge Liquipedia's hero short names (valen, esme, yss...) | Model-neutral | Built the M8 draft cheat sheet |
| 82 | Draft at international Bo1 (M8 wildcard) | Bo1 only \~61% predictable; draft doesn't help there | Rule: treat wildcard Bo1 as near coin flips |
| 83 | A team's record so far in the same event | Teams that over-performed earlier regress a little | Pointed to round 84 |
| 84 | Slower rating updates after a team's first series of an event | Every slower setting beats the default (best 66% to 67%), not significant | M8 re-check candidate |
| 85 | Combine with rating noise; check by stage | Group/Swiss favourites overconfident (a 70% call wins \~63%); knockouts accurate | Practical M8 tip |
| 86 | M8 scoreboard split by stage, with in-event variants | M7 dry run: better log loss, lower accuracy | M8 will decide |
| 87 | Fill missing season-start ratings from dated transfers | Affected teams' first 5 series: 66.9% to 71.0% | Candidate |
| 88 | Same fix in the full rolling test | Ensemble 65.5% to 65.6%, not significant; filled rosters checked by hand | Tested in round 89 |
| 89 | Transfer fill in both halves of the model (Elo and Kalman) | Ensemble 65.46% to 65.52%, not significant | Not adopted; re-check after the S19 season starts |
| 90 | Build M8 rosters from transfers, since Liquipedia's M8 player slots are blank | Transfers find only a third of real players. Real rosters are worth \~5 pts at internationals (69.3% vs 64.1% on M7 and MSCs) | Rerun M8 odds as soon as real rosters appear |
| 91 | A lower starting rating for international teams with no history (5 M8 wildcard teams) | Debutants under-performed before 2024 but are on expectation since (won 43.0% vs 43.2% expected) | No change; they stay at average |
| 92 | Frenx's idea: PH teams lose at MSC but bounce back at the M-series, and MSC winners don't carry it to M | The PH MSC dip is almost all MSC 2026 (won 3 of 8 vs \~80% expected); MSC 2022-25 were on expectation. PH beat expectation slightly at M-series (+1 to 3 pts). MSC champions won what the model expected at the next M (ONIC, SRG, Liquid PH). Full weight on MSC results predicts M best | No change; PH-vs-other series scored separately at M8 |
| 93 | Check how teams are labelled at internationals (follow-up to round 92) | Found a data bug: 11 known MPL teams with empty roster cards were rated as unknown average teams (e.g. Bren at MSC 2024, SRG.OG and ONIC at M7). Fixing it: internationals 2022-26 accuracy 66.0% to 68.0% | Data fix used for international research from now on; M8 odds already handled this |
| 94 | Put the round-93 fix into the M8 scoreboard; recheck the international candidates on the fixed data | M7 dry run 68.9% to 72.1%. Rating noise and slower in-event updates still help slightly but not significantly; group-stage favourites still overconfident | M8 scoreboard updated; candidates re-checked on M8 |
| 95 | Look for the same empty-roster bug in domestic MPL data | 16 team-seasons affected (mostly MY and SG). Fixing them barely moves accuracy (65.46% to 65.61%), because ratings reset hard at each season start anyway | Fix kept as an option; no default change |
| 96 | Re-tune the title simulation's upset allowance on the fixed data (8 past events) | Any allowance in a wide range works about equally; big upsets (SRG at MSC 2024, Spirit at MSC 2026) are why title odds need it | M8 title odds unchanged (Spirit 22%, Falcons PH 11%) |
| 97 | Frenx's idea: teams from multi-region orgs (Aurora, Liquid, ONIC, RSG, Falcons/Bren, EVOS...) are stronger from shared scrims and info | Domestic: sister-org teams won 57.7% vs 55.8% expected, but adding it to the model gains nothing. Internationals: they did slightly worse than expected (57.1% vs 59.9%) | No change; any shared-scrim benefit already shows in the team's own results |
| 98 | Psychology: do favourites choke under pressure (deciding maps, match point, facing elimination, late season)? Idea from a CS:GO overtime study | Favourites in deciding maps won 59.2% vs 60.8% expected, a tiny dip; adding pressure terms gains nothing. A favourite facing elimination is losing the series, and the score already tells the model that | No change; no choking beyond the score |
| 99 | Advanced math: Whole-History Rating (a Bayesian rating used for Go that re-fits a team's whole season each day) | Slightly worse than plain Elo (64.7% vs 65.5%), also inside the ensemble. Team strength barely changes within a season, so there is no hidden trend to recover | No change |
| 100 | Frenx's idea: teams promoted from MDL or qualifiers get crushed in MPL; lower-tier teams jump after a mid laner + coach change (Team Fuego) | Confirmed in direction: newcomers with mostly new players won 38.1% vs 42.7% expected (2022-26). A small newcomer discount helps every year but isn't significant yet. MDL teams under .500 bounce back \~20 pts the next season whatever they change; Fuego went 40% to 75% and 2nd in MDL S8 | Newcomer discount is a candidate; re-check on S19 newcomers |
| 101 | Psychology: tilt. Does a team that just got stomped (lost a map in under \~13 minutes) do worse on the next map? Also traced Frenx's MDL example | Yes: after a stomp loss teams won the next map only 33.6% vs 50.2% expected (599 maps); after a long loss they were normal. Small but real gain for the live model. Frenx's case: Lazy Esports won MDL S4, then two of its players joined AP.Bren, which went 3-11 in MPL S15 | Candidate for the live model; checking it with the draft and at internationals next |
| 102 | Is the stomp effect real? Checked it together with the draft, at MSC/M-series, and on whole-series predictions | It holds: it still helps when the draft is already known, and it points the same way at internationals (stomp losers won 38.7% vs 44.4% expected). Bonus: most of the 'map winner keeps winning' effect is really fast wins; a long close loss barely matters | Added to the live tool as an optional input: previous map's length and who won it. Re-check at M8 |
| 103 | Advanced math: a hierarchical Bayes model for where teams start a new season (blend each team's players' old ratings with the league average, trusting it more when more players return and when the core stayed together) | No gain (first 5 series of new seasons: same log loss, 66.0% vs 65.5%). Keeping the core together again told us nothing extra. Small hint: teams with only 1-2 known players are better rated from those players than from zero | Not adopted |
| 104 | Information theory: are teams with wide, unpredictable hero pools stronger, and do surprise drafts (heroes a team rarely plays) win more? | No to both. A wide hero pool says nothing about strength, and off-script drafts neither help nor hurt once hero form and counters are counted | Not adopted |
| 105 | How analytics projects are run: audited our own methods the way pro forecasting teams do (calibration checks, a standard significance test for forecasts, and correcting for having tested \~150-300 ideas) | Draft features are rock solid even after the correction. Stomp, stronger shrinkage and extra-event hero stats are real-looking but small, so treat them as provisional until M8. The live model's percentages are honest (off by under 1 pt on average); pre-match is about 3 pts low for the team listed first | No model change; M8 is the real test. Queued Frenx's veteran and heartbeat ideas as rounds 106-107 |
| 106 | Frenx's idea: do veterans who never won a title (Chaknu, Edward, Phew) drag their teams down? | Title-less veterans lean slightly negative but not clearly. The flip side shows up a bit: teams with past champions beat their rating slightly. Chaknu's last MPL season (Omega S13) won 21% vs 35% expected; Edward and Phew are multi-time champions and their late seasons were about as expected | Champion share is a weak candidate; re-check on S19 and M8 |
| 107 | Frenx's idea: use the players' heartbeat shown on broadcasts | No free published heart-rate data exists; it only lives in the stream overlays. Studies of pro players found winners and losers had the same heart readings before matches; differences appear only after the result, so heart rate follows the game rather than predicting it | Parked until an organiser publishes per-player data |
| 108 | Frenx's follow-up: do players decline as they get older in the game (Escalera, Benthings, Ribo quit)? | Partly true: players' last two seasons before leaving were \~5 pts below expectation (vs \~2 pts for players still active), so there is a farewell dip, but you only see it afterwards. Experience itself is flat until about year 6. Adding 'how many veterans' to the pre-match model made it worse: the ratings already pick up a decline once results drop | Not adopted |
| 109 | Why does the team listed first win more than predicted? | It's real in every league but mostly in regular-season Bo3s (54% vs 51% predicted), strongest in 2024-25, and absent in playoffs. Likely Liquipedia lists the higher seed first. A small correction learned from past years helps a little (accuracy 65.7% to 66.1%) but not reliably yet | Weak candidate; re-check on S19. Not used for M8 |
| 110 | Error anatomy: where is the model most wrong, and is there a pattern in its misses? | Upsets cause 58% of the model's error, but they look random: no league, stage, rematch, new-team or post-international pattern holds up. Only single-game (Bo1) tiebreakers stand out, where favourites won just 50%. Hints to watch: Singapore favourites a bit overrated, and underdogs on a 3-series win streak won 8 pts more than expected | Treat Bo1s as near coin flips; watch the hot-underdog hint on S19/M8 |
| 111 | New question: can we predict the score (2-0 vs 2-1) and how long a game lasts, not just who wins? | Bo3s end 2-0 more often than the simple math says (58.7% vs 54.2%), because we never know a team's exact strength; a version that allows for that predicts scores a bit better. Game length is basically unpredictable before the draft, and a team's usual pace says nothing about who wins | Use the adjusted version for exact-score picks; winner odds unchanged |
| 112 | Game theory of drafting: for each draft, how much better could each team have picked given what was still available (the 'best response')? | Teams that left less value on the table won 55% of maps, but that is the same information the draft features already use (hero form + counters), so nothing new. Pick order (first pick vs last pick) isn't recorded in the data | No change |
| 113 | Lessons from forecasting competitions (M4/M5, Kaggle, superforecasters): combine more models, make blended forecasts bolder, use a median instead of an average | None helped. Past years say our model is slightly too confident, but correcting it never holds up on new seasons. Adding a third rating model nudges accuracy 65.7% to 66.1% but isn't reliable: all our models read the same results, so mixing them adds little. We need genuinely different information, not more versions of the same | No change |
| 114 | Team science: do players who have played many games together beat their rating (like NBA studies of shared experience)? | A little, borderline: long-together cores ran +1 pt over expectation and brand-new rosters -1 pt. Same direction as round 106 (teams with past champions slightly beat their rating) | Borderline candidate; test it together with champion share on S19 |
| 115 | Lane matchups: does gold lane vs gold lane (jungle vs jungle, etc.) hero matchups predict the map better than whole-team counters? | No. Lane-by-lane matchups add nothing and can't replace whole-team counters. Matchups work team-wide, which fits how MLBB players rotate and roam | No change |
| 116 | Combined rounds 106 + 114 into one 'experienced core' score (past champions on the roster + games played together) and locked it in before S19, together with six other open ideas | Promising: on 2024-26 it improved predictions in every year, after being fitted only on 2019-23. But we picked its parts after looking at recent seasons, so only a fresh season can prove it. All seven candidates are frozen with a fixed pass rule; S19 and M8 decide | Pre-registered; judged on S19/M8 without any re-tuning |
| 117 | Survival analysis: do win streaks and first losses behave differently than the model expects (hot hand, or 'first loss opens the floodgates')? | No. Real win streaks are exactly as long as random simulations from the model's own odds; teams don't collapse after their first loss, and hot streaks regress only slightly (not significant) | No change |
| 118 | Network science: map who has played with whom (like Google's PageRank for players). Are rosters of well-connected players better than their rating says? | A little, mostly at season starts, but not significant. It's the same story as rounds 106 and 114: experienced, well-travelled players slightly beat their rating | No change (the pre-registered experience index already covers this) |
| 119 | Ban phases: do first-phase bans (taking away meta heroes) or second-phase bans (reacting to picks, taking away the opponent's comfort heroes) predict the map? | No. Once the final picks are known, what got banned in either phase adds nothing; the picks already show how the ban battle went | No change |
| 120 | Cause and effect audit: drew a map of what causes what (org money, roster, practice, experience, draft, luck, results) and checked which past findings could be fooling us | Flagged a few traps (e.g. players retire after bad seasons, so a 'farewell dip' only shows in hindsight; titles mix strength with luck). The key check passed: the experienced-core score still works after controlling for which org a team belongs to, so it isn't just 'rich orgs win' | Experience index stays pre-registered for S19 |
| 121 | Crowd effect: do results change between COVID no-crowd seasons (MPL PH S5-S9, ID S5-S8) and live-arena seasons? Do big-fanbase teams get a boost from their fans? | No crowd effect. Favourites and upsets behave the same with or without fans. Big-fanbase orgs (Bren, Blacklist, ONIC, RRQ, EVOS...) ran slightly above expectation in both settings, so it isn't the crowd | No change |
| 122 | Meta-review: which kinds of ideas worked (122 tests over 121 rounds) | Adopted 11, candidate 13, null 87, worse 11. Adoption rate: draft & heroes 21%, live 17%, results remixes 9% (none since round 58), roster & people 3%, context 0%, outside text 0%. Gains come from information that only exists at draft or game time. | New queue R123-R130: leading meta from other leagues, pick-order sources, ranked hero history, patch-note numbers, live tool v2, upper-bound study, S19/M8 scoring pipeline (r243) |
| 123 | Does the meta arrive from other leagues first? (hero form learned only from other regions and events) | No. -0.0002 log loss (CI spans 0) domestic, +0.0003 internationals; it overlaps 87% with the hero form already used, and a league's own results matter slightly more. | Null, no change (r245) |
| 124 | Is draft pick order available anywhere free? (for a last-pick counter test) | No. Liquipedia, id-mpl.com, MLBBHub (copies Liquipedia), mlbb.io and a Hugging Face dataset all list picks without sequence; only broadcast VODs show order, and those are off limits. | Parked until a permitted source appears (r247) |
| 125 | Old ranked hero win rates (Wayback Machine) and patch-note numbers | Both sites are blocked by the cloud's network list; an allow request is waiting for Frenx. | Parked until allowed |
| 126 | How much could the live model still gain? (hindsight oracles for hero and team strength) | Little: perfect hero and team strength together add \~0.005 log loss and \~0.3 pts map accuracy. The draft terms already capture \~80% of what perfect hero-meta knowledge could give. | Informational: bigger gains need different information (r249) |
| 127 | Exact final score chances in the live tool (2-0, 2-1, 3-1...) | In Bo3, treating the map chance as uncertain and learned from maps played (kappa 10) matches the real 2-0 sweep rate (58% vs 59%; old way 54%), -0.0026 log loss (CI excludes 0). Bo5/Bo7 no better. | Tool: live\_model.py --exact (Bo3 urn, provisional until M8/S19) (r251) |
| 128 | Ready-to-run scoring of the frozen candidates on S19 and M8 | Built and checked; 0 new series yet. One season can only confirm pre-match effects of about -0.004 or bigger, so the small candidates may need S19 and S20 together. | Tool: score\_preregistered.py (r253) |
| 129 | Does experience in key roles (jungler, roamer) matter more than average roster experience? | No. Role terms made predictions worse in 2025-26 (roles are only labelled from 2025). Average roster experience helps a little (-0.0046, p .07), the same family as the frozen experience candidate. | Null, no change (r255) |
| 130 | Are some teams comeback or late-game teams? (MPL ID official kills and map length) | Comeback wins are rare (6.5%), long-map skill is not a lasting trait, and neither predicts the next series or the map after a long one. | Null, no change (r257) |
| 131 | Does tournament format change upset rates? (league size, round-robin legs, elimination games, playoff rounds) | No. 38 segment tests, none survive multiple-testing correction; must-win elimination games look like any other. First playoff round +8.6 pts is selection noise. | Null, no change (r259) |
| 132 | Audit of the live tool by league, map number and draft strength | Well calibrated in PH/ID/MY; SG, internationals and game 1 look underconfident in 2023-26, but every recalibration learned on earlier years made things worse. The stomp effect has the same sign in every league. | Audit, no change (r261) |
| 133 | Does it matter when bans take away a team's best heroes? (hero-pool depth) | No. Pool cut by bans, remaining depth and off-pool picks all made the live model slightly worse at home and at internationals; hero form and counters already hold the draft's information. | Null, no change (r263) |
| 134 | Should the draft count more when its heroes have lots of history? (evidence-dependent weights) | No gain out of sample (+0.0003 to +0.0005; internationals worse). The global shrinkage adopted in round 73 already discounts thin evidence. New idea queue R134-R141 written. | Null, no change (r265) |
| 135 | Does how a team changes its draft between games of a series matter? | No. Hero swaps, the gain of the new draft over the old one, and the winner repeating picks add nothing beyond the new draft's own hero form and counters, at home or internationals. | Null, no change (r267) |
| 136 | Learn hero stats from 20k lower-tier maps, weighted by tournament tier | No measurable gain: -0.0004 log loss at home (CI spans 0), slightly worse at internationals. Lower tiers add nothing, weighted or not (same as round 73). | Null, no change (r269) |
| 137 | Do flex heroes (playable in several roles) help a draft? | No. Team flex and flex x counter add nothing to the live model in 2023-26 or at internationals. | Null, no change (r271) |
| 138 | Is blue side (first pick) worth more when a few heroes dominate the meta? | No. Side x meta concentration and side x counters add nothing at home or internationals; coefficients are \~0. | Null, no change (r273) |
| 139 | Literature dive: what MOBA prediction research found | Published pro-level numbers match ours; one untested feasible idea (team-specific same-side form) | Notes only (r275) |
| 140 | Does each team have its own blue-side or red-side form? | No: side-specific form +0.0001 log loss, recent over-performance mildly reverts; internationals flat | Null (r277) |
| 141 | Is the M8 pipeline ready? | Yes: full dry run works (M7 replay 72.1%, 85.4% after game 1); rosters still blank, 6 teams unrated; runbook written | Ready (r279) |
| 142 | Can the draft predict how long a map lasts? | Barely: within a season r 0.085 (R2 0.7%); pace terms add nothing to win odds | Null (r281) |
| 143 | Where does the live model's skill come from? | Strength 69%, draft 17%, stomp 8%, score 3%, side 0%; \~92% of the reachable signal already captured | Diagnostic (r283) |
| 144 | How early in the draft is the edge known? | Builds about linearly: 1/2/3/4 heroes per side give 16/35/54/75% of the full draft gain; role slot 3 most informative | Diagnostic (r285) |
| 145 | Are league strength gaps drifting? | PH lead keeps widening (+36 Elo/yr); extrapolating drift hurts; slower offset learning (k\_off 8) -0.0057 LL, CI spans 0, gain only 2024-25 | Weak candidate, not adopted (r287) |
| 146 | Shrink new heroes toward their role instead of 50%? | Role win rates are \~50% by construction (one hero per role per team), so no change | Null (r289) |
| 147 | Does a new coach change a team's draft style? | No: hero-pool change beyond the meta is the same with or without a new coach; style change does not predict strength change | Null (r291) |
| 148 | Do upsets carry more information than expected wins? | No: boosting or damping rating updates after upsets is worse out of sample (ensemble +0.0003 to +0.0010) | Null (r293) |
| 149 | Do old maps pollute the hero stats? | No: modern-era-only stats are equal or worse (+0.0008 to +0.0018 LL); all-history stays | Robustness OK (r295) |
| 150 | How well can we predict final standings? | Pre-season moderately (rank correlation 0.43, PH 0.60; playoff odds 8% better than equal strengths); by midseason results already played carry almost everything | Diagnostic (r297) |
| 151 | Are the model's percentages honest? | Yes: pre-match calibration error 2.3 pts, live map 0.6 pts, Bo3 sweeps 58 vs 59%; only MPL SG favourites overrated | Audit (r299) |
| 152 | Which picks are worth making? | 65%+ picks: half the series at \~75% right; 70%+: a third at \~79%. Edge over plain Elo real but thin; after game 1 the model equals the G1-winner rule unless the draft is used | Decision guide (r301) |
| 153 | Are MPL playoff favourites overrated? | No: champions always come from the model's top 3 (#1 in 12/24; PH most open, 2/8); top-seed path odds 47% vs 50% realised | Diagnostic (r303) |
| 154 | Player ratings from MPL ID official lineups | Blend with the ensemble -0.0062 LL, accuracy 60.3 -> 61.6% (CI spans 0); players carry strength across seasons better than team names | Weak candidate, MPL ID only (r305) |
| 155 | Does a published LoL prediction model beat ours? | No: on our data the paper's design is worse by 0.012 LL on game-1 maps (63.1% vs 61.6%) | Benchmark (r307) |
| 156 | The '96% on MPL Malaysia' study (Frenx's question) | Uses the same game's end-of-match gold/tower damage/KDA, so it describes the result. On our data: more-gold-wins 97.6%; previous maps' stats -> next map 52.9% | Leakage, not usable (r309) |
| 157 | Are early-season picks less trustworthy? | No: same accuracy (65-67%) whether ratings are new or settled; shrinking uncertain picks hurts | Null (r311) |
| 158 | Where are the official patch notes? | Loaded from Moonton's API host api.gms.moontontech.com, still blocked; asked Frenx to allow it | Parked (r313) |
| 159 | Pretrain a draft model on 41k maps, fine-tune on MPL (Frenx's idea) | Worse than current hero stats (+0.0046 LL, 62.1 -> 61.8%); pretraining on lower tiers adds nothing | Null (r315) |
| 160 | Discount a hero's form right after a patch changed it (official patch API is signed, not used; patches.csv instead) | Null: fresh-hero split +0.0003, since-patch reset +0.0005, buff/nerf +0.0004 LL, all CIs span 0 | Not adopted; 90-day form already adapts (as round 14) |
| 161 | Upset anatomy: did the draft warn before favourites (65%+) lost a map? | Draft leaned to underdog on 55% of upsets vs 44% of fav wins, but flipped the live call on only 4.5%; 23% of series upsets had no draft warning | Descriptive; upsets mostly unforeseeable, draft tilts only |
| 162 | Revenge rematches: does last meeting's loser outperform (or the winner keep an edge)? | Null: loser wins 38.7% vs 38.5% expected (1,447 rematches); no sweep, gap or league effect | Not adopted; ratings already carry the previous meeting |
| 163 | Match slot within the matchday (first vs later series, late-night starts, second series same day) | Null: favourites hold in every slot and hour (3rd slot -3.0 pts z -1.6); terms worse out of sample | Not adopted; scheduling closed with round 69 |
| 164 | Own-league meta comfort at internationals (drafting heroes popular back home) | Null: intl maps 0.0000 with domestic coefs; intl-only coefficient worse (+0.0014) | Not adopted |
| 165 | Lower-bracket run momentum in playoffs | Null, underpowered: 36 meetings, lower team +2.9 pts (z 0.4); terms add nothing | Not adopted; recheck when S19/M8 playoffs land |
| 166 | Brand-new heroes: are they overpowered (or a liability) in their first 30/60 pro days? | Null: terms +0.0001 LL, coefficients \~0, internationals too | Not adopted; 50% shrink prior is fine |
| 167 | Competitive balance vs how predictable a season is | Uneven seasons are easier (r 0.75) and this explains PH's lead; not knowable in advance (r 0.19). S19 bands: PH 62-76%, ID 58-73, MY 59-73, SG 58-72 | Descriptive; use bands when judging S19 |
| 168 | Read a season's balance from its first 3 weeks to adjust confidence | Null: early spread vs later accuracy r 0.05; stretch/shrink variants all within noise | Not adopted; balance only visible in hindsight |
| 169 | Rivalries: do long-running org pairs (ONIC-RRQ etc.) behave differently; does head-to-head record matter? | Null: no consistent pattern by number of meetings; H2H term +0.0000 LL | Not adopted; ratings already hold the H2H info |
| 170 | Second meta-review of rounds 123-169 + fresh queue R171-R180 | 1 adopted of 29 tests (3%); draft family saturated (0/14); descriptive rounds most useful | Review; 8 open candidates wait for S19/M8 |
| 171 | Role-slot weighted draft (separate weights for exp, jungle, mid, gold, roam) | Slot counters -0.0005 LL (just significant, every year); slot form worse. Mid-lane counters and gold/roam hero form matter most | Weak candidate; S19 watch list |
| 172 | Richer shape for previous-map length in the live model (hinges, long-game flag) | Null: +0.0005 to +0.0012 LL; only fast losses carry information | Adopted 16-min stomp term confirmed |
| 173 | Champion hangover: domestic and MSC/M champions in their next domestic season | Domestic champs fine (+2.8 pts); intl champs dip -16 pts in first 3 weeks (z -2.4, n 47) then recover; terms add nothing | Null; hint on S19 watch list |
| 174 | Re-picking heroes inside a series (after a win, after a loss, stealing the hero that beat you) | Domestic nothing; internationals: re-pick after a loss -0.0016 LL (every year) | Weak candidate; M8 watch list |
| 175 | Dataset audit across core / extra / lower-tier layers | No cross-layer duplicates; 7 copied drafts in core (harmless); 12k partial drafts dropped in lower tiers; 'zx' = Zhuxin alias added | Data fit for purpose |
| 176 | Franchise-slot sales / rebrands at season start | Null: renamed teams +1.4 pts, same name new roster +2.6 (n.s.); terms add nothing | Not adopted; prior already follows players |
| 177 | Confidence tiers: pre-match favourite x whether the locked draft agrees (M8 cheat sheet) | 70%+ favourite with agreeing draft wins 83.5% of maps, against 64.9%; slight favourite with draft against 47.9% (intl 40.3%) | Descriptive; cheat sheet in frenx\_vs\_model |
| 178 | Nothing to play for: teams already locked into or out of playoffs | Null: locked-in -3.0 pts, eliminated +6.5 (n 71), both n.s.; terms worse | Not adopted; no tanking |
| 179 | Blue side in international Bo1 games | Null, underpowered: blue 54.8% vs 51.7% expected (only 93 Bo1 maps with sides); terms add nothing | Recheck after M8 |
| 180 | S19/M8 readiness check + watch list + queue R181-R190 | No new data yet; watch list (7 frozen tests, 5 watch items, S19 accuracy bands) in the pick-log folder S19\_M8\_watchlist.md | Ready for M8 (Dec 17) |
| 181 | Pythagorean luck: teams winning more close series than their map share implies | Null: no regression next season (r -0.05), in-season term -0.0003 LL n.s. | Not adopted |
| 182 | Grand-final pedigree: experienced finalists vs first-timers | Null: 73 finals; experienced players -2.7 pts, experienced orgs -9.9 (n.s.) | Not adopted |
| 183 | Import coaches (foreign / Filipino head coaches abroad) | Null: domestic +0.9 / -0.4 pts, terms add nothing; intl samples tiny | Not adopted; coach family closed |
| 184 | Hero-pool depth in Bo5/Bo7 vs Bo3 | Null: deeper pools +0.7 pts in Bo3, 0.0 in Bo5/7; terms add nothing | Not adopted |
| 185 | Unusual lineups in all leagues | Not testable: player lists are season roster cards (0 of 615 team-seasons vary); per-series lineups only for MPL ID | Parked (no allowed source) |
| 186 | MSC/M-bound teams in domestic play | Leakage artefact: 85% vs 59% expected, but the slot is earned by those same results | Not adopted |
| 187 | Hero-pool overlap / ban war | Teams wanting the same heroes neither flatten nor sharpen favourites; ban-war terms null | Null |
| 188 | Giant-killer persistence | Beating expectation as underdog does not carry to the next tournament (r -0.04) | Null |
| 189 | Literature dive 2: luck and rating methods (temporal Massey) | Literature backs our Elo-family setup; Massey on map margins 63.1% alone, blend adds nothing | Null |
| 190 | Meta-review 3 (rounds 171-189) | 15 tests: 0 adopted, 2 weak candidates on the M8 watch list, 1 leakage; next 10 rounds shift to new targets (map length, stomp chance, exact scores) and M8 readiness | Review |
| 191-192 | Map-length and stomp-chance forecasts | Already tested in rounds 111 and 142 (map length unpredictable before the map) | Skipped (duplicate) |
| 193 | Exact-score sheet | Final-score chances by favourite band; Bo3 matches 2023-26 actuals within \~5 pts | Product |
| 194 | Data quality pass 2 | Core leagues \~100% complete since 2019; small gaps listed; one hero-name fix (matilda) | Audit |
| 195 | M8 day-1 readiness run | All M8 tools run clean and reproduce shipped files; runbook now covers scoring the watch items | Ready |
| 196 | Free-source scan 3 | No new usable source; MLBBHub still needs written permission (already requested) | Scan |
| 197 | How sure is a quoted chance? | Every band is honest within \~5 pts; engine disagreement does not flag shaky calls | Descriptive |
| 198 | Ranked snapshot check | mlbb.io data hadn't changed in 3 days (1 real snapshot); snapshot tool now skips duplicates; test after \~10 updates | Data fix |
| 199 | Live-model error anatomy 2 | No series-state blind spot survives correction; game-1 favourites slightly underpriced as before, not fixable | Null |
| 200 | Milestone review (rounds 1-199) | \~175 tests, 12 adopted; pre-match 65.2→65.5%, live series 71.0→71.7%, live map 61.7→62.8%; new gains need new data (M8, S19, MLBBHub) | Review |
| 201 | Do upsets cluster on the same match day? | No: same-day upsets are uncorrelated; earlier results that day add nothing | Null |
| 202 | Do upset-heavy weeks continue? | No: a league's recent upset rate does not predict the next series | Null |
| 203 | Summary doc refresh | Research summary doc brought up to round 202 | Doc |
| 204 | Reproducibility pack | One command rebuilds every scoreboard number in \~21 s; all match exactly | Audit |
| 205 | Literature dive 3: live win-probability models | Published LoL ideas already tested here; Polymarket MLBB odds exist but its terms bar automated collection | Literature |
| 206 | Learning-path draft for January | 8-week plan using this project's scripts; held until January | Draft |
| 207 | S19 pre-season standings tool | Ready for S19; S18 dry run rank correlation PH 0.95, MY 0.74, ID -0.03 | Tool |
| 208 | Meta-review 5 + pacing | No new data; remaining ideas are re-runs. Moving to one deep item per 6-hourly run until M8 data (Dec 17), unless Frenx prefers otherwise | Review |
| 209 | Luck ceilings with 90% intervals | Audit | PH 73.8 (68-79), ID 64.1 (61-67), MY 73.6, SG 67.3. ID model is at its ceiling; PH/MY/SG have 4-6 pts left, mostly at season starts. |
| 210 | Power table for the frozen S19/M8 tests | Method | One S19 + M8 gives only 7-35% power; scoring becomes cumulative across seasons (added before any data). Items needing 20+ seasons retired as untestable. |
| 211 | Literature: carrying player value across rosters | Literature | Basketball, soccer and LoL carry methods are already tested here or need data we lack. One new idea queued: coach changes may hurt strong teams more (R217). |
| 212 | M8 viewing pack | Tool | Odds for all 28 matchups among the top 8 M8 contenders (map, Bo3, Bo5, exact scores). Provisional until rosters land; in the runbook. |
| 213 | Where the missed points live | Descriptive | Returning teams whose strength changed over the off-season, misread in their first 5 (PH, SG) to 10 (MY) series. New teams are not the problem. |
| 214 | Tough opening schedule | Null | Teams with hard first 3 opponents are \~1-2 pts underrated afterwards (same sign in both periods), but the usable term is -0.0005 LL, not significant. |
| 215 | Which role changed over the off-season | Null | Changing the jungler, roamer or any other role does not predict a returning team's early results beyond the model. |
| 216 | League-specific season-start carry | Null | Already tuned per league in the default; a wider settings grid or a longer tuning window both did worse. |
| 217 | Coach change at strong vs weak teams | Null | No extra cost for strong teams (if anything they do slightly better, not significant). The coach family of tests is closed. |
| 218 | Average rating settings instead of picking | Null | Averaging beats picking for Elo alone in 2019-22, but not in 2023-26, and adds nothing inside the ensemble. |
| 219 | Off-season activity | Null | Teams that played nothing between seasons start \~2 pts below the model, but a usable term flips sign and hurts out of sample. |
| 220 | S19 standings with uncertainty ranges | Tool | Pre-season tool now gives 80% ranges for wins and rank. Calibrating on past seasons needs \~140 Elo of pre-season rating error; schedule luck alone covers only half. |
| 221-222 | MLBBHub API (new source, with permission) | Data | 931 games with per-map players and box scores (PH/ID/MY S17-18). Scores match Liquipedia on 347 of 348 series. No pick order. Data: MLBBHub (mpl.mlbbhub.com). |
| 223 | Literature: off-season change | Literature | Studies agree with ours: regression to the mean and roster carry are what is predictable. New watch item: production-weighted returning share, testable once S19/S20 box scores land. |
| 224 | Meta-review 6 | Review | 0 adopted in rounds 209-223; scoreboard unchanged. Next: objective stats in the live model, an M8 live poller using MLBBHub, literature on in-play models. |
| 225 | PH previous-map objectives (MLBBHub) | Weak | Fixed a data quirk (PH stats listed blue side first). Dominating the previous map (towers, gold) carries to the next map, same family as the stomp term; only 209 maps, so a watch item for S19/M8. |
| 226 | Hero strength from box scores (MLBBHub) | Null | A hero's damage share reflects its role, not its strength; it adds nothing to win-rate form. |
| 227 | M8 live poller (picks/m8\_live.py) | Tool: polls MLBBHub live feed at most once a minute; prints score, pre-series and live odds after each map (draft once locked). Replay of an S18 match equals the live model exactly. | r447 |
| 228 | Live poller replay over all S18 matches | Pipeline check on 208 matches / 557 maps: fixed two bugs before M8 (Malaysia maps all credited to one team; Bo7 finals listed as Bo5). Works end to end (in-sample, not a test). | r449 |
| 229 | Literature dive 6: in-play win probability | In-map models need minute-by-minute gold/objectives (no free allowed MLBB feed); between maps the signal is our stomp term. Nothing new to test. | r451 |
| 230 | Summary doc refresh | Summary doc now covers rounds 203-229; scoreboard unchanged. | r453 |
| 231 | Data freshness + M8 roster check | Nothing new: no S19 yet, M8 page has schedule only (no teams/matches), no newer snapshot. | r455 |
| 232 | Meta-review 7 | 0 adopted in R225-R231. New queue uses MLBBHub per-map lineups for PH/MY (lineup changes, subs, player ratings, player-hero comfort, data audit). | r457 |
| 233 | Lineup changes in PH/MY/ID (MLBBHub per-map players) | Null: a player outside the usual five changes nothing (series -1.2 pts, maps +1.8 pts, both within noise). Replicates the ID-only result from round 8. | r459 |
| 234 | Mid-series substitutions | Not testable: only 14 subs inside a series in S17-18 (lineup changes happen between series). Recheck on S19/M8. | r461 |
| 235 | Player ratings from actual lineups (PH/MY/ID) | Null: on 203 S18 series player ratings (68-69%) trail team ratings (71.9%); blending does not help. | r463 |
| 236 | Player-hero comfort (PH/MY/ID) | Null on 893 maps: a player's own record on a hero adds nothing beyond the hero; no first-time-hero penalty. | r465 |
| 237 | MLBBHub data audit | Clean: agrees with Liquipedia and id-mpl.com on winners 99.9%, sides 100%, durations 98%, drafts 99%, players 100%. | r467 |
| 238 | Literature dive 7: player rating systems | TrueSkill-style player ratings help when teammates change; pro MLBB fives are fixed within a season, which explains our nulls. Nothing new to test. | r469 |
| 239 | S19 scoring path via MLBBHub | Tool: converts MLBBHub data into our snapshot format so S19 can be scored early. Pipeline check on 352 old series: map winners 925/925. | r471 |
| 240 | Meta-review 8 | 0 adopted in R233-R239; player-level data confirms team-level view. Next: underdog draft risk, Swiss-stage sim check for M8, information-arrival guide. | r473 |
| 241 | Underdog draft risk | Underdogs do not draft riskier. A tiny hint that less-proven hero picks by underdogs beat the draft model slightly (watch list, not adopted). | r475 |
| 242 | Swiss-stage check of the M8 simulator | On M6 the Swiss qualification odds clearly beat a coin flip (log loss 0.52 vs 0.69), roughly calibrated; keep rating noise 150. Found duplicate team keys in M7 data to fix. | r477 |
| 243 | Information arrival within a series | Game results carry \~98% of what the model learns mid-series; drafts matter most in deciders (\~5 pts). Bo3 call: 67% before, 81% after game 1. M8 viewing guide written. | r479 |
| 244 | Literature dive 8: tournament formats | The M8 simulator already does the main thing the literature asks (rating uncertainty); seeded pairing can wait for published M8 seeds. No change. | r481 |
| 245 | Data check + international team-key audit | No new data. 6 name-containment duplicate candidates, none by shared players; known M7 duplicates missed, so an alias table is needed. Report only. | r483 |
| 246 | Meta-review 9 + new queue | 0 adopted in rounds 241-245 (one weak watch item). Queue 247-254: Myanmar S4 fresh check, intl alias table, concept-drift lit dive, data check, playoff live states, reliability refresh, doc refresh, meta-review 10. | r485 |
| 247 | Myanmar/Thailand Super League holdout | Draft signal replicates on 721 never-used maps (log loss -0.0059, CI just touches 0), same size as round 48; accuracy flat. Holds in 8 leagues; no change. | r487 |
| 248 | International team-name alias table + M7 Swiss rerun | 6 hand-checked merges, 2 false alarms kept apart. M7 Swiss now clean (16 teams). Swiss odds log loss 0.48-0.50 vs 0.69 coin; sd 150 kept (32 outcomes too few). | r489 |
| 249 | Literature dive 9: forecasting under concept drift | Published gains are small and already covered by our Kalman/decay/patch tests. One new idea queued (R255): per-team carry-vs-reset season start. | r491 |
| 250 | Data check + M8 roster check | Nothing new: no S19, no M8 teams or matches, no newer snapshot. Next round uses the core layer for Bo5/Bo7 live states (MLBBHub has only 40). | r493 |
| 251 | Live odds at Bo5/Bo7 score states | 694 states 2023-26: calibration slope 0.98, log loss 0.530 vs 0.582 score-only. Comeback odds honest (Bo5 0-2: 10.9% predicted, 11.2% actual). No change. | r495 |
| 252 | Per-league reliability on MLBBHub S18 | Before-draft odds within noise in PH/ID/MY (ECE 0.07-0.11 at n\~170). After-draft numbers are in-sample (hero stats include S18), so not trusted. No drift; no change. | r497 |
| 253 | Summary doc refresh | Summary doc gained "Update, rounds 230-252". | r499 |
| 254 | Meta-review 10 + new queue | 0 adopted in rounds 247-253 (1 replication, 1 data fix). Queue 255-262: carry-vs-reset season start, Myanmar/Thailand check of live terms, intl tests with alias table, data check, season-phase ensemble weights, inter-league hero pools, lit dive 10, meta-review 11. | r501 |
| 255 | Carry-vs-reset season start per team | Null: +0.0003 log loss on 1,865 test series; tuning prefers almost pure carry-over. Results can't separate same vs new team faster than the ensemble already does. | r503 |
| 256 | Myanmar/Thailand check of stomp term + Bo3 exact scores | Stomp term same direction but not significant out of region. Bo3 exact-score urn beats independent maps (1.197 vs 1.211). No change. | r505 |
| 257 | International candidates re-run with the alias table | Slower league-offset updates still -0.0076 log loss (not significant); in-event K still null. The alias fix touches only 7 series sides and changes nothing material. | r507 |
| 258 | Data + M8 check | Nothing new. Season-phase counts ready for next round (\~1,150 series per early/mid/late phase). | r509 |
| 259 | Season-phase ensemble weights | Null: weights tuned per early/mid/late phase +0.0005 log loss, shared weights -0.0005 (not significant). Equal-weight ensemble stays. | r511 |
| 260 | League meta gap at internationals | Null and too small (64 series): favourites don't fade when the two leagues' hero metas differ; the fitted term flips sign and is worse out of sample. | r513 |
| 261 | Literature dive 10: consistent map/series/tournament odds | Our methods already match tennis and tournament-forecasting practice. One gap queued: score the M8 simulator's full placement odds, not just title and Swiss odds. | r515 |
| 262 | Meta-review 11 + new queue | 0 adopted in rounds 255-261. Queue 263-270: full-placement scoring of the M8 simulator, data checks, accuracy drift by year, new-entrant literature, showcase website refresh, M8 pack refresh, meta-review 12. | r517 |
| 263 | Full-placement scoring of the tournament simulator | Simulator beats a flat guess by 17% on every placement (TRPS 0.149 vs 0.180, M4-M7 + MSC 2023-26); noise sd 150 tied best, so the M8 default stays. | r519 |
| 264 | Data check + accuracy by year | No new data. Rolling accuracy by year: 2019 60.6% ... 2026 69.2% (best since 2020); no sign MLBB is getting harder to predict. | r521 |
| 265 | Is MLBB getting harder to predict? | No: across 58 league-seasons, accuracy changes +0.4 pts per year (SE 0.3) after season balance; swings come from how lopsided a season is. | r523 |
| 266 | Literature dive 11: priors for new teams | Football/NHL practice (promoted-team haircuts, squad value) matches what we tested; the missing input, player market value, doesn't exist for MLBB. Nothing queued. | r525 |
| 267 | Showcase website refresh | Hero KPIs on scoreboard; research status, adopted list, MLBBHub credit | r527 |
| 268 | Bo5/Bo7 exact scores on MSL | 35 Bo5: urn -0.038 LL n.s., more 3-0s; split with MPL; watch on M8 | r529 |
| 270 | Meta-review 12 | 0 adopted R263-268; queue R271-278 (intransitivity, hero ratings, Murphy, forfeits, M8 SPRT, Dota replication) | r531 |
| 271 | Intransitivity / style cycles | Fewer cycles than simulated (321 vs 442); blade-chest term shrinks to 0. Null | r533 |
| 272 | Hero Bradley-Terry ratings | Finds draft signal but worse than form+counter (+0.0014). Worse | r535 |
| 273 | Murphy decomposition | Calibration \~perfect (0.001); all skill is resolution (0.033). Gains need new separating info | r537 |
| 274 | Forfeits/walkovers/remakes audit | Walkovers never enter models; 3 score contradictions + one 2-min map flagged, no fix | r539 |
| 275 | M8 monitoring plan | Accuracy bands by checkpoint (final 80% 63-76%); E>=20 rule; versions need \~630 series | r541 |
| 276 | Dota 2 replication | OpenDota robots bars Anthropic agents, not used; literature agrees with MLBB findings | r543 |
| 277 | Pick order in old Liquipedia drafts | Likely real draft order in 1,810 pre-2023 maps; first/last pick adds nothing (+0.0009) | r545 |
| 278 | Data check + lit dive 12 (matchups, draft order) | No new data; mElo needs cycles (none); first-pick evidence weak | r547 |
| 279 | Meta-review 13 | 0 adopted R271-278; pick order found in old data, no gain; queue R280-285 | r549 |
| 280 | Pick order in lower-tier data | 19 more tournaments (1,555 maps) in draft order; \~3,365 maps total; descriptive | r551 |
| 281 | Phase-2 bans vs open roles | 75% hit opponent's open roles vs 42% placebo; draft order confirmed; descriptive | r553 |
| 282 | Win chance along pick sequence | Blue first pick 37% of draft edge, red last pick 28%; descriptive | r555 |
| 283 | S19/M8 readiness + data check | No new data; all M8/S19 tools run | r557 |
| 284 | Summary doc refresh | Update, rounds 253-283 added | r559 |
| 285 | Meta-review 14 | 0 adopted R280-284; queue R286-292 built on real pick order | r561 |
| 286 | Draft discipline | Null: meta-priority picking is a team style (r .45) but doesn't win | r563 |
| 287 | Flex-pick timing | Null: flex heroes not picked earlier, early flex doesn't win | r565 |
| 288 | Last-pick counter value | Red's last pick \~2.5x per counter pair; no prediction gain | r567 |
| 289 | Pick denial | Null after strength control; raw signal was team strength | r569 |
| 290 | Data check + era split | Nothing new; pick-sequence pattern holds in 2022 (B1 31%) | r571 |
| 291 | Showcase website refresh | Research status now round 290, \~256 tests, 12 adopted | r573 |
| 292 | Meta-review 15 | 0 adopted R286-291; queue R293-299 | r575 |
| 293 | Strength-control audit | R286/R287 nulls hold with strength proxy | r577 |
| 294 | Pick-sequence weights with team strength; istlesports check | Not confirmed on 343 MPL maps (too few); istlesports = Liquipedia + id-mpl.com copy, not used | r579 |
| 295 | S19 season-start pre-registration | 3 season-start options frozen for S19's first 5 series per team | r581 |
| 296 | Literature dive 13: draft AI | Published draft-only accuracy (55-57%) matches ours; nothing new to test | r583 |
| 297 | M8 viewing pack: how to read a draft | Plain-language draft-reading section added for M8 | r585 |
| 298 | Data check + ranked snapshot count | Nothing new; the ranked hero source updated only once in 3 days | r587 |
| 299 | Meta-review 16 | 0 adopted in rounds 293-298; next ideas queued (milestone review next) | r589 |
| 300 | Milestone review | Scoreboard reproduced exactly (pre-match 65.5%, live series 71.7%, live map 62.8%); ~260 tests, 12 adopted; the draft is the only consistent new skill | r591 |
| 301 | Summary doc update | Research summary brought up to round 300 | r593 |
| 302 | M8 Swiss seeding check | Draw not published yet (M7's came ~12 Dec); re-check 12-16 Dec | r595 |
| 303 | Brainstorm of 10 new hypotheses | Written up in v2/notes/BRAINSTORM_R303.md; picked predator-prey meta dynamics and meta diversity | r597 |
| 304 | Hero meta as predator-prey (rising heroes and their counters) | Null: counter-pressure from rising heroes is 81% the same signal as hero form; log loss +0.00001 | r599 |
| 305 | Meta diversity x favourite edge | Null/worse: favourites equally reliable in narrow and wide metas (slopes 0.93/0.85/0.90); interaction +0.0074 log loss | r601 |
| 306 | Data check | Nothing new (MLBBHub seasons 17-18, M8 schedule only, no newer snapshot) | r603 |
| 307 | Meta-review 17 | 2 tests, 0 adopted; ~264 tests, 12 adopted overall; next ideas queued | r605 |
| 308 | Meta speed x stomp term | Null: the stomp effect is the same in fast and slow metas; interaction +0.00014 log loss | r607 |
| 309 | Rating velocity (a Kalman model with a trend) | Null: no usable within-season improvement trend; tuned +0.00024 log loss, bigger slopes worse | r609 |
| 310 | Young rosters learning in-season | Rookie-heavy teams start ~3 pts below forecast, but that is the experience signal already frozen for S19; adds -0.0003 beyond it, no learning curve | r611 |
| 311 | Summary doc refresh | Summary updated for rounds 301-310 | r613 |
| 312 | Data check + reproducibility | Nothing new; scoreboard rebuilt with 0 mismatches | r615 |
| 313 | Literature dive 14: evolutionary game theory of metas | Card-game metas cycle; MLBB shows no cycling beyond hero form; queued a test of whether popular heroes' edge shrinks | r617 |
| 314 | Public log + website refresh | Rows 308-313 published here; website status now 313 rounds, ~267 tests, 12 adopted | r619 |
| 315 | Meta-review 18 | 3 tests since round 308, 0 adopted; next ideas queued | r621 |
| 316 | Frequency-dependent hero form | Null: popular heroes' edge shrinks only trivially; ~0 log loss | r623 |
| 317 | Strength-adjusted hero stats | Weak: crediting heroes by result minus expected -0.0003 log loss, same sign every year, not significant | r625 |
| 318 | Strength-adjusted hero stats, all data layers | Not a candidate: -0.0006 log loss 2023-26 but worse in 2021-22 | r627 |
| 319 | League-specific draft weights | Null: drafts matter about equally in every MPL league | r629 |
| 320 | Data check + adjusted hero stats on the MSL holdout | No new data; holdout -0.0025 log loss (borderline); added to the M8/S19 watch list | r631 |
| 321 | Literature dive 15: adjusted plus-minus | Adjusting hero stats matters in ranked play, little among pros | r633 |
| 322 | Biggest live-model misses 2025-26 | 80%+ map calls lost 8.5% of the time (16.6% expected); misses cluster in game 2 after a game-1 win and when the draft disagrees | r635 |
| 323 | Meta-review 19 | 5 tests, 0 adopted (~272 tests, 12 adopted overall); next ideas queued | r637 |
| 324 | Ramadan schedule effect (fasting-month matches in MPL ID/MY) | Null | Not adopted (r639) |
| 325 | RAPM-style regularised hero ratings | Worse (+0.0015 log loss) | Not adopted (r641) |
| 326 | Watch-list scorer | Built tools/watch_score.py to score the watch-list ideas on data after the cutoff, no refitting | Ready for M8/S19 (r643) |
| 327 | MPL Malaysia upset audit | The upsets are genuine; Selangor Red Giants are calibrated (31 wins vs 29.9 expected) | Descriptive (r645) |
| 328 | Data check + site status | Nothing new | No change (r647) |
| 329 | Literature dive 16: the forecast combination puzzle | Explains why stacking kept failing: an equal-weight pool is the textbook answer | Notes only (r649) |
| 330 | Summary doc refresh | Summary updated for rounds 311-329 | Summary doc (r651) |
| 331 | Meta-review 20 | Next ideas queued, starting with an ambiguity screen | Review (r653) |
| 332 | Ensemble diversity screen (Krogh-Vedelsby ambiguity) | No saved rating model adds anything to Elo + EB-Kalman; new rule for future members: ambiguity at least 2x and signal at least 0.05 | Not adopted |
| 333 | Data check | Nothing new | No change |
| 334 | Literature dive 17: esports/MOBA prediction | Our results match the published ones; ranked hero win rates queued | Notes only |
| 335 | Brainstorm: signals that aren't past results | Chose the "PH imports" level shift to test | Notes only |
| 336 | Filipino imports in the MY/SG/ID season-start prior | Full version overfits (+0.0074 log loss); simple version not significant | Not adopted |
| 337 | Data check + site status | Nothing new | No change |
| 338 | Summary doc + player-age feasibility | Birth dates exist only in raw player pages | Parked |
| 339 | Meta-review 21 | Next ideas queued | Review |
| 340 | Blue/red side edge by patch | Blue wins 51.7%; per-patch differences are coin-flip noise (p .46) | Not adopted |
| 341 | Where the gap to the hindsight ceiling comes from | Lopsided early-season series are 53% of the gap; early-season odds are calibrated | Descriptive |
| 342 | Literature dive 18: crowds and experts | Pre-season power rankings are the free expert signal to test | Notes only |
| 343 | Expert pre-season rankings, MPL PH | Leftover signal beyond our prior .28, not significant (24 team-seasons) | Research only |
| 344 | Expert rankings, adding MPL ID and MY | Experts rank new seasons better than our prior (.47 vs .38); leftover .22 (CI -.03 to .46) | Research only |
| 345 | Data check + brainstorm 2 | Public proxies for expert knowledge were all tested earlier | Notes only |
| 346 | What expert rankings know | Public proxies explain part of the experts' ranks but not results; leftover expert signal .20 (CI .007 to .345), likely private info such as scrims | Descriptive |
| 347 | Housekeeping | Public log rows and website status updated | No change |
| 348 | Meta-review 22 | Next ideas queued | Review |
| 349 | How much is pre-season information worth? (oracle blend) | Knowing true strength at half weight would give 68.5% (+3 pts); expert-level information is worth only ~0.003 log loss, +0.4 pt | Descriptive |
| 350 | Prospective pre-season ranking log | Protocol and pre-registered rule (12+ league-seasons, rank correlation .25+, CI excluding 0) | Notes only |
| 351 | Watch-list readiness | 7 frozen tests and 10 watch items, with pass rules in the M8 runbook | Notes only |
| 352 | Summary doc update | Rounds 338-351 | Summary doc |
| 353 | Brainstorm 3 | 5 reframed questions; 4 already answered by earlier rounds | Notes only |
| 354 | Live model's gap to an oracle | 0.0105 log loss, 71% of it early in the season; the draft gain is the same with the oracle (independent signals) | Descriptive |
| 355 | Meta-review 23 | One lever left: early-season team strength | Review |
| 356 | Literature dive 19: cold-start priors (TrueSkill, Matchbox, SP+) | One new idea: scale start-of-season uncertainty by roster turnover | Notes only |
| 357 | Off-season draft quality as a prior | Duplicate of rounds 15/32/219: drafting edge is not a stable team trait | Null |
| 358 | Weighting fast early wins more (first 6-12 maps) | First 5 series -0.0015 log loss (CI excludes 0) but mostly 2019-22; not significant overall | Watch item |
| 359 | Start-of-season variance by roster turnover and league parity | +0.0003 log loss, not significant | Null |
| 360 | Data check | Nothing new | No change |
| 361 | Housekeeping | Public log rows and website status updated | No change |
| 362 | Brainstorm 4: early-season strength | 8 ideas, 4 already tested; picked rounds 364 and 365 | Notes only |
| 363 | Meta-review 24 | Next ideas queued | Review |
| 364 | Stacking two early-season hints (two-season player blend + weighting fast early wins) | First 5 series -0.0025 log loss (CI excludes 0); overall -0.0009, not significant, weak in 2023-26 | Watch item |
| 365 | Bought vs retained roster core in the season-start prior | Same value per player (0.69 vs 0.71); splitting them +0.0018 log loss | Null |
| 366 | Data check | Nothing new | No change |
| 367 | Summary doc update | Rounds 352-366 | Summary doc |
| 368 | Literature dive 20: in-season learning rates | Score-driven models = Elo, uncertainty scaling = Kalman; all already covered | Notes only |
| 369 | Meta-review 25 | Reframed the next questions: simplicity, robustness, data needs | Review |
| 370 | Simplicity ladder: how much each layer adds | Coin 50% -> pre-season prior only 58.8% -> in-season win % 64.9% -> plain Elo 64.6% -> Elo + player carry 65.3% -> EB-Kalman 65.6% -> ensemble 65.5%; EB-Kalman alone is within 0.002 log loss | Descriptive |
| 371 | Robustness to data errors | 1% wrong map results costs 0.0015 log loss; measured ~0.1% error rate = ~0.0002; roster noise absorbed by the ensemble | Descriptive |
| 372 | Learning curve: would more data help? | No: half the prior data costs 0.0005 log loss; the last 2-3 years work as well as all history | Descriptive |
| 373 | Data check | Nothing new | No change |
| 374 | Literature dive 21: series formats in other esports | CS/Dota map-1 momentum is strength information, already used | Notes only |
| 375 | Brainstorm 5: new information sources | No free, rule-respecting source with value left; focus on prospective tests (M8, S19) | Notes only |
| 376 | Housekeeping | Public log rows and website status updated | No change |
| 377 | Meta-review 26 | Next ideas queued (M8 pipeline, S19 scorer, data check) | Review |
| 378 | M8 pipeline re-check | All tools dry-run clean | No change |
| 379 | S19 scorer for the early-season watch item (tools/watch_first5.py) | Pseudo run on 2026 data +0.0006 log loss (fading); the real run waits for S19 | Tool built |
| 380 | Data check | Nothing new | No change |
| 381 | Internal planning | Not published | No change |
| 382 | Summary doc update | Rounds 367-381 | Summary doc |
| 383 | Meta-review 27 | Next ideas queued | Review |
| 384 | Do early-season surprises repeat? (residual autocorrelation within a tournament) | Yes, a little: early lag-1 correlation +0.064 (p .001). A small feedback term (tuned on 2019-21) gives 2022-26 -0.0008 log loss (CI just excludes 0), -0.0021 in early series | **Candidate, pre-registered for S19** |
| 385 | Watch scorer gains the round-384 item + reproducibility re-run | Scoreboard reproduces exactly | Tool updated |
| 386 | Stress test of round 384 | Holds with an EB-Kalman base, with last-series-only and early-only versions; MPL ID and MY carry it, SG goes the other way; replaces the round-364 watch item | Watch item (round 364 superseded) |
| 387 | Brainstorm 6: why early surprises repeat | 9 hypotheses, duplicates checked | Notes only |
| 388 | Map margin, slow updating, carry across tournaments | Map-share residual adds nothing; carrying into the next tournament hurts (+0.0003); a cumulative K bump is not significant | Null |
| 389 | Off-season turnover x feedback; persistence by league | No turnover interaction; gain largest for stable rosters; SG early autocorrelation -0.09 | Null / descriptive |
| 390 | Data check | Nothing new (M8 not started, no S19 yet) | No change |
| 391 | Meta-review 28 | Next ideas queued | Review |
| 392 | Does the round-384 effect differ by league? (is MPL SG mean-reverting?) | SG's sign flips by year and there is no pre-2022 SG data to tune on; ID prefers a stronger term (c .2); the pooled c .1 is kept | Null |
| 393 | Round-384 effect at internationals (MSC / M-series) | Tuning picks c = 0; the frozen c .1 is slightly worse on 2022-26 (9 events) | Null |
| 394 | Round-384 effect inside the live map model | All maps, c .1: -0.0005 log loss (CI touches 0) | Not significant |
| 395 | Summary doc update | Rounds 382-394 | Summary doc |
| 396 | Website research status | 396 rounds, ~296 tests, 12 adopted | No change |
| 397 | Literature dive 22: rating lag vs genuine form | Short-lived residual autocorrelation calls for an AR(1) innovation term (what round 384 is), not more process noise | Notes only |
| 398 | Data check | Nothing new (M8 not started) | No change |
| 399 | Meta-review 29 | Next ideas queued | Review |
| 400 | Whiteness diagnostic for round 384 | 2019-21 residuals are white at c .1-.2; 2022-26 would need c ~.3 (the effect grew); the frozen c .1 is kept | Diagnostic |
| 401 | M8 tools readiness | All dry runs pass | No change |
| 402 | Brainstorm 7: angles beyond team strength | 10 ideas, 7 already tested | Notes only |
| 403 | Asymmetric / size-dependent version of round 384 | The win/loss asymmetry doesn't replicate; a squared-magnitude version -0.0014 vs round 384, not significant | Null |
| 404 | Day of the week | 96% of series are Friday-Sunday; a weekend term acts like global shrinkage, not significant | Null |
| 405 | Data check | Nothing new | No change |
| 406 | Public log update | Rows 392-405 published here | No change |
| 407 | Meta-review 30 | Next ideas queued | Review |
| 408 | Uncertainty-weighted surprise feedback (round 384 weighted by rating uncertainty) | Weighting by a team's own uncertainty is worse (+0.0014 vs round 384, CI excludes 0); opponent certainty adds 0; plain round 384 kept | Null |
| 409 | How fast can future seasons confirm round 384? | Power .33 after one year (S19+S20), .57 after four; false-alarm rate ~.05; score cumulatively | Diagnostic |
| 410 | Literature dive 23: early-event form in esports and sports | Form adds little beyond ratings; season starts are the lever; nothing new to test | Notes only |
| 411 | Season-start stack: transfer priors + two-season memory + round 384, all frozen | 2022-26 early series -0.0077 log loss (CI -0.0118 to -0.0039), all series -0.0027 (CI excludes 0), accuracy 65.7% -> 66.1%; the parts add up and are uncorrelated | **Candidate, pre-registered for S19** (power ~.64 in one season) |
| 412 | Stack added to the S19 scorer (tools/watch_first5.py) | Ready; waiting for S19 data | Tool updated |
| 413 | M8 day 1 | Scheduled 17 Dec | Pending |
| 414 | Summary doc update | Rounds 395-413 | Summary doc |
| 415 | Meta-review 31 | Next ideas queued: stack anatomy, per-league, live priors, a fourth part, expert oracle | Review |
| 417 | Anatomy of the season-start stack | The parts split the work: transfer priors fix high-turnover teams, round 384 helps stable rosters, two-season memory helps the first matches; MY/SG gain most, PH least; no subgroup is harmed | Diagnostic |
| 418 | Stability of the stack | Early-season gain is negative (better) in 5 of 5 years 2022-26; leave-one-league-out and leave-one-year-out all have CIs excluding 0; ~0 in 2019-21 | Diagnostic |
| 419 | Experienced-core index as a fourth part | No early-series gain (a whole-season signal only); the stack stays at 3 parts | Null |
| 420 | Stack as the live model's prior | Early-season maps -0.0041 log loss, all maps -0.0013 (CI excludes 0); after game 1 in early series 82.9% -> 83.1%; pre-registered as a live corollary | Candidate (corollary) |
| 421 | How much of the early-season gap the stack closes | 27.5% of the gap to hindsight; about 0.87x the value of expert pre-season information | Diagnostic |
| 422 | Literature dive 25: winner's curse | After correcting for selecting the best of many ideas, the expected gain is ~30-70% of the raw one; one season gives power .1-.33, so a verdict likely needs 2-3 years | Notes only |
| 423 | Website research status | 423 rounds, ~304 tests, 12 adopted | No change |
| 424 | Meta-review 32 | Follow-ups for the season-start stack queued | Review |
| 425 | Season-start stack at international events | Not applicable: teams arrive with a median of 17 domestic series already played | Null |
| 426 | Weights for the three stack parts | Equal weights stay; a 2019-21 fit (1, 0, 1.5) is slightly worse out of sample | Null |
| 427 | Case study of the stack | Internal learning note (published later) | No change |
| 428 | Literature dive 26: player-value priors | One untested idea queued: production-weighted returning share | Notes only |
| 429 | Summary doc update | Rounds 414-428 | Summary doc |
| 431 | Meta-review 33 | The stack is fully characterised; next ideas queued | Review |
| 432 | Production-weighted returning share (MPL ID box scores) | Adds nothing on top of the stack (193 early series) | Null |
| 433 | Brainstorm 8 | Chose calibration, decision value and standings tests | Notes only |
| 434 | Calibration of the stack on early series | Slope 1.03 (CI .87-1.19) vs ensemble 1.02, same calibration error; no shrinking needed | Diagnostic |
| 435 | What the stack changes in practice | Flips the favourite on 4.7% of early series and is right 55.8% of those times; the gain sits in regular-season Bo3 (CI excludes 0); playoffs and Bo5 are too few to tell | Diagnostic |
| 436 | Stack in season standings forecasts | 25 seasons: rank correlation +0.008, playoff-qualification Brier -0.002, both CIs include 0 | Null |
| 437 | Public log update | Rows 424-436 published here | No change |
| 438 | Summary doc update | Rounds 429-437 | Summary doc |
| 439 | S19 transfer-prior dry run | The pipeline runs end to end (priors for PH 8/8, ID 9/9, MY 7/8 teams); transfer data ends 4 Dec, re-run in January | Readiness |
| 440 | Literature dive 27: dynamic paired comparisons with covariates | All covered except a pre-season rating that keeps some weight all season (as in KenPom) | Notes only |
| 441 | Persistent pre-season anchor | Keep 10% weight on the roster-based pre-season prior once both teams have 10+ series (tuned on 2019-21): 2022-26 late series -0.0068 log loss, all series -0.0019 (CI excludes 0); beats plain shrinkage | Candidate |
| 442 | Robustness of the anchor | Every league/year left out keeps the CI below 0; same on the plain ensemble; not just a slope fix; a prior without transfers works equally | **Candidate, pre-registered for S19** |
| 443 | Automatic S19 scorer for the anchor | Added to tools/watch_first5.py | Tool updated |
| 444 | Brainstorm 9 | Chose learning-rate, weight-curve and live tests | Notes only |
| 445 | Meta-review 34 | The stack covers early season, the anchor late season; next ideas queued | Review |
| 446 | Is the anchor just a too-high late-season learning rate? | No: a lower late K gains nothing, the anchor adds -0.0068 on top, and late residual autocorrelation is ~0 | Diagnostic |
| 447 | One prior-weight curve across the season | A per-bucket fit zigzags (noise); a smooth fit is a constant 10%; anchor unchanged | Null |
| 448 | Anchor in the live map model | Late-series maps -0.0021, all maps -0.0007 (CI excludes 0); pre-registered as a live corollary | Candidate (corollary) |
| 449 | Stack + anchor together, season view | Against the current ensemble 2022-26: -0.0045 log loss (CI excludes 0), 65.7% -> 66.1%; gains at series 0-4 and 10-14 of a season | Diagnostic |
| 450 | Public log update | Rows 437-449 published here | No change |
| 451 | Summary doc update | Rounds 438-450 | Summary doc |
| 452 | Website research status | 452 rounds, ~316 tests, 12 adopted | No change |
| 453 | Brainstorm 10 | Chose the "5-9 series hole", prior quality and playoff-odds tests | Notes only |
| 454 | Meta-review 35 | Next ideas queued | Review |
| 455 | Is the "5-9 series hole" in the anchor's gain just noise? | It's real: the bootstrap picks zero weight at series 5-9 in 82% of resamples | Diagnostic |
| 456 | Which pre-season prior makes the best anchor? | All five candidate priors help late in the season; the roster-based prior is best or tied | Diagnostic |
| 457 | Anchor and late-season playoff odds | No change in playoff odds | Null |
| 458 | Why the gain at series 10-14? | Present in every subset (rematches, rating gaps, patches, playoff races); no schedule explanation | Diagnostic |
| 459 | Literature dive 28: rating drift | Already covered; queued an anchor split by roster continuity | Notes only |
| 461 | Scorer smoke test | All scorers run; no data after 7 Dec yet | Tool check |
| 462 | Case study of the anchor | Internal learning note (published later) | No change |
| 463 | Brainstorm 11 | Chose an MDL replication, an exploratory 0.25-weight anchor and the M8 scoring list | Notes only |
| 464 | Meta-review 36 | Next ideas queued | Review |
| 465 | "Nothing at stake": teams already eliminated or clinched | -2.0 pts vs the model (CI -8.8 to +4.7, 182 series); a cross-validated term is worse | Null |
| 466 | Anchor by roster continuity | No continuity split; test years prefer a bigger weight than the frozen 0.1 (not changed) | Null |
| 467 | Anchor in MDL Indonesia/Philippines (out of domain) | Late series +0.0029 log loss, worse (193 series); MDL priors are weak | Null (no replication) |
| 468 | Exploratory anchor at weight 0.25 | Reported beside the frozen version, never used as a pass rule | Tool updated |
| 469 | M8 scoring list | What M8 can and cannot test, with the commands | Notes only |
| 476 | Fixes after an independent audit | Removed future roster years from international home leagues (47 series, 5 events); replaced invented map orders with order-independent rating updates (452 series); the prospective test now needs 5+ tournaments, clustered tests and Holm correction, at fixed checkpoints only; added a timestamped prediction ledger. Pre-match Elo 65.12% / log loss 0.6258, ensemble 65.49% / 0.6209; live numbers unchanged. Accuracy and log loss are now reported separately (in PH, Elo picks more winners while the ensemble gives better probabilities). 2019-26 is treated as development data | **Fix** |
| 477 | Exact score vs series chance in the live tool | The live tool now uses one distribution (urn shape rescaled to the series chance); exact-score log loss same as before | **Fix** |
| 478 | Best-of format audit, data cutoff, draft order, clean checkout | 869 series now use the format their score proves; pre-match ensemble 65.52% / log loss 0.6207 (Elo 65.12% / 0.6257); live series 71.92%, map 62.37% on 4,797 states; draft order is unverified but not used; a clean unzip reproduces every number | **Fix** |
| 479 | Consolidate the rating engines | New v2/mlbbpred/ package; live tools import one canonical copy of the code; frozen experiment scripts run only through an md5-checked runner; 9 regression tests; scoreboard reproduces exactly | **Fix** |
| 480 | Lineup table + check of the published repo | A fresh clone of the public repo reproduces the scoreboard; M8 viewing-pack exact scores now add up to the printed Bo3/Bo5 odds (test added, 10 pass). Built a per-map lineup table from two independent sources: 740/740 agree where both cover a map, 602 dated lineup changes, unknowns flagged; draft order unknown in both. Raw lineup data is not published (source terms) | No model change |
| 481 | New priorities pre-registered; player availability; shrunk player Elo | No source publishes announced starters; the last lineup seen on an earlier day matches game 1 in 56-93% of cases. A shrunk player Elo on top of the ensemble (same 610 series, 2024-26) is not better: log loss +0.0014 (CI -0.0003 to +0.0030), accuracy 67.9% vs 67.4%; replicates rounds 154 and 235. Development data only | Null |
| 482 | Fixes after a second independent audit (v2/notes/AUDIT2_FIXES.md) | All 10 findings confirmed and fixed: Bo1 series now use the map chance (was Bo3 maths); M8 live Bo1 lookup (was 50% for all 342 pairs); checkpoint names and windows validated (no false PASS); the M8 scorer verifies the prediction ledger (hash + event); one impossible map order quarantined (MPL SG S11); live input validation; configurable data paths; a missing ledger now fails verification. 20 regression tests and a CI workflow that re-runs them and the scoreboard on every push. Pre-match ensemble 65.55% / log loss 0.6205 (Elo 65.15% / 0.6254); live series 71.95%, map 62.38% | **Fix** |
| 483 | End-to-end M8 dry run | Predict, freeze (temporary ledger), verify, score and 60 live replays all run clean; bad formats and probabilities are now refused by the M8 simulator and live tool. 3 new tests (23 pass) | No model change |
| 484 | Lineup familiarity (who actually played together) | On top of the ensemble, same 610 series as round 481: log loss +0.0011 (CI -0.0013 to +0.0035). Roles not testable (one league-season); hero experience, synergy and continuity were already null. Player-level work paused until announced starters or per-map roles exist. Also fixed a crash from round 482 and added an end-to-end test (24 pass) | Null |
| 485 | Do teams have a stable playstyle? | Six style features (game length, fast wins, loss-vs-win length, side split, hero-pool breadth, meta conformity) from earlier maps only. Across separate 6-month windows a team's profile barely resembles its own earlier one (r .11 vs -.02 for other teams; cluster agreement 0), so style clusters and labels are not used | Descriptive |
| 486 | Do playstyle differences predict results? | Six team-style differences on top of the ensemble, fitted on earlier years, 1,464 domestic series 2023-26: log loss +0.0027 (CI -0.0017 to +0.0073), accuracy 64.9% vs 66.1%. Playstyle line of research closed: styles are unstable and add nothing beyond strength | Null |
| 487 | Learning hero relationships from drafts alone (masked-hero model, step A) | Hide one of the 10 picked heroes and predict it from the other 9, using no match results; quarterly refits 2023-26 on 41,056 maps. Masked log loss: pick frequency 4.355, co-occurrence 3.764, embedding model 3.359 (CI vs co-occurrence -0.439 to -0.367; PH the same). Passed its first gate; step B tests whether it helps predict winners | Step A passed |
| 488 | Masked-hero model, step B: does "draft fit" predict winners? | The round-487 model's draft-fit score (how conventional each side's heroes are) added to the live map model, rolling 2023-26, 4,785 maps: log loss +0.0001 (CI -0.0002 to +0.0004), accuracy unchanged at 62.8%; alone it picks the map winner 49.6% of the time. All three priorities pre-registered in round 481 are now closed | Null |
| 489 | M8 freeze rehearsal | A full rehearsal of the pre-tournament freeze found that only 6 of 20 wildcard matches would get a forecast (two teams missing from the snapshot, two named differently). The M8 model now takes the official participant names (exact, then prefix matching): 20/20 covered, freeze and verify clean. New regression test (29 pass). Team names: MLBBHub (mpl.mlbbhub.com) | Fix |
| 490 | M8 scorer reads MLBBHub results | Checking the scorer against the real M8 freeze found it could only read Liquipedia results, matched team names exactly (a renamed team would have dropped out of the prospective count) and had no PH split. Added an MLBBHub results path, normalised and prefix name matching and a PH-team summary; M7 output unchanged; end-to-end test with a temporary ledger (30 tests). Data: MLBBHub (mpl.mlbbhub.com) | Fix |
| 491 | Fixed a data bug in the MLBBHub flatten tool: in 148 MPL PH games (S17 75, S18 73) where team A played red, the kill totals stayed blue side first, so kills were credited to the wrong team; two games had all totals reversed. Totals are now placed by matching each team's own player rows | Kills now match the player sums in 931/931 games and gold in 341/341 PH games; regression test added (31 tests pass). No model read the kill columns; one watch-only objectives test moved (-0.0104 to -0.0150 log loss) because one game changed | Nothing promoted: the objectives result rests on one game and two seasons of reused data, so it stays watch-only. Scoreboard, models, M8 forecasts and ledger unchanged |

Side record: Frenx's M8 title pick, Team Falcons PH (model 11%, favourite Team Spirit 22%), is logged and will be scored after the final on 23 Jan 2027.

## What we learned and what's next

Teams win mainly because they are stronger over the whole season, and that strength is already in the ratings. Form, fatigue, breaks, coaches, travel, crowds, meta shifts and box scores add nothing on top.

- **What works:** the locked draft (hero form in the current patch and team-wide counters), now with extra-event data and shrinkage. It is a live signal only, because drafting well is not a stable team skill.
- **Where misses come from:** each team's first few series of a season, and international group stages where favourites are overconfident.
- **Best practical edge:** pick selectively. Model calls at 70%+ domestically, or 65%+ at internationals, hit about 77%; waiting for the game-1 draft lifts that to about 80%.
- **Next:** rerun the M8 odds once Liquipedia fills the M8 rosters (worth about 5 points at internationals). Re-check the in-event Elo speed, rating noise and opener ideas on real M8 results (17 Dec 2026 to 23 Jan 2027). Score Frenx's picks against the model daily during M8.

Code and full numbers for every round: [v2/research/2026-12-05_why_teams_win/README.md](v2/research/2026-12-05_why_teams_win/README.md) (one numbered entry per round, with the script that ran it) and the running journal [v2/notes/RESEARCH_JOURNAL.md](v2/notes/RESEARCH_JOURNAL.md).
