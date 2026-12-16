# Why do teams win, and where is the missing accuracy? (2026-12-05)

Long-running research programme (thread "Research why teams win to beat 70%"). Question: is ~70% really the limit,
what kind of randomness is in MLBB results, why did more leagues lower PH accuracy, and what information could push
toward ~75% without luck or leakage. Running journal: `../../notes/RESEARCH_JOURNAL.md`.

**Status: exploratory research.** Data: Liquipedia multi-league layer (r10–r13). Nothing changes the default model,
bundles, raw or curated data. Walk-forward by day; settings chosen on 2021–22 only, scored on 2023–26 (retrospective,
these years were looked at in r15). Tests: `python -I why_tests.py` (3 pass).

## Scripts and outputs (run from this folder, any order; deterministic)
| Script | Output | Question |
|---|---|---|
| randomness.py | out_randomness.json | skill share per league/year, within-season drift, within-series correlation |
| hindsight.py | out_hindsight.json | accuracy with perfect season strength (leave-one-series-out); does the correlation survive? |
| hindsight_local.py | out_hindsight_local.json | does short-term form beat season strength, even in hindsight? |
| hindsight_by_season.py | out_hindsight_by_season.json | ceiling per PH season |
| gap_by_phase.py | out_gap_by_phase.json | where in a season the reducible error sits |
| why_pooled_hurt.py, carry_fix.py, carry_fix_paired.py | out_why_pooled_hurt.json, out_carry_fix*.json | why pooled data hurt PH, and a fix |
| portability.py, player_signal.py, case_studies.py | out_portability.json, out_player_signal.json, out_case_studies.json | does strength travel with players? Kelra/Kairi |
| kalman_ml.py | out_kalman_ml.json | Bayesian strength model seeded from players, every league |
| lineup_test.py | out_lineup_test.json | unusual lineups (PH S17–18 per-map players) |
| season_start.py (round 2) | out_season_start.json | how much season strength is knowable at season start; empirical-Bayes Kalman |

## Findings (plain language)
1. **A series is a set of fair-but-biased coin flips.** Raw map results inside a series look correlated (PH rho 0.15,
   4 SE; extra 2-0s), but with hindsight season strength the correlation disappears (PH 0.03 ± 0.04, all leagues ≈ 0).
   There is no hidden "day form" factor at series level: once you know how strong each team really is, the maps are
   independent. All predictable signal is "how strong is each team right now".
2. **Strength barely moves within a season.** Half-season persistence 0.97 (PH, ID), 0.83 (MY), 0.64 (SG). Even in
   hindsight, weighting recent maps (14–60 day windows) does not beat whole-season strength. Form-chasing will not help.
3. **The empirical ceiling** (perfect season strength, leave-one-out) for 2023–26 series: PH 73.8%, MY 73.6%,
   SG 67.3%, ID 64.1%. The model is at 69.5 / 67.2 / 61.5 / 63.0. PH model captures ~75% of the available strength
   information (log loss 0.693 coin → 0.595 model → 0.562 hindsight).
4. **The ceiling depends on the season.** PH seasons range from 58% (S12) to 86% (S1); S14 81%, S17–S18 84%.
   Lopsided seasons allow 80%+; balanced ones cap near 60–65%. This is likely where a feeling of "80–90%" comes from.
5. **Leagues differ in how much skill shows.** Skill share of map-record spread: PH 0.77, ID 0.74, MY 0.72, SG 0.63.
   ID's recent seasons are compressed (true win-share SD ~0.10): high parity, so ID is genuinely harder to predict.
6. **Where the error is:** PH gap to hindsight 6.8 pts in the first third of a season, 1.8 in the middle, 4.2 at the end
   (playoffs). The season start is the main lever.
7. **Why more leagues hurt PH:** the pooled model let short international events overwrite each player's carried rating,
   so a PH team started the next season from its MSC/M snapshot instead of its PH form. Writing carried ratings only
   from domestic leagues removes the harm (PH 69.1% / 0.5937 vs pooled 68.0% / 0.5995 and own-league 69.5% / 0.5949;
   log-loss gain vs own tiny, Holm p 0.08). Extra leagues are now neutral for PH, not harmful, but not a big gain.
8. **Strength travels with players at ~70% per season, whether they move together or alone** (core 0.71, solo mover 0.74,
   cross-league import 0.59 with a very wide CI). No evidence that some players reliably lift the teams they join
   (correlation of a player's "lift" across two moves 0.06, p 0.43). Results-only data cannot see individual carry.
9. **Kelra/Kairi:** Liquipedia redirects already merge IGN changes. Kelra's ONIC ID was the strongest ID team in S17
   (36-13 maps) and 6th of 9 in S18; Omega S8–S12 ranged 3rd to 7th. The "bad in ID" impression fits S18 only.
10. **Bayesian (Kalman) model with player-seeded priors:** PH 69.5% / 0.5891 (log loss −0.006 vs Elo, p 0.07), SG 64.4%
    (−0.016, p 0.02), ID and MY slightly worse. After Holm over 4 leagues nothing is significant.
11. **Lineups (PH S17–18 only):** maps where a team fielded one player outside its usual five: 25 won vs 30.9 expected
    (−8.4 pts, z −1.5, 70 maps). Suggestive, too little data. Per-map lineups are the most promising missing data.

## Round 2 (season start)
12. **Only 16–32% of a team's season strength is predictable from its players' past teams** (R² on 2023–26: PH 0.32,
    SG 0.22, ID 0.18, MY 0.16; prior fitted on 2017–22). Most of what decides a season is new information: rookies,
    roster chemistry, meta fit, preparation. This is the information a watcher like Frenx may have and results lack.
13. **Empirical-Bayes Kalman** (starting mean and uncertainty taken from that regression, only drift and a variance
    scale tuned on 2021–22): PH 69.9% / log loss 0.5809 vs Elo 69.5% / 0.5949 (−0.014, CI −0.027 to −0.001, p 0.035);
    MY −0.009 (p 0.16), SG −0.008 (p 0.52), ID +0.004 (p 0.58). Holm over 4 leagues: PH p 0.14. Best PH log loss so far on
    this dataset, not yet significant. Candidate for a locked prospective test.

## Round 3 (more test signal, stronger models, live model)
Scripts: rolling_eval.py (out_rolling_eval.json, out_rolling_predictions.csv), features_test.py (out_features_test.json),
live_model.py (out_live_model.json).
14. **Rolling-origin backtest, 2019–26, all four leagues: 3,492 test series** (settings for year Y chosen on Y-2..Y-1;
    EB prior refitted on seasons before Y). Accuracy / log loss: Elo 65.2% / 0.6252, Kalman 65.1% / 0.6232,
    EB-Kalman 65.6% / 0.6224, ensemble (Elo+EB) 65.5% / 0.6207, EB calibrated 65.6% / 0.6241. Only the ensemble beats Elo
    after Holm (log loss −0.0046, CI −0.008 to −0.001, Holm p 0.028), and its accuracy gain is +0.2 pts.
    PH alone 2019–26 (1,027 series): Elo 67.7%, EB-Kalman 67.5%, ensemble 66.7% / best log loss 0.601.
    Reading: the rating-model family is saturated; better maths on the same results moves accuracy by tenths of a point.
15. **Beyond-rating features (offset logistic on the ensemble, fitted on the 3 previous years):** meta fit, hero win
    rates of a team's picks, hero-pool size, rest days, back-to-back days, recent over/under-performance, international
    experience. None improves out-of-sample; all together are worse (+0.006 log loss). Stable-but-useless signs:
    international experience +0.13 to +0.19 every year (already priced into ratings), recent over-performance slightly
    negative (mean reversion). Drafts/meta from hero picks do not add pre-match information, now on 3,500 series.
16. **Live model (2023–26):** after game 1 of a Bo3 the series is called 79–82% right in every league, but simply taking
    the game-1 winner does the same (79–82%). At 1-1 in a Bo3 it falls to 54–62%. Watching a match live makes 80%+ easy
    to reach after game 1; pre-match the same information is not there.

## Round 4 (Frenx's prep-time hypothesis)
Scripts: prep_time.py (out_prep_time.json), prep_time_oos.py (out_prep_time_oos.json). On the 3,492 rolling-origin
series, favourite = the side the ensemble makes > 50% (expected 66.3%, actual 65.4%).
17. **Hypothesis: long gaps let underdogs study the favourite and catch up.** The data points the other way, weakly:
    favourites after 15+ days without a match won 72.8% vs 64.9% expected (147 series); after an 8–14 day league
    break 73.2% vs 65.2% (112). With rest, underdog rest and league break as continuous measures, no effect is
    significant (p 0.19–0.26). More recent footage of the favourite looked like it shrank its edge (Holm p 0.012), but
    that disappears once early-season and long-break flags are in the same model (−0.017): it was a timing effect.
18. **Post-international slump:** favourites whose roster just played MSC/M won 72.7% vs 71.9% expected (44 series).
    No slump visible (underdog side only 3 cases).
19. **Out of sample** (fit on 3 previous years): none of footage, early season, break, or all three improves the
    ensemble (log loss +0.001 to +0.002). Not adopted.

## Round 5 (coaches and staff)
Scripts: coaches.py (out_coaches.json), coach_change.py (out_coach_change.json). Staff come from the Liquipedia roster
cards already cached (1,265 staff rows: head coach, coach, assistant, analyst). Coverage of a head coach per team-season:
PH and ID ~100% since 2020, MY ~90% 2022–25 (6/16 in 2026), SG 60–80%.
20. **Coach history does not predict next-season strength.** Adding the head coach's previous team strength and
    "coach has MPL history" to the season-start prior: R² on 2023–26 0.207 vs 0.210 without (gain CI −0.037 to +0.026).
    Coach's previous team strength coefficient ≈ 0 (−0.018).
21. **No persistent coach effect.** A coach's team over- or under-performing its player prior does not repeat on his
    next stint (r 0.02, p 0.72; after changing team r 0.07, p 0.48; 87 coaches with 2+ stints).
22. **Changing the head coach while keeping the core** (215 team-seasons, 114 with a new coach): no effect after
    mean reversion (−0.02, CI −0.19 to +0.17). Teams that changed coaches were weaker the season before (0.25 vs 0.46).
Limits: one staff list per tournament (no mid-season hire dates), Liquipedia role labels vary, coaches without a page
matched by name. Not adopted.

## Round 6 (meta shifts detected from drafts)
Script: meta_shift.py (out_meta_shift.json). Patch dates are mostly missing (18 in the dex mirror), so a meta shift is
detected from the drafts: Jensen-Shannon divergence between the last 7 days' hero picks+bans and the 28 days before
(all leagues pooled, only earlier maps).
23. **Favourites do not lose their edge when the meta moves:** high-turnover third 67.0% actual vs 66.6% expected;
    low-turnover third 64.1% vs 66.7% (interaction −0.008, CI −0.13 to +0.20).
24. **Kalman with an uncertainty bump on meta shifts** (bump size chosen rolling-origin): worse in every league
    (PH log loss 0.6066 vs 0.6039; the tuning picked 'no bump' in most years). Meta shifts move all teams together;
    they do not reshuffle who is stronger in a way the results miss. Not adopted.

## Round 7 (new data from the Mac updater, r22 snapshot)
Scripts: load_all.py (loader for data/multi_league/mac_update_2026-12-05: refreshed core + extra layer),
extra_data_test.py (out_extra_data_test.json), extra_data_test2.py (out_extra_data_test2.json). Same Kalman family,
same rolling protocol and the same 3,492 test series as round 3; only what feeds players' carried strength changes.
25. Adding other MPL regions (Cambodia, MENA, Brazil, LATAM, Myanmar): no change (log loss +0.0001).
26. Adding off-season events (Snapdragon/ESL, MCT, SEA Games, SIBOL) as carry: +0.0004 (CI −0.0015 to +0.0023); PH
    accuracy 65.1% → 65.9%, other leagues down; early-season accuracy unchanged (63.4%).
27. Adding MDL development leagues (carry shifted down by a tuned offset): +0.0011, slightly worse.
28. Gentler version (off-season results blended 25–50% into carry; MDL only for players with no MPL history):
    +0.0002 (CI −0.0014 to +0.0019). None adopted.
Reading: results from other events do not tell us more about a team's MPL season than its MPL history does. Preseason
events are short, mixed-strength, and teams may not show their full strategies there.

## Round 8 (official MPL ID match pages: per-map lineups, kills, gold)
Data: id-mpl.com match-detail pages 331–1130 (robots.txt allows all; fetched politely, 2 s apart, after Frenx approved
allowlisting the host). v2/idmpl_import.py parses 725 matches / 1,877 games / 18,616 player rows into
data/multi_league/idmpl_2026-12-05 and links 688 to Liquipedia MPL ID S9–S18 series (score + player-name overlap,
anchored by date windows; per-map winner sequence agrees with Liquipedia on 687/688). Scripts: idmpl_tests.py,
player_stats_prior.py. Tune = S9–S13 (311 series), test = S14–S18 (377 series).
29. Lineup changes with real per-map lineups (S9–S18, 2,948 team-maps): one player outside the usual five −1.5 pts
    vs expectation (z −0.9), two or more −0.6 (z −0.2). The PH S17–18 hint (−8 pts) does not replicate.
30. Elo updated on gold margin as well as the win: log loss −0.0044 (CI −0.014 to +0.005), accuracy 62.1% → 60.7%.
    Not significant.
31. Player ratings from who actually played (and the most recent lineup before each series): no gain
    (+0.0007 and −0.0013 with gold; CIs ±0.022), accuracy lower (59.7–60.0%).
32. Season-start prior from box scores (79 team-seasons, leave-one-season-out): old teams' strength explains
    cross-validated R² 0.09 of next-season strength; old teams' gold margin per minute 0.18 (gain CI −0.003 to +0.185,
    borderline); individual shares (kill participation, death/damage/gold share) 0.08, no help (they mostly reflect role).
Reading: per-map lineups and box scores do not move pre-match accuracy. The one lead is that gold margin seems a less
noisy measure of a team's strength than wins, which may matter most at season start. It needs more seasons (or
PH gold data) before it could be adopted.

## Round 9 (follow-ups: gold prior, playoffs, safe-seed games, patches)
Scripts: gold_prior.py, playoffs.py, dead_rubber.py, patches.py (+ out_*.json). 33–35 use the round-3 rolling
predictions (Elo+EB ensemble, 3,492 series).
33. Gold-margin season-start prior inside the MPL ID Kalman (settings chosen on S10–S13, tested on S14–S18, 400 series):
    chosen blend log loss −0.0007 (CI −0.011 to +0.009), accuracy unchanged; first third of seasons slightly worse.
    Most blend settings were a little better on test (0.647–0.651 vs 0.653) but the gain is too small to detect.
    The round-8 R² lead does not turn into better predictions.
34. Playoffs: ensemble accuracy 66.4% (529 series) vs 65.3% regular season. Calibration slope 1.16 in playoffs
    (CI 0.87–1.49; favourites if anything win more than predicted) vs 0.87 in the regular season (CI 0.77–0.98;
    the model is a bit overconfident, most in the late regular season, 0.79). Rescaling out of sample, one scale or one
    per phase, fitted on earlier years only: log loss +0.0023 (worse). The slope moves too much from year to year.
35. "Safe seed" games: favourites in the table's top 2 during the last regular-season week won 5.9 pts below
    expectation (n 176, z −1.85), but favourites generally run 2–4 pts below late in the season. No distinct effect.
36. Patches (csv_data/patches.csv, 109 patches): no loss of favourite edge after patches (0–13 days: −1.5 pts,
    z −1.3) or after big patches with 10+ hero changes (+4.2 pts, z +1.0). Same as the round-6 meta-shift result.
Reading: none of the four changes pre-match predictions. The model is slightly overconfident in the late regular
season, but the size of that changes too much between years to correct reliably.

## Round 10 (live in-series model; M8 pick log)
Scripts: live_margin.py, live_states.py, team1_bias.py, blue_side.py (+ out_*.json); picks/m8_model.py.
37. How a map was won (MPL ID official data, 616 test maps S14–S18): adding last map's gold lead per minute, kill
    difference and length to (pre-series strength + score so far) makes next-map predictions worse (log loss +0.008,
    CI −0.005 to +0.021); cumulative margins +0.0001. A stomp predicts the next map no better than a close win
    (last-map winner takes the next map 55% after a 350+ gold/min lead, 57% after <100).
38. Live series probabilities for every score state (2,863 states in 2023–26): independent maps from the pre-series
    probability already score log loss 0.527 / 73.7%; adding a per-map rating step (0.1 logit) or a per-state
    calibration (rolling) changes it by < 0.001. The table is saved as live_table in out_live_states.json.
39. Team1 (listed first) wins 2.4 pts more series than predicted (3,492 series, z 3.1; varies −1 to +6 by year).
    Part of it is side: team1 is on blue in 61% of game 1s, and blue wins 52.0% of 14,636 MPL maps (53.4% of game
    1s). A rolling team1 shift improves log loss only −0.0005 (CI −0.0025 to +0.0013), +0.35 pts accuracy.
40. Knowing the next map's side (rolling, 5,408 test maps): −0.0004 (CI −0.0022 to +0.0014); a per-league
    previous-year blue rate is worse (+0.0011). The loser of a map takes blue next map 57% of the time.
Reading: live, the score and the pre-series strength carry almost everything; margins, sides and listing order add
less than 0.001. M8 pick log: picks/m8_model.py (frozen international Elo with league offsets) writes the M8 team
ratings and a pair matrix and fills model_prob_a in Frenx's pick file.

## Round 11 (draft-time model: does the locked draft predict the map?)
Script: draft_test.py (out_draft_test.json). 14,636 Liquipedia maps with 5 v 5 picks (all MPL regions +
internationals) give walk-forward draft features using only earlier days. Evaluated on 4,607 PH/ID/MY/SG maps
2023–26 (rolling refit each year), against strength + score so far + side (log loss 0.6529, 61.7%).
41. Hero form (recent win rate of the picked heroes, half-life 90 days): log loss −0.0053 (CI −0.0075 to −0.0029).
42. Hero-vs-hero counters (past results of each team1 hero against each team2 hero, past year): −0.0052
    (CI −0.0071 to −0.0031).
43. Both together: −0.0055 (CI −0.0077 to −0.0033), map accuracy 61.7% → 62.4%. Better in every test year
    (−0.004 to −0.008) and every league (−0.005 to −0.006). Survives Holm over the 7 candidates.
44. Team comfort (how often the team picked those heroes) makes it worse (+0.0015, CI +0.0005 to +0.0024); the team's
    own win rate on the heroes adds nothing (−0.0004). Draft alone without team strength is clearly worse (+0.012).
Reading: first signal that beats the results-only model out of sample. It only exists once picks are locked, so it
helps live (map by map), not before the series. Teams that pick in-form heroes and good counters win slightly more
than their strength says; sticking to comfort picks does not help. Candidate for the live model (not adopted into
the pre-match default).

## Round 12 (draft in the live series model; bans; first pick)
Script: draft_live.py (out_draft_live.json). Same 4,607 test maps (states where the next map's draft is known).
45. Live series chance with the draft of the next map: series log loss 0.5571 → 0.5542 (−0.0029, CI −0.0047 to
    −0.0008), series accuracy at those states 71.0% → 71.8%.
46. Bans: taking away the opponent's comfort heroes or banning in-form heroes adds nothing (coefficients ≈ 0; map log
    loss −0.0049 vs −0.0055 without them).
47. First pick (blue side picks first): no interaction with draft quality (−0.0057 vs −0.0055).
Reading: the draft signal carries through to the series and is worth about +0.8 pts of live accuracy. Bans and
first pick add nothing beyond the heroes that end up picked.

## Round 13 (draft memory lengths, synergy; live draft helper)
Scripts: draft_features.py (shared walk-forward features; hero names now case-folded), draft_tune.py
(out_draft_tune.json), picks/draft_helper.py + picks/draft_model.json.
48. Memory lengths chosen on 2021–22 (hero form 30–180 d x counters 180–730 d): all within 0.005 of each other;
    the chosen 180/180 scores the same as round 11's 90/365 on 2023–26 (−0.0053 vs −0.0054). The signal does not
    depend on tuning. (Case-folding hero names moved round 11's figure from −0.0055 to −0.0054.)
49. Hero synergy (how pairs of heroes on the same team have done together): adds nothing (−0.0051 with it).
Draft helper: `form` (heroes by recent win rate), `counter --enemy ...` (best answers to the enemy's picks so far,
with the map edge each one gives), `draft --a ... --b ... --pre p --bo n --score a-b [--a-blue]` (map and series chance
before and after the draft). Coefficients fitted on all 6,643 evaluation maps (round-11 memory lengths).

## Round 14 (what is behind the draft signal: patch meta? lanes?)
Script: draft_round14.py (out_draft_round14.json).
50. Hero win rate since the current patch (csv_data/patches.csv) instead of decayed form: same (+0.0006, CI −0.0006
    to +0.0019); adding it on top: −0.0001. Buff/nerf flags of the current patch: nothing (+0.0005). Decayed form
    already captures the patch meta. (Maps to 2026-05-31; patch list ends 2026-05-13.)
51. Lane matchups (from 2023 picks are listed in role order, ~90% in the usual slot): the 5 same-lane pairs alone are
    worse than all 25 pairs (+0.0017, CI +0.0003 to +0.0033) and add nothing on top (+0.0002). Counters work
    team-wide (teamfight / composition), not lane by lane.

## Round 15 (is drafting well a team skill?)
Script: draft_skill.py (out_draft_skill_{pre2023_weights,form_only,live_weights}.json).
52. A team's draft edge (form + counters of its picks, per map) barely persists: first vs second half of a tournament
    r = 0.09 (916 team-tournaments), one tournament to the next r = 0.04–0.07 (642). Same with any weighting.
53. A team's past draft edge (decayed, shrunk) adds nothing to pre-series predictions: log loss change 0.0000
    (CI ±0.0004) on 1,865 series 2023–26.
54. Side note: fitted on maps before 2023 only, the counter weight is negative (−0.42); counters only start to pay
    from about 2023 (when the pick data also becomes role-ordered and complete). Rolling round-11 tests still gain in
    every year 2023–26, but the counter signal is newer than the hero-form signal.
Reading: a good draft is mostly a per-game event (reading the meta and the opponent's picks on the day), not a stable
team trait the model could know in advance. It belongs in the live model only.

## Round 16 (player-hero records, MPL ID official data)
Script: player_hero.py (out_player_hero.json). 1,734 ID maps with 5 v 5 player rows; history warmed up on 2022,
tested 2024–26 (1,191 maps) on top of strength + score + side + draft form/counters.
55. A player's own win rate on the hero: +0.0009 (CI −0.0010 to +0.0027). Hero depth (games on the hero): +0.0033.
    First-time heroes: +0.0012. All three: +0.0047 (worse).
56. Teams with 1 or 2+ players on a hero they never played in MPL ID win exactly as predicted (+0.7 and −0.2 pts,
    |z| < 0.4). Pros do not lose more on new heroes.
Reading: hero meta and counters matter; who plays the hero, and how often he played it before, does not show up.

## Round 17 (packaged live model + calibration)
Scripts: live_calibration.py (out_live_calibration.json, writes picks/live_model.json), picks/live_model.py.
57. Live model on 4,606 test maps 2023–26 (rolling): without draft map 61.7% / series 71.0% (log loss 0.6529 /
    0.5571); with draft map 62.3% / series 71.7% (0.6475 / 0.5543).
58. Calibration: predicted vs actual within 2 pts on average (map 1.8–2.3, series 2.0). Team1 runs ~3 pts above the
    prediction in the 40–60% bins (known listing/side bias, round 10) and long shots (<10%) win ~4 pts more often.
picks/live_model.py: --pre (pre-series chance), --bo, --score, --side, optional --a/--b drafts -> next map and series.

## Round 19 (draft-adjusted rating updates for pre-match)
Script: draft_adjusted.py (out_draft_adjusted.json). Own-league Elo whose per-map update removes the share of the
result the draft explained (blend a = 0 / 0.5 / 1, chosen per league-year on the two previous years). 88% of series
have draft data. Rolling 2019–26, 3,492 series.
59. Draft-adjusted Elo vs plain Elo: log loss −0.0006 (CI −0.0022 to +0.0007), accuracy 65.2% → 65.1%. Same with
    clean (form-only, pre-2023) or live weights.
60. Averaged with the ensemble: +0.0012 (worse), accuracy 65.5% → 65.6–65.7%. Not adopted.
Reading: draft luck is a small part of each result; taking it out does not sharpen the season's strength estimate
enough to show.

## Round 20 (stacking the rating models)
Script: stacking.py (out_stacking.json). Rolling logistic stacker on the logits of Elo, Kalman and EB-Kalman,
fitted on years before each test year; test 2021–26 (2,756 series).
61. Pooled stacker: log loss −0.0009 (CI −0.0032 to +0.0013), accuracy 65.3% vs ensemble 65.4%. With league
    intercepts: +0.0002. Per-league weights: +0.0103 (clearly worse, overfits). Equal-weight ensemble stays.

## Round 21 (series format calibration; upset patterns)
Script: format_upsets.py (out_format_upsets.json). Rolling ensemble predictions, 3,492 series 2019–26.
62. The Bo formula (independent maps) holds: favourites win as expected in Bo3 (66.7% vs 66.7%), Bo5 (+1.7 pts, z 0.5)
    and Bo7 (−4.2, z −0.7, n 58). A per-format scale fitted on earlier years is worse out of sample (+0.0032).
63. Upsets by strength gap: favourites at 60–70% and 80–90% win 2.6 and 3.8 pts less than predicted (z −1.7, −2.1);
    other bins on target. MPL SG regular season is the clearest overconfidence (−7.3 pts, z −2.5; SG is the smallest,
    most volatile league). Playoff favourites in PH and ID do better than predicted (+4.9, +5.3; z ~1.3).
Reading: mild overconfidence in strong-favourite regular-season games, strongest in SG; corrections fitted on past
years keep failing out of sample (rounds 9, 10, 21), so the model stays as it is.

## Round 22 (learning speed at season start)
Scripts: learning_speed.py (out_learning_speed.json), fast_start.py (out_fast_start.json).
64. Gap to the hindsight limit by how many series the less-experienced team has played this tournament:
    0 → 4.0 pts (n 324), 1–2 → 4.8 (546), 3–5 → 6.6 (763), 6+ → 1.4 (1,859). About two thirds of the remaining
    error sits in each team's first five series of a season.
65. Elo with a larger step for a team's first 6 or 12 maps (x1.5–3, chosen on earlier years): log loss +0.0034
    (CI −0.0012 to +0.0085), accuracy 65.2% → 65.2%; in the ensemble +0.0022. Faster learning adds noise as fast as
    it adds signal: early results are too few to read strength from, whatever the step size.

## Round 23 (mid-season departures; hero-pool variety)
Script: hero_pool.py (out_hero_pool.json).
66. Liquipedia rosters mark 269 MPL players as left/former, but with no dates, so departures cannot be placed in time
    (per-map lineups from official MPL ID data were tested in round 8: no effect).
67. Team hero-pool variety (distinct heroes per 10 maps, past 180 days) and pick entropy as pre-series features:
    +0.0004 and +0.0011 log loss (n.s.), accuracy 66.8% → 67.0%/66.7% on 1,580 series 2023–26. No gain.

## Round 24 (international model for M8)
Script: intl_model.py (out_intl_model.json). 394 international series 2022–26, rolling settings per year.
68. Domestic-only player carry and decaying league offsets were never chosen on earlier years; the rolling base grid
    (k 16–32, regress 0.9, offset step 8–16) scores 67.5% vs the frozen M8 settings 66.0% (cross-region 72.6% vs
    71.4%), log loss −0.0036 (CI −0.0131 to +0.0062, Holm 1). Not a clear win; m8_model.py keeps its settings. The
    2025–26 choice (k 16, regress 0.9, offset step 8) is the alternative if M8 results favour it.

## Round 25 (M8 dry run on M7)
Script: picks/dryrun_m7.py (output /mnt/project-files/frenx_vs_model/dryrun_m7/).
69. M7 replayed as M8: the frozen international model with ratings fixed at M7's start picks 68.9% of 61 series
    (70.4% on the 54 the scorer counts; it skips 50/50 rows); walk-forward inside M7 60.7%. The pick-log scorer ran
    end to end (late-row check, calibration, McNemar on disagreements) with a stand-in "region" picker (65.6%).
    Reference for M8: about 66–70% with this model; 61 series give ±12 pts, so one event decides little.

## Data sources checked for per-map lineups (round 2)
- Liquipedia match pages: heroes per map, no players per map (checked all cached pages).
- MLBBHub: per-game player K/D/A, gold, damage (2026 seasons); its terms forbid automated scraping without written
  permission, so not used. Permission would have to be asked by Frenx.
- id-mpl.com (official MPL ID): robots.txt allows all; season player stats with games played; the cloud proxy blocks
  it, so it needs the host allowlisted. ph-mpl.com robots disallows season pages (unchanged).
- Hugging Face mpl_s14_dataset: heroes by role only, no players. bo3.gg: blocked from cloud, not checked.

## Limits
Registered rosters (not lineups) outside PH S17–18; hindsight ceilings use a light ridge and leave-one-series-out,
so they are estimates; 2023–26 was seen in earlier rounds; ~500 series detect only ~0.01 log-loss gains.

### Round 26: roster retention and home crowds (retention.py, host_advantage.py)
70. Season-start ratings that count new players as below-average 'rookies' (0/−30/−60 Elo) and regress harder when
    fewer than 3 of 5 players come from the same previous team: log loss +0.0001 (CI −0.0012 to +0.0013) vs plain Elo,
    accuracy 65.5% → 65.2%; ensemble +0.0002, 65.5% → 65.6%. In each team's first 5 series (n 1,373), where the gap
    lives: Elo +0.0016 (worse), ensemble −0.0009 (CI −0.0029 to +0.0011). Not adopted: how many players return does not
    say more than their carried ratings already do.
71. Home crowd at MSC/M-series (host-country team vs a foreign team, 103 series, 9 events with crowds): host teams won
    55.3% vs 57.0% predicted (−1.7 pts, CI −8.7 to +4.2); a leave-one-event-out host bonus makes log loss worse
    (+0.0054). No home advantage. (MSC 2023 Cambodia not testable: Cambodian teams carry no league code.)

### Round 27: two-season memory (two_season.py)
72. Season-start ratings blending each player's last two tournaments (w = 0.5–1 chosen on earlier years; w 0.5 chosen
    for about half the test series): log loss 0.0000 (CI −0.0020 to +0.0021) vs plain Elo; ensemble −0.0003 (CI −0.0013
    to +0.0006), accuracy 65.5% → 65.7%. First 5 series: ensemble −0.0011 (CI −0.0033 to +0.0009), 64.6% → 65.3%.
    Small, not significant; not adopted (kept as a candidate to re-check with S19).

### Round 28: shrinking early-season predictions (early_shrink.py)
73. Glicko-style shrink of the ensemble when either team has played few series this tournament (c chosen on earlier
    years): log loss +0.0021 (CI +0.0007 to +0.0037), worse; first 5 series +0.0050. Calibration slope is ~0.9 both early
    (0.915) and later (0.895): early predictions are not extra overconfident, they just lack information.

### Round 29: roster experience (experience.py)
74. Players' earlier tournaments (log count, team difference) and rookie count as an offset model on the ensemble,
    fitted on earlier years: first 5 series +0.0048 (CI −0.0037 to +0.0151) and −0.0007 for rookies (CI −0.0054 to
    +0.0043); all series +0.0005 / −0.0002. In-sample a rookie costs about −0.11 logit, but it does not hold out of
    sample. Experience adds nothing beyond carried ratings.

### Round 30: ideas from coach interviews (loser_adapts.py; notes in notes/RESEARCH_JOURNAL.md)
Frenx asked to study how coaches (Bon Chan, Duckeyyy, Yeb, Arcadia, Ynot) explain preparation, as inspiration only:
nothing a coach says goes into the model. Readable interviews/analyses (free articles; videos not watchable here):
- Duckeyyy (Bren vs Blacklist, M2 era): fixed bans on the opponent star's comfort heroes to break their draft order.
- Yeb (ONIC PH vs MTB, MSC 2023 final): won by adjusting bans/picks to the opponent game by game.
- Arcadia (ECHO): unity of a star roster, equal-intensity practice for subs; Ynot (ONIC PH): opponents adapt to a
  team that stays on top, so it must keep changing.
75. Targeted bans (banning heroes the opponent plays most) were already tested in round 12 ('ban_comfort'): nothing.
76. "The loser adapts": the previous map's loser does not get a better draft next map (edge −0.0009, CI −0.006 to
    +0.004, 2023+; same before). Map-2 losers draft map 3 no better than they drafted map 1 (+0.0026, CI −0.012 to
    +0.017). Bounce-backs are not draft adjustments on average; the draft does explain who wins the next map
    (prev loser wins 47.7% with a positive edge vs 38.7% without, 2023+), which the live model already uses.

### Round 31: do teams get figured out? (figured_out.py)
77. 490 domestic team-seasons (8+ series): over/under-performance vs the ensemble in the first half of a season does
    not carry into the second half, either way (r −0.01, CI −0.10 to +0.08). The top quarter of first-half
    over-performers (+24 pts per series) are at −2.4 pts in the second half (CI −5.5 to +0.7), and the bottom quarter
    at −1.9: no 'figured out' decline beyond noise. Ratings already absorb early surprises at the right speed.

### Round 32: hero-pool fit to the meta (meta_fit.py)
78. Usage-weighted current form of the heroes a team has been playing (pre-series, walk-forward) as an offset on the
    ensemble: log loss +0.0010 (CI +0.0002 to +0.0020), worse; first 5 series +0.0013. Count of the 15 most in-form
    heroes in the team's pool: +0.0001 / −0.0003, nothing. A team's meta fit before the draft says nothing beyond its
    rating; the draft edge only shows once heroes are locked (consistent with round 15).

### Round 33: map MVP awards (mvp_prior.py)
79. Liquipedia per-map MVPs (4,649 of 5,683 names matched to rosters) as a decayed player-quality signal: roster MVP
    rate as an offset on the ensemble −0.0003 (CI −0.0010 to +0.0003); first 5 series +0.0005. Star dependence (one
    player's share of the roster's MVPs) +0.0007 / +0.0029 (n.s., worse). MVPs mostly go to winners, so they repeat
    what ratings already know; nothing new about who will win.

### Round 34: travel / time-zone shift at internationals (travel_tz.py)
80. 239 international series with known homes and a physical host (MSC 2021 online skipped). Time-zone shift gap
    between the two teams as an offset: best in-sample weight 0, leave-one-event-out log loss +0.0113 (worse). With a
    3+ hour gap (37 series) the less-travelled team won 75.7% vs 72.2% predicted: no travel effect beyond the
    league offsets.

### Round 35: per-team volatility (volatility.py)
81. Glicko-2-style step size (k × (team's recent surprise size / league average)^a, a and span chosen on earlier
    years; a = 1 chosen for half the test series): log loss +0.0005 vs plain Elo (CI −0.0001 to +0.0013), ensemble
    +0.0001; first 5 series +0.0009 / +0.0004. Teams whose results surprise more are not better tracked by moving
    their rating faster. Not adopted.

### Round 36: bounce-back and closing as team traits (bounce_trait.py)
82. A team's past record after losing a map (4,521 test maps 2021-26) and when one win from taking the series
    (5,724), decayed and shrunk, added to a map model with the pre-series map chance and score: log loss 0.0000 in
    both (CI −0.0010 to +0.0011 and −0.0007 to +0.0008). 'Mentally strong' or 'good closers' are not stable team
    traits beyond strength. (PH's higher bounce-back rate in round-14 patterns is strength, not character.)

### Round 37: dated mid-season moves (transfers_midseason.py; new data: Liquipedia Player Transfers, r78 snapshot)
83. 8,929 dated transfer rows; 622 fall inside an MPL team's running tournament (591 player and 187 staff moves,
    258 team-seasons). Teams that make a mid-season player move were under-performing before it (−4.3 pts per series
    vs the ensemble) and are at par in their next 5 series (−0.3, CI −3.5 to +3.0); staff moves the same (−4.2 →
    +0.3, CI −4.9 to +5.2). A 'move in the last 21 days' flag as an offset: players +0.0007 (CI −0.0010 to +0.0022),
    staff +0.0018 (CI +0.0002 to +0.0039, worse). Moves follow bad runs and the ratings already handle what follows:
    no new-player dip and no new-coach bounce. Closes the round-5 open item on dated staff changes.

### Round 38: M8 refresh attempt (picks/m8_model.py on mac_update_2026-12-06)
84. The r78 snapshot has 185 M8 roster rows for 20 teams, but all with empty player names, so the M8 model still uses
    the team-name fallback and its output is identical to Dec 5 (top: Team Spirit, Aurora PH, Aurora, Falcons PH,
    Bigetron, NAVI). No new results since 2026-11-15, so the international alternative cannot be re-checked yet.
    Asked the data thread to check the M8 page / parser.

### Round 39: style clashes (style_clash.py)
85. Game durations on 14,617 maps give each team a walk-forward pace and fast-win share. As offsets on the ensemble
    (2021-26, 2,756 series): fast-win share +0.0003 (CI −0.0009 to +0.0014), pace +0.0001, aggression × slow
    matchup 0.0000. Fast teams do not beat slow teams (or vice versa) beyond their ratings.

### Round 40: map modes (map_modes.py)
86. Liquipedia lists a map mode from 2025 (1,301 MPL maps with a pre-series map chance). Favourites win about as
    predicted on every mode; the largest gaps are Dangerous Grass −5.0 pts (n 261, z ≈ −1.7) and Revealing Wisps +6.3
    (n 59), both within noise across 7 modes. Team × mode specialist records (fitted before 2026-03, tested after on 856
    maps): log loss +0.0022 (CI −0.0006 to +0.0049), worse. Too little data and no sign of mode specialists yet;
    revisit when 2027 maps accumulate.

### Statements (run in the separate "Track player and coach statements" thread; files in
/mnt/project-files/statements_corpus/)
87. 203 dated player/coach quotes, 61 linked to series and scored against this research's rolling ensemble: sentiment
    vs the next 3 series' residual +0.009 per point (CI −0.07 to +0.09); negative-topic flag −1.4 pts (CI −14 to +12);
    held-out 2024-26 log loss worse with a sentiment offset (0.5225 → 0.5326). Sentiment tracks past results (r 0.47
    with the previous 3 series) but not future surprises (0.07). Closed as a pre-match angle; rare org crises untested.

### Round 42: kitchen-sink machine learning (gbm_kitchen.py)
88. Gradient boosting and an L2 logistic trained on every pre-series feature (rating-model logits, meta fit, pool,
    rest, form, international experience, games played, format, phase, league), rolling by year (3,121 test series
    2020-26): boosting log loss +0.0170 (CI +0.0077 to +0.0274), accuracy 66.0% → 64.2%; logistic +0.0102
    (CI −0.0005 to +0.0227), 64.6%. Flexible learners overfit noise at this sample size; the simple ensemble stays best.

### Round 43: duration-weighted Elo (duration_elo.py)
89. Weighting each map's rating step by how quickly it was won ((16 min / duration)^m, clipped 0.5–2; m = 1 chosen
    for most test series): log loss +0.0007 vs plain Elo (CI −0.0018 to +0.0032), ensemble +0.0001; first 5 series
    +0.0006 / +0.0002. Game length as a margin of victory adds nothing (like gold margin in round 8).

### Round 44: published preseason power rankings (preseason_rankings.py)
90. Only 4 genuinely pre-season rankings were findable for free (Hotspawn PH S15, PH S17, MY S17; TheGame.ph PH S17).
    Rank correlation with final map-win share: PH S15 model start 0.79 vs article 0.69; PH S17 0.60 vs 0.57 / 0.69;
    MY S17 −0.24 vs −0.07 (both wrong). First 5 series, favourite right: 15/21 both (S15); model 13/21 vs articles
    15 and 14/21 (S17); model 14/21 vs 11/21 (MY). Experts know about as much as the season-start ratings, not more;
    too few seasons to fit a blend. Not pursued further.

### Round 45: draft interactions in the live model (draft_interactions.py)
91. Letting the draft weigh more in close matchups, on map 3+, or on map point (4,606 test maps 2023-26): log loss
    +0.0003 (CI −0.0003 to +0.0007), +0.0016 (CI +0.0003 to +0.0030) and +0.0009 (CI +0.0001 to +0.0019), all worse.
    The draft's effect is the same size in every situation; the simple live model stays.

### Round 46: more draft data from extra events (draft_extra.py) — small, consistent gain
92. Learning hero form and hero-vs-hero counters from core + extra-layer maps (MDL, Snapdragon/ESL, MCT, SEA Games and
    others; 6,489 usable maps) instead of core only, same live map model, 4,606 test maps 2023-26: log loss −0.0013
    (CI −0.0026 to +0.0001) vs core-only draft statistics; draft vs no draft now −0.0067 (was −0.0054). Better or equal
    in every year (2023 −0.0011, 2024 0.0000, 2025 −0.0022, 2026 −0.0019). Map accuracy 62.29% → 62.31%. Just short of
    the significance gate: kept as candidate 'draft_extra' and re-checked on M8 drafts; more draft data is the one
    direction that keeps paying.

### Round 47: refining the extra draft data (draft_extra2.py)
93. Against round 46 (core + extra maps, equal weight), 4,606 test maps 2023-26: extra maps weighted 2× (chosen on
    2021-22, where the three weights differ by < 0.0004) +0.0010 (CI +0.0002 to +0.0018, worse); counters shrunk toward
    role-pair rates +0.0005 (worse); hero form within pick slot −0.0001 (CI −0.0005 to +0.0003, Holm p 0.91). Equal
    weighting and plain shrinkage stay; the round-46 candidate is unchanged.

### Round 48: out-of-region test of the draft signal (draft_other_regions.py)
94. Live-model coefficients fitted on the 4 main MPLs, applied unchanged to MPL Cambodia, MENA, LATAM and Brazil
    2023-26 (2,051 maps never used for fitting, simple own-league Elo pre-series chance): the draft helps there too,
    log loss −0.0044 (CI −0.0089 to −0.0001), map accuracy 62.2% → 63.3% (MENA −0.0101, strongest). The round-46
    extra-data candidate: −0.0012 (CI −0.0034 to +0.0008), same direction and size as in the main leagues (−0.0013);
    pooled across the two independent tests about −0.0013 (z ≈ −2.1), but its map accuracy here is lower (62.7% vs
    63.3%). Candidate stays a candidate; the draft signal itself now holds on 6 independent leagues.
95. Off-field crises (separate statements thread, /mnt/project-files/statements_corpus/crises/): 23 dated events;
    next 5 series within 120 days −1.1 pts vs the ensemble (CI −11 to +9; random-date placebo p 0.36). Post-hoc
    'org dysfunction' subset (n 7) −8 pts, CI −20 to +9: a hypothesis only. Closed as a pre-match angle.

### Round 49: value of waiting for the game-1 draft (g1_draft_value.py)
96. 1,743 series 2023-26 (4 MPLs, rolling): the series pick made right after the game-1 draft (before the map is
    played) vs pre-match: accuracy 66.3% → 66.7%, log loss −0.0044 (CI −0.0069 to −0.0019). The G1 draft flips the
    favourite in 5.1% of series and those flips are right 54%. After the draft, 47.7% of series have a side at 65%+,
    and those picks are right 76.3%. Practical rule: wait for the G1 draft before logging a pick; the gain is small
    on average but free.

### Round 50: selective picking (selective.py)
97. Accuracy when only confident picks are made (domestic MPL, rolling, no hindsight). Pre-match: 55%+ → 68.8% on 81%
    of series, 60%+ → 70.8% (64%), 65%+ → 74.2% (49%), 70%+ → 77.7% (36%), 75%+ → 80.4% (24%). Rule 'lowest threshold
    that reached 75% in earlier years' picks 70% from 2022 on: 76.8% right on 37.6% of series (1,035 picks, 2021-26).
    After the game-1 draft the same rule (70%) gives 80.3% on 35.2% (2024-26). 75% overall is out of reach on every
    series, but 75%+ is reliable on the confident third.
    CORRECTION (round 476, after Frenx's audit): two different policies were mixed above. Fixed 70% threshold on all
    series 2019-26: 77.7% on 35.6% (pre-audit) / 77.9% on 35.4% (fixed pipeline, r478). Adaptive rule: 76.8% on 37.6% of
    2021-26 series (pre-audit) / 76.8% on 37.6% (fixed, r478). Neither is accuracy on all matches (65.5%): both abstain on
    close games. See notes/SCOREBOARD.md.

### Round 51: selective picking at internationals (selective_intl.py)
98. 592 MSC/M-series series with the frozen international model (walk-forward): all picks 68.1%; 60%+ → 75.1% on 68%,
    65%+ → 76.6% on 53%, 70%+ → 77.4% on 43%, 80%+ → 82.1% on 27%. Cross-region matchups are easier (72.5% overall,
    65%+ → 80.6% on 59%). The no-hindsight rule (threshold chosen on earlier events) picked 55–60% and scored 73.0% on
    77% of series, a little under 75%. For M8: pick at 65%+ for a ~75% target (60% is the rule's minimum).

### Round 52: draft signal at internationals (draft_intl.py)
99. MSC/M-series maps 2023-26 (766 maps), frozen international Elo as pre-series chance, live coefficients from the 4
    MPLs: draft vs no draft −0.0077 (CI −0.0146 to −0.0013), map accuracy 64.0% → 64.2% (core) / 64.9% (core+extra).
    Extra-data candidate vs core −0.0010 (CI −0.0036 to +0.0018), the third independent test in the same direction
    (main leagues −0.0013, other regions −0.0012). Inverse-variance pooled ≈ −0.0012, z ≈ −2.4 (p ≈ 0.01).
    Decision: adopt core+extra draft statistics in the live tools (draft_helper / live model), as the evidence across
    three independent test sets passes; the pre-match model is untouched.

### Round 53: live tools now use extra-event hero statistics (refit_draft_model.py)
100. picks/draft_helper.py and picks/live_model.py learn hero form and counters from core + extra maps (21,125 maps up
     to 2026-11-15); draft_model.json refitted (form 0.131, counter 1.845; old file kept as
     draft_model_core_only_2026-12-05.json, '--no-extra' gives the old behaviour); live_model.json coefs_with_draft
     updated. Copies refreshed in /mnt/project-files/frenx_vs_model/. Pre-match model unchanged.

### Round 54: recoverable draft data (inline count)
101. Maps dropped by load_maps: core 14,636 usable of 14,908 (188 without picks, 82 without a series date of which only
     3 have picks, 2 without winner); extra 6,489 of 6,977 (442 without picks, 45 without date, none with picks). Only
     3 maps are recoverable, so nothing to test. The id-mpl official games are the same MPL ID maps already in
     Liquipedia (688/725 linked). More draft data must come from tournaments not yet fetched; asked the data thread.

### Round 55: memory lengths with core+extra hero stats (draft_extra_tune.py)
102. Hero half-life 45/90/180 × counter half-life 180/365/730: all within 0.0004 log loss on 2021-22 and 0.0003 on
     2023-26. Chosen 180/730 vs adopted 90/365: −0.0001 (CI −0.0005 to +0.0004). Memory length does not matter; tools
     keep 90/365.

### Round 56: ranked meta vs pro meta, first look (ranked_vs_pro.py; table in /mnt/project-files/ranked_snapshots/)
103. One mlbb.io snapshot (2026-12-05, past day, all ranks) vs pro maps of the last 90 days (1,301 maps, core+extra):
     pro pick/ban presence correlates with ranked ban rate (Spearman 0.36) and pick rate (0.25), not with ranked win
     rate (−0.01); pro and ranked win rates 0.19. Pro staples are often average in ranked (Freya 51.4%, Atlas 50.2%,
     Hirara 50.0% but 67% banned); ranked winners ignored by pros: Argus 57.2%, Khufra 55.2%, Diggie 55.1%.
     Ranked and pro metas overlap only loosely; daily snapshots continue so a patch-start test becomes possible
     (needs a few patches). Liquipedia abbreviations (yz, zx, val, yss, pove) need an alias map later.

### Audit: series accuracy after game 1 (after_g1_audit.py, answering Frenx 2026-12-06)
104. 2,577 Bo3/Bo5/Bo7 series 2019-26 in the 4 MPLs (Bo1 and series without map order excluded from the 3,492):
     model after G1 79.2% vs 'pick the G1 winner' 79.1% (they disagree on 112 series); pre-match 66.6%.
     By league: ID 77.3/77.1 (891), MY 80.3/80.3 (613), PH 79.8/80.2 (827), SG 81.3/80.1 (246). By format: Bo3
     80.1/80.4, Bo5 71.4/68.1 (210), Bo7 72.4/67.2 (58): the model only adds value over the naive rule in Bo5/Bo7.
     Calibration: within ~3 pts except 0.6-0.7 (predicted 65%, actual 73%), slightly underconfident after G1.
     Chronological: rolling-origin (settings from earlier years, ratings updated by day, only earlier days used).
     No free historical MLBB odds archive found (OddsPortal's archive terms forbid automated collection; odds APIs
     are paid), so no bookmaker comparison.

### Round 57: M8 tournament simulation (picks/m8_sim.py, m8_sim.csv)
105. 20,000 Monte Carlo runs of wildcard (2 Bo1 groups + Bo5 bracket, 3 spots), 16-team Swiss (Bo1, Bo3 when
     advancing/eliminating), 8-team double elimination (Bo5, final Bo7), from the frozen international ratings.
     Provisional split (13 highest-rated direct to main stage; real split goes in picks/m8_participants.csv). Title:
     Team Spirit 43%, Aurora Gaming PH 22%, Aurora Gaming 21%, Team Falcons PH 9%, Bigetron/NAVI/Guangzhou ~1% each.
     Caveats: ratings come from team names (M8 rosters still blank), 'Aurora Gaming' and 'Aurora Gaming PH' may be the
     same organisation's two squads, and six teams have no rating history (0 = average of unknown).
106. Round 58 (sim_backtest.py, out_sim_backtest.json): the M8-style simulation run on 8 past events (M4-M7, MSC
     2023-26), ratings frozen the day before each event, title chance among the real knockout teams. Raw ratings are
     overconfident: the knockout favourite averaged 63% title chance and won 2 of 8 (M5 Bren, M6 Fnatic ONIC PH);
     champions were rated 1st-2nd in 6 of 8 fields, but MSC 2024 Selangor (10th) and MSC 2026 Spirit (6th) came from far
     back. Champion log score: raw 1.94-2.01, uniform 2.24, half rating gaps 1.67, per-tournament rating noise sd 150
     1.70 (leave-future-out shrink 1.84). picks/m8_sim.py now adds rating noise (--sd 150 default; --shrink also
     available). M8 title chances fall to Spirit 21%, Aurora PH 15%, Aurora 15%, Falcons PH 11%. Lesson: series odds
     can be fine while tournament odds are too sharp, because a team's rating error repeats in every match it plays.
107. Round 59 (series_uncertainty.py): single international series odds integrated over rating noise (sd chosen on
     pre-2022 internationals = 75). 2022-26 internationals (394 series): LL 0.6160 -> 0.6113, d -0.0046 (tournament
     bootstrap CI -0.0129..+0.0039); cross-region (266): d -0.0058 (CI -0.0205..+0.0058). Accuracy unchanged by
     construction (64.5% / 71.1%). Favourites given 69.2% won 65.2% (cross-region 73.5% vs 71.1%): mild overconfidence,
     same direction as round 58. CANDIDATE, not adopted (CI includes 0); re-check prospectively on M8 with sd 75.
108. Round 60 (season_start_noise.py): domestic version of round 59. Rolling ensemble series p mapped back to an Elo
     gap and averaged over noise sd0*exp(-n/tau) (n = fewer series played this tournament), sd0/tau chosen on earlier
     years (picked sd 100-150, tau 16). Test 2023-26 domestic (1,865 series): LL +0.0010 (CI -0.0006..+0.0026), worse;
     early-season +0.0027, PH +0.0028 and MY +0.0032 (CIs exclude 0, worse). Domestic odds are not too sharp, so no
     change. picks/m8_model.py now also writes bo3/bo5/bo7_p_a_sd75 columns (round 59 candidate) for the prospective
     M8 comparison; the original columns stay the pick-log default.
109. Round 61 (region_evidence.py): is the international overconfidence where cross-region evidence is thin? No, the
     opposite. Test 2022-26 by tercile of prior cross-region series of the two regions: thin evidence favourites given
     69.0% won 69.5% (calibrated); middle 69.9% vs 63.4%; rich 68.8% vs 62.9%. Fitted sd = a + b/sqrt(1+n) picks b=0
     (constant sd 75), so no gain over round 59. Hint: overconfidence grows as evidence accumulates, i.e. later in time,
     which points to regions converging (old offsets/strength gaps too wide), not to missing evidence.
110. Round 62 (region_convergence.py): are regions converging? No. Cross-region calibration by year is noisy, not
     trending (favourites given/won: 2021 72/70, 2023 73/79, 2024 76/68, 2025 70/66, 2026 74/67). Decaying league
     offsets at each new international event helps before 2022 (d 0.6, tune LL 0.5839 -> 0.5797) but hurts 2022-26
     (+0.0086, CI -0.006..+0.023); capping offsets at +-50 hurts significantly (+0.0132, CI excludes 0). Region gaps
     have become more persistent since 2022 (PH +129, ID +79 vs MY -78, SG -170 now), so the full-memory offsets stay.
111. Round 63 (offset_by_seed.py): does one league offset fit all its teams? Yes. In cross-region international
     series (all years), the stronger league's top seed was given 62.4% and won 59.7%; its lower seeds were given 54.8%
     and won 57.2%, so lower seeds are, if anything, slightly under-credited, not over-credited. Applying only part of
     the offset to seeds 2+ is not chosen on pre-2022 data (s = 0); on 2022-26 any positive s is worse. No change.
112. Round 64 (intl_calibration_where.py): where the 2022-26 international overconfidence sits. Already at map level
     (962 maps: favourite given 63.1%, won 60.8%; map logit slope 0.85 in 2022-26 vs 1.05 before 2022), so it is rating
     spread, not dependence between maps. By series: Bo1 68.4/60.0, Bo3 67.9/65.5, Bo5 70.9/71.3; group/Swiss
     68.9/64.2, knockout 70.1/67.9. Knockouts and Bo5 are calibrated; the early, short-format stage is where favourites
     disappoint (ratings of unfamiliar teams most spread then). Series logit scale c chosen pre-2022 = 0.9: test
     -0.0044 (CI -0.0105..+0.0015), same size as sd75 (round 59). One consistent but not significant hint; M8 logs it.
113. Round 65 (stage_debut.py): (1) separate logit scales for group/Swiss (0.95) and knockout (0.6) chosen pre-2022
     are worse on 2022-26 than one scale 0.9 (+0.0066, CI excludes 0): the pre-2022 knockout fit does not carry over.
     (2) Debutant teams (fewer than 3 players with prior international series) are not the problem: series involving
     one were calibrated (given 66.6%, won 68.6%, n 70); the miss is in experienced-vs-experienced group-stage series
     (given 69.9%, won 63.0%, n 216). Debutant-only shrink: -0.0002. Single scale 0.9 stays the best of this family
     (-0.0044, CI -0.0107..+0.0013), not adopted.
114. Round 66 (group_stakes.py + inline check): stakes in international group games. Group stems in sids are too
     fragmented to rebuild standings (no Swiss deciders recovered), so stakes cannot be measured cleanly. What does show:
     a team's first series of the event. 2022-26 openers: favourites given 69.5% won 59.3% (n 113); after 1-2 series
     69.7/66.7; after 3+ 68.3/66.4. But before 2022 openers went the other way (69.0 given, 75.4 won, n 57), so a
     shrink tuned pre-2022 would not pick it up and the pattern is not stable. Logged as a hypothesis for M8 (score
     openers separately); no model change.
115. Round 67 (late_form_carry.py): does end-of-season form make a better starting point for next season? No. Own-
     league Elo per MPL with k multiplied by m in the last L days of each season, scored on every team's first 5 series
     of the next season (2023-26, 746 series). Leaning on late form hurts steadily (m 1.5-3: LL 0.6334 -> 0.636-0.670).
     Leaning away from it (m 0.25-0.5 in the last 4 weeks, chosen on earlier years) is a wash: d 0.0000 (CI -0.0075..
     +0.0075), accuracy 65.7 -> 66.0%. Late-season and playoff results carry no extra signal about next season beyond
     the whole-season rating.
116. Round 68 (imports_start.py): cross-league imports at season start. Only 4.8% of teams' first-5 series involve a
     player whose last team was in another league, so the test is small. Strength-weighted imports (sum of league-offset
     gaps /100, w chosen on earlier years, drifting from -0.1 to +0.25): 2023-26 LL -0.0021 (CI -0.0057..+0.0015);
     plain import counts +0.0002. Direction is sensible (imports from stronger leagues help a little) but not
     significant; the pooled player-carry engine already covers this case. No change.
117. Round 69 (fatigue.py): fatigue. 4,084 series (domestic ensemble + internationals); 42% have one team that
     played more maps in the previous day. That team won 50.0% vs 48.0% expected (no fatigue; if anything warmed up);
     teams whose last series (within 2 days) went the distance won 47.7% vs 49.2% expected. Offset-logistic weights
     tuned before 2023 do not help 2023-26: maps last day +0.00003, last 2 days +0.0003, went-the-distance +0.0008 (CI
     excludes 0, worse). No fatigue effect at pro level.
118. Round 70: summary doc (private doc) updated with a section for rounds
     41-69. Comfort-hero bans were not re-tested: round 30 already tested bans aimed at a team's most-played heroes
     (targeted bans) in the live draft model and found nothing, and round 15 found team comfort picks hurt.
119. Round 71: picks/m8_score.py, the M8 prospective scoreboard. After each M8 day (once the Mac updater has results)
     it scores the frozen pre-event model (m8_teams.csv ratings), the sd75 candidate, score-only odds after game 1, an
     opener flag, calibration bins, and runs score_picks.py on Frenx's picks; writes m8_scoreboard.csv and
     m8_scoreboard_daily.csv to frenx_vs_model. Dry run on M7 (61 series): pre 68.9% / LL 0.6140, sd75 68.9% / 0.6048,
     after G1 85.4% (41 series of Bo3+); openers given 63.5% won 62.5%, later series 71.7% vs 71.1% (calibrated at M7).
120. Round 72 (cold_start.py, cold_start_wide.py): cold-start shrinkage in the draft statistics. draft_features
     already pulls hero form toward 50% with 5 pseudo-games and counter pairs with 3. Grid chosen on 2021-22 test years:
     hero 40 / pair 10 pseudo-games. 2023-26 live map model LL vs adopted 5/3: -0.0011 (series bootstrap CI -0.0018..
     -0.0003); the whole 2023-26 surface prefers stronger shrinkage (best 80/30 -0.0013). CANDIDATE: heroes with few
     recent pro games should count for less. Re-test with the third data layer (round 73) before adopting, since more
     maps change how much shrinkage is needed.
121. Round 73 (draft_more.py, refit_draft_model_r73.py): third data layer (liquipedia_more, 20,239 drafted maps after
     dedupe: S 374, A 4,433, B 10,797, C 3,563, D 1,072). Adding them to hero form/counter statistics adds little: the
     2021-22 choice (all tiers, shrink 40/10) vs adopted core+extra 5/3: -0.0010 (CI -0.0026..+0.0008); S/A/B tiers with
     40/10 tested best (-0.0016, CI -0.0031..+0.0001) but was not the pre-registered choice. The gain is the shrinkage:
     40/10 alone -0.0011 (CI -0.0018..-0.0004), better in 2023, 2024, 2025, flat 2026. ADOPTED in the live tools:
     picks/draft_model.json refit with shrink [40, 10, 3] (coefs 0.0639, 0.916, 0.1508, 0.0796, 0.2431, 2.8802),
     live_model.json synced, draft_helper/live_model read 'shrink' from the json; old file
     draft_model_shrink5_2026-12-06.json. The third layer stays out of the draft stats for now (re-test at M8).
122. Round 74 (promotion_prior.py): promotion prior from lower-tier results. A tier-weighted lower-tier Elo over
     19,083 dated third-layer series, matched to MPL teams in their first season in that league by normalised name:
     238 of 1,594 early-season series have a matched team (127 in 2023-26). Weight chosen on earlier years (0.1-0.3 per
     100 points): 2023-26 LL +0.0009 (CI -0.0005..+0.0026), on matched series alone +0.0051 (worse). Lower-tier form
     does not tell us how a newly promoted team will fare in MPL beyond its players' carried ratings. No change.
123. Round 75 (side_bias.py): rolling side bias. Blue-side map win rate by month (2021-26, 68 months, all layers)
     ranges 45.1-56.8% with sd 2.5 points, about what sampling noise alone gives. Adding side x logit(blue rate over the
     last 30/60/120 days) to the live map model is worse on 2021-22 (fixed side term chosen); on 2023-26 the 60-day
     version is -0.00016 (CI -0.00043..+0.00014). The side edge is small and stable; the fixed term stays.
124. Round 76 (outside_results.py): results between MPL teams outside MPL as extra rating evidence. Only 2-42 third-
     layer series a year (S/A/B tiers) have both teams mapped to current teams of the same MPL. With k x 0.5 (chosen
     every year): 2023-26 all MPL series d 0.0000 (CI -0.0004..+0.0004), first 5 per team -0.00035 (CI -0.0009..
     +0.0001), accuracy 65.7 -> 65.8%. Too little overlap to matter. No change.
125. Round 77 audit (rolling_eval.py rerun, live_audit.py): rolling predictions and evaluation reproduce byte for byte.
     Pre-match: Elo 65.2% / LL 0.6252, ensemble 65.5% / 0.6207 (3,492 series). Live at draft-known states (2023-26,
     4,606 map states): no draft 71.0% series / map 61.7%, LL 0.5571 / 0.6529; round 17 core-only draft 71.7% / 62.3%;
     core+extra 5/3 71.5% / 62.3%; adopted core+extra 40/10 71.7% / 62.8%, LL 0.5531 / 0.6451. Table in
     notes/SCOREBOARD.md.
126. Round 78 (unrated_from_lower.py): rating teams with no international/MPL history from lower-tier results. Lower-
     tier Elo over third-layer series (tier-weighted, names normalised), mapped onto the international scale by a
     regression fitted on rated teams of earlier events. The mapping does not work: among rated teams the slope is
     slightly negative (-0.17 per point at the last event, 120 pairs), because strong teams play few lower-tier events
     and lower-tier Elo mostly measures regional circuits. On 152 series (10 events) with an unrated matched team, the
     mapped ratings are worse than leaving them at 0: accuracy 67.8% -> 57.9%, LL +0.072 (CI -0.011..+0.139). M8
     model unchanged: unrated teams stay at the league-average default and flagged LOW confidence.
127. Round 79 (data, 2026-12-06): M8 stage split from esports.info.bd (checked against pressthegame.com, which agrees on
     the teams it names) in picks/m8_participants.csv: 11 main-stage teams, 8 of 10 wildcard teams; 2 main and 2
     wildcard slots unconfirmed (filled at the league-average default and the weakest rating). Knockout first round Bo3.
     m8_sim (sd 150): Spirit 22%, Aurora PH 15%, Aurora 15%, Falcons PH 11%, NAVI/BTR 5%, Guangzhou 5% (wildcard, 59% to
     reach the main stage). Six teams are still unrated (DreamMax, Aurevia, LYON, Titan, FUT, Yandex).
128. Round 80 (hero_fm.py): a learned hero model (per-hero strength + rank-4 antisymmetric hero-vs-hero matchups),
     refit weekly with time decay on 41,326 unique drafted maps from all three layers (206 hero names), fed to the live
     map model instead of / beside the win-rate form and counter features. Alone it is worse (2023-26 LL 0.6474-0.6509
     vs 0.6455); beside them the 2022-chosen setting (T90, L2 1e-3) is +0.0007 (CI -0.0004..+0.0019); the best on test
     (T180, L2 1e-2) -0.0007, accuracy 62.5 -> 62.7%, chosen after the fact so not credited. Simple shrunk win rates
     already capture what the draft says. No change.
129. Round 81 (hero_alias.py, alias_test.py, m8_cheatsheet.py): Liquipedia writes many heroes with short names
     (valen/valentina, fred/fredrinn, esme/esmeralda, yss/yi sun-shin ...): about 60 aliases of ~45 heroes across the
     three layers. Merging them (hero_alias.canon) changes the live map model by +0.00014 LL on 2023-26 (CI -0.0008..
     +0.0012): better in 2023-24, worse in 2025-26, so no model change (the split names cost nothing measurable). The M8
     draft cheat sheet (frenx_vs_model/m8_draft_cheatsheet.md, copy in picks/) uses merged names for readability:
     strongest heroes (Masha, Marcel, Barats, Valir, Melissa, Kalea), weakest still picked (Gatotkaca, Esmeralda,
     Valentina), and the best answers to the 20 most-picked heroes.
130. Round 82 (intl_bo1_draft.py): live map model (4 MPLs, all years, adopted core+extra draft stats, shrink 40/10)
     applied unchanged to 2023-26 internationals with the pooled intl Elo as pre-match chance. Bo1 maps (n 95): 61.1%
     without draft vs 57.9% with, LL +0.0043 (CI -0.019..+0.030); picks at 60%+ hit only 60-63% either way. All intl
     maps (n 901): 64.0 -> 64.5%, LL -0.0058 (CI -0.0128..+0.0016); 70%+ picks 75.1% (24% of maps) vs 75.6% (27%).
     Game 1 of Bo3+ (n 279): LL -0.0088 n.s. Practical rule for the M8 wildcard Bo1 groups: treat as near coin flips
     (~61%), draft only a mild tiebreak; no model change.
131. Round 83 (tourney_record.py): Swiss standings can't be rebuilt (round 66), so used each team's whole-tournament
     record and residual (wins minus Elo-expected) before each international series, as offset terms on the pooled
     intl Elo logit (fit 2019-21, test 2022-26, n 394). Sign is negative in both periods (residual coef -0.16 pre-2022,
     -0.18 all): teams that over-performed earlier in the event regress, i.e. Elo k=32 over-reacts within a tournament.
     Gain small and not significant: residual -0.0024 LL (CI -0.0061..+0.0012), record -0.0019 (CI -0.0042..+0.0006),
     accuracy unchanged 65.2%. Elimination-state series (a team 0-2+) calibrated (68.0 given, 72.4 won, n 29).
     Consistent with the earlier k16 alternative and international overconfidence (rounds 24, 59, 64); logged as an M8
     re-check, no model change.
132. Round 84 (intl_k_in_event.py): separate Elo speed for a team's first series of an international event (k_first)
     vs later series in the same event (k_in), domestic unchanged. Tuned on 2019-21: best 48/8 (tune LL 0.5707 vs
     0.5808); on 2022-26 (n 394) -0.0017 LL (CI -0.018..+0.013), by year mixed (2022 -0.022, 2023 +0.012, 2024 -0.015,
     2025 +0.002, 2026 -0.002). Every grid cell with k_in < 32 beats the default on test (best 32/16 -0.0040, acc
     66.0 -> 67.0%), so the direction (react fast to the first series, slowly after) is consistent with round 83, but
     the gain is small and noisy. Candidate for M8 re-check (k_first 32-48, k_in 8-16); default unchanged.
133. Round 85 (intl_combo.py): in-event K split (round 84) combined with series-odds rating noise (round 59), 2022-26
     internationals (n 394, same-day grouping). Effects add up roughly: default 0.6194; sd75 -0.0054; KE 32/16 -0.0040;
     KE 32/16 + sd75 -0.0078 (CI -0.024..+0.007); KE 48/8 + sd50 (best on 2019-21) -0.0044 (CI -0.023..+0.012). No combo
     has a CI excluding 0, so nothing added to m8_model.py beyond the existing --sd option. Calibration slope on 2022-26:
     group/Swiss 0.62 (strongly overconfident: a 70% call behaves like ~63%), knockout 0.98 (calibrated). Noise fixes the
     group stage but makes knockouts underconfident (slope 1.21 at sd75), and round 65 showed the pre-2022 stage split
     does not carry forward, so the stage pattern is reported for M8 picking, not modelled.
134. Round 86 (picks/m8_score.py extended): M8 scoreboard now also scores p_roll (pooled Elo updated after each event
     day) and p_ke (in-event k 32/16 + sd75, rounds 84-85 candidate), and splits group/Swiss vs knockout. M7 dry run
     (61 series): pre 68.9% / LL 0.6140, sd75 68.9% / 0.6048, roll 60.7% / 0.5895, ke 62.3% / 0.6014; group
     favourites given 66.8% won 70.2%, knockout given 78.5% won 64.3% (14 series). One event: in-event updating helps
     log loss but costs accuracy on M7, so M8 will decide; frozen pre-event odds stay the pick-log default.
135. Round 87 (transfer_prior.py) CANDIDATE: about 20% of new team keys start at a neutral prior because fewer than 3
     roster-card players have a carried rating. Filling them with players whose latest dated transfer (transfers.csv,
     date before the team's first match) moved them to that team name gives a prior for 48 team keys (24 in 2022-26).
     On those teams' first 5 domestic series (n 145 team-series): LL 0.6267 -> 0.5886 (-0.038, team bootstrap CI
     -0.088..+0.005), accuracy 66.9 -> 71.0%. All 2022-26 domestic series in the pooled engine (n 2,339): LL 0.6285 ->
     0.6260 (-0.0025), accuracy 65.8 -> 66.1%. No leakage by construction (moves dated before the first match; the
     rounds 26/37 nulls were about retention share and mid-season moves, not missing priors). Next: run it inside the
     per-league rolling setup and ensemble with tournament bootstrap before any adoption.
136. Round 88 (rolling_eval_transfer.py, compare_rolling.py, transfer_prior_rolling.py): round 87's transfer fill run
     inside the official rolling setup (rolling_eval.py reproduces out_rolling_predictions.csv byte for byte; only the
     own-league Elo engine swapped, per-year tuning kept). Elo -0.0019 LL (CI -0.0047..+0.0004), 65.2 -> 65.5%;
     ensemble -0.0009 (CI -0.0021..+0.0002), 65.5 -> 65.6%. Years mixed (2022 +0.0015, 2024 -0.0048); best in SG
     (-0.0055) and MY, slightly worse in ID. Audit of 25 filled teams: matches look right (e.g. Bren S9 Coco/Ribo,
     Omega S13 Ribo/E2MAX, RRQ S12 Lemon/R7/Skylar). Not an adopt-candidate yet (CI includes 0, not every year <= 0).
     The pooled-engine gain in round 87 shrinks because per-league engines regress harder. Next: apply the same fill
     to the EB-Kalman season-start prior (the ensemble's other half still uses card players only).
137. Round 89 (rolling_eval_transfer2.py): transfer fill in both halves of the ensemble. EB-Kalman season-start rosters
     get transfer-matched players where fewer than 3 card players have an earlier team (40 team-seasons, 98 players).
     Official rolling setup, 3,492 series: EB-only fill ensemble -0.0003 (CI -0.0011..+0.0006); both halves ensemble
     -0.0010 (CI -0.0022..+0.0002), accuracy 65.46 -> 65.52%; eb_calibrated -0.0005 (CI incl 0), accuracy 65.6 -> 65.3%.
     2022 and 2025 slightly worse. Not adopted: the transfer fill is a consistent small direction (mostly 2020 and 2024)
     but never clears the bar. Kept as rolling_eval_transfer2.py for re-check after the S19 season starts.
138. Round 90 (m8_rosters_transfers.py): rosters from dated transfers for internationals with blank roster cards.
     Backtest on M7, MSC 2025, MSC 2026 (153 series, pooled engine frozen before each event): transfer rosters find
     only ~1/3 of the real players (recall 0.29-0.36, precision 0.58-0.64), because most players stay put and only
     movers appear in transfers. Series LL / accuracy: real roster cards 0.6911 / 69.3%; team-name fallback (what
     m8_model uses now) 0.7121 / 64.1%; transfer rosters 0.7183 / 64.1%; transfer rosters only where no name match
     0.7101 / 64.1% (27 series affected). Lesson: real rosters are worth ~5 accuracy points at internationals, so the
     M8 rerun once Liquipedia fills the player slots matters more than any model tweak; transfers are no substitute.
     For M8 now only DreamMax e-Sports gains a transfer roster (6 players, rating 127 instead of 0); m8_model unchanged.
139. Round 91 (debut_prior.py): prior for unrated teams (fewer than 3 carried players) at internationals. Before 2024
     they under-performed (expected 28.0%, won 21.1%, n 142), so a lower start (c = -50 Elo) is chosen on 2019-23. On
     2024-26 (253 series) it gives -0.0011 LL (CI -0.0036..+0.0022), and on the 100 series that involve an unrated team
     it is slightly worse (+0.0021): recent debutants are calibrated at 0 (expected 43.2%, won 43.0%, n 86). The
     newer unrated teams come from stronger regions than early ones, so the old discount no longer applies. No change;
     M8's five unrated wildcard teams stay at 0.
140. Round 92 (msc_vs_m.py, Frenx's hypothesis): "PH loses at MSC, bounces back at M; MSC winners don't carry it to M".
     (1) PH vs other regions, expected (pooled walk-forward Elo) vs won: all MSCs 76.5 / 77.4% (84 series), all M-series
     75.8 / 78.6% (84). 2022-26: MSC 82.2 / 76.6% (47), M 78.9 / 80.0% (50). The MSC dip is almost all MSC 2026
     (expected 79.7%, won 37.5%, 3 of 8); MSC 2022-25 were on expectation. M-series PH beat expectation slightly
     (+1 to +3 pts), not significant at these sizes. Caveat: some PH teams carry home 'unknown' at MSC (e.g. Bren 2024),
     so a few PH series are missing from the split. (2) MSC champions at the next M won what the model expected:
     ONIC 6 vs 5.4 (M5), SRG 6 vs 6.2 (M6), Team Liquid PH 15 vs 14.6 (M7), RSG PH 1 vs 1.9 (M4). (3) Weighting MSC
     results less for M-series predictions: w=1 (full weight) is best (M-series LL 0.6069; w=0 0.6168, w=0.5 0.6085).
     Verdict: MSC results do carry over to M; the model neither over- nor under-weights them. The PH bounce-back is a
     one-event effect (MSC 2026) plus a small M-series edge. Team Spirit won MSC 2026; its M8 title chance (22%)
     already includes rating noise.
141. Round 93 (intl_name_link.py): home detection is fine where players are known (no MPL team mislabelled by player
     history), but 11 international team keys with an EMPTY roster card started unrated (0, home unknown) although they
     are known MPL teams under another name: MSC 2024 'bren' (= Falcons AP.Bren, PH S13 champion), 'red giants esports',
     'team flash'; M6 'rrq' (= RRQ Hoshi); M7 'srg.og' and 'onic id'; MSC 2026 'onic id'; older airs/evos/smg. Linking
     each to the most recent team key whose name contains it (or vice versa, last 270 days) - a data fix, nothing tuned:
     2022-26 internationals 66.0 -> 68.0% accuracy, LL 0.6194 -> 0.6153 (-0.0042, CI -0.015..+0.006); all years
     68.1 -> 68.4%. Every link checked by hand and correct. This also explains part of round 92's "PH lost at MSC 2024"
     caveat. m8_model already falls back by name, so M8 odds are unaffected; research intl engines and m8_score's
     frozen engine should use the link from now on (NL class). Earlier international rounds (58-66, 82-85, 91-92) ran
     without it; their conclusions are unlikely to flip (they were nulls or small) but numbers shift slightly.
142. Round 94 (picks/m8_score.py with NL; intl_recheck_nl.py): (a) m8_score's frozen, rolling and KE engines now
     include the round-93 name link. M7 dry run: pre 68.9 -> 72.1%, LL 0.6140 -> 0.5847; sd75 0.5783; roll 65.6% /
     0.5605; ke 63.9% / 0.5774; after G1 85.4%. Copied to frenx_vs_model. (b) International candidates rechecked on
     the NL base (2022-26, n 394, base 68.0% / LL 0.6153): sd75 -0.0062 (CI -0.015..+0.003); KE 32/16 -0.0027
     (CI -0.012..+0.007), 68.5%; KE 32/16 + sd75 -0.0075 (CI -0.024..+0.007). Same picture as before the fix: small,
     consistent, not significant. Group/Swiss slope 0.64 vs knockout 0.93 remains, so the "discount group-stage
     favourites" tip stands. All stay M8 re-check candidates.
143. Round 95 (domestic_name_link.py): the round-93 bug in domestic data. 16 MPL team-seasons have an empty roster card
     (MY 11, SG 3, ID 2, PH 0; e.g. Red Giants MY S13, Selangor RG S15, Team Flash SG S7-8, RRQ Hoshi S12) and start
     at average. Linking them by name to their previous season inside the official rolling setup: Elo -0.0000,
     ensemble -0.0002 (CI -0.0015..+0.0011), accuracy 65.46 -> 65.61%; SG -0.0044. Linking every team with < 3 carried
     players (63 team-seasons, mostly real roster rebuilds): ensemble -0.0003 n.s., PH worse (+0.0015). Domestic
     effect is small because per-league Elo regresses strongly at season start anyway and the empty-card teams are few.
     The empty-card link is a correct data fix with no downside, kept as an option for the next rolling refresh;
     no default change now.
144. Round 96 (sim_backtest_nl.py): round 58's title-odds backtest (M4-M7, MSC 2023-26) rerun with the round-93 name
     link. Champion log score by rating-noise sd: 0 2.11, 75 1.95, 100 1.88, 125 1.88, 150 1.86, 175 1.83, 200 1.85,
     250 1.84 (uniform 2.24). The curve is flat from 100 to 250, so sd 150 stays the m8_sim default (no change; 175
     differs by 0.03 on 8 events). The fix moved M7 (Aurora PH now rank 3 of all, SRG.OG rated) but MSC 2024 (SRG rank
     12) and MSC 2026 (Spirit rank 7) remain big upsets, which is what keeps the noise high. M8 sim unaffected (m8_teams
     already rates teams by name). Note: overall log score at sd 150 is 1.86 with the link vs 1.70 without (round 58):
     correctly rating teams like Bren at MSC 2024 made those events' upsets look bigger, so the link improves series
     odds (round 93) but not title odds on these 8 events.
145. Round 97 (sister_orgs.py, Frenx's idea): multi-region organisations (ONIC, EVOS, Geek Fam, Falcons/Bren, RSG,
     RRQ, Liquid, Aurora, ...; org = known org token in the name). Domestic 2022-26: teams with a sister team active in
     another MPL won 57.7% vs 55.8% expected (n 952), a small edge, but as model terms (has-sister, sister strength;
     weights fitted on earlier years) the gain is nil: -0.00004 and -0.0002 LL (CIs straddle 0). Internationals: the
     opposite, sister-org teams won 57.1% vs 59.9% expected (n 140); terms +0.0048 worse (strength) / -0.0003 (has).
     Verdict: sharing an organisation doesn't make a team stronger than its own results show. If shared scrims
     help, the help already shows up in the team's own results, which the rating captures.
146. Round 98 (pressure.py): choking under pressure (idea from Vasiliev et al., JEBO 2024: CS:GO overtime lowers player
     rating ~2% and accuracy ~7%). Domestic Bo3/5/7 maps (6,724; test 2022-26 5,410), live map model plus pressure terms
     refit by year: decider map x favourite logit +0.00015 LL (CI -0.0002..+0.0005), match point / facing elimination
     -0.0001 (CI straddles 0), last third of season incl. playoffs x logit -0.0003 (n.s.). Descriptive 2022-26: favourites
     in deciders won 59.2% vs 60.8% given (n 825; other maps 61.4 vs 61.0); internationals 63.3 vs 62.7 (n 98). Favourites
     facing elimination won only 53.9% vs 59.5% pre-series chance, but that is the in-series score (the underdog is
     ahead, i.e. playing better), which the live model already uses. No choking effect beyond what the score shows.
147. Round 99 (whr.py): Whole-History Rating (Coulom 2008) per MPL season: Bradley-Terry on maps with a Wiener-process
     drift per team-season, season-start prior from the official Elo engine's player carry, MAP refit by Newton after
     every match day, past-only. Tuned (drift, prior variance) per league on 2019-21 (SG 2021-22). Test 2022-26 (2,339
     series): WHR 64.7% / LL 0.6300 vs Elo 65.5% / 0.6252 (+0.0048, CI -0.0022..+0.0120); WHR+EB-Kalman 65.5% / 0.6231
     vs official ensemble 65.7% / 0.6208 (+0.0023, CI -0.0011..+0.0056). Re-fitting the whole season backwards adds
     nothing over a forward filter here, consistent with round 1 (strength is near-constant within a season, so there
     is no hidden trajectory to recover). No change.
148. Round 100 (newcomers_mdl.py, Frenx's MDL/promotion ideas). (a) Teams new to an MPL with mostly unrated players
     (typically promoted from MDL/qualifiers; 137 team-seasons): in their first 20 series they won 38.1% vs 42.7%
     expected in 2022-26 (n 289; all years 39.6 vs 42.9, n 641), so they are overrated by ~4-5 points, i.e. they do get
     "crushed" more than an average start implies. A newcomer discount fitted on earlier years is negative in every
     fold (-0.05 to -0.15 logit) but small: -0.0003 LL (CI -0.0011..+0.0004). Candidate, consistent direction.
     (b) Lower tiers: MDL teams below .500 in one season improve by ~20 points the next season whatever they do
     (regression to the mean: no change 53 teams +19.8 pts); coach+mid change +24 pts (n 3), coach only +13 (n 6), mid
     only -7 (n 4); too few to separate from the mean reversion. Frenx's case is in the data: TEAM FUEGO went 40% in MDL
     PH S7 (coach Aggressive joined Mar 2026 mid-season) to 75% in S8 after adding mid Windelll (Aug 2026), and lost
     the S8 final 1-4 to Team Falcons Academy (2nd). MDL PH finals in the data: S4 Lazy Esports beat RRQ Kaito 4-3;
     S6 AP.Bren x Rough World Era beat RRQ Kaito 4-2 (that roster became Twisted Minds RWE, MDL S7 runner-up). Rounds
     74/78 already found lower-tier ratings don't transfer to MPL (mapping slope negative), which matches (a).
149. Round 101 (tilt.py) CANDIDATE: how the previous map was lost. Domestic Bo3+ maps, live map model (pre-series map
     logit, score difference, side) plus the previous map's duration (core maps.csv, mm:ss; 4,096 maps with a previous
     duration). A team that lost the previous map in a stomp (shorter than 13.3 min, the 25th percentile) won the next
     map only 33.6% vs 50.2% the base model expected (2022-26, n 599); after a long loss (>= 18.9 min) 50.9% vs 49.7%
     (n 930). As a term refit by year: stomp -0.0013 LL (CI -0.0022..-0.0003), better in 2023-26, slightly worse in
     2022; continuous short-margin version -0.0017 (CI -0.0027..-0.0005). Interpretation: a fast win is information
     that the winner is stronger than the ratings say (or the loser tilts); the score alone treats a 12-minute and a
     25-minute win the same. Live-only signal. Next: does it survive alongside the draft terms, and at internationals?
     Frenx's case (round 100 follow-up): Lazy Esports won MDL PH S4 (12-1, final 4-3 vs RRQ Kaito); Der and Shizou
     then joined AP.Bren for MPL PH S15, which went 3-11 (bottom two with Twisted Minds PH 3-12).
150. Round 102 (stomp_robust.py, stomp_coefs.py) ADOPTED as an optional live input. The previous-map short-margin
     term dm = +-max(0,(16-minutes)/4) (+ when team A lost the previous map) tested three ways.
     (a) Domestic, draft-aware live map model (core+extra hero stats, shrink 40/10), refit by year: 2022-26
     -0.0020 LL (CI -0.0032..-0.0006), every year <= 0 except 2024 (+0.0001); maps after G1 -0.0032 (CI excl 0).
     Same with the tool's exact feature build (raw names): no draft -0.0018 (CI -0.0031..-0.0004), with draft -0.0019
     (CI -0.0033..-0.0005), so the stomp term adds on top of the draft. (b) Internationals 2022-26 (pooled NL Elo,
     domestic coefficients): -0.0029 (CI -0.0078..+0.0019), same sign; stomp losers there won 38.7% vs 44.4% expected
     (n 111). (c) Series level after G1: domestic -0.0013 (CI -0.0027..+0.0002), accuracy unchanged (74.6%);
     internationals +0.0007 n.s. With dm in the model the score-difference coefficient falls 0.147 -> 0.055: most of
     the "map winner keeps winning" effect is fast wins; a long close loss carries almost no penalty.
     picks/live_model.py now takes --prev-minutes and --last (A/B); live_model.json has coefs_*_prev_map. Without
     those arguments the tool is unchanged. Example: Bo5 1-1, pre 60%, B just won in 11 min -> A next map 56.6% -> 46.1%.
151. Round 103 (hier_bayes.py, rolling_eval_hb.py) NULL: hierarchical normal-normal season-start prior. Start =
     shrink * n/(n+kappa) * mean carried player rating (partial pooling to the league mean; n = carried players, from 1
     instead of >= 3), roster continuity (share from the modal previous team) as a group-level shrink predictor.
     Tuned on 2019-21 first-5 domestic series: kappa 2, continuity weight 0 (continuity hurt in tuning, as in round 26),
     nmin 1. Test 2022-26 first 5 series: -0.0002 LL (CI -0.0086..+0.0077), acc 65.5 -> 66.0%. Official rolling:
     own-league Elo -0.0014 (CI -0.0051..+0.0022), ensemble +0.0001 (CI -0.0016..+0.0018). Small consistent hint:
     using teams with only 1-2 carried players (nmin 1) beat the >= 3 rule at every kappa > 0 (about -0.002 to -0.003 on
     2022-26 first-5 series), but not enough to move the ensemble. Not adopted.
152. Round 104 (draft_entropy.py) NULL: information theory on drafts (core+extra maps, canon names, 120-day window,
     earlier days only). Team pick entropy (bits) diff as a pre-series term next to the ensemble: +0.0006 LL (CI
     -0.0004..+0.0016), accuracy 66.4 -> 66.0% (1,928 series 2022-26). Draft 'surprise' (mean -log2 frequency of the
     picked heroes vs the team's own history, or vs the field) as a live map term on top of draft + stomp: own
     +0.0010 (CI -0.0001..+0.0021), field +0.0002, both +0.0008; coefficients ~0. Unpredictable/off-script drafts
     neither help nor hurt beyond hero form and counters, and wide hero pools are not a strength signal.
153. Round 105 (methods_audit.py) METHODS AUDIT against pro forecasting practice (proper scoring rules, reliability,
     Diebold-Mariano, multiple testing; e.g. Walsh & Joshi 2024, "should model selection be based on accuracy or
     calibration?" - calibration-selected models earned more than accuracy-selected ones). (1) Multiple testing: ~152
     findings, ~150-300 candidate tests in rounds 1-104. Only the draft terms (r11, p ~1e-6) survive Holm or BH at
     m 152 or 300; stomp (p .003), shrink 40/10 (p .004) and extra-layer stats (p .016) do not. They are small, consistent
     improvements adopted on replication across years, but formally they should be treated as provisional until M8
     confirms them prospectively. (2) Reliability, 2022-26: live map model (draft+stomp) ECE 0.007 (every bin within
     ~3 pts); live series after G1 ECE 0.018 (75% bin underconfident: 75.2% predicted, 79.7% actual); pre-match
     ensemble ECE 0.034 - mostly a constant shift: team1 (listed first) won 54.6% vs 51.8% predicted (same listing
     bias as round 10; round 75 found it unstable to correct). (3) Diebold-Mariano with series-clustered variance
     (2,051 series): draft vs none t -4.8 (p 2e-6); stomp on top of draft t -3.0 (p .003); both vs none t -5.5.
     Process gaps vs pro practice: no market benchmark (no free odds archive, so no CLV), no pre-registration
     (mitigated by fixed rolling years and test-before-adopt), and the M8 log is the first prospective test.
154. Round 106 (veterans.py, Frenx: Chaknu/Edward/Phew). Core events; career start = first roster card; title = on the
     winning card of an MPL/MSC/M tournament's last-day series (proxy; can mislabel placement matches). Terms next to
     the rolling ensemble, test 2022-26 (2,267 series, tournament bootstrap): mean career years +0.0014 (n.s.),
     title-less veteran share (>= 3 years, no title) +0.0008 (coef -0.43, n.s.), past-champion share -0.0021 (CI
     -0.0040..-0.0001, coef +0.30): weak CANDIDATE in the opposite framing - rosters with proven champions beat their
     rating slightly; title-less veterans not distinctly worse. Team-season residual vs veteran share r -0.11 (330
     team-seasons); teams with >= 40% title-less veterans -1.0 pt vs expected (n 30). Examples: Ch4knu's last MPL
     season (S13 Omega) won 21% vs 35% expected; Edward and Pheww are multi-title champions in the data (Blacklist,
     Bren), their late seasons ran close to expectation. Re-check champion share on S19/M8.
155. Round 107 (Frenx: broadcast heart rate) PARKED, no data. Searches found no free published per-player heart-rate
     data from MLBB broadcasts: overlays exist only live/in VODs (wearable sponsor segments, e.g. Garmin Instinct Esports
     launch with Tier One, Pulsoid/ESportsBattle stream widgets), with no stats tables or datasets; VOD extraction is out
     of scope. Literature: Brazilian pros (n 50, CS:GO/R6, decisive international matches; PMC9454608) - winners and
     losers did NOT differ in HRV or stress before the match; differences appear only after the result (winners calmer,
     losers more stressed). LoL case studies (arXiv 2302.14269, Frontiers 2022) show arousal rises in fights/key moments,
     i.e. heart rate follows game state rather than predicting it. Expected value low: the live model already knows the
     score and draft. Revisit only if an organiser publishes per-player biometric data.
156. Round 108 (aging.py, Frenx: Escalera, Benthings, Ribo quit as they got older). Player-tournament team residuals
     (series won minus ensemble expectation, MPL 2019-26, >= 5 series). (a) Within-player trend -1.1 pts per career
     year (CI -1.5..-0.7, 321 players), but the career-year profile is flat (year 0 -2.3, years 1-5 between -0.3 and
     +0.7) except year 6+ (-3.5, n 55); much of the slope is selection/mean reversion (players stay after good seasons).
     (b) Players who left before 2026 (>= 4 MPL tournaments, n 128): last two tournaments -3.2 pts vs +1.6 earlier
     (diff -4.8, CI -6.5..-3.1); active players' "last two so far" also drop -2.2 (selection control), so the extra
     final-seasons decline is ~-2.6 pts - real but only known afterwards. (c) Pre-match term, share of 5+ year players
     (A-B): +0.0062 LL WORSE (CI +0.0022..+0.0114), coefficient -0.13: veteran share does not predict; the rating
     already captures decline as results come in. Examples: Escalera S14 -27 pts, S15 -5; Benthings S10-12 -15/-8/-8;
     Ribo S7-8 -3/-5 after +9/+15 in S5-6. Not adopted.
157. Round 109 (team1_bias.py): team listed first. 2022-26 team1 won 54.6% vs 51.8% predicted, in every league (ID +4.2,
     MY +3.0, PH +1.6, SG +1.6 pts) and phase, mostly Bo3 regular season (54.1 vs 50.9%); playoffs/Bo5 fine (61.1 vs
     60.7%); internationals small (55.8 vs 54.5%, n 394). By year it flips (2021-22 none, 2024-25 +5-6 pts). A
     pooled logit intercept fitted only on earlier years: -0.0013 LL (CI -0.0028..+0.0002), accuracy 65.7 -> 66.1%,
     worse in 2022 and better 2023-26; per-league and last-2-year versions no better. Likely cause: Liquipedia lists
     the higher seed / home slot first in later seasons (not checkable without seed data). Weak candidate: pooled
     intercept (~+0.11 logit) for domestic regular season; re-check on S19. Not for M8.
158. Round 110 (error_anatomy.py): where the rolling ensemble is wrong, domestic 2022-26 (2,339 series; favourites
     66.3% predicted, 65.6% won; upsets carry 58% of all log loss). 28 clusters, tournament-clustered z, BH: only
     domestic Bo1 tiebreakers pass (favourites 50% vs 64.5%, n 32 - same as round 82's international Bo1: treat Bo1
     as near coin flips). Not significant after BH: MPL SG favourites -4.6 pts (z -2.5; known since round 21),
     underdog on a 3-series win streak +8 pts for the underdog (z -1.9 for favourites, n 140; earlier form tests were
     null), 80-90% favourites -4.2 pts (z -1.6). Flat: league ID/MY/PH, phase, year, Bo3/5/7, new teams, rematches
     (either way), favourite after an international event, favourite on a 2-series losing streak. The 25 biggest misses
     have no common tag (mostly 88-97% favourites in MY/SG losing to mid-table teams). Verdict: residual errors look like
     noise rather than a missing pattern, apart from Bo1 and SG; next checks: hot-underdog streak on S19 and M8.
159. Round 111 (margins.py): reframed targets. (a) Exact series score, domestic Bo3/5/7 2022-26 (2,052 series):
     Bo3 sweeps (2-0 either way) happen 58.7% vs 54.2% predicted by independent maps at the pre-series map chance -
     scores are more lopsided than the formula says, because the pre-series strength is uncertain (round 1's
     independence holds only for hindsight strength). Beta-mixed map chance (kappa 10, tuned 2019-21): exact-score LL
     -0.0041 (CI -0.0094..+0.0010); 'momentum' shift tuned at the grid edge (+0.3 logit) -0.0028 n.s. Series winner
     probabilities are unchanged by design. Practical: for exact-score picks, use the beta-mixed version (more 2-0s).
     (b) Map length (5,402 maps, mean 16.9 min, sd 4.5): strength gap, league and both teams' 180-day pace explain
     R2 0.008 out of sample, same as the league mean alone; bigger strength gap -> slightly shorter maps (-0.32 min per
     logit unit). Team pace does not predict the winner beyond the rating (+0.0002 LL). Map length is mostly
     unpredictable before the draft; its value is as a live signal (round 101-102 stomps).
160. Round 112 (draft_game.py): game theory of drafting. Literature: MCTS drafting (Chen et al. 2018 "The Art of
     Drafting", arXiv 1806.10130; JueWu-Draft arXiv 2012.10171) treats the draft as a two-player zero-sum
     extensive-form game whose value is the predicted win rate; "Lost in Draft" (UiA 2021) finds pick-order effects in
     MOBA drafting. No pick-order field exists in our data (maps.csv has picks/bans only; role order from 2023), so
     first-pick/last-pick value can't be measured directly (side = first pick, round 12: null). Best-response gap per
     draft (role slot pools of the 30 most-picked heroes, minus bans and picks; value = hero form + counters vs the
     5 opposing picks): mean 1.34 logit units per team; the team with the smaller gap won 55.1% (4,211 maps
     2023-26). As a live term alone it carries the draft signal (-0.0067 LL, CI -0.0105..-0.0028) but adds nothing on
     top of form + counters (+0.0003): "value left on the table" is the same information as draft quality. No change.
161. Round 113 (forecast_lessons.py): forecasting-competition lessons (M4/M5: combinations of diverse methods win and
     simple methods are robust; Good Judgment/Satopaa et al. 2014: extremize aggregated forecasts when members share
     information). On the rolling ensemble 2022-26 (2,339 series): earlier years always want the opposite of
     extremizing (logit factor 0.84-0.90 pooled, 0.6-0.94 per league = the model is a bit overconfident), but applied
     out of sample it does nothing (pooled -0.0004, per league +0.0009, both n.s.; same lesson as rounds 9 and 21).
     Third member (Kalman) in an equal logit mean: -0.0005 n.s., accuracy 65.7 -> 66.1%; median of three -0.0011 n.s.;
     probability vs logit averaging identical. Our members are too similar (all rating filters on the same results)
     for combination gains; a genuinely different information source is what would help. No change.
162. Round 114 (familiarity.py): team familiarity (Berman, Down & Hill 2002 - NBA teams with more shared experience win
     more beyond talent; Huckman & Pisano 2006 - surgeon/team familiarity). Roster cards (no per-map lineups): average
     maps previously played together over all player pairs on the card. Pre-series term log1p(shared maps) A-B next
     to the rolling ensemble 2022-26 (2,267 series): -0.0015 LL (CI -0.0032..+0.00004), coefficient +0.10 (more
     shared experience -> slightly better than the rating); share of 'new' pairs -0.0007 n.s.; both -0.0013 n.s.
     Residuals: veteran cores (60+ shared maps) +1.0 pt, new rosters -0.9 pt (se ~1.2-1.5). Borderline candidate that
     points the same way as round 106's champion share (experienced, proven cores slightly beat their ratings);
     re-check jointly on S19 before adopting.
163. Round 115 (lanes.py): lane matchups as a unit (role-ordered picks from 2023; slot-vs-slot hero win rates, 365-day
     decay, shrink 10/20/40, core+extra maps). On top of form + team-wide counters + stomp, rolling 2024-26 (4,211
     maps): +0.0004/+0.0004/+0.0004 LL (all n.s., none better in any year). Replacing team-wide counters with lanes:
     +0.0001..+0.0003 vs form only, while team-wide counters give -0.0009 there. Confirms round 14: matchups act
     team-wide, not lane by lane (MLBB lanes rotate and roam). Role-strength part (b) skipped - lane signal absent.
164. Round 116 (core_index.py, notes/PREREGISTERED_S19.md): experienced-core index = mean of z-scored champion share
     (r106) and log shared maps (r114), z-stats from 2019-21, coefficient fitted 2019-23 (+0.099 per index unit):
     2024-26 out of sample -0.0030 LL (CI -0.0063..+0.0004, one-sided p 0.04; 2024 -0.0025, 2025 -0.0041, 2026
     -0.0023; 1,347 series). Encouraging but not clean (components picked after seeing 2022-26), so it is frozen with
     six other open candidates in notes/PREREGISTERED_S19.md with a fixed pass rule (one-sided p < 0.05 on S19/M8,
     no refitting). Methods note there on forking paths (Gelman & Loken 2013).
165. Round 117 (streaks.py): survival analysis of streaks (542 domestic team-seasons 2019-26, 6,984 team-series,
     rolling ensemble as offset). Hazard terms: on a 3+ win streak -0.13 logit (CI -0.28..+0.04; won 62.2% vs 64.2%
     expected - slight regression, not significant), on a 3+ loss streak -0.07 (n.s.), first series after a team's
     first loss following 4+ wins +0.00 (won 62.6% vs 62.0%) - no 'floodgates'. Longest win streak per team-season vs
     2,000 independent-series simulations: real 3.59 vs simulated 3.44; PIT mean 0.497 (se 0.013) and flat quintiles
     (19-22% each). Streaks are what independent series with these probabilities produce: no hot hand, no
     floodgates (consistent with rounds 3 and 31). No change.
166. Round 118 (network_centrality.py): network science. Teammate graph from roster cards (core events; 1,316 players;
     edge weight = shared tournaments), PageRank recomputed before each tournament from earlier tournaments only.
     Team value = mean log PageRank of its card. Term (A-B) next to the rolling ensemble 2022-26: -0.0015 LL (CI
     -0.0048..+0.0020), teams' first 5 series of a tournament -0.0033 (CI -0.0087..+0.0019); coefficient +0.12 per
     sd. Direction matches the experience family (r106 champions, r114 familiarity): well-connected, long-circuit
     players slightly beat the rating, most at season starts - but not significant and largely the same information.
     'Talent-pipeline orgs' part not run (needs org-level transfer flow; low prior after this null). No change.
167. Round 119 (ban_phases.py): ban phases (positions 1-3 = phase 1, 4-5 = phase 2, per the video-data thread's
     order check; maps with 5+5 bans, 2023-26, 4,603 maps). Per phase: comfort denial (log1p of the opponent's
     365-day pick count of the banned heroes) and meta denial (logit hero form of the banned heroes), A-B. On top of
     draft + stomp, rolling 2024-26: phase-2 comfort +0.0004, phase-2 form +0.0003, phase-1 comfort -0.0000, phase-1
     form +0.0001, all four +0.0006 (all n.s.; coefficients ~0). Who bans what (in either phase) adds nothing once
     the picks that remain are known - the picks already carry the outcome of the ban phase (consistent with rounds
     12 and 30). No change.
168. Round 120 (core_index_org.py) CAUSAL AUDIT. Working causal graph (observational data only):
     ```mermaid
     graph LR
       Org[Org resources / coaching] --> Roster[Roster quality]
       Org --> Prep[Scrims, draft prep]
       Roster --> Strength[True strength]
       Prep --> Strength
       Exp[Experience, familiarity, past titles] --> Strength
       Roster --> Exp
       Strength --> Rating[Our rating]
       Strength --> Results[Map / series results]
       Luck[Luck, variance] --> Results
       Draft[Locked draft] --> Results
       Prep --> Draft
       Meta[Patch meta] --> Draft
       Side --> Results
       Results --> Rating
       Results --> Title[Titles]
       Results --> Retire[Retire / leave]
       Results --> Roster
     ```
     Biases this exposes in past rounds: r106 title share is a collider-ish proxy (titles = strength + luck), so part of
     its signal is luck already in the rating; r108 'farewell dip' is selection (players leave after bad seasons:
     Results -> Retire), so it cannot be used before the fact - correctly not adopted; r110 hot-underdog and r117
     streaks condition on past results that also update the rating (double counting), hence weak; coach/staff (r5),
     statements (r87), heart rate (r107) and pick order (r112) are unobserved or downstream of Results. Questions the
     data cannot answer: why a team is strong (Org vs Prep vs Roster are not separately observed), and the causal effect
     of any intervention (coach change, roster swap) because changes are chosen in response to results.
     Confounding check: org fixed effect (org's shrunk mean residual in earlier series) vs the experienced-core index,
     coefficients 2019-23, test 2024-26 (1,347 series): org alone +0.0001 (no out-of-sample value); index alone -0.0030
     (one-sided p .04); index given org -0.0028 (CI -0.0059..+0.0001, one-sided p .03). Index and org correlate 0.39,
     but the index keeps its effect after the org control - it is not just 'rich org' in disguise. Pre-registration
     (notes/PREREGISTERED_S19.md) unchanged.
169. Round 121 (venue_crowd.py): venue and crowd. Sourced season table: MPL PH no live audience S5-S9 (COVID; S8
     finale and S9 offline studio without fans; Philstar 2022-08-11 "MPL Philippines welcomes back live audience for
     Season 10"; GMA "no live audience for now" for S9), crowds S3-S4 and S10+. MPL ID no audience S5-S8 (S5 playoffs
     online; S7 offline without fans), S9 audience from week 8 only (excluded), crowds S10+ (ONE Esports/AFK Gaming on
     S9). MY/SG not classified. Results (rolling ensemble, tournament-clustered z, BH over 18 tests): favourites vs
     expectation no different with or without a crowd (PH -1.9 vs -0.6 pts, ID +0.8 vs -1.5, all |z| < 1.1); upset
     excess (actual minus expected log loss) ~0 in both (ID crowd +0.033, z 2.6, not BH-significant). Big-fanbase orgs
     (Bren, Blacklist, ONIC PH, Echo/Liquid, RRQ, EVOS, ONIC) beat expectation by +2.0 pts with crowds and +3.1 without
     (the one BH 'pass', ID no-crowd z 17, rests on only 4 tournaments - a clustering artefact, not a finding): the big
     orgs' small edge does not depend on a crowd, and round 120 showed org history adds nothing out of sample. No
     crowd/home effect; no change.
170. Round 122 (meta_review.py, out_meta_review.json) META-REVIEW of findings 1-169. Each finding hand-classified once
     by information source and outcome (codes in the script, auditable). 122 real tests: adopted 11, candidate 13,
     null 87, worse 11 (plus 32 descriptive facts, 15 tools/audits). Adoption rate by source: draft & heroes 6/29 (21%),
     in-game/live 1/6 (17%), results remix 3/35 (9%; all three in rounds 3 and 58 - nothing since), roster & people
     1/31 (3%; a data fix, not a feature), schedule & context 0/17, external text/rankings/biometrics 0/4. Candidates
     cluster in roster & people (7 of 13, all about -0.001 to -0.003 and frozen for S19). Lesson: (1) pre-match
     accuracy is saturated near 65.5% rolling because every pre-match idea is another view of the same results;
     roster-history ideas land at most a weak -0.002. (2) Every solid gain came from information that exists only at
     draft/game time (hero form, counters, extra draft data, shrinkage, stomp) - live map 61.7 -> 62.8%, live series
     71.0 -> 71.7%. (3) The next gains need either new observations (pick order, ranked hero history, patch numbers,
     prospective S19/M8 data) or better use of draft information, not more remixes of results or context.
     New ranked queue R123-R130 (expected value / cost): R123 leading-meta transfer (hero form from leagues and layers
     that played the same patch earlier, weighted by lead time) - medium / low; R124 pick order: check whether any
     free official source (id-mpl.com match pages, MPL MY site) shows draft sequence, then a last-pick counter test -
     medium-high if found / low to check; R125 ranked hero history from Wayback Machine snapshots of free hero-stat
     pages (robots respected) as patch-start hero priors - medium / medium; R126 patch-notes numbers (per-hero stat
     change size, official notes) to shift hero form at patch start - low-medium / medium (buff/nerf flags were null,
     round 14); R127 integrated live tool v2 (score + draft + stomp + beta exact-score probabilities) with an
     international calibration check - medium for use / low; R128 upper-bound study: how much a perfect draft model or
     perfect pre-match strength would add to live series accuracy, to aim effort - informational / low; R129 S19/M8
     scoring pipeline ready to run the pre-registered tests with no refit - required / low; R130 data ask (needs
     Frenx/permission): per-map lineups PH/MY (MLBBHub written permission or ph-mpl.com allowlist) - low (ID lineups
     were null) / high, ask only if Frenx wants it.
171. Round 123 (leading_meta.py) NULL: leading-meta transfer. Hero form learned only from OTHER leagues/layers (other
     MPLs, internationals, extra-layer events; strictly earlier days; half-life 30 or 60 days) plus a meta-trend term
     (pooled 30-day minus 90-day hero form) added to the adopted live map model (form, counters, stomp). Domestic 6,642
     maps, rolling 2023-26: other30 -0.00017 (CI -0.00074..+0.00043), other60 -0.00011, trend -0.00016, both -0.00017;
     accuracy 62.55% in all; tuning years 2021-22 were worse for every variant (+0.0002 to +0.0033). Internationals
     2022-26 (815 maps): +0.0002 to +0.0003, n.s. Other-league form correlates 0.87 with the pooled form already used;
     its full-sample coefficient is negative (-0.26) next to pooled form, i.e. if anything a league's own recent results
     matter slightly more than other regions'. The meta does not 'arrive' from other leagues in a way the pooled
     90-day form misses. No change.
172. Round 124 (source check, no script) PARKED: no free source of draft pick ORDER was found. Checked:
     (a) every cached Liquipedia page (all three layers' wikitext): map templates carry t1h1-5/t2h1-5 picks (role order
     from 2023), t1b/t2b bans (phase order), team sides, length, MVP, VOD links - no pick-sequence, first-pick or
     phase parameter on any page; (b) id-mpl.com match pages (2 pages fetched politely, 2 s apart): per-player hero
     and box score only, no ban/pick/draft section at all; (c) MLBBHub draft pages (one page viewed): five heroes per
     team and a first-ban summary, no pick sequence, and its draft data is itself taken from Liquipedia (terms forbid
     automated use anyway); (d) mlbb.io: ranked data and a live draft assistant, no pro draft records; (e) Hugging Face
     community dataset (mpl_s14_dataset): heroes by role per game, no order; (f) MPL MY/SG official sites and Moonton
     esports pages did not answer from the cloud (no robots.txt reachable), so nothing could be checked there. Pick
     order is visible only in broadcast VODs, which the video-data thread ruled out (platform terms). The last-pick
     counter test is parked until a free, permitted order source appears. Next: R125 (ranked hero history).
173. Round 125 (ranked hero history) PARKED, network: the Wayback Machine (web.archive.org CDX API) is not on the cloud
     allowlist (proxy refusal; WebFetch also blocked). An allowlist request was raised to Frenx on 2026-12-06 and is
     still open. Patch-note numbers (R126 in the round-122 queue) are blocked the same way: official developer notes live
     on mobilelegends.com (not allowlisted), and the legacy patches.csv has empty hero adjustments in 74/109 records
     (notes/PATCH_RESEARCH.md). Both resume when the hosts are allowed.
174. Round 126 (upper_bound.py) HEADROOM STUDY with hindsight oracles (future data on purpose; ceilings, not models).
     Domestic live map model, 6,642 maps, rolling 2023-26. Map log loss / accuracy: no draft 0.6511 / 61.98%; adopted
     live model 0.6433 / 62.55%; oracle hero strength (each hero's win rate within +-60 days incl. the future, series
     removed) 0.6415 / 62.64%; oracle team strength (tournament map record, series removed) 0.6401 / 62.74%; both
     oracles 0.6387 / 62.83%. Series accuracy after map 1: 74.3% / 74.7% / 75.0% / 74.8% / 74.9%. So the current draft
     terms already capture ~80% of what perfect hero-meta knowledge could add (-0.0078 of -0.0096), and perfect
     knowledge of both team and hero strength would add only ~0.005 log loss and ~0.3 pts of map accuracy on top of the
     live model. Remaining live-model headroom from these kinds of information is small; bigger gains need information
     of a different kind (who plays what in-game, objectives, gold), which free sources do not provide. Informational.
175. Round 127 (exact_score_live.py; picks/live_model.py --exact) TOOL + small Bo3 gain. Exact final series score from
     any live state: next map at the live map chance, later maps either independent at the pre-series map chance
     (current tool) or a Beta 'urn' (true map chance Beta(kappa q, kappa (1-q)), updated by each map played). Kappa on
     2020-22 states: 10 best (1.0736 vs 1.0754 independent), as in round 111. Domestic 2023-26 (4,606 states,
     tournament bootstrap): all -0.0009 (CI -0.0045..+0.0024); Bo3 -0.0026 (CI -0.0052..-0.0002); Bo5 +0.0078
     (CI -0.0020..+0.0172); Bo7 +0.0013 (wide); mid-series states +0.0005; internationals 2022-26 -0.0008 n.s. Bo3
     sweep rate at 0-0: actual 59.0%, independent 53.8%, urn 58.0%. live_model.py gains an --exact flag (default output
     unchanged): Bo3 uses the urn (kappa 10, live_model.json exact_kappa_bo3), Bo5/Bo7 independent maps. The Bo3-only
     split was chosen after seeing the test years, so treat it as provisional until M8/S19. With the urn the Bo3
     exact-score total for A can differ from the series line by ~1 pt (the series line keeps independent maps).
     Copied to /mnt/project-files/frenx_vs_model/.
176. Round 128 (score_preregistered.py) CONFIRMATORY SCORING PIPELINE, ready for S19/M8. Scores, with no refit, every
     frozen item of notes/PREREGISTERED_S19.md on series dated on/after --after (default 2026-12-07): (1) experienced-
     core index, (3) team1 intercept, (4) newcomer discount, (5) hot underdog, (6) Beta-mixed exact scores, plus the
     provisional live-tool items - (2) stomp term with and without draft, draft terms, extra-event hero stats (frozen
     shrink-5 bundle vs core-only bundle), shrink 40/10 (current vs shrink-5 bundle), Bo3 urn (r127). Item 7 stays in
     picks/m8_score.py. Verdict per item: PASS = log-loss gain with one-sided tournament-bootstrap p < .05; under 30
     series / 60 maps -> 'not enough data yet'. Steps for new data are in the script docstring (place snapshot, rerun
     rolling_eval.py, run). Current snapshot: 0 new series (all 'not enough data yet'), as expected.
     Code-path check only, NOT A TEST (--pseudo-after 2026-01-01; these data shaped the candidates and the shipped
     coefficients include 2026): 468 domestic series / 1,414 maps / 10 tournaments; draft terms -0.0051, stomp -0.0054
     and -0.0051, Bo3 urn -0.0087 would 'pass'; core index -0.0026 (p .12), team1 -0.0017, newcomer -0.0003, hot
     underdog +0.0003, extra stats -0.0009, shrink -0.0004 would not. Power warning: one S19 season (~4 leagues, ~450
     series) can only confirm pre-match effects of about -0.004 or larger; the -0.002/-0.003 candidates will likely need
     S19 + S20 pooled (the note's rule allows reporting both; adoption still needs one-sided p < .05).
177. Round 129 (role_experience.py) NULL for roles: is experience in high-impact roles worth more than average roster
     experience? Liquipedia roster cards label roles for only about half of main-roster rows, and the jungler label
     appears only from 2025 (678 domestic series with a jungler on both cards: 227 in 2025, 451 in 2026), so the planned
     2019-23 fit is impossible for role terms. (a) Average roster experience (mean log1p career maps of the 5 card
     players), offset on the rolling ensemble, fit 2019-23 / test 2024-26 (1,347 series): -0.0046 (CI -0.0106..+0.0012,
     one-sided p .07); first 5 series of a team's tournament -0.0113 (p .03). This is the same experience family as the
     frozen experienced-core index (rounds 74, 106, 114, 116) - not a new candidate, and it does not change the freeze.
     (b) Role terms, leave-one-tournament-out inside 2025-26 (12 tournaments): jungler+roamer experience +0.0012, beyond
     average experience +0.0043, same-role experience beyond average +0.0014, other three roles beyond average +0.0038,
     jungler/roamer new to the team +0.0074 (CI +0.0033..+0.0128, i.e. worse). Roamer alone (train <=2023 on 221
     series) -0.0004 with a near-zero coefficient (0.005). No sign that experience in jungle or roam matters more than
     experience anywhere on the roster; role terms only add noise. No change.
178. Round 130 (comebacks.py) NULL: comeback / late-game style, MPL ID official data S9-S18 (1,775 linked maps).
     Winning with fewer kills is rare (6.5% of maps where a team trails in kills); 20.8% of maps last over 20 minutes.
     Persistence of style residuals (rate minus what the team's overall map win rate implies, shrunk): comeback rate
     split-half r 0.32 (87 team-tournaments), next tournament 0.18 (74) - partly strength leaking through a crude
     adjustment; long-map win-rate residual split-half -0.03, next tournament 0.10 (no trait). Predictive value, rolling
     by season (test S12-S18, 527 series): comeback residual +0.0002, long-map residual +0.0002, both +0.0001 (CIs span
     0). Live: next map after a long map (139 test maps) +0.0030 n.s. Consistent with rounds 37 (last-map gold/kills),
     82 (bounce/closing traits) and 85 (pace): how a team wins carries no information beyond whether it wins. No change.
179. Round 131 (formats.py) NULL: tournament format. 3,492 domestic series (rolling ensemble), 38 segment x Bo tests,
     tournament-clustered z, Benjamini-Hochberg: none pass. Favourite actual minus expected: regular season -1.4 pts,
     playoffs +2.1; first vs second+ meeting of a pair -1.0 / -2.4; 8-team vs 10-team leagues -0.3 / -1.1; elimination
     vs non-elimination playoff series +2.0 / +2.3 (no must-win effect); season thirds +1.8 (Bo3 early), -2.5 (mid),
     -2.2 (late). Strongest hint: first playoff round favourites +8.6 pts (121 series, p .025, not BH-significant); a
     logit scale fitted <=2022 (1.25, 55 series) gave -0.015 on 66 test series, but the segment was picked as the top
     p-value and its Bo3 part goes the other way (+0.047), so it is selection noise on top of round 9's playoff slope
     1.16. Format does not change how often favourites win. No change.
180. Round 132 (live_audit_league.py) AUDIT of the shipped live map model (live_model.json, with draft, stomp term when
     the previous map length is known; no refit), 2023-26. By league (log loss / accuracy / calibration slope / ECE):
     PH 0.633 / 63.8% / 1.05 / .015; ID 0.658 / 61.9% / 0.96 / .024; MY 0.636 / 63.2% / 1.04 / .014; SG 0.625 / 65.3% /
     1.18 / .044; internationals (out of sample) 0.637 / 64.9% / 1.31 / .053. By map: G1 0.631 / 65.2% / slope 1.26;
     G2+ 0.644 / 62.6% / 0.98; deciders 0.657 / 61.4% / 0.91. By draft strength (thirds of |draft logit|): weak 64.7%
     (slope 1.26), medium 61.3%, strong 64.2%. So the model looks underconfident on game 1 and at internationals in
     these years - but every recalibration fitted on <=2022 and tested 2023-26 makes things worse: per league +0.0014
     (CI -0.0005..+0.0034), per map number domestic +0.0039 (CI +0.0021..+0.0058, worse every year), internationals
     +0.0067, G1-vs-rest +0.0007. The 2023-26 slopes are not stable across eras (G1 slope was 0.89 in <=2022), so the
     shipped single calibration stays. Stomp coefficient refit per league (descriptive, all years): PH -0.29, ID -0.24,
     MY -0.14, SG -0.84 (200 maps), internationals -0.38 - same sign everywhere, close to the shipped -0.35. No change.
181. Round 133 (pool_depth.py) NULL: hero-pool depth under bans. Per organisation, a 180-day decayed record of its own
     picks gives a top-10 hero pool (value = games x shrunk win rate). Per map (6,251 core maps with bans and pools):
     cut = share of the team's pool value banned by the opponent, depth = top-10 heroes still available, forced =
     share of its picks outside its pool; A-B terms added to the adopted live map model (form, counters, stomp).
     Rolling 2023-26 (4,474 maps): cut +0.0005 (CI +0.0001..+0.0010), depth +0.0005 (CI +0.0001..+0.0008), forced
     +0.0007 (n.s.), all three +0.0015 (CI +0.0003..+0.0026) - all worse; tuning years 2021-22 also worse except
     forced (-0.0010). Internationals 2022-26 (719 maps): +0.0001 to +0.0018, worse. Full-sample coefficients are tiny
     (cut +0.03, depth -0.01, forced -0.08). Losing pool heroes to bans or playing outside the usual pool carries no
     information beyond the heroes' own form and counters - consistent with rounds 44 (comfort), 46 (targeted bans)
     and 119 (ban phases). No change.
182. Round 134 (draft_uncertainty.py) NULL: evidence-dependent draft weights. Per map, nh = log1p(mean decayed games of
     the 10 picked heroes), np = log1p(mean decayed games of the 25 hero pairs) from the adopted core+extra statistics
     (shrink 40/10); terms form x nh, counter x np (centred), with or without nh/np main effects, added to the adopted
     live map model. Rolling 2023-26 (4,606 maps): interactions +0.0005 (CI -0.0005..+0.0014), full +0.0003 (CI
     -0.0010..+0.0017); tuning years 2021-22 also worse (+0.0009 / +0.0026); internationals +0.0015 (CI excludes 0,
     worse) / +0.0007. Full-sample coefficients point the expected way (counter weight rises with pair evidence,
     +2.5 per log unit) but add nothing out of sample: the global pseudo-count shrinkage (round 72-73) already
     discounts thin evidence. No change. (Fresh queue R134-R141 written in the journal.)
183. Round 135 (draft_adaptation.py) NULL: series draft adaptation, game 2+ (4,101 maps; 2,863 test maps 2023-26).
     Terms next to the adopted live model: hero swaps vs the team's previous-map draft (A-B) -0.0002 (CI -0.0007..
     +0.0004); gain of the new draft over the old one against the opponent's new picks +0.0002; previous winner
     repeating its picks +0.0001; all three -0.0001 (CI -0.0011..+0.0010). Tuning years 2021-22 all worse except
     repeat (~0). Internationals (542 maps): -0.0005 / +0.0002 / -0.0002 / -0.0021 (CI -0.0049..+0.0007), no year
     pattern. Full-sample coefficients are small and negative (adapting teams do slightly worse than their draft
     says, if anything). How a draft changed carries no information beyond the new draft's own form and counters -
     same as round 76 (loser adapts). No change.
184. Round 136 (tier_weights.py) NULL: tier-weighted third-layer hero statistics. 20,239 deduped liquipedia_more maps
     weighted by tier (S=A=1; B 0.5/1; C 0/0.25/0.5; D/unknown 0/0.25) next to core+extra maps (weight 1) when
     learning hero form and counters (shrink 40/10), fed to the adopted live map model with stomp. Tuning 2021-22: all
     12 weightings within 0.0005 of core+extra only (0.6681); chosen B 0.5, C 0.5, D 0.25 (0.6678). Rolling 2023-26
     vs adopted core+extra: chosen -0.0004 (CI -0.0013..+0.0005), B1/C0.5/D0.25 -0.0001, B1/C0/D0 -0.0002; only 2026
     leans negative (-0.0011 to -0.0013). Internationals 2022-26: chosen +0.0019 (CI -0.0010..+0.0047, worse 4 of 5
     years). Same conclusion as round 73: lower-tier drafts add nothing measurable to hero statistics, weighted or not.
     No change.
185. Round 137 (hero_flex.py) NULL: hero flex value. Flex = normalised entropy of a hero's pick-slot shares (role
     order from 2023; 180-day decayed counts, core+extra, earlier days only). Terms next to the adopted live map model
     (form, counter, stomp), leave-one-year-out within 2023-26 (4,606 maps): mean team flex (A-B) +0.0002 (CI
     -0.0000..+0.0005), flex x counter -0.0002 (CI -0.0007..+0.0004), both +0.0000; internationals 2023-26 (766 maps)
     +0.0001 / -0.0006 / -0.0006 (CIs span 0). Coefficient on flex ~0 (-0.05); the interaction leans positive (counter
     edges count a bit more when the countering side has flexible heroes) but does not hold out of sample. No change.
186. Round 138 (side_meta.py) NULL: side x meta concentration. Concentration = share of picks taken by the 10 most-
     picked heroes over the previous 60 days (core+extra). Terms next to the adopted live map model: side x
     concentration (standardised) and side x counter. Rolling 2023-26 (4,606 maps): +0.0001 (CI -0.0003..+0.0004),
     +0.0002, both +0.0002; tuning 2021-22 -0.0005 / +0.0001 / -0.0004; internationals 2022-26 -0.0002 / +0.0000 /
     -0.0002 (CIs span 0). Full-sample coefficients ~0 (+0.02 per sd, -0.04). Blue side is worth no more in a
     concentrated meta, and blue drafts are not countered more. No change.
187. Round 139 (notes/LITERATURE_DRAFT_2026-12.md) LITERATURE DIVE: 8 MOBA prediction papers 2018-26 (LoL pro
     paired-comparison 2024-26, MLBB MSC 2025, HoK BPCoach, Dota/LoL draft and player-champion studies). Published
     pro-level numbers match ours: draft-only map accuracy ~56-62%, pre-game Brier ~0.22 (log loss ~0.64) with stable
     shrunk strength + form - the same design as our ensemble; adding end-of-game stats to ratings hurt there too.
     High in-game accuracies (84-88%) use mid-game snapshots we do not have. Almost every feature in the literature
     was already tested here. Untested and feasible: team-specific same-side form (EWMA of a team's blue and red
     results separately) -> round 140. Parked for lack of free data: market odds, ranked player-hero mastery, in-game
     time snapshots.
188. Round 140 (team_side_form.py) NULL: team-specific same-side form (the one untested idea from round 139). Per team
     (name carried across seasons), 90-day half-life, shrunk (k=8) average of map residuals (result minus pre-series
     map probability) overall and on blue/red separately; earlier days only. On the adopted live map model, rolling
     2023-26 (4,606 maps): side-specific form +0.00007 LL (CI -0.00025..+0.00038), overall residual form +0.0005
     (CI -0.0004..+0.0013; fitted coefficient negative = slight mean reversion), both +0.0005. Tuning view 2021-22 all
     worse; internationals 2022-26 (815 maps) 0.0000 / +0.0003. Teams do not carry a side-specific edge beyond the
     league-wide side term; recent over-performance beyond the rating does not persist. Out: out_team_side_form.json.
189. Round 141 (notes/M8_RUNBOOK.md) READINESS: no newer Mac snapshot than mac_update_2026-12-06b; M8 player slots
     still blank. Dry-ran the whole pipeline: m8_model (6 LOW-confidence teams rated 0, the rest name matches with no
     players), m8_sim, m8_score on M7 (p_pre 72.1%, after G1 85.4%), score_preregistered pseudo run (NOT A TEST).
     All run end to end; outputs unchanged (m8_sim.csv restored to the 20,000-sim file). Runbook lists the M8-day
     steps, the post-final scoring and the gotchas.
190. Round 142 (draft_pace.py) NULL: can the locked draft predict map length? Hero pace = decayed (180 d), shrunk (k=20)
     average minute residual from earlier days. Rolling 2023-26 (4,600 maps): fastest-pace fifth of drafts 16.0 min
     vs slowest fifth 17.8 (stomps <13.3 min 26% vs 14%), but most of that is era/league drift: within a league-season
     the correlation is r 0.085 (R2 0.7%), and against the season mean R2 is ~0. Map length stays essentially
     unpredictable before the map (as round 111 found from strength). Win model: pace x map logit +0.0007 LL,
     pace x counter +0.0005, both +0.0013 (all CIs span 0); internationals flat/worse. No use for the stomp term or
     exact scores. Out: out_draft_pace.json.
191. Round 143 (shapley_info.py) DIAGNOSTIC: Shapley split of the live map model's log-loss gain over a coin flip
     (rolling 2023-26, 4,606 maps; gain 0.0499 = LL 0.6433). Shares: strength 69%, draft (form+counters) 17%, stomp
     8%, score difference 3%, side 0%. By league: draft matters most in MPL ID (28%) and SG (21%), least in PH/MY
     (12%); SG also leans on stomp (14%). Internationals 2022-26: strength 56%, draft 18%, stomp 8%, score 7%.
     Score difference alone looks useful (0.006) but is almost all strength in disguise. Hindsight oracles (round 125)
     would add only 0.0046 more, i.e. the model already captures ~92% of what perfect season strength + perfect
     hero stats could give; the remaining ~0.64 LL is outcome noise. Out: out_shapley_info.json.
192. Round 144 (draft_timing.py) DIAGNOSTIC: how much of the draft edge is there with part of the draft? On the adopted
     live map model, rolling 2023-26 (4,606 maps with 5 heroes a side), full draft vs no draft -0.0078 LL. Knowing k
     random heroes per team gives 16% (k=1), 35% (2), 54% (3), 75% (4) of that gain: the edge builds roughly linearly,
     so there is no single decisive pick and most of the value arrives with the last picks. Dropping one role slot
     (Liquipedia role order) keeps 61-88%; slot 3 carries the most (dropping it loses 39%), slot 1 the least (12%).
     Caveat: the 2023 fold uses coefficients fitted on full drafts (no subset rows before 2023). No pick order exists
     in free data, so true phase-by-phase timing cannot be measured. Out: out_draft_timing.json.
193. Round 145 (league_drift.py) WEAK CANDIDATE / NO CHANGE: league offsets over time (NL engine). The PH lead over the
     mean of ID/MY/SG grows every year in the offsets (2022 161 -> 2026 237 Elo points; slope +36/yr) - partly real
     (PH 77.6% cross-region, round 14 of the data thread) and partly accumulation (offsets never decay). Offset
     momentum (extrapolating last event's change) is worse at every k_off (tune and test). Slower offsets k_off 8,
     chosen on 2019-21, beat the current 16 on 2022-26 internationals: -0.0057 LL (CI -0.0144..+0.0020), acc
     67.1 -> 67.4%, but the gain is all 2024-25 (2022, 2023, 2026 slightly worse). Same direction as the round-24
     alternative (off 8). Not adopted; m8_score can show it as a side line if wanted. Out: out_league_drift.json.
194. Round 146 (role_shrink.py) NULL: shrink hero form toward the hero's role-class win rate instead of 50%. Role class
     = modal role-order slot (2023+). Class rates sit within 0.4 pt of 50% (mean |dev| 0.0036, p90 0.0074) because
     every team fields one hero of each role, so the prior is effectively 50% anyway: -0.00004 LL overall (CI
     -0.0001..+0.0001), +0.0001 on the 886 maps with a low-sample hero, internationals +0.00002. Out:
     out_role_shrink.json.
195. Round 147 (coach_draft_style.py) NULL: does a new head coach change the draft, and does a draft-style change predict
     a strength change? 209 team-seasons keeping >=3 players (2019+, 113 with a new head coach). Hero-pick
     Jensen-Shannon divergence vs the previous season, minus the league's meta shift: new coach 0.121 vs same coach
     0.119 (diff +0.002, CI -0.013..+0.016); first-10-map version also ~0. Early style divergence does not predict the
     strength change (+0.02 per SD, CI -0.06..+0.11; strength-change SD 0.67) nor its size. Draft style follows the
     players and the meta, not the coach, in this data. Out: out_coach_draft_style.json.
196. Round 148 (asym_k.py, out_asym_k.json) NULL: asymmetric K in the own-league Elo (upset of a clear favourite K x
     (1+a), expected win K x (1-a)), run through the official rolling_eval.py (a = 0 reproduces
     out_rolling_predictions.csv exactly). Tuning 2021-22 picks a = -0.1 (damp upsets, -0.0055 Elo LL there), but on
     2023-26 it is worse: Elo +0.0018, ensemble +0.0008 (CIs span 0). No a value helps the ensemble on 2023-26
     (+0.0003 to +0.0010). Upsets carry the information the symmetric Elo already gives them.
197. Round 149 (modern_era.py) ROBUSTNESS OK: dropping pre-2022 (or pre-2023) maps from the hero form/counter stats
     makes the live map model worse, not better: from-2022 +0.0008 LL (CI +0.0002..+0.0015), from-2023 +0.0018 (CI
     +0.0005..+0.0033), mostly the 2023 fold where modern stats are thin; on 2024-26 alone both ~0 (+0.0002 / -0.00003).
     Internationals from-2022 +0.0010. Old maps do no harm (90-day hero memory already fades them; 365-day counter
     memory keeps some useful history). Adopted all-history stats stay. Out: out_modern_era.json.
198. Round 150 (standings_sim.py) DIAGNOSTIC: whole-season predictions, MPL PH/ID/MY 2023-26 (21 regular seasons; SG
     skipped for group formats; seasons whose playoff teams are not all in the regular season skipped). Own-league Elo
     frozen at season start, rest simulated 20,000x on the real schedule. Pre-season: Spearman expected vs actual
     series wins 0.43 on average (PH 0.60, ID 0.31, MY 0.36; range -0.24..0.93), mean rank error 1.8 places,
     playoff-qualification Brier 0.184 vs 0.199 for equal strengths (8% better). Worst: ID S16 (Brier 0.42), MY S17,
     PH S14. Halfway: Spearman 0.84, rank error 0.9, Brier 0.090 vs 0.093 equal - by midseason the results already
     played carry almost everything; ratings add ~3%. Rank error is the same for teams with carried ratings (1.86) and
     new/unrated ones (1.92). Note: events()['order'] is per tournament, not global - use list position.
     Out: out_standings_sim.json.
199. Round 151 (reliability_audit.py -> notes/RELIABILITY_2026-12.md) AUDIT: are the shipped percentages honest
     (2023-26, out of sample)? Pre-match series ensemble: 1,865 series, 66.3% right, ECE 0.023, slope 0.95 (CI
     0.83-1.07) - honest overall; 65-70% band slightly overconfident (63.6% won), 85-90% band 82%. By league: PH 1.08,
     MY 1.05, ID 0.84, SG 0.75 (CI 0.52-0.98: SG favourites overrated, as round 21 found). Playoffs 1.16 (n.s.).
     Live map model: 4,606 maps, 62.5% right, ECE 0.006, slope 1.05 (CI 0.96-1.15); every band within ~1 pt except
     80-90% (said 84, won 88). Weakest situations: game 4+ (ECE 0.046) and maps where the pre-series favourite trails
     (59.8% right). Bo3 2-0 predicted 58.3% vs actual 58.9% (all bands within 2 pts). No change; SG note kept.
200. Round 152 (decision_value.py) DECISION VALUE (2023-26, 1,865 series, out of sample): (1) Coverage curve - picking
     only at 60%+ covers 64% of series at 71.7% right; 65%+ 49% at 74.8%; 70%+ 35% at 79.2%; 80%+ 14% at 83.5%.
     (2) Kelly (stake cap 25%) against a fair market priced by own-league Elo alone: +0.0040 log-growth per series
     (CI +0.0002..+0.0081) - the ensemble's edge over plain Elo is real but thin (~+49% bankroll per 100 series in a
     frictionless world; a typical bookmaker margin would likely erase it). Reverse (Elo vs ensemble market) loses. (3)
     After game 1: model 79.4% vs game-1-winner rule 79.1%; they disagree on only 72 of 1,743 Bo3+ series
     (model right 54% there); on confident subsets the two are identical. Practical: for Frenx's pick log / a picks
     site, publish pre-match picks with the 65%/70% thresholds; after G1 the simple rule is as good as the model
     unless the draft is used (live model, round 12).
201. Round 153 (playoff_title_odds.py) DIAGNOSTIC: MPL PH/ID/MY playoffs 2023-26 (24 playoffs, 196 series; bracket
     formats not in the data, so no full title simulation). Champion's rank by Elo frozen at playoff start: #1 in
     12/24, #2 in 8, #3 in 4 - never outside the top 3. By league the top-rated team won MY 6/8, ID 4/8, PH only 2/8
     (PH playoffs are the most open). Top-rated team's chance to win its realised path averaged 47% vs 12/24 = 50% won
     (no sign of overconfidence). Series log loss: frozen ratings 0.603, with rating noise sd 75 0.602, sd 150 0.612,
     ratings updated through the playoffs 0.607 - the domestic playoffs need no extra noise (unlike M-series title
     odds, round 58, where sd 150 was needed). Out: out_playoff_title_odds.json.
202. Round 154 (id_player_elo.py) WEAK CANDIDATE (MPL ID only): player Elo from id-mpl.com per-map lineups (1,734
     maps, S9-S18; team rating = mean of its 5 players; k, season regression tuned on earlier seasons), scored
     pre-series on S11-S18 (463 series that are also in the official rolling ensemble). Using only each team's
     previous lineup (no peeking at the game-1 lineup): player Elo LL 0.6706 vs ensemble 0.6767 (-0.0062, CI
     -0.022..+0.012); 50/50 blend of ensemble and player Elo -0.0062 (CI -0.0138..+0.0028), accuracy 60.3 -> 61.6%.
     With the actual game-1 lineup (known only at the draft) the blend reaches -0.0080 (CI just below 0). Tuned player
     k 16-32 with little season regression (r 0.9-1.0) vs team k 16-24, r 0.5-0.7: players carry strength across
     seasons better than team codes. Not adopted (n.s., and per-map lineups exist only for MPL ID; id-mpl.com pages
     >= 1116 return errors). Recheck on S19 if lineups become available. Out: out_id_player_elo.json.
203. Round 155 (lol_benchmark.py) BENCHMARK: the published LoL pre-game spec (round 139: ridge-shrunk stable team
     strength refit monthly on the last 365 days + EWMA same-side form + side flag; ridge lambda 0.3 tuned on 2021-22)
     against our pre-series map chance on 2023-26 core maps. Game-1 maps (pure pre-match, n 1,743): ours LL 0.6423 /
     Brier 0.2257 / 63.1% vs LoL spec 0.6539 / 0.2311 / 61.6% (ours better by 0.0116, CI 0.004-0.019). All maps with
     score + stomp added to both: ours 0.6511 vs 0.6579 (ours better by 0.0068, CI 0.003-0.011). Our ensemble (player
     carry-over, per-season regression, EB-Kalman) beats the paper's design on MLBB data; their Brier ~0.22 on LoL is
     the same level as ours. Out: out_lol_benchmark.json.
204. Round 156 (box_score_leakage.py) LITERATURE CHECK, Frenx's "90%+ on MPL Malaysia" study: Ardine (2025),
     "Prediksi Hasil Pertandingan MPL Berdasarkan Statistik Individu Pemain Menggunakan CatBoost", UPN Veteran Jawa
     Timur thesis - MPL MY S14 per-player stats, CatBoost, random 5-fold CV, 96.15% / 96.50% tuned; top features
     GPM, tower damage, KDA, taken from the end-of-match statistics of the game being predicted. That is a
     description of the result, not a prediction. Reproduced on MPL ID official box scores (1,771 maps): 'more gold
     wins' alone 97.6%; logistic on same-game gold/kills/deaths/turret 98.9% (random 5-fold) and 99.6% (train S9-14,
     test S15-18). The honest version - the same stats from each team's previous 5 maps, predicting the next map -
     gives 52.9%. Related: MSC 2025 study (JAIC) 84-88% from in-game snapshots, draft-only <=57%. Nothing usable:
     we have no free mid-game snapshots; our live after-G1 model (79-85% series) is the fair comparison.
205. Round 157 (uncertainty_trust.py) NULL: does rating uncertainty tell which pre-match picks to trust? Proxy = series
     the less-experienced team has already played in the tournament. 2023-26: new (0-2) 65.4% right, slope 1.27
     (if anything under-confident - the season-start priors are cautious enough); some (3-6) 66.2%, slope 0.91;
     settled (7+) 66.8%, slope 0.88. Group-specific shrinkage tuned on 2021-22 hurts (+0.0040 LL, CI -0.0001..+0.0078);
     expanding-window tuning +0.0008 (n.s.). Accuracy barely depends on how settled the ratings are, and the ensemble
     already prices the uncertainty. No change.
206. Round 158 (source check, no script) PARKED: official patch notes. www.mobilelegends.com is a React shell; its
     scripts load content from Moonton's API host api.gms.moontontech.com (paths /api/gms/source/, /api/content/
     inner/query/), which is not on the allowlist; api.moba5v5.com and new.mobilelegends.com also blocked. Asked
     Frenx (2026-12-07 09:41 Manila) to add api.gms.moontontech.com; check its robots/terms before any fetch.
     web.archive.org still resets connections (site side). Patch dates already exist in csv_data/patches.csv (round 9).
207. Round 159 (nn_pretrain.py) NULL, Frenx's fine-tuning idea: pretrain a small draft model (per-hero strength + 8-dim
     antisymmetric counter embeddings, numpy/Adam, L2) on all 41,330 deduplicated drafted maps (core 14,631, extra
     6,488, lower-tier 'more' layer 20,211; 138 heroes), time-weighted (180-day half-life), refit every quarter
     2023Q1-2026Q4 on earlier maps only, then fine-tune 3 epochs on core (MPL/international) maps. Inside the live map
     model, rolling 2023-26 (4,606 maps): replacing form+counter with the fine-tuned net +0.0046 LL (CI +0.0013..
     +0.0078, worse every year), accuracy 62.1 -> 61.8%; core-only net (no pretraining) +0.0044 (pretraining adds
     nothing); current + net +0.0004 (n.s.). Draft-only accuracy 54.0% vs 56.4% for the current hand-built terms.
     The decayed, shrunk win-rate statistics beat a learned representation at this data size, matching rounds 80
     (factorisation) and 112, and the literature (round 139). Out: out_nn_pretrain.json.
208. Round 160 (patch_discount.py) NULL. Official patch notes: www.mobilelegends.com fetches them through a signed API
     (Authorization computed with a server key), so not used (no bypass). Existing patches.csv (35 patches with hero
     BUFF/NERF lists, 2019-26) instead. 'Fresh' heroes = changed by a patch in the last 30 days (17% of maps have one,
     0.33 per map). Live map model, rolling 2023-26 to 2026-05-31 (3,935 maps): separate fresh-hero form term
     +0.0003 LL (CI -0.0002..+0.0007; in-sample coef -0.21 vs form 0.36, i.e. a discount that does not generalise);
     since-patch form for fresh heroes +0.0005 (CI -0.0001..+0.0011); buff/nerf count +0.0004 (n.s.). Tuning view
     2021-22 all 0 at W 14/30/60. Same as round 14: the 90-day form already adapts. Out: out_patch_discount.json.
209. Round 161 (upset_draft.py) DESCRIPTIVE. Upset anatomy by draft, rolling live map model 2023-26, favourites >= 65%
     pre-series (2,234 maps, fav wins 67.4%; 729 upset maps). The draft leaned to the underdog on 55% of upset maps vs
     44% of favourite wins, but flipped the live model to the underdog on only 4.5% of upsets (2.2% of fav wins) and
     recovers ~1% of upset-map log loss. When the draft was strongly against the favourite (draft logit < -0.3, 8% of
     maps) they won 57%; strongly for, 74.5%. Series upsets (217): draft favoured the underdog on 56% of their map
     wins; on every one in 35%; never in 23%. Same pattern every league/year (MY weakest). Upsets are mostly not
     visible in the draft; the draft tilts, it does not foretell. Out: out_upset_draft.json.
210. Round 162 (revenge.py) NULL, Frenx-style hypothesis: revenge rematches. Domestic series whose teams met earlier
     in the same season (1,447 in 2019-26; 807 in 2023-26): last meeting's loser won 38.7% vs 38.5% expected (+0.2
     pts, z 0.1). Splits: after a sweep +0.9, after a close series -0.8, rematch within 21 days +2.2 (z 1.1), later
     -0.8; playoff rematch of a regular-season meeting only 14 cases (most playoff meetings follow another playoff
     meeting). Leagues ID -0.2, MY +3.4, PH -1.4, SG +1.5 (all |z| < 1.3). Residual terms on the rolling ensemble
     2023-26: all +0.0000..+0.0003 LL (CIs span 0); tuning view 2021-22 all worse. Neither adaptation by the loser nor
     a lasting matchup edge for the winner: ratings already carry the previous meeting. Out: out_revenge.json.
211. Round 163 (day_slot.py) NULL, Frenx-style: match slot within the matchday. series.csv has minute start times
     (3,162 of 3,492 rolling series). Favourites vs expected by slot: 1st -0.1, 2nd 0.0, 3rd -3.0 (z -1.6), 4th+ -1.4
     pts; by local hour <17h -1.1, 17-20h +0.1, >=20h -2.8 (z -1.1). Teams on their second series of a day (84, rare)
     won 40.5% vs 44.4%. Residual terms on the rolling ensemble 2023-26: fav x first slot +0.0002, fav x late +0.0017
     (helped in 2021-22 tuning, -0.0026, but not after), same-day earlier series +0.0014 (CI -0.0000..+0.0031). No
     slot or time-of-day effect; with round 69 (previous-day maps) scheduling is closed. Out: out_day_slot.json.
212. Round 164 (home_meta.py) NULL, Frenx-style: own-league meta comfort at internationals. hm = mean pick share
     (last 90 days, own league's domestic maps) of a team's 5 heroes, team1 minus team2. Live map model: domestic
     rolling 2023-26 +0.0003 LL (CI -0.0001..+0.0008; on domestic maps it is just 'popular heroes', coef ~0 beside
     form); internationals 2022-26 (815 maps) with domestic coefs 0.0000; intl-only coefficient, leave-one-tournament-
     out, +0.0014 (CI +0.0004..+0.0024, worse; full intl coef 0.004). Residual terciles: low hm 54.4% vs 50.8%
     predicted, high 63.2% vs 65.7% (opposite sign to the idea, n.s.). Teams do not gain from drafting their league's
     meta abroad beyond hero form. Out: out_home_meta.json.
213. Round 165 (lower_bracket.py) NULL (underpowered), Frenx-style: lower-bracket run momentum. Bracket side from
     results (a team that already lost a playoff series and still plays = lower bracket). 256 rolling playoff series,
     36 lower-vs-unbeaten meetings 2019-26: lower team won 38.9% vs 36.0% expected (+2.9 pts, z 0.4); by run length
     0/1/2 wins -30 (n 5) / +6.9 (19) / +5.9 (11); leagues mixed (MY -11, ID +13). Residual terms on the rolling
     ensemble 2023-26: lb +0.0002, lb x run +0.0009 LL (CIs span 0); tuning 2021-22 zero. Too few meetings to see
     anything below ~15 pts; recheck after S19/M8 adds playoffs. Internationals not tested (formats vary).
     Out: out_lower_bracket.json.
214. Round 166 (new_heroes.py) NULL: brand-new heroes. First pro appearance of each hero across all three map layers
     (18 heroes first seen 2023-26). Terms = new heroes (within 30/60 days of first appearance) team1 minus team2 in
     the live map model: rolling 2023-26 +0.0001 / +0.0001 LL (CIs span 0), full coefs +0.02 / -0.02, internationals
     -0.0001 / +0.0002, tuning 2021-22 ~0. New heroes are neither overpowered nor a liability once hero form (shrunk
     to 50%) is in the model. Out: out_new_heroes.json.
215. Round 167 (balance.py) USEFUL DESCRIPTIVE: competitive balance vs predictability, 58 domestic league-seasons.
     Same-season Noll-Scully ratio (spread of series win%) vs model accuracy r 0.75 (0.21 accuracy per NS unit); the
     raw PH lead (+2.2 pts) disappears once balance is controlled (PH -1.3 +- 1.5): PH is easier to predict because
     its seasons are less even (mean NS 1.73 vs ID 1.66, MY 1.56, SG 1.40). But last season's balance does not
     predict next season's accuracy (r 0.19; leave-one-out RMSE 7.4 pts = same as the plain mean). S19 expectation
     (S18 NS regression, 68% band): PH 68.9% (61.7-76.1), ID 65.4 (58.2-72.6), MY 65.9 (58.6-73.1), SG 64.7
     (57.5-71.9). Season-to-season accuracy swings of +-7 pts are mostly about how even the league turns out, not
     model quality; S18's 81% PH is not the new normal. Out: out_balance.json.
216. Round 168 (early_balance.py) NULL: reading a season's balance early. 54 domestic seasons; after the first 21
     days, early Noll-Scully ratio vs rest-of-season accuracy r 0.05; early surprise (ensemble LL minus expected)
     r -0.19. Stretching/shrinking the rest-of-season ensemble logits (fitted on earlier years): constant shrink
     (~0.88) -0.0003 LL (CI -0.0031..+0.0024), by early balance +0.0003, by early surprise +0.0002 (CIs span 0).
     The evenness that drives accuracy (round 167) only shows up late; early weeks are too noisy to use it.
     Out: out_early_balance.json.
217. Round 169 (rivalry.py) NULL, Frenx-style: rivalries. Org = team name without season prefix/suffixes (168 orgs);
     most-played pairs ONIC-RRQ and Alter Ego-ONIC (33 each). Favourites vs expected by earlier-season meetings:
     0: +0.1, 1-4: -3.7 (z -2.6), 5-9: -1.0, 10-19: +1.7, 20+: +5.6 (n 74) pts - not monotone, so no 'familiar
     rivals neutralise gaps' pattern (the 1-4 dip is one of 5 bins). Head-to-head side (n>=5 meetings) won 56.5% vs
     54.4% expected. Rolling 2023-26: fav x log(meetings) +0.0005, shrunk H2H residual +0.0000 LL (CIs span 0);
     tuning 2021-22 no gain. Ratings already hold what the head-to-head record knows. Out: out_rivalry.json.
218. Round 170 (meta_review2.py) REVIEW of rounds 123-169 (47 rounds, 29 tests): adopted 1 (R127 exact-score live
     tool), candidates 2 (R145 intl k_off 8, R154 MPL ID player Elo), null 24, worse 2; 12 descriptive, 3 parked
     (no allowed source), 2 infra. Draft family 0/14 since R123 (current terms saturate it; R143 oracles add 0.005);
     context/schedule/psychology 0/5 here (0/9 counting R140/R157-like), results remix 0/6. Open candidates (8) all
     wait for prospective S19/M8 scoring; none survives BH across ~180 tests. Descriptive rounds gave the most
     usable outputs. Fresh queue R171-R180 in the journal. Out: out_meta_review2.json.
219. Round 171 (slot_draft.py) WEAK CANDIDATE (counters) / WORSE (form): slot-weighted draft, role-ordered picks
     2023-26 (4,606 maps; every variant incl. base trained on 2023+ only, tested 2024-26). Five slot counter terms
     instead of one: -0.0005 LL (lam 10: CI -0.0010..-0.0001, all three years <0; lam 1 CI spans 0). Five slot form
     terms: +0.0036 / +0.0023 (worse, CI excl 0; 2024 trained on 2023 alone overfits). Full 2023-26 slot weights
     (exp, jungle, mid, gold, roam): form -0.04, 0.34, 0.15, 0.61, 0.55 - gold-lane and roam hero form carry the
     signal, exp-lane form none; counters 0.75, 0.23, 1.35, -0.12, 0.43 - mid-lane matchups vs the enemy team matter
     most (cf. R144 slot 3 most informative). Six variants tried, so the counter gain does not survive correction;
     added to the S19 watch list, not adopted. Out: out_slot_draft.json.
220. Round 172 (duration_kernel.py) NULL - adopted stomp term confirmed. Previous-map length kernels in the live map
     model (4,096 maps with a previous map duration): four hinges at 12/16/20/24 min +0.0005 LL (CI -0.0002..+0.0012),
     long-game flag (>22 min) +0.0006, symmetric linear length +0.0012 (worse, CI excl 0); tuning 2021-22 hinge/long
     slightly better but not after. Internationals: hinge -0.0013 (CI -0.0027..+0.0001, n.s.). Only fast losses
     carry information; the simple 16-minute stomp term is the right shape. Out: out_duration_kernel.json.
221. Round 173 (hangover.py) NULL with hints, Frenx-style: champion hangover. 61 flagged team-seasons. Domestic
     champions next season +2.8 pts vs expected (z 1.2; first 21 days +5.7), runners-up +0.2 (early +11.0 z 2.5, rest
     -4.8 z -1.6), MSC/M champions in their next domestic season -4.7 (first 21 days -16.1 pts, z -2.4, n 47; rest
     0.0). Season-long residual terms on the rolling ensemble 2023-26: champ +0.0000, runner-up +0.0006, intl champ
     +0.0007 LL (CIs span 0). The early-season intl-champion dip is one of 9 cells (BH fails) and fades after 3 weeks;
     noted as a hint for S19 (watch the M7/MSC 2026 winners' first S19 weeks). Out: out_hangover.json.
222. Round 174 (repick.py) WEAK CANDIDATE (internationals only): same-hero re-picks inside a series. 60% of later
     maps have a re-pick or 'stolen' hero. Domestic rolling 2023-26: re-pick after win +0.0001, re-pick after loss
     -0.0002, stolen -0.0001, all three -0.0002 LL (CIs span 0; tuning 2021-22 re-pick-after-loss +0.0013 worse).
     Internationals 2022-26 (domestic coefs): re-pick after loss -0.0016 (CI -0.0030..-0.0000, every year <0),
     all three -0.0020 (CI spans 0). Coef +0.05 per hero: a team that sticks with a hero it just lost with does
     slightly better than its draft stats say (conviction / prepared pocket pick). Eight comparisons, so it does not
     survive correction; M8 watch list. Out: out_repick.json.
223. Round 175 (data_audit.py) AUDIT. Maps loaded: core 14,636, extra 6,489, more 20,239. No map appears in two layers
     (same day + same two drafts): 0 cross-layer duplicates, so no double counting in draft stats. Within-layer
     identical drafts: core 7 (6 consecutive maps of one series with all ten heroes repeated, 1 copied between two
     MPL MY S17 series - likely wiki copy errors; none affects results, 7 of 14,636 maps), extra 1, more 30. Maps
     dropped for <5 picks: core 267 (mostly 2022 and undated), extra 487, more 12,297 (lower tiers often list partial
     drafts). Dates: core 5,603 minute-UTC, 1,115 day-only, 178 undated; 'more' has 3,096 undated and some unparsed
     Moscow-time dates. Hero names: 138 after aliasing; leftovers 'zx' (3 MPL ID S18 maps = Zhuxin, alias ADDED in
     hero_alias.py, model-neutral size) and 'js' (2 MPL SG maps, ambiguous, left). Data good enough; nothing re-run.
     Out: out_data_audit.json.
224. Round 176 (rebrand.py) NULL, Frenx-style: franchise-slot sales / rebrands. 543 domestic team-seasons with a
     previous season: 67 renamed with >=3 core players kept, 59 same org name with <=1 player kept. First 5 series vs
     the rolling ensemble: renamed-core +1.4 pts (z 0.5), same-name-new-roster +2.6 (z 0.9), others -1.4. Residual
     terms 2023-26 +0.0001 / +0.0008 LL (CIs span 0). The player-carry season-start prior already follows players,
     not names. Out: out_rebrand.json.
225. Round 177 (draft_tiers.py) DESCRIPTIVE + M8 cheat sheet (frenx_vs_model/draft_agreement_cheatsheet.md): map wins
     of the pre-match favourite by pre-match map chance x locked-draft agreement (live-model draft logit > +0.1 /
     within 0.1 / < -0.1), rolling 2023-26 domestic (4,606 maps) and 2022-26 internationals (815). Domestic: 70%+
     favourite with agreeing draft 83.5% (5% of maps), neutral 75.8%, against 64.9%; 60-70%: 67.6 / 67.8 / 57.6;
     50-60%: 62.8 / 55.4 / 47.9. Internationals: 50-60% favourite with the draft against wins only 40.3% (live model
     still 56% right by flipping); 60-70% 75.0 / 70.6 / 55.0. The draft moves a map by ~10-20 points around the
     pre-match chance; that is what the live model already uses. Out: out_draft_tiers.json.
226. Round 178 (tanking.py) NULL, Frenx-style: nothing to play for. Domestic regular seasons with a known playoff
     size (1,691 rolling series): conservative mathematical locks before each series (409 team-series locked in, 79
     locked out). Locked-in teams won 73.1% vs 76.1% expected (-3.0 pts, z -1.1); locked-out teams 31.0% vs 24.5%
     (+6.5, z 1.3, n 71) - eliminated teams play loose and slightly better, not tanking. Residual terms 2023-26 all
     worse (+0.0006 to +0.0019 LL, CIs span 0). No measurable tanking or 'resting' effect. (First domestic stakes
     test; R66 covered international groups.) Out: out_tanking.json.
227. Round 179 (bo1_side.py) NULL (underpowered): international Bo1 side. MSC/M maps 2022-26 with a recorded side:
     908 (only 93 Bo1). Blue/first side won 54.8% of Bo1 maps vs 51.7% model-expected, and 50.7% vs 50.5% in Bo3+.
     By event (Bo1): M4 60%, M6 50%, M7 65%, MSC 2024 33%, MSC 2026 56%. Leave-one-tournament-out terms on the live
     model: side x Bo1 +0.0001, side x counter x Bo1 +0.0001, both +0.0003 LL (no gain). Too few Bo1 maps with sides
     to see a ~3-point edge; recheck with M8 wildcard/Swiss Bo1s. Out: out_bo1_side.json.
228. Round 180 READINESS: no newer Mac snapshot than mac_update_2026-12-06b and no new data-thread ZIP, so S19/M8
     scoring cannot run yet. Wrote frenx_vs_model/S19_M8_watchlist.md (7 frozen tests + 5 watch items + S19 accuracy
     bands + M8 aids). Fresh queue R181-R190 in the journal.
229. Round 181 (pyth_luck.py) NULL, Frenx-style: Pythagorean luck. Luck-to-date = series wins minus wins expected
     from the team's map win share so far (binomial Bo3/5/7 conversion), shrunk by n+5. Rolling ensemble 2023-26
     (1,743 series): term -0.0003 LL (CI -0.0012..+0.0005); full coef +0.68 (close-series winners keep winning
     slightly, no regression), tuning 2021-22 +0.0001. Season level (213 org pairs): last season's luck vs next
     season's residual r -0.05. Close-series records are neither a skill the ratings miss nor luck they over-reward.
     Out: out_pyth_luck.json.
230. Round 182 (final_pedigree.py) NULL, Frenx-style: grand-final pedigree. 73 finals 2019-26 scored (59 domestic on
     the rolling ensemble, 14 MSC/M via NL engine; favourite won 60.3%). Side whose players had played more earlier
     finals: won 53.6% vs 56.3% expected (-2.7 pts, z -0.5); org with more earlier finals: 47.4% vs 57.3% (-9.9, z
     -1.7, n 57) - if anything first-time finalists slightly overperform ('hunger'), not significant. Leave-one-out
     terms: player experience +0.0127 LL (worse), org experience -0.0052 (se 0.032, noise). Finals experience adds
     nothing beyond ratings; consistent with R106/R116 being weak. Out: out_final_pedigree.json.
231. Round 183 (import_coach.py) NULL, Frenx-style: import coaches. 430 team-seasons with a head-coach nationality
     flag (half of staff rows have none). Domestic, team with a foreign head coach vs expected: +0.9 pts (n 582, z
     0.5); Filipino coach on a non-PH team -0.4 (n 231). Rolling 2023-26 terms +0.0004 / +0.0001 LL (CIs span 0).
     Internationals: too few matched cases (import 13, PH coach abroad 22; both below expectation, z -2.6 / -1.9,
     tiny n). Coach nationality adds nothing; with R5/R147 the coach family is closed. Out: out_import_coach.json.
232. Round 184 (pool_depth.py) NULL: hero-pool depth in long series. Effective hero pool (exp entropy, last 60 days,
     core maps by org) for 2,707 rolling series. Deeper-pool side vs expected: Bo3 +0.7 pts (n 1,881), Bo5/7 0.0
     (n 260) - depth does not matter more in long series. Terms 2023-26: pool -0.0002, pool x long +0.0001, pool x
     Bo3 -0.0000 LL (CIs span 0). Out: out_pool_depth.json.
233. Round 185 (lineup_variation_check.py) NOT TESTABLE: lineup deviation in all leagues. events() players never vary
     within a season (0 of 615 domestic team-seasons: PH 160, ID 163, MY 185, SG 107) - they are per-season roster
     cards, not per-series lineups. Per-series lineups exist only for MPL ID via id-mpl.com (round 8: -1.5 pts, n.s.).
     No free source with per-series lineups for PH/MY/SG is allowed (ph-mpl.com disallows, MLBBHub terms forbid
     scraping; round 124). Parked. Out: out_lineup_variation_check.json.
234. Round 186 (msc_bound.py) LEAKAGE, NOT ADOPTED: domestic series of teams whose org plays MSC/M within 1-30 days
     after. Flagged teams won 85.3% vs 59.0% expected (n 75, z 4.85; playoffs n 40 +27.8, regular n 35 +24.6), rolling
     2023-26 -0.0043 LL (CI -0.0077..-0.0005). This is selection: the MSC/M slot is decided by those same domestic
     results, so the flag carries future information. A clean test needs a slot fixed before the series; not
     available in the event data. Out: out_msc_bound.json.
235. Round 187 (pool_overlap.py) NULL: hero-pool overlap / ban war. Cosine similarity of the two orgs' 120-day decayed
     comfort pools (core+extra, earlier days; mean 0.69, 2,672 series). Favourites by overlap tercile: low +0.9,
     mid -3.6 (z -2.2), high +0.6 pts - not monotonic. Series variance term logit x overlap: rolling 2023-26 -0.00006
     LL (CI -0.0006..+0.0005), tuning +0.0003. Live map model: mp x overlap -0.0001, mp x ban-war share (23% of bans on
     the shared top-10 pool) -0.0002, form x overlap +0.0008 (all CIs span 0). Out: out_pool_overlap.json.
236. Round 188 (giant_killer.py) NULL: giant-killer persistence. Per org and domestic tournament, underdog residual
     (won - p when p < .5). Consecutive tournaments: r -0.04 (278 org pairs, >=3 underdog series each); favourite
     residual r 0.01 (263). Underdogs with prior giant-killing +2.7 pts (n 806, z 1.6), prior flops -2.1 (n 721,
     z -1.3) - a hint, but the shrunken term on logit(ensemble) gives rolling 2023-26 -0.00016 LL (CI -0.0007..
     +0.0003), tuning +0.0005; flat-track-bully term +0.0004. Over-performing as underdog is not a trait.
     Out: out_giant_killer.json.
237. Round 189 (massey_temporal.py + notes/LITERATURE_LUCK_2026-12.md) NULL: literature dive 2 (EsportsBench,
     luck-vs-skill coefficient, temporalized Massey). Temporal Massey on map margins per org (M 80 tuned 2021-22):
     alone 63.1% vs ensemble 66.2% (rolling 2023-26, n 1,865), blend -0.0002 LL (CI -0.0010..+0.0005). Literature
     confirms our setup (Elo-family best on sparse esports data; luck sets the ceiling). Out: out_massey_temporal.json.
238. Round 190 meta-review 3 (rounds 171-189, no script). 15 hypothesis tests: adopted 0, weak candidates 2 (R171
     slot counters, R174 intl re-pick; both on the S19/M8 watch list) + 1 watch hint (R173 intl champions' domestic
     hangover), null 10, leakage 1 (R186), not testable 1 (R185). Products: data audit (R175), draft-agreement cheat
     sheet (R177), S19/M8 watch list (R180), literature notes (R189). Exhausted families: pre-match results remixes,
     people/org stories (coaches, veterans, rebrands, pedigree), schedule/context, draft refinements. Since R123:
     1 adopted in 48 tests. No newer Mac snapshot than 2026-12-06b; ranked snapshots 2 days only. Queue R191-R200
     in the journal: new targets (map duration, stomp chance, exact-score sheet), data quality, M8 readiness,
     source scan, uncertainty intervals.
239. Rounds 191-192 SKIPPED as duplicates (queue check): map-duration forecast and stomp-chance forecast were already
     tested in round 111 (map length unpredictable from strength) and round 142 (draft pace: within league-season
     r 0.085, R2 ~0 vs season mean; stomp share by pace mostly era drift; win-model terms null). No new script.
240. Round 193 (exact_sheet.py) PRODUCT: exact-score sheet (notes/exact_score_sheet.md, copy in frenx_vs_model/).
     Pre-match final-score chances from the favourite's view by band, live tool's --exact method at 0-0 (Bo3 urn kappa
     10). Backtest 2023-26 domestic (rolling, no hindsight): Bo3 bands match within ~5 pts (n 97-299 per band; 70-75%
     favourites swept 50% vs 45%); exact-score LL Bo3 1.2770 vs independent 1.2821 (n 1,538); Bo5 (161) and Bo7 (44)
     too small to judge. Internationals not in the rolling file. Out: out_exact_sheet.json.
241. Round 194 (data_quality2.py, notes/DATA_COVERAGE.md) AUDIT 2. Field coverage by layer/league/year: core MPL
     ID/MY/PH/SG and internationals ~100% for side, duration, picks from 2019 (bans from 2019/2020; ID/MY 2021 bans
     ~60%); gaps: internationals 2022 84%, MPL Brazil 2022 82%, MPL SG 2023 91%, 35 undated MPL SG maps; extra
     89-100%; 'more' (lower tiers) 50-75% with 2,526 undated maps. Rare tokens after canon (68 of ~420k uses):
     'matilda' -> alias to mathilda ADDED (3 maps), 'argus' real hero (34), placeholders tbd/none/unknown/1/t/8
     (21 uses, left), 'hc' (7, IESF Africa), 'js' (3 maps: MPL SG S1, S7 roam slot, MPL KH) - likely Johnson
     (roam slot in role order) but not verifiable from the cloud, left unaliased (no guessing). Model-neutral.
242. Round 195 M8 readiness (no new script): every runbook step re-run on snapshot 2026-12-06b - m8_model.py
     reproduces m8_teams/m8_matrix exactly (6 LOW teams), m8_score.py reports no played M8 series yet,
     score_preregistered.py runs, live_model.py --exact and draft_helper.py work, frenx_vs_model copies identical.
     Gap: watch items have no frozen scorer; runbook now lists the script per item and the --after split to add
     when data lands. Nothing broken.
243. Round 196 (notes/SOURCE_SCAN_3.md) SCAN: no new usable source. MLBBHub now publishes agents.md/llms.txt welcoming
     agents (robots allows public pages, no rate limit) but its Terms (Oct 2026) still forbid automated extraction
     without written permission - still blocked; Frenx's emailed request is the opening. bo3.gg match details behind
     disallowed paths; ridwaanhall API wraps ph-mpl.com (disallowed); Kaggle/HF sets are subsets of Liquipedia.
244. Round 197 (call_bands.py, notes/CALL_BANDS.md) DESCRIPTIVE + NULL: how sure is a quoted chance? Domestic
     2023-26 rolling, favourite bands: every band's 90% bootstrap interval of actual win rate contains the quoted
     value (e.g. 70-75%: quoted 72.4, actual 75.5, 70.9-80.0; 85%+: 89.6 vs 86.3, 80.9-90.8) - calls are good to
     ~+-5 pts. New proxy, member disagreement (sd of elo/kalman/eb_kalman logits): rises with favourite size,
     slope 0.89/0.92/1.02 by tercile; shrink term +0.0005 LL (CI -0.0004..+0.0013) null (R157 games-played proxy
     also null). Out: out_call_bands.json; copy frenx_vs_model/CALL_BANDS.md.
245. Round 198 (ranked snapshot check, tools/mlbbio_snapshot.py fixed): the three saved mlbb.io snapshots (12-05,
     12-06, 12-07) hold identical numbers - all created_at 2026-12-06T03:04Z, 'Past 1 day', rank ALL, 133 heroes -
     and the live page (now redirects to /en/hero-statistics) still served that same data at 2026-12-07 05:38Z. The
     source updates irregularly, so the daily files were duplicates. The tool now skips saving when created_at
     equals the newest saved file's. Effective history so far = 1 distinct day; pro-vs-ranked test postponed until
     >= 10 distinct updates (check again ~2026-12-21).
246. Round 199 (live_anatomy2.py) NULL: live map model error anatomy by state x favourite size x decider, rolling
     2023-26 (4,606 maps, favourite's view). No cell survives BH 10% (17 cells). Largest: level non-decider maps
     (mostly game 1) - small favourites +5.1 pts (z 2.5, but +0.2 in 2023-24, +9.9 in 2025-26) and big favourites
     +4.7 (z 2.6, +6.7 / +3.1); deciders slightly overpriced for favourites (-0.5 to -2.5, n.s.); small favourites
     trailing -5.1 (z -1.8). Same G1-underconfidence R132 found, where every recalibration fitted earlier hurt.
     Score x strength interaction term +0.0003 LL (CI -0.0001..+0.0006). No change. Out: out_live_anatomy2.json.
247. Round 200 MILESTONE meta-review 4 (no script). ~175 tests in 199 rounds: 12 adopted (EB-Kalman ensemble, draft
     form+counters, live series draft, extra-layer stats, shrink 40/10, stomp term, intl name link fix, exact-score
     urn, ...), ~16 frozen/watch candidates waiting for S19/M8, 5 leakage catches, the rest null. Scoreboard vs
     2026-12-05: pre-match 65.2 -> 65.5% (LL 0.6252 -> 0.6207), live series 71.0 -> 71.7%, live map 61.7 -> 62.8%.
     Since round 123 only 1 adoption in ~57 tests: results-only and our draft data are saturated; remaining gains need
     new information (M8 rosters ~Dec 17, M8/S19 results, MLBBHub permission, ranked history). Products: exact-score
     sheet, call bands, draft-agreement cheat sheet, watch list, M8 runbook, data coverage. Queue R201-R208 in the
     journal (non-duplicates checked against this README).
248. Round 201 (matchday_shock.py) NULL: matchday common shock. Domestic 2021-26 (2,756 series, 1,083 league-days,
     2,511 same-day pairs): favourite residuals of different series on the same league-day are not correlated (ICC
     ~0.005; shuffled-day null p 0.45). Earlier same-day results as a live term: rolling 2023-26 +0.0001 LL (CI
     -0.0009..+0.0011), tuning 2022 +0.0017. Upsets do not come in daily waves. Out: out_matchday_shock.json.
249. Round 202 (upset_regime.py) NULL: upset-rate persistence. A league's favourite residual over the previous 7/14/28
     days does not predict the next series (r -0.010 / 0.004 / 0.002, domestic 2021-26). Term rolling 2023-26 (W 28
     tuned on 2022): +0.0007 LL (CI -0.0001..+0.0017); W 7 +0.0001, W 14 +0.0005. No 'chaotic meta' regimes.
     Out: out_upset_regime.json.
250. Round 203 (no script) DOC: research summary Claude Doc (private doc) gained
     "Update, rounds 70-202": scoreboard, adoptions since R69, null families, the two leakage traps (R156, R186),
     products for Frenx, and what comes next.
251. Round 204 (tools/reproduce_scoreboard.py) AUDIT: one command re-runs rolling_eval.py, live_audit.py all40 and
     stomp_robust.py (~21 s) and checks 13 scoreboard numbers: all reproduce exactly, rolling predictions csv
     byte-identical. SCOREBOARD.md notes the stomp term's extra -0.0020 map LL. Nothing changed.
252. Round 205 (notes/LITERATURE_LIVE_2026-12.md) LITERATURE: live/pre-game esports win probability. A 2026 LoL paper
     (arXiv 2609.08060) gets map log loss 0.637 with shrunk strength + side-specific form + first pick; margins hurt;
     models tie Polymarket. Our matching tests were already null (R140 side form, R8-9 margins, R199 deciders).
     New find: Polymarket lists MLBB markets (M7, MSC 2026, MPL series) with a no-auth price-history API, but its
     Terms forbid scraping/automated collection outside the builder program - not used; noted as an option for
     Frenx. No test run.
253. Round 206 (notes/LEARNING_PATH_DRAFT.md) DRAFT: 8-week learning path for Frenx's January study plan using this
     repo's scripts and real results (scoring, ratings, luck ceiling, logistic/live models, leakage traps R156/R186,
     multiple testing, a prospective forecast project). Not sent; to offer in January 2027.
254. Round 207 (picks/s19_preseason.py) TOOL: pre-season standings odds (expected wins, expected rank, P(1st),
     P(top N)) for any MPL regular season, from own-league Elo as of the first series + player-carried ratings for
     new teams, simulating the season's schedule (or a double round robin if the schedule is not out yet). Dry run
     on S18 using only earlier data: Spearman vs actual PH 0.95 (rank error 0.78), MY 0.74 (1.25), ID -0.03 (2.73) -
     in line with round 150. S19 is not in the 12-06b snapshot; the runbook has the command. Copy in frenx_vs_model/.
255. Round 208 meta-review 5 (no script). Rounds 201-207: 2 tests null (same-day upset waves, upset regimes), 5
     products/tools (summary doc to R202, reproducibility script, live-model literature + Polymarket note, January
     learning-path draft, S19 pre-season tool). No new data: newest Mac snapshot still 2026-12-06b, no data-thread
     ZIP since r142, mlbb.io unchanged since 12-06, no MLBBHub reply. Grep of this README shows the remaining ideas
     are re-runs of tested families. PACING: back-to-back 1-minute chaining stops here; rounds continue on the
     6-hourly task with one deep item per run (queue in journal) and a self-wake on 2026-12-17 for M8 rosters.
     Frenx asked for a decision card (can override).
256. Round 209 (ceiling_ci.py, out_ceiling_ci.json) D1 CEILINGS WITH UNCERTAINTY: luck ceiling = accuracy of
     hindsight strength (leave-one-series-out per tournament, 2023-26 domestic), 5,000-draw tournament cluster
     bootstrap. PH 73.8% (90% CI 68.0-79.1), ID 64.1 (61.1-67.0), MY 73.6 (70.8-76.4), SG 67.3 (61.3-73.2). Model
     gap: PH 4.1 pts (2.9-5.5), ID 0.3 (-1.8-2.6), MY 5.8 (1.7-10.0), SG 4.3 (1.0-8.1). PH ceiling credibly above
     ID (+9.6, p .008); PH vs MY equal. Reading: ID is at its ceiling (no headroom - stop tuning ID); PH/MY/SG keep
     4-6 pts, almost all at season starts (round 1). Future gains should target season-start priors in PH/MY.
257. Round 210 (power_table.py, out_power_table.json) D2 POWER TABLE: units needed for one-sided p<.05 at 80% power
     for each frozen S19/M8 test and watch item, from its observed effect and CI (per-unit sd backed out of the CI).
     One S19 + M8 gives only 7-35% power at the OBSERVED effects (less at the true ones, which are likely smaller):
     stomp term 35% (needs ~2,000 later maps, ~4 seasons), intl-champ early dip 30% (50 series), slot counters 25%,
     core index 20% (2,700 series, ~9 seasons), team1 14%, beta exact 15%, intl sd75/KE ~10% (2,100+ intl series =
     decades of M/MSC), newcomer 9% (23,500), lower bracket 7%. Consequence: an S19 'fail' says almost nothing.
     Added a power addendum to notes/PREREGISTERED_S19.md (definitions unchanged): score each item cumulatively on
     every new season/event with the frozen definitions; adopt when the cumulative prospective one-sided p < .05;
     drop items whose cumulative prospective estimate has the wrong sign after ~2 seasons. Items needing >20 seasons
     (newcomer, lower bracket, intl Bo1 side, intl sd75/KE) are effectively untestable - retired to 'unknowable'.
258. Round 211 (notes/LITERATURE_CARRY_2026-12.md) LITERATURE: player-value carry across rosters (KenPom/EvanMiya
     preseason projections, PandaSkill LoL ratings, Player Kernel, soccer Transfer Portal, Elo vs Transfermarkt).
     Everything they do is already tested here or needs data we lack (per-player minutes, per-player event stats,
     market values). One untested idea: KenPom's coach-change penalty that grows with the team's previous strength
     (our coach tests were flat effects); rough power ~570 series needed vs ~500-750 available -> queued as R217.
259. Round 212 (picks/m8_viewing_pack.py, picks/M8_VIEWING_PACK.md, copy in frenx_vs_model/) PRODUCT: one line per
     matchup among the top 8 M8 title contenders (28 pairs): map chance, Bo3/Bo5 odds with and without sd75 noise,
     Bo3 exact scores (beta urn kappa 10) and Bo5 exact scores. Provisional (team-name fallback ratings while the
     Liquipedia M8 player slots are blank); rerun after m8_model.py/m8_sim.py when rosters land. Example: Spirit vs
     Aurora PH map 55%, Bo3 58%, Bo5 60%; Spirit vs Falcons PH Bo5 69%.
260. Round 213 (gap_anatomy.py, out_gap_anatomy.json) DESCRIPTIVE: where the model-vs-hindsight accuracy gap sits,
     domestic 2023-26 (each series charged half to each team-season; hindsight LL is unreliable in small tournaments,
     so accuracy is primary). Total gap in series: PH 21, MY 26, SG 12, ID 2. By the team's series index (accuracy
     gap pts): PH 1-5 +6.2, 6-10 +2.5, 11+ +3.6 (48% of the gap in the first 5); MY +6.9 / +7.0 / 0.0 (all of it in
     the first 10); SG +8.3 / -0.9 / -6.2 (all in the first 5). New teams are NOT the problem: returning team keys
     hold 86% (PH), 67% (MY) of the gap (new teams PH +2.8, MY +4.6 vs returning +4.4, +6.6). MY's top tier misses
     most (+7.7 pts). Concentration is moderate: top 10% of team-seasons hold 22% (PH) to 48% (SG) of the gap
     (Gini .55-.74). Reading: the headroom is returning teams whose strength changed over the off-season, read too
     slowly in their first 5-10 series - but faster early updating (R22, R60) and transfer/roster priors (R26, R87-90)
     already failed, so the change is not visible in results or rosters before it shows in play. Worst cases: MY S13
     HomeBois/Red Giants underrated, PH S14 Fnatic ONIC underrated. ('Misjudged quartile' uses hindsight: descriptive.)
261. Round 214 (opening_schedule.py, out_opening_schedule.json) NULL (consistent sign): opening-schedule bias. Teams
     whose first 3 domestic opponents were strong do slightly better than the ensemble expects in series 4-15: per
     1 sd of usable early difficulty (1 - mean model win chance in the first 3 series) +1.0 pts (2019-22, z 0.9) and
     +1.1 pts (2023-26, z 1.4); hard starts (top third) +1.6/+2.2 pts, easy starts -1.3/-1.2. Hindsight opponent
     strength: 2019-22 +0.2 (z 0.2), 2023-26 +2.0 (z 2.2) - unstable. Usable term fitted 2019-22 (+0.30 logit per
     unit difference): 2023-26 -0.0005 LL (CI -0.0018..+0.0008, n 1,387). Small, same direction in both periods
     (ratings over-react a little to expected early losses), but below anything a season can confirm (R210 power:
     ~10k+ series). Not adopted; not added to the watch list.
262. Round 215 (role_change.py, out_role_change.json) NULL: which role changed over the off-season. Roles from the
     players' most common 'pos' in dated transfers (cards are in role order: slot agreement 85-95% where known), else
     card slot; returning team keys only; residual of the rolling ensemble over a team's first 10 series (3,209
     team-series). No role matters: jungler change -0.7 pts (z -0.4; 2023-26 -2.4, z -1.1), roamer +1.6 (z 0.9), exp/
     mid/gold within +-1 pt, 3+ changes -0.1. Usable term (core jgl+roam vs other changes) fitted <=2022: +0.0004 LL
     on 2023-26 (worse, CI spans 0). Caveat: per-role change rates (44-48%) look high, so card-name noise (aliases,
     subs listed on cards) dilutes any effect; the R185 limit (cards are season-level) also applies. Consistent with
     R26/R37 (retention and moves null) and R129 (role experience null).
263. Round 216 (league_regress.py, out_league_regress.json) NULL / mostly DUPLICATE: league-specific season-start
     carry is already in the default - rolling_eval.py tunes Elo k and between-season regress per league and year,
     and round 22 tuned a per-league first-maps K multiplier (worse). New descriptive: the picked regress jumps between
     grid edges year to year (PH 0.5,0.5,0.7,0.9,0.5,0.5,0.9,0.9; SG always 0.9 despite R1 persistence .64 - regress acts
     on carried player ratings, so it is not the same quantity). Elo-only rolling variants vs current: wider grid
     (k 8-64, regress 0.3-1.0) +0.0035 LL 2023-26 (CI -0.0003..+0.0082, worse), all-previous-years tuning window
     +0.0024 (worse), both +0.0029. The year-to-year jumps are noise the 2-year window tolerates; widening or smoothing
     overfits/underfits more. Nothing to change.
264. Round 217 (coach_strength.py, out_coach_strength.json) NULL, opposite of the KenPom prior: does a head-coach
     change cost strong teams more? Teams keeping >=3 players, same league (215 team-seasons, 114 new coach). Strength
     change: changed -0.02 (CI -0.19..+0.16), changed x previous strength +0.06 (CI -0.10..+0.25); strong teams that
     changed coach fell less (-0.25) than strong teams that kept theirs (-0.54) - mean reversion, not a coach cost.
     Residual on the rolling ensemble, first 10 series: changed -2.3 pts (z -1.2), changed x prev strength +1.9 pts
     per sd (z 1.5): strong teams with a new coach +4.0 pts, weak -0.1. Term fitted <=2022: -0.0004 LL on 2023-26
     (CI -0.0014..+0.0006). The coach family (R5, R147, R183, R217) stays closed.
265. Round 218 (model_averaging.py, out_model_averaging.json) NULL: average the Elo (k, regress) grid instead of
     picking one config per league-year. On the 2019-22 tuning years the pick is clearly worse than averaging (Elo LL
     0.6333 vs equal average 0.6254, online Hedge eta 1 / decay .97 0.6244), and BMA's tuned temperature is 0 (= equal
     average): the 2-year pick mostly chases noise. But on 2023-26 (1,865 series) the gain almost vanishes: equal
     average -0.0002 LL (CI -0.0053..+0.0044, acc -0.4 pt), Hedge -0.0011 (CI -0.0055..+0.0029); inside the
     ensemble (logit mean with rolling EB-Kalman; rebuild reproduces the shipped ensemble to 3e-6) both are slightly
     worse (+0.0009, +0.0005). The ensemble already does the averaging that matters (Elo + EB-Kalman), so smoothing
     Elo's own settings adds nothing. Default unchanged.
266. Round 219 (offseason_activity.py, out_offseason_activity.json) NULL: off-season activity. 23,766 non-MPL played
     series (core internationals + extra + more layers, deduped) between a league's previous MPL tournament and the
     next; linked to 357 returning MPL team-seasons by name or >=3 shared registered players. 54% played something
     (median 5 series). Team view, first 10 series: idle teams -1.8 pts vs ensemble, active +0.6 (any-activity
     coef +2.4 pts, z 1.7; same in both periods, z 1.2 each); off-season win rate (shrunk) mixed sign (2019-22 -,
     2023-26 +). Series-level terms fitted <=2022 (only series where both teams are returning and early, n 496)
     get the opposite sign and are worse on 2023-26: any +0.0053 LL (CI +0.0014..+0.0090), win rate +0.0020, both
     +0.0067. A small 'idle teams start slow' pattern exists descriptively but does not survive as a usable term.
267. Round 220 (picks/s19_preseason.py upgraded, copy in frenx_vs_model/) PRODUCT + CALIBRATION: pre-season standings
     now carry 80% bands (wins_lo/hi, rank_lo/hi) by drawing a team rating error each simulation (--sd, Elo points).
     --calibrate checks band coverage on past seasons (tune PH/ID/MY S15-17 + SG S9-11, 110 team-seasons; test S18 +
     SG S12, 35): with no rating error the wins band covers only 51% (test 71%) - schedule luck alone is far too
     narrow; sd 100 -> 71%, sd 150 -> 82% (test 97%); default set to sd 140. Rank bands already cover 83% at sd 0
     (integer ranks, 8-10 teams) and over-cover at sd 140 (96%), so read rank bands as generous. Same CLI; old columns
     kept. Meaning for S19: a team's pre-season rating is uncertain by ~140 Elo (about +-20 pts of map win chance vs
     an even opponent) - the same season-start uncertainty R213 found in the misses.
268. Rounds 221-222 (tools/mlbbhub_fetch.py, tools/mlbbhub_flatten.py, mlbbhub_check.py, out_mlbbhub_check.json,
     notes/CREDITS.md) NEW SOURCE: MLBBHub's public MPL API (mpl.mlbbhub.com/api/v2), now permitted (owner's email
     to Frenx 2026-12-07: free use with credit; robots allows all; no key; 600 req/min). Fetched 425 responses into
     /mnt/project-files/mlbbhub/2026-12-07/: PH S17-18, ID S17-18, MY S17-18 (S17 drafts only), MSL Myanmar S4,
     M8 schedule. Flattened: 352 series, 931 games, 9,310 player-game rows (player, hero, K/D/A, gold, damage,
     damage taken, tower damage, items); team gold/lord/turtle/towers per game for PH; durations for ID and MY.
     Cross-check vs our Liquipedia core: 348/352 series matched, 347 identical scores (1 MY S18 mismatch is a
     same-day name-alias mix-up; 4 ID S17 GEEK playoff series not matched). Pick ORDER is NOT in the API (picks in
     wiki slot order), so the parked pick-order tests stay parked. What is genuinely new: per-map lineups and box
     scores for MY S18 (PH S17-18 and ID were already available) and per-game objective stats for PH. Its main value
     is forward-looking: S19 and M8 per-map lineups for PH/ID/MY as they happen, lifting the R185 limit (cards are
     season-level). Rerun tools/mlbbhub_fetch.py + flatten during M8 and S19 (runbook). Credit: "Data: MLBBHub
     (mpl.mlbbhub.com)" on every output that uses it.
269. Round 223 (notes/LITERATURE_OFFSEASON_2026-12.md) LITERATURE: off-season change. Regression to the mean is the
     main predictable part (Aldous); experts' preseason standings do not beat last season's table (SABR) - matches
     R44/R150. One untested idea: Connelly-style production-weighted returning share (gold/damage share that
     returns, not headcount); MLBBHub box scores give only one season boundary (S17->S18, ~24 team-seasons), so it
     is a data-dependent watch item (PREREGISTERED_S19.md), testable cumulatively from S19/S20.
270. Round 224 META-REVIEW 6 (no script). Rounds 209-223: 0 adopted. Tests 8 null (opening schedule, role change,
     league carry = duplicate, coach x strength, grid averaging, off-season activity; plus R209/R213 descriptive);
     methods/products 6 (ceiling CIs, power table + cumulative-scoring addendum, M8 viewing pack, S19 standings bands
     with calibrated sd 140, two literature dives); new data 1 (MLBBHub API with permission: 931 games with per-map
     players and box scores, no pick order). Scoreboard unchanged (pre-match 65.5%, live series 71.7%, live map
     62.8%). Key lessons: the remaining headroom is season-start strength change of returning teams (R213), which no
     results/roster/coach/activity signal has captured; prospective confirmation needs several seasons (R210). New
     data check: no Mac snapshot after 12-06b, no data-thread ZIP after r142, mlbb.io unchanged, M8 teams not yet
     published (MLBBHub /events/m8 has the schedule only). Queue R225-R232 in the journal.
271. Round 225 (objectives_live.py, out_objectives_live.json; tools/mlbbhub_flatten.py fixed) WEAK, same family as
     the stomp term. DATA FIX first: MLBBHub's PH per-game summaries (gold, kills, lord, turtle, towers) are listed
     blue side first, not in match team order - with team A on red the 'teamA' gold matched the map loser; after
     swapping when team A is red, gold leader = map winner in 96.8% of 341 PH games. Then, PH S17-18 maps after map 1
     (n 209), base = walk-forward season map-rate gap + score + previous-map winner, leave-one-season-out: previous
     map's tower share -0.0059 LL (CI -0.0130..+0.0016), gold share -0.0005 (CI -0.0010..-0.0000), lord -0.0021,
     turtle -0.0018, all four -0.0104 (CI -0.0223..+0.0011). A dominant previous map (towers, gold) carries forward,
     which is what the adopted stomp term (R101-102: fast wins) already encodes; with only 209 maps this cannot
     separate from it. Watch item: previous-map tower/gold share in the live model on S19 + M8 per-game data,
     scored cumulatively with the stomp term in the base.
272. Round 226 (hero_boxscore.py, out_hero_boxscore.json) NULL: hero strength from box scores (MLBBHub players,
     PH/ID/MY S17-18, 924 maps with full lineups). Walk-forward per hero: shrunk win-rate form vs shrunk damage share
     within its team. Leave-one-season-out: hero win-rate form over season map-rate strength -0.0031 LL (CI
     -0.0070..+0.0008; same direction as the adopted draft form, small sample); damage share on top +0.0000, alone
     +0.0002. Damage share describes the hero's role (mages/marksmen deal damage whether they win or not), not its
     strength - as R8 found for players. Box scores do not improve hero priors.

273. Round 227 (picks/m8_live.py) TOOL: M8 live poller. Polls MLBBHub /live (ETag, >= 60 s apart), fetches
     /matches/{id}, and prints teams, Bo, score, pre-series odds (picks/m8_matrix.csv by normalised team name, 50% with a
     warning otherwise) and live odds with exactly live_model.py's arithmetic (score, next-map side, previous-map
     minutes when durationSec is set, locked draft when 5+5 picks are present, exact-score chances). --once found no
     live games (next M8 slot 2026-12-17 12:00 UTC); --replay on an S18 PH match matched live_model.py's CLI to the
     decimal. Runbook step 3c. Copy in frenx_vs_model/. Credit: Data: MLBBHub (mpl.mlbbhub.com).

274. Round 228 (m8_live_replay.py, out_m8_live_replay.json) PIPELINE CHECK of picks/m8_live.py on all 208 MLBBHub S18
     matches (PH/ID/MY, 557 maps; 553 with 5v5 drafts, 384 with durations; pre-series odds from the rolling ensemble,
     208/208 linked). Found and fixed two bugs: (1) MY games carry team labels without ids, so every MY map was
     credited to team B (orientation now by id, else name/short name/slug); (2) three playoff Bo7s are listed as Bo5
     with formatSource 'assumed' (now inferred from maps; live mode bumps the Bo when a team passes the target). After
     the fixes: score-only 0.641 LL / 65.0%, + side and stomp 0.638 / 65.7%, + draft 0.586 / 69.1% (draft gain is
     inflated: S18 is inside the fit window and hero stats include S18 maps - pipeline check, not a test). Series
     calibration within ~6-10 pts per bin (underdogs at 0-30% won a bit more than predicted, n 136).

275. Round 229 (notes/LITERATURE_INPLAY_2026-12.md) LIT DIVE 6: in-play MOBA win probability (Hodge et al. Dota,
     LoL/Dota arXiv papers, MLBB student papers). In-map models live on minute-t gold/objectives (no free allowed
     timeline for MLBB); between maps the literature's dominance signal is our stomp term + R225 objective share (weak).
     Objectives mostly re-measure the gold lead. Nothing new to test; watch item kept.

276. Round 230 DOC: summary doc (private doc) gained "Update, rounds 203-229"
     (headroom = returning teams' early series, cumulative scoring, MLBBHub data, M8 live tool + replay fixes, lit dives
     3-6, nulls). Scoreboard unchanged.

277. Round 231 DATA CHECK (2026-12-07 08:25Z): MLBBHub regions all at S18 'closed' (MM S4 active), no S19; /events/m8 same
     content as the 12-07 fetch (schedule only, 0 matches, results_published false, no teams); newest Mac snapshot still
     mac_update_2026-12-06b; no newer data-thread ZIP. No refetch, M8 tools not rerun. M8 wildcard starts 2026-12-17.

278. Round 232 META-REVIEW 7: R225-R231 = 0 adopted, 1 weak watch item (R225 previous-map objective share), 1 null
     (R226), 1 lit dive with nothing to test (R229), 2 tools (R227 m8_live.py; R228 replay found 2 bugs), 1 doc, 1 data
     check. Scoreboard unchanged (65.5 / 71.7 / 62.8). New lever: MLBBHub per-map lineups for PH/MY S17-18 lift the
     R185 limit (lineups were ID-only). Queue R233-R240 in the journal (grep-checked against R8, R16, R154, R185).

279. Round 233 (lineup_hub.py, out_lineup_hub.json) NULL: lineup deviation with MLBBHub per-map players (PH S17-18,
     MY S18, ID S17-18; 345/349 series linked to the rolling ensemble). Usual five walk-forward (>= 5 previous maps).
     Game-1 lineup deviation vs pre-series odds: 289 series, deviating team -1.2 pts vs expected (n 102), beta CI
     -0.39..+0.50; PH+MY alone +0.9 pts (n 53). Next-map term in the live model: 757 maps, deviating team +1.8 pts,
     beta -0.08 (CI -0.35..+0.20), LL -0.0002 in sample. Same answer as R8 (ID official, -1.5 pts n.s.): who plays
     beyond the usual five does not move the odds. 24% of team-maps have someone outside the usual five (ID 30%).

280. Round 234 (subs_hub.py, out_subs_hub.json; lineup_hub.py now also keeps per-series rows) NOT TESTABLE: mid-series
     substitutions are rare. Of 549 maps 2+ in a series (PH 204, ID 247, MY 98) only 14 team-maps change a player from the
     previous map (PH 1, ID 5, MY 8); 10 usable (opponent unchanged). Subbing teams +14.7 pts vs live model (CI -7.9..+35.5),
     reactive subs after a loss +10.2 (n 8). Lineup changes happen between series, not inside them (R233: 24% of team-maps
     differ from the usual five, almost all from game 1). Recheck cumulatively on S19/M8.

281. Round 235 (player_elo_hub.py, out_player_elo_hub.json) NULL: player Elo from MLBBHub per-map lineups (PH S17-18,
     ID S17-18, MY S18; k 0.2 chosen on S17 maps; previous lineup, no peeking). S18, 203 series: ensemble LL 0.594 /
     71.9%, player 0.605-0.607 / 68-69%, 50/50 blend +0.003 worse (CI -0.008..+0.014) at every regress r (0.5/0.7/0.9).
     PH-only blend -0.004..-0.012 (r 0.9 CI just below 0, but one of 9 region x r cells, n 64) - noted, not a finding;
     ID/MY worse. Only one season of history (MY cold start). Agrees with R13/R154: player identity adds no edge over
     team ratings at this sample size.

282. Round 236 (comfort_hub.py, out_comfort_hub.json) NULL: player-hero comfort with MLBBHub per-map heroes (893 maps,
     all hub hero slugs map to draft-stat names). Walk-forward shrunk player-on-hero rate minus the hero's rate: beta
     -0.49 (CI -1.95..+1.12) beyond the pre-draft live model, -0.74 (CI -2.15..+0.76) beyond the draft model; first-time
     picks beta -0.01 (CI -0.11..+0.08). Sign, if anything, the same as R11's 'comfort picks hurt'. Replicates R16 (ID
     official) in PH/MY: who is comfortable on a hero adds nothing beyond the hero itself.

283. Round 237 (hub_audit.py, out_hub_audit.json) DATA AUDIT: MLBBHub vs Liquipedia core (348 series, 892 maps) and
     id-mpl.com (ID, 370 maps). Map winners agree 891/892 (1 MY S18 BTR-Flash game 2 differs; core lacks game 3),
     sides 885/885, durations within 5 s 545/556 (2 of the 11 match another game number = game-order swaps on
     Liquipedia), drafts (5 heroes each side, after hero_alias) 883/891 (8 left = alias spellings, e.g. yss), id-mpl.com
     players: same ten players on every one of 370 maps (107 'differ' only because id-mpl.com left/right flips per game,
     an audit-side orientation issue, not the data), durations 370/370. MLBBHub is clean; no systematic side flip.
     17 games could not be oriented by name (left out).

284. Round 238 (notes/LITERATURE_PLAYER_RATINGS_2026-12.md) LIT DIVE 7: TrueSkill/TrueSkill 2, PandaSkill (LoL),
     CS:GO rating analysis. Player-sum systems shine with mixed teammates; pro MLBB fives are fixed within a season, so
     player ratings add only noise (fits R13/R154/R235). TrueSkill 2's gains come from extra per-player evidence =
     box-score shares here (role, not strength: R8/R226). Hybrid carry at season start already tested (R26, R87-89).
     Nothing new to queue; revisit with S19 MLBBHub lineups at the S18->S19 boundary.

285. Round 239 (tools/hub_to_score.py) TOOL: MLBBHub -> core snapshot schema (series.csv/maps.csv) for scoring S19 before
     the Mac snapshot catches up; --merge adds only series the core lacks. Fixed on the way: core keys one team two ways
     in a season (Onic PH / ONIC Philippines) and in mixed case; MY game-level labels (SRG/TR) need acronym matching.
     PSEUDO CHECK - NOT A TEST on all 352 hub S17-18 series already in core: scores 350/352, map winners 925/925,
     picks 842/925 (rest = hero spellings, canonicalised by loaders). Runbook S19 steps added.

286. Round 240 META-REVIEW 8: R233-R239 = 0 adopted; nulls R233 (lineup deviation, 3 leagues), R235 (player Elo), R236
     (player-hero comfort); R234 not testable (14 subs); R237 hub audit clean; R238 lit dive nothing new; R239 S19 scoring
     tool. Per-player data, now available for PH/MY too, confirms the team-level view. Scoreboard unchanged
     (65.5 / 71.7 / 62.8). Checked and dropped as repeats: margin targets (R8-9, R189 Massey), cross-league draft pooling
     (R46, R53, R123, R136), Bo5/Bo7 exact scores (R111, R193). Queue R241-R246 in the journal.

287. Round 241 (underdog_risk.py, out_underdog_risk.json) MOSTLY NULL + weak hint: underdog draft risk on 4,730
     domestic drafted maps 2023-26 (strict walk-forward; 2,326 with a clear pre-draft underdog, map chance < 0.4).
     Q1: underdogs do NOT draft riskier - rare heroes +0.012 per draft (CI -0.009..+0.033), hero-stat uncertainty
     +0.0005 (CI spans 0). Q2 (fit 2023-24, test 2025-26, beyond form+counters): rare-hero count hurts out of sample
     (+0.0006 LL); hero uncertainty helps a little (-0.0010, CI -0.0019..-0.0001; riskier underdog drafts do slightly
     better than form says). One of two variants, tiny - added to the watch list, not adopted. Pros do not chase
     variance when behind; the draft model's shrinkage may slightly under-rate little-played heroes in underdog hands.

288. Round 242 (swiss_backtest.py, out_swiss_backtest.json) SWISS CHECK of the M8 simulator's Swiss rules on M6 and M7
     (pooled intl Elo frozen at the stage start, NL linking, 20k sims, rating noise sd 0/75/150/250). M6 is clean
     (16 teams, 8 advanced): Brier 0.158-0.174 vs 0.25 naive, log loss 0.515-0.534 vs 0.693; sd 75-150 best on log loss.
     Favourites at >65% advanced 73% (pred 82%), teams under 35% advanced 11% (pred 25%) - roughly calibrated, slightly
     compressed at the bottom. M7 is NOT clean: one team appears under two keys inside the stage (srg.og / selangor red
     giants, dfyg / dianfengyaoguai; roster cards with < 3 shared players), so 18 keys for 16 teams - a core identity
     issue to fix before using M7 for intl tests (merge by shared players works for rrq/rrq hoshi, onic id/onic). Pooled
     both events: sd 150 best log loss (0.596 vs 0.693). Swiss odds are useful; keep --sd 150. Only 32 outcomes.

289. Round 243 (information_arrival.py, out_information_arrival.json; frenx_vs_model/INFO_ARRIVAL.md) DESCRIPTIVE:
     series-odds timeline on 1,743 domestic series 2023-26 with full drafts (strict walk-forward draft stats; stomp
     term left out). Bo3: pre 66.6% -> after G1 draft 66.9% -> after G1 80.5% -> after G2 83.0%; G3 draft at 1-1 62.4%,
     moves odds 4.8 pts on average (vs ~2 pts for G1/G2 drafts). Bo5: 64.0 -> 72.0 (G1) -> 76.4 (G2) -> 82.0 (G3).
     Share of the series log-loss drop: results 98% (Bo3) / 99.5% (Bo5/Bo7), drafts 2%. Drafts matter most in deciders.
     Series-level counterpart of R143's map-level Shapley split. Product: M8 viewing guide.

290. Round 244 (notes/LITERATURE_FORMATS_2026-12.md) LIT DIVE 8: Swiss/double-elimination forecasting (tournament-design
     efficacy papers, CS2 Major pick'em simulator, chess Monte Carlo). Key advice = simulate rating uncertainty (m8_sim
     does: sd 150, R58/R242); seeded/Buchholz pairing and record-based knockout seeding are second-order and only worth
     adding once M8 seeds are published. No change before M8. Data-fix queue: M7 duplicate team keys (R242).
291. Round 245 (intl_key_merge.py, out_intl_key_merge.json) DATA CHECK + KEY AUDIT: data freshness repeat of R231 = nothing
     new (no M8 rosters/results yet). Report-only audit of likely duplicate team keys inside each international event
     2022-26 (9 events): 6 candidate pairs, all from org-name containment, none from shared players (>=2):
     MSC24 bren~falcons ap.bren; M6 rrq~rrq akira, rrq~rrq hoshi; M7 aurora gaming~aurora gaming ph, onic~onic id;
     MSC26 onic~onic id. Several are likely genuinely different teams (ONIC PH vs ONIC ID, Aurora PH vs MY, RRQ Akira vs
     Hoshi), so name rules alone cannot merge. The R242 M7 duplicates (srg.og/selangor red giants, dfyg/dianfengyaoguai)
     were NOT caught (they met each other in the data or share <2 roster cards) -> needs an alias table, not heuristics.
     Loaders unchanged.
292. Round 246 META-REVIEW 9: R241-R245 = 0 adopted; 1 weak watch item (R241 hero-uncertainty term, 1 of 2 variants),
     1 descriptive (R243 information arrival -> INFO_ARRIVAL.md), 1 tool check (R242 Swiss sim, keep sd 150),
     1 lit dive (R244, no change), 1 data audit (R245, report only). Since R225: 21 rounds, 0 adopted, 2 weak watch
     items, 6 nulls/not testable, rest tools/docs/audits. Per-player MLBBHub family (R233-R236) closed. Scoreboard
     unchanged (pre 65.5, live series 71.7, live map 62.8). Queue R247-R254 (grep-checked, none repeat README):
     R247 MSL Myanmar S4 (MLBBHub) as a fresh out-of-region check of live/draft tools, R248 hand alias table for intl
     duplicate keys (M6/M7/MSC) + rerun swiss_backtest on M7, R249 lit dive 9 forecasting under concept drift,
     R250 data check + M8 roster check, R251 live model on MLBBHub Bo5/Bo7 playoff states only, R252 per-league
     reliability refresh with hub S18 data, R253 summary doc refresh (rounds 230-252), R254 meta-review 10.
293. Round 247 (mm_holdout.py, out_mm_holdout.json) REPLICATION: fresh out-of-region check of the draft signal on
     MLBB Super League Myanmar S1-S4 + Thailand S1-S2 (liquipedia_more layer = never used for fitting or for the
     adopted draft statistics; MSL Myanmar S4 is the same season MLBBHub lists as 'mm s4'). Same design as R48: live
     map coefficients fitted on the 4 MPLs, applied unchanged; own-league Elo pre-series chance; MSL maps feed the
     draft walk only walk-forward. 721 maps: draft vs no draft log loss -0.0059 (CI -0.0123..+0.0004), Myanmar
     -0.0068, Thailand -0.0043, MSL Myanmar S4 alone -0.0084 (n 140, CI spans 0). Map accuracy flat or lower
     (68.2 -> 67.3%; S4 69.3 -> 72.1%). Extra-layer stats vs core: -0.0014 n.s. Same sign and size as R48 (-0.0044),
     so the draft signal now holds in 8 leagues; no change to tools.
294. Round 248 (intl_aliases.csv, swiss_backtest_alias.py, out_swiss_backtest_alias.json) DATA FIX (report only):
     hand-checked alias table for duplicate team keys inside international events, each with roster/meeting evidence.
     Merge 6: MSC24 bren->falcons ap.bren; M6 rrq->rrq hoshi; M7 srg.og->selangor red giants, dianfengyaoguai->dfyg,
     onic id->onic (roster Kairi/Kiboy/S A N Z = ONIC Indonesia); MSC26 onic id->onic. Keep apart 2 name-containment
     false alarms: M6 rrq akira (Brazilian roster) and M7 aurora gaming (Lunar/Pagu/Rosa/Sigibum/Tienzy, no players
     shared with Aurora PH). With the table, M7 Swiss is clean (16 teams, 8 advanced; R242 heuristic left 18/7).
     Swiss advance odds over 32 team outcomes: log loss sd0 0.477, sd75 0.479, sd150 0.495, sd250 0.528 vs naive 0.693
     (M6 best sd75 0.515, M7 best sd0 0.428). Lower noise looks slightly better for the Swiss stage, but 32 outcomes
     cannot overturn the title backtest (R58) behind sd 150; m8_sim unchanged. Loaders unchanged; use intl_aliases.csv
     in any later M6/M7/MSC test (add new rows per event after checking rosters).
295. Round 249 (notes/LITERATURE_DRIFT_2026-12.md) LIT DIVE 9: concept drift / dynamic strength (weighted dynamic
     Bayesian football models with per-team spike-and-slab borrowing, adaptive Glicko-2 season shocks, changepoint
     detection, LoL patch papers). Gains in the papers are small (shocks alone 0.33% Brier) and match what we already
     adopted/tested (Kalman bump, EB-Kalman, decay, meta/patch detectors, uncertainty updates, transfer priors).
     One untested idea queued as R255: per-team two-regime season start (carry vs reset mixture updated by early
     results), aimed at the R213 gap.
296. Round 250 DATA CHECK (2026-12-07 10:29Z): MLBBHub regions still S18 closed (MM S4 active), /events/m8 schedule
     only (matches 0, no teams, results_published false); no newer Mac snapshot (latest mac_update_2026-12-06b) or
     data-thread ZIP; mlbb.io snapshot unchanged since 12-07. M8 runbook not triggered. R251 prep: MLBBHub has only 40
     Bo5/Bo7 series (PH S17-18 16, ID 16, MY 8) -> R251 uses the core Liquipedia layer (all years) instead, hub only as
     a cross-check.
297. Round 251 (bo57_live.py, out_bo57_live.json) CALIBRATION CHECK, no change: live series odds (rolling ensemble ->
     map chance, independent maps, no draft) at every Bo5/Bo7 mid-series state 2023-26 (694 states). Slope 0.98,
     intercept -0.13; log loss 0.530 vs 0.582 for a score-only rule (state win rates from 2019-22); accuracy 72.6%.
     Trailing team's comeback chance is honest: Bo5 0-2 pred 10.9% / actual 11.2% (n 89), 1-2 24.6/24.3, 0-1 28.3/31.1;
     Bo7 0-2 13.2/13.0, 0-3 4.6/0 (n 14), 2-3 21.8/25.0. No reverse-sweep or closing-out bias. Only hint: Bo7 level
     states (1-1, 2-2, 3-3, team1 view) 61% predicted vs 45% actual, n 47, too few and fits R62's Bo7 -4 pts; not acted
     on. Complements R10 (state table), R62 (Bo formula), R104 (after G1).
298. Round 252 (hub_reliability.py, out_hub_reliability.json) RELIABILITY REFRESH, no drift flagged: live map tool on
     MLBBHub S18 (557 maps; Data: MLBBHub (mpl.mlbbhub.com)) per league. Before draft (score+side+stomp): all ECE
     0.058, slope 0.97, acc 65.7%; PH ECE .107 slope 1.17, ID .084 / .78, MY .071 / .90. ECE noise at n~170 is ~0.05,
     so per-league gaps are within noise. After draft: slope 1.36 (PH 1.39, ID 1.47, MY 1.28), LL 0.586, acc 69.1% -
     too good to trust: hero stats in the replay include the S18 maps themselves (R228 note), so this is in-sample.
     The clean check stays R151 (2023-26 rolling: ECE .006, slope 1.05) and the prospective M8/S19 scoring.
     RELIABILITY_2026-12.md not changed.
299. Round 253 DOC: summary doc (private doc) gained "Update, rounds 230-252"
     (MLBBHub player-level family null, hub audit clean, MSL holdout replicates the draft signal, information arrival,
     Bo5/Bo7 calibration, intl alias table, M8/S19 tools, lit dives 7-9; scoreboard unchanged).
300. Round 254 META-REVIEW 10: R247-R253 = 0 adopted; 1 replication (R247 MSL holdout, draft -0.0059), 1 data fix
     (R248 intl_aliases.csv), 2 calibration checks (R251 Bo5/Bo7, R252 hub S18), 1 lit dive (R249, one idea), 1 data
     check, 1 doc refresh. Since R225 (29 rounds): 0 adopted. Scoreboard unchanged. Queue R255-R262 (grep-checked):
     R255 per-team two-regime season start (carry vs reset mixture, R249 idea, R213 gap), R256 MSL holdout for the
     other adopted live terms (stomp, Bo3 urn), R257 intl candidates (k_off 8, in-event K, sd75) re-run with
     intl_aliases.csv, R258 data/M8 check, R259 season-phase ensemble weights (Kalman share by series-in-season;
     R20 tested only fixed/per-league weights), R260 hero-pool overlap between leagues as intl draft edge (check R164/
     R187 first), R261 lit dive 10 (forecast reconciliation map->series->tournament), R262 meta-review 11.
301. Round 255 (two_regime.py, out_two_regime.json) NULL: per-team two-regime season start (R249 idea). Each returning
     team-season is a mixture of "carried" (Elo x0.7) and "reset" (fresh Elo) regimes; P(carry) starts at w0 and is
     updated by Bayes (tempered) from each result; applied to the rolling ensemble as a logit shift. Tuning on 2019-22
     (w0 0.5-0.95, k_reset 32-64, tau 0.5/1) found no setting better than the ensemble (best +0.0002, at w0 0.95 =
     almost pure carry). Test 2023-26 (1,865 series): +0.0003 LL (CI -0.0002..+0.0007), early-season series +0.0001,
     accuracy 66.3 -> 66.4%. Results cannot tell "same team" from "new team" faster than the ensemble already adapts;
     joins R22/R103/R157 (season-start family closed again).
302. Round 256 (mm_holdout2.py, out_mm_holdout2.json) REPLICATION CHECK of two other adopted live terms on the never-used
     MSL Myanmar/Thailand maps (as R247; coefs fitted on the 4 MPLs). (a) Previous-map stomp term (R102, MPL coef
     -0.34): 721 maps -0.0006 LL (CI -0.0045..+0.0035), with draft -0.0007; on the 238 maps after a short (<16 min)
     map -0.0074 (CI -0.0188..+0.0036). Same sign as in MPL, not significant here. (b) Bo3 exact scores (240 series):
     Beta urn kappa 10 log loss 1.197 vs independent 1.211 (Myanmar 1.172 vs 1.180, Thailand 1.237 vs 1.259) - the
     urn replicates out of region. Sweeps are even more common than the urn says: 67.5% actual vs 57.5% urn vs 53.2%
     independent, partly because the simple own-league Elo here is underconfident (weak pre-series odds). No tool change.
303. Round 257 (intl_alias_rerun.py, out_intl_alias_rerun.json) RE-RUN, no change: international candidates on
     2022-26 (394 series, NL engine) with and without intl_aliases.csv (7 series sides re-keyed). Without aliases:
     base LL 0.6153 / 68.0%; k_off 8 -0.0074 (CI -0.0172..+0.0013); in-event K 32/16 -0.0021 n.s. With aliases:
     base 0.6199 / 68.3%; k_off 8 -0.0076 (CI -0.0171..+0.0007); KE -0.0032 n.s. Candidate directions and sizes are
     unchanged by the fix. Aliasing itself makes the base slightly worse (+0.0046, CI +0.0001..+0.0099) on 7 sides:
     after a merge, the split-off key inherits the canonical key's in-event rating instead of NL's name-linked
     domestic rating, and here the domestic rating happened to predict better - a 7-series effect, not a reason to
     prefer duplicates. Keep the alias table for Swiss/format work (R248), leave the rating loaders as they are.
304. Round 258 DATA CHECK (10:53Z): nothing new (MLBBHub S18 closed, MM S4 active; /events/m8 0 matches, results not
     published; no newer snapshot or data-thread ZIP; mlbb.io unchanged). R259 prep: out_rolling_predictions.csv has
     a phase column (early/mid/late tertiles of each season): 1,185 / 1,155 / 1,152 series overall; 2023-26 per
     league about 93 (SG) to 211 (ID) per phase - enough for phase-specific ensemble weights tuned on <=2022.
305. Round 259 (phase_weights.py, out_phase_weights.json) NULL: season-phase ensemble weights. The official ensemble
     = equal logit pool of Elo + EB-Kalman (MAE 3e-6). Logit-pool weights over Elo/Kalman/EB-Kalman (sum 1, step 0.1)
     tuned on <=2022: shared 0.3/0.2/0.5; per phase early 0.3/0.1/0.6, mid 0.3/0.5/0.2, late 0.3/0.1/0.6 (unstable).
     Test 2023-26 (1,865 series) vs ensemble (LL 0.6139, 66.3%): shared -0.0005 (CI -0.0015..+0.0005, 66.5%), per phase
     +0.0005 (CI -0.0012..+0.0022, 66.1%); early-season phase weights -0.0004 n.s. Weighting by season phase does not
     help; agrees with R20. Ensemble unchanged.
306. Round 260 (intl_meta_gap.py, out_intl_meta_gap.json) NULL / TOO SMALL: the planned "league meta overlap" test is
     already R164 (own-league meta comfort) + R187 (org pool overlap), so instead: league-level meta gap = JS divergence
     of the two home leagues' domestic picks before an international series (4 MPLs only: 53% of intl sides 2022-26
     have no known home league). 120-day window (60 days left 38 series - internationals fall in off-seasons): 64
     series, 9 events. Favourites by gap tercile: low 71.4% won vs 68.5% pred, mid 52.4 vs 71.5, high 68.2 vs 69.4 -
     not monotonic. Series term logit(p)*(1+b*gap): b flips sign with the window (-20 at 60 d, +6 at 120 d) and is worse
     leave-one-tournament-out (+0.023 LL). Closed; meta-mismatch at internationals joins R164/R187.
307. Round 261 (notes/LITERATURE_RECONCILE_2026-12.md) LIT DIVE 10: coherence of map/series/tournament odds (tennis
     point->match Markov recursion with in-match shrinkage, tournament rank probability score). Our Bo recursion,
     Bo3 urn, score-only live updates and noisy tournament simulation already match or go beyond these. One gap
     queued: score m8_sim's full placement distribution with TRPS (backtests M4-M7/MSC, then M8).
308. Round 262 META-REVIEW 11: R255-R261 = 0 adopted; nulls R255 (two-regime season start), R259 (phase weights),
     R260 (intl league meta gap, too small); replications R256 (Bo3 urn holds out of region; stomp same sign n.s.);
     re-run R257 (intl candidates unchanged by aliases); data check R258; lit dive 10 R261 (one evaluation gap).
     Since R225: 37 rounds, 0 adopted. Scoreboard unchanged. Queue R263-R270 (grep-checked): R263 TRPS scoring of
     m8_sim placements on M4-M7/MSC backtests (sd 0/75/150/250), R264 data/M8 check, R265 model accuracy drift by
     year 2019-26 (is the meta getting less predictable?), R266 lit dive 11 new-entrant/expansion-team priors,
     R267 showcase website refresh (still on r14-era numbers), R268 data check, R269 M8 pre-tournament pack refresh
     if rosters land (else Bo5 exact-score sheet check vs MSL), R270 meta-review 12.
309. Round 263 (sim_trps.py, out_sim_trps.json) EVALUATION, no change: tournament rank probability score (lit dive 10)
     of the R58 knockout simulator over the full placement distribution (double elim 1/2/3/4/5-6/7-8; single elim by
     round) on M4-M7 + MSC 2023-26. Mean TRPS: flat 0.180, sd0 0.151, sd75 0.1485, sd150 0.1485, sd250 0.153 - the M8
     default sd 150 is tied best and beats flat by 17%. Worse than flat only at MSC 2024 (0.216 vs 0.154) and MSC 2026
     (0.173 vs 0.163), both events whose knockout key lists still carry a duplicate team (bren / onic id, R248; 9 and
     13 'teams' instead of 8 or 12) - placement scoring there is partly a data artefact; random seeding also hurts.
     sd 150 stays; when M8 ends, score its placements with this script (add seeds then).
310. Round 264 DATA CHECK (11:12Z) nothing new (M8 0 matches; S18 closed; no newer snapshot/ZIP). R265 prep - rolling
     ensemble by year, all 4 MPLs: accuracy 2019 60.6%, 2020 71.2, 2021 63.3, 2022 63.5, 2023 64.5, 2024 65.9, 2025
     65.5, 2026 69.2 (LL 0.661 -> 0.599). No sign that MLBB is getting harder to predict; 2026 is the best year since
     2020. League-years swing widely (PH 54.7% in 2022 to 78.9% in 2026; ID 2026 59.4%, its lowest since 2019; SG 2025
     55.1%). R265 will test a trend with season balance (R167) as control.
311. Round 265 (drift_by_year.py, out_drift_by_year.json) DESCRIPTIVE: predictability over time, 58 league-seasons
     (R167 data), weighted OLS with league fixed effects. Accuracy per year +0.51 pts (SE 0.44) alone, +0.41 (SE 0.29)
     after season balance (Noll-Scully coef +0.21 per unit, SE 0.026); log loss per year -0.0037 (SE 0.004) / -0.0027
     (SE 0.0023). Balance itself barely moves (+0.006 NS/yr). So: no drift either way that is distinguishable from
     zero; the model is, if anything, slightly better on recent seasons, and season-to-season swings are explained by
     how lopsided the season is (R167), not by the meta getting more chaotic.
312. Round 266 (notes/LITERATURE_NEWTEAMS_2026-12.md) LIT DIVE 11: priors for promoted/expansion/new teams (football
     promoted-team haircuts, Transfermarkt-weighted ratings in lower English leagues, NFL/NHL expansion Elo). Practices
     match what we tested (R100 newcomer discount, R74-78 lower-tier mapping, R87-89 transfer prior, R216 regression);
     the only missing input is a player market-value proxy, which MLBB does not publish. Gains in the papers are small
     (Brier -0.001 to -0.002). Nothing queued.

## 313. Round 267: showcase website refresh (2026-12-07)
Website (private doc) (dashboard, sharing unchanged). Hero lead and three KPI
cards now read the scoreboard (pre-match 65.5% vs 65.2, live series 71.7 vs 71.0, live map 62.8 vs 61.7); new
"Research status" section (rounds/tests/adopted note, scoreboard table, 6 adopted changes) and the MLBBHub credit in
the footer. Older S12-S17 sections kept and labelled. Dataset CSVs in site_r267/ (scoreboard, adopted,
research_status). Reversible: page versions 15 -> 20; the old accuracy_ladder dataset is untouched.

## 314. Round 268: Bo5/Bo7 exact scores on MSL (2026-12-07)
bo5_exact_msl.py -> out_bo5_exact_msl.json. MSL Myanmar/Thailand (liquipedia_more, never fitted), own-league map Elo
walk-forward. Only 35 Bo5 and 6 Bo7 series. Urn kappa 10 vs independent maps: Bo5 -0.038 exact-score LL (CI
-0.096..+0.021), Bo7 -0.106 (CI -0.35..+0.14); kappa 20 -0.024 (CI -0.055..+0.008). Bo5 lengths 3/4/5 maps: actual
15/14/6, independent 9.7/13.1/12.2, urn 12.0/12.6/10.3 - more sweeps than independence again. Caveat: a crude Elo
leaves chances near 50%, which flatters the urn. On the 4 MPLs (R127) the urn was slightly worse for Bo5/Bo7 (n.s.),
so evidence is split: NO CHANGE (live tool keeps independent Bo5/Bo7). Watch item: Bo5/Bo7 urn on M8 knockouts.

## 315. Round 270: meta-review 12 (2026-12-07)
Data check 11:31Z: MLBBHub /events/m8 still schedule only (matches 0, results_published false); no newer Mac snapshot.
R263-R268: 0 adopted (TRPS confirms m8_sim sd 150; no accuracy drift by year; lit dive 11 nothing; website refreshed;
Bo5 urn on MSL n.s., watch item). Running tally ~236 tests, 12 adopted, none since R225. Queue R271-R278 (grep-checked
for intransitivity, hero Elo, Murphy decomposition, forfeits, SPRT, OpenDota - none tested before):
- R271 intransitivity: style cycles beyond ratings (rolling blade-chest / low-rank matchup term vs Bradley-Terry).
- R272 hero ratings: Bradley-Terry on opposing hero sets (time-decayed) vs current form+counter draft stats.
- R273 Murphy decomposition of Brier (reliability / resolution / uncertainty) by league and year: where skill comes from.
- R274 forfeits, walkovers and remakes audit (status, sub-5-minute maps) and their effect on ratings.
- R275 M8 sequential monitoring plan (SPRT-style: how many M8 series before model vs coin / Elo can be called).
- R276 out-of-domain replication on Dota 2 pro matches (OpenDota; robots/terms first): does Elo+EB-Kalman beat Elo
  and does the Bo3 urn hold in another MOBA.
- R277 data check + literature dive 12 (low-rank matchup models, blade-chest, multidimensional Elo).
- R278 meta-review 13.

## 316. Round 271: intransitivity / style cycles (2026-12-07)
intransitive.py -> out_intransitive.json. (a) Cyclic triangles (A beat B beat C beat A, latest meeting) in 32 domestic
tournaments 2023-26: 321 actual vs 442 expected when outcomes are redrawn from the ensemble's pre-match chances (90%
range 402-478); fewer cycles than the model's own randomness in every league (PH 61 vs 74, ID 104 vs 132, MY 101 vs
169, SG 55 vs 69). Results are MORE transitive than pre-match odds imply: true in-season strength is more separated than
the pre-match ratings know (the known season-start gap), not rock-paper-scissors. (b) Rolling rank-2 skew-symmetric
(blade-chest style) term on ensemble residuals: tuning on 2021-22 prefers it shrunk to zero (lam 1 +0.00005, lam 20
0.0); test 2023-26 d_ll 0.0000 on 1,865 series, accuracy 66.3 = 66.3. NULL: no style cycles beyond a 1-D rating
(agrees with the earlier pair-matchup r~0).

## 317. Round 272: hero Bradley-Terry ratings (2026-12-07)
hero_bt.py -> out_hero_bt.json. Walk-forward hero ratings (map logit = sum of own hero ratings minus opponent's, SGD
eta 0.01 chosen on <=2022, 90-day decay; core+extra maps) inside the live map model (fit <=2022, test 2023-26, 4,606
map states). vs no draft: -0.0053 LL (CI -0.0073..-0.0030) - it finds the draft signal, correlation with hero form
0.94. vs adopted form+counter (shrink 40/10): +0.0014 worse (CI +0.0005..+0.0022); as an add-on +0.0012 worse (CI
excl 0); accuracy 62.0 vs 62.2%. WORSE: win-rate form + pair counters already capture what joint hero ratings see;
nothing changes.

## 318. Round 273: Murphy decomposition of the Brier score (2026-12-07)
murphy.py -> out_murphy.json (rolling pre-match series 2019-26, 3,492 series, 10 bins). Brier = reliability -
resolution + uncertainty. Elo 0.2172 = 0.0012 - 0.0317 + 0.2485 (skill vs coin BSS 0.123); ensemble 0.2157 = 0.0011 -
0.0330 + 0.2485 (BSS 0.129). Calibration is already near perfect pooled: all skill is resolution (how far forecasts
move from 50% and stay right), and the ensemble's gain is +0.0013 resolution, not calibration. Per league resolution
PH 0.042 > SG 0.036 > MY 0.031 > ID 0.030 (PH most predictable, as before). Per year resolution 2019 0.023, 2020 0.065,
2021-24 0.026-0.032, 2025 0.038, 2026 0.049; per-year reliability 0.001-0.010 is about the binning noise for ~470
series (~0.005), so no real yearly miscalibration. Lesson: more accuracy needs information that separates teams
(resolution), not recalibration - consistent with every failed recalibration test. Learning-path addendum added.

## 319. Round 274: forfeits, walkovers and remakes audit (2026-12-07)
forfeit_audit.py -> out_forfeit_audit.json. Core layer: 6,896 series = 6,797 played, 27 walkovers, 72 no-result;
events()/bt.load keeps only status 'played' main-stage series, so no walkover or no-result enters any model (checked:
0). Of played series feeding events(), 452 are score-only (no map rows; map list rebuilt from the score - fine for
series models, excluded from map/draft models). Maps under 5 minutes: 1 in core (MPL ID S5 Aura Fire vs Alter Ego
game 1, 2:04, likely a remake or early forfeit; kept, one map). No gapped game numbers. Map winners disagree with the
series score in 3 core series that feed events (MYSG S6 Red Esports vs Ole, SG S1 Kingsmen vs EVOS SG, MSC 2024 See
You Soon vs Red Giants); Liquipedia contradicts itself and no second source covers those seasons, so they are left as
is and flagged (only the MYSG one is in the 3,492-series rolling test; ~0.0002 LL at most). 5 impossible scores in core are all qualifiers (not
in events). Extra and more layers have more of each (more: 426 walkovers, 119 impossible scores, 48 mismatches) -
those layers feed only draft statistics from maps with full picks, where a walkover has no picks. Verdict: no data
fix needed; documented in notes/DATA_COVERAGE.md.

## 320. Round 275: M8 sequential monitoring plan (2026-12-07)
m8_monitor_plan.py -> out_m8_monitor_plan.json; guide notes/M8_MONITORING_PLAN.md (copy in frenx_vs_model/, linked
from M8_RUNBOOK.md). Proxy forecasts = M7 dry run (avg favourite 69.5%), 67 series (20 wildcard, 33 Swiss, 14 KO).
Honest model: accuracy 80% bands 55-80% after wildcard, 62-77% after Swiss, 63-76% at the end. Anytime-valid
e-process vs coin (product of p/0.5, threshold 20) crosses by wildcard/Swiss/final with probability 57/96/98.5%
(z test 52/75/82%); if 30% overconfident 28/60/67%. Model-vs-variant comparisons need ~630 series (M7 sd75 diff
0.009, sd 0.093): M8 cannot separate versions; cumulative scoring only.

## 321. Round 276: Dota 2 replication -> literature comparison (2026-12-07)
api.opendota.com robots.txt disallows ClaudeBot/Claude-Web/anthropic-ai (Content-Signal ai-train=no, use=reference),
so no OpenDota data was collected (one first-page test request before reading robots in full, not saved; host removed
from the allowlist again). Literature comparison instead: notes/LITERATURE_DOTA_2026-12.md. Dota 2/CS:GO show the same
map-to-map dependence (map-1 winner +34%/+28% on map 2 beyond pre-match odds) and weak hero-only prediction (55.8% on
113 pro maps) as our MLBB results (Bo3 urn, draft +0.7 pt). Nothing new to test.

## 322. Round 277: pick order hidden in old Liquipedia drafts (2026-12-07, Frenx's re-check request)
Frenx asked whether pick/ban order is already in our data. Checked: MLBBHub openapi says picks are "wiki slot order, not
draft order" and /live carries no draft; Liquipedia's Map template has only t#h#, t#b#, team#side, length, winner,
mapmode, comment, vod (568 cached pages) - no order/phase/time field; dex and id-mpl.com data have no order. But
pick_order_check.py (out_pick_order_check.csv/json): from 2023 the per-team lists are role order (hero->slot
concentration 0.91); before 2023 they are not (0.47-0.55). In 13 tournaments (1,810 maps, mostly 2022: MPL PH/ID/MY S9,
MSC 2022, MY S8, ID S1, MYSG S6, Brazil S2...) mean hero presence falls along the 1-2-2-2-2-1 snake (Spearman <= -0.7),
e.g. PH S9 B1 .365, R1 .363, R2 .374, B2 .303, B3 .323, R3 .304, R4 .283, B4 .243, B5 .281, R5 .257 => very likely
real draft order (inference, no VOD check). 18 early tournaments unclear (some reversed). pick_order_tests.py
(out_pick_order_tests.json): on those maps walk-forward hero form also falls along the snake (B1 +0.023 ... R5 -0.003;
role-order maps show no snake trend) - second, partly independent support. Late picks do NOT counter better than early
ones (red last two minus first two counter -0.006, CI -0.010..-0.001; counter stats are noisy). Order features (late-pick
counter, first-pick form) add nothing to a full-draft model (tournament CV, +0.0009 LL, CI -0.0000..+0.0018). Verdict:
pick order exists for ~1,800 2018-22 maps, but who picks first/last carries no extra win information there. Lit dive 12
moves to R278, meta-review 13 to R279.

## 323. Round 278: data check + literature dive 12 (2026-12-07)
Data check 12:05Z: MLBBHub M8 still schedule only (matches 0); no newer Mac snapshot; mlbb.io snapshot 12-07 present.
notes/LITERATURE_MATCHUPS_2026-12.md: mElo/blade-chest help only when results have a cyclic part - R271 found MLBB
results more transitive than the model's own odds, so nothing to add; Nash averaging is about evaluation, not
forecasting. Draft order: Dota TI 2024 first-pick teams 58.8% of 51 games (noisy), Noxville finds a weak link; matches
R277 (order adds nothing in MLBB). No new test; R277 follow-ups go to meta-review 13.

## 324. Round 279: meta-review 13 (2026-12-07)
Data check 12:09Z: M8 still schedule only; no newer snapshot. R271-R278: 0 adopted (intransitivity null, hero BT worse,
Murphy = skill is resolution and calibration is already ~perfect, forfeit audit clean, M8 monitoring plan, OpenDota not
allowed, pick order FOUND in 1,810 pre-2023 maps but adds nothing, lit dive 12). Tally ~244 tests, 12 adopted, none since
R225. Queue R280-R285 (grep-checked; ban phases R119 were tested only as bans, not with real pick order):
- R280 extend the pick-order check to the extra and more Liquipedia layers (pre-2023 MDL, MSC qualifiers, lower tiers).
- R281 second validation: on draft-order maps, do phase-2 bans target roles the opponent has not yet picked?
- R282 in-draft win probability along the real pick sequence (strength + heroes known after each of 10 picks),
  for live viewing; compare with the role-slot build-up of R144.
- R283 S19/M8 readiness check (runbooks, scoring scripts, snapshots) + data check.
- R284 summary doc refresh (rounds 253-283).
- R285 meta-review 14.

## 325. Round 280: pick-order check on the extra and more layers (2026-12-07)
pick_order_layers.py -> out_pick_order_layers.csv/json (R277 verdict logic; presence pooled per year over core+extra+more,
40,930 maps with full picks and side). Extra: 2 draft order (MDL Indonesia S5 285 maps, SEA Games 2021), 35 role order,
1 unclear. More: 17 draft order (1,239 maps, 2020-22 women's/invitational/LATAM events + GMX Lightborn 2025), 205 role
order (15,184), 7 unclear; 270 tournaments under 30 maps not judged. By year, role order dominates lower tiers already in
2020-21. Total likely-draft-order maps with R277: ~3,365. Descriptive; no model change.

## 326. Round 281: phase-2 bans vs the opponent's open roles (2026-12-07)
ban_phase2_roles.py -> out_ban_phase2_roles.json. Draft-order maps from R277 + R280 (32 tournaments, 2,602 maps with 5+5
bans). Hero role = most common slot in 2023+ role-ordered lists (167 heroes, >=20 picks, >=60% in one slot). Per team:
opponent's open roles after its first 3 picks (mean 2.14 of 5, chance 0.429). Phase-2 bans (last 2) in open roles 0.748
vs phase-1 bans (placebo, made before picks) 0.416; diff +0.332, map-bootstrap CI 0.311-0.351. Hit the opponent's last two
picked roles 0.627 vs 0.385 (+0.242, CI 0.222-0.261). Confirms the pre-2023 lists are real snake order and the 3+2 ban
phase split. Descriptive; no model change.

## 327. Round 282: win chance along the real pick sequence (2026-12-07)
draft_sequence.py -> out_draft_sequence.json. Likely draft-order maps from R277 + R280 (3,375 maps with side and 5+5
picks, 32 tournaments, mostly 2020-22). Strength-free model (lower tiers not linkable to ratings): blue logit = a +
b*form + c*counter on heroes known after snake pick k; stats walk-forward on core+extra+more layers (aliases, shrink
40/10); coefficients leave-one-tournament-out. Side-only LL 0.6935; full draft gain 0.0054 (tournament bootstrap CI
0.0009-0.0102), accuracy 51.0 -> 55.1% (older, weaker draft era, cf. R15). Share of the full gain after each pick:
B1 .37, R1 .22, R2 .39, B2 .45, B3 .43, R3 .53, R4 .58, B4 .66, B5 .72, R5 1.00. Versus R144's random-hero proxy
(16/35/54/75% at 1-4 per side) the real order front-loads blue's first pick (top meta hero) and gives red's last pick
(counter with full view) ~28%. Steps are noisy (non-monotone R1, B3). Descriptive; no model change (live model sees the
full draft before the map).

## 328. Round 283: S19/M8 readiness + data check (2026-12-07 12:21Z)
No new data: MLBBHub regions ph/id/my list seasons 18 and 17 only; /events/m8 = schedule (first slot 2026-12-17 12:00Z,
matches 0); /live empty; newest Mac snapshot mac_update_2026-12-06b. Pipeline dry runs all pass: picks/m8_score.py
--tournament 'M7 World Championship', picks/m8_live.py --once, picks/s19_preseason.py --season 'MPL/Philippines/Season 18'
--dry-run, score_preregistered.py --after 2026-12-07 (items wait for data). M8_RUNBOOK.md unchanged.

## 329. Round 284: summary doc refresh (2026-12-07)
Claude Doc (private doc) gains "Update, rounds 253-283": scoreboard unchanged (nothing
adopted since R225), pick order in ~3,365 pre-2023 maps confirmed by phase-2 bans (75% vs 42%), blue first pick 37% /
red last pick 28% of the draft edge, Murphy calibration ~0, results more transitive than odds, M8 monitoring plan and
readiness, OpenDota not used (robots), walkovers excluded.

## 330. Round 285: meta-review 14 (2026-12-07)
Data check 12:27Z: no new data. R280-R284 0 adopted (all descriptive or readiness). Running tally ~250 tests, 12 adopted,
none since R225; scoreboard pre 65.5 / live series 71.7 / live map 62.8%. New queue, built around the real pick order
(the one genuinely new data feature since R270), grep-checked against R15, R112, R119, R137:
- R286 draft discipline: on draft-order maps, does following meta priority (high-presence heroes picked early) win
  beyond form+counters?
- R287 flex-pick timing: heroes with ambiguous roles picked early vs late (hide role), effect beyond R137 hero flex.
- R288 last-pick counter value: counter term for the final pick (R5/B5 pair) vs earlier picks, by era.
- R289 pick denial: do blue's B2-B3 picks take heroes red wanted (red comfort/meta), and does denial pay off?
  (R119 tested denial by bans only.)
- R290 data check + M8 roster check.
- R291 showcase website research_status refresh.
- R292 meta-review 15.

## 331. Round 286: draft discipline (2026-12-07) NULL
draft_discipline.py -> out_draft_discipline.json. Likely draft-order maps (R277+R280), 3,329 with side and >50 prior maps.
Adherence per team-map = -Spearman(own pick position, as-of-date hero presence; 90-day decayed pick+ban share, all
layers walk-forward). Mean +0.25 (contested heroes go first). Draft-only model form+counter (leave-one-tournament-out)
LL 0.6878; adding blue-minus-red adherence 0.6882 (+0.0003, tournament bootstrap CI 0.0000..+0.0007), full-fit coef
-0.03. Blue win by adherence-gap tercile 53.0 / 49.4 / 50.9%. Adherence is a stable team style (split-half r 0.45 over
243 team-tournaments with 10+ maps) that carries no win information beyond the heroes themselves.

## 332. Round 287: flex-pick timing (2026-12-07) NULL
flex_timing.py -> out_flex_timing.json. Flex = entropy of a hero's slot distribution in 2023+ role-ordered lists (130
heroes, >=20 picks; mean 0.38, max 1.26 nats). Draft-order maps (R277+R280) with all ten heroes rated: 3,311. Within-team
pick position on standardized flex and presence: flex -0.022 slots/SD, presence -0.343 (teams order by contestedness,
not by role hiding). Blue-minus-red mean flex of first two picks on top of form+counters (leave-one-tournament-out):
+0.0003 LL (tournament bootstrap CI -0.0003..+0.0010), coef -0.08. Caveat: role mix of 2020-22 heroes may differ from
2023+. Consistent with R137 (hero flex null).

## 333. Round 288: last-pick counter value (2026-12-07) DESCRIPTIVE
last_pick_counter.py -> out_last_pick_counter.json. Draft-order maps (R277+R280), 3,311. Counter pairs (blue x red, logit
shrunk pair rate, walk-forward) split: (a) R5 x blue five (5 pairs), (b) B4/B5 x red first four (8), (c) other 12; each
as per-pair mean. Single counter coef 2.017 (sum/25) implies equal-value per-pair-mean coefs 0.40 / 0.65 / 0.97.
Fitted: R5 0.99 (90% bootstrap 0.59-1.55), B4/B5 0.27 (-0.59..1.29), other 0.71 (-0.15..1.77). Red's last pick is worth
~2.5x an average pair (the pick made with the full draft in view), consistent with R282. Prediction: split vs single
-0.0002 LL (tournament bootstrap CI -0.0012..+0.0009), no gain. R277's 'late picks don't counter better' was about the
counter strength achieved; this is about its weight.

## 334. Round 289: pick denial (2026-12-07) NULL (confounded)
pick_denial.py -> out_pick_denial.json. Draft-order maps (R277+R280), 3,329. Team comfort = 365-day decayed count of the
team's earlier picks of a hero; denial = log1p(opponent comfort) - log1p(own comfort) of the hero taken. Of blue B2-B3 /
red R3-R4 picks, 57% were heroes the opponent had played. Draft-only form+counter base LL 0.6878. Raw: middle-pick denial
-0.0056 (CI -0.0113..-0.0003), all picks -0.0069, but coefficient negative (own comfort helps, opponent's hurts less).
Control for team strength (log1p decayed map volume + shrunk decayed win rate; alone -0.0407 vs base): denial on top
+0.0003 (CI +0.0001..+0.0004, coef 0.001); own+opp comfort +0.0003 (CI -0.0003..+0.0010). The raw signal was team
strength. Draft-only tests with team-count features need this control (R286 adherence has no counts; unaffected).

## 335. Round 290: data check + era split of the pick-sequence result (2026-12-07 12:44Z)
No new data: MLBBHub /events/m8 matches [] (results_published false), seasons 17-18 only; newest snapshot 12-06b;
picks/m8_teams.csv still team-name fallback (players 0); ranked snapshot 2026-12-07 saved. draft_sequence_era.py ->
out_draft_sequence_era.json: 2020-21 (845 maps) full draft gain only 0.0010 LL, step shares unstable; 2022+ (2,530 maps)
gain 0.0061, shares B1 .31, R1 .18, R2 .41, B2 .50, B3 .51, R3 .61, R4 .67, B4 .70, B5 .79, R5 1.00. R282's pattern
(big first pick, big last counter) is driven by 2022 and holds there (B1 31% vs 37% pooled; R5 step 21% vs 28%).

## 336. Round 291: showcase website research refresh (2026-12-07)
Showcase site (slug c0914919-...) dataset research_status updated (version 2): rounds 290, tests ~256, adopted 12, adopted
since R200 0, next event M8 2026-12-17. CSVs in site_r291/. Adopted list and scoreboard unchanged (pick-order rounds
R277-R290 descriptive only). Sharing untouched.

## 337. Round 292: meta-review 15 (2026-12-07)
Data check 14:34Z: no new data. R286-R291 0 adopted. Tally ~256 tests, 12 adopted, none since R225; scoreboard
unchanged. One methodological lesson (R289): draft-only tests on unlinked tiers need a team-strength proxy when a
feature is built from team counts. Queue:
- R293 strength-control audit (R289 lesson): list every draft-only or team-count test since R277 and re-check any
  without a team-strength control.
- R294 with-strength check of the pick-sequence weights: MPL 2022 draft-order maps in the live model (ratings known),
  do blue's first pick and red's last counter still carry the most?
- R295 S19 season-start addendum to PREREGISTERED_S19.md (options to freeze before S19 starts).
- R296 lit dive 13: draft AI / sequential pick evaluation.
- R297 M8 viewing pack note on draft reading (first pick, last counter, bans on open roles).
- R298 data check.
- R299 meta-review 16.

## 338. Round 293: strength-control audit of draft-only tests (2026-12-07)
Audit of R280-R290 (draft-only, unlinked tiers): pick_order_layers / ban_phase2_roles - no outcome term, unaffected;
draft_sequence / draft_sequence_era / last_pick_counter - hero-only features, no team counts (strength could leak only
through hero choice; R294 checks on MPL 2022 with real ratings); draft_discipline / flex_timing - no team counts but
rerun anyway; pick_denial - team counts, fixed in R289. Reruns (draft_discipline_sc.py, flex_timing_sc.py ->
out_*_sc.json) with team map volume + shrunk decayed win rate in both models: base LL 0.6878 -> 0.6471; adherence
+0.0003 (coef -0.03), early flex +0.0002 (coef -0.15). Both nulls hold.

## 339. Round 294: pick-sequence weights with team strength (2026-12-07) NOT CONFIRMED
draft_sequence_strength.py -> out_draft_sequence_strength.json. Core MPL maps in R277 draft-order tournaments that are in
the rolling test: 343 (MPL ID/PH S9, MY S8-S9, MYSG S6, SG S3). Strength = logit map_p(ensemble). Strength-only LL
0.6815; full draft gain 0.0049 (tournament bootstrap CI -0.0033..+0.0080). Shares by pick erratic (B1 -0.47, R2 -0.73,
B3 0.15, R3 0.66, R4 1.49, B5 0.95, R5 1.00). R288 split with strength: R5 per-pair 0.59 (equal-value 1.08, 90% CI
-2.14..1.58), B4/B5 1.26 (1.73), other 3.57 (2.59); split worse than single counter (+0.0129 LL, overfit). R282's
first-pick share and R288's last-pick weight are not confirmed once strength is in, on this small sample; keep them as
descriptive draft-only findings. Side check: istlesports.com (Frenx 2026-12-07) repackages Liquipedia + id-mpl.com;
nothing new (no pick order, per-map lineups or timelines); not collected.

## 340. Round 295: S19 season-start pre-registration (2026-12-07)
notes/PREREGISTERED_S19.md gains a season-start addendum written before any S19 data: S1 transfer-filled priors
(transfer_prior_rolling.py, md5 053d4f67287ec7e7e214bc99ae796455), S2 two-season memory (two_season.py ens_two, md5
e8921aa37a76c6c8fe0b0ebcc5bb5a3f), S3 experienced-core index (item 1) on the first-5 subset. Scope: each team's first 5
MPL S19 regular-season series (PH/ID/MY), series log loss vs the then-current ensemble, one-sided tournament bootstrap,
cumulative across seasons (R210 rule). Not added: R255 mixture, R103 hierarchical start, newcomer discount (retired).

## 341. Round 296: lit dive 13, draft AI and pick evaluation (2026-12-07)
notes/LITERATURE_DRAFTAI_2026-12.md. Art of Drafting (MCTS), JueWu-Draft, DraftRec, BPCoach (KPL 2022: RF draft-only
56.4%, AUC .572), Draft-Analysis of the Ancients, MSC 2025 MLBB RF/XGBoost (draft 57%; in-game 88% uses same-game stats).
Published draft-only accuracy 55-57% matches ours (R282 55.1%); no paper values pick position with strength controlled.
Next-pick / personalised ideas already tested null (R16, R104, R236, R286). No new test.

## 342. Round 297: M8 viewing pack, reading a draft (2026-12-07)
picks/m8_viewing_pack.py appends a plain-language "Reading a draft" section (kept on regeneration); the current
/mnt/project-files/frenx_vs_model/M8_VIEWING_PACK.md was patched in place (copy in notes/). Content: draft edge ~1 pt per
map, ~5 pts in deciders (R243); 70%+ favourite with agreeing draft 83.5% of domestic maps vs 64.9% against (R177);
phase-2 bans hit opponent's open roles 75% vs 42% (R281); final counter pick not confirmed with strength (R288/R294).

## 343. Round 298: data check + ranked snapshot count (2026-12-07 14:54Z)
No new data (MLBBHub M8 matches 0, seasons 17-18, /live empty; snapshot 12-06b; M8 rosters still name fallback).
/mnt/project-files/ranked_snapshots: 2026-12-05/06/07 files, 133 heroes each, all the same source update (created_at
2026-12-06T03:04Z, identical pick/win/ban rates). One distinct mlbb.io update in ~3 days, so R198's pro-vs-ranked test
(~10 distinct updates) is not reachable by 12-21 at this pace. Plan: re-check 12-14; if <=3 distinct by 12-21, watch-only.

## 344. Round 299: meta-review 16 (2026-12-07)
R293-R298 0 adopted. Tally ~260 tests, 12 adopted, none since R225; scoreboard pre 65.5 / live series 71.7 / live map
62.8%. Queue:
- R300 milestone review (as R200): improvement vs the 2026-12-05 baseline, what worked by family, what is left;
  rerun tools/reproduce_scoreboard.py to confirm the numbers.
- R301 summary doc update (rounds 295-300) + new round-log rows to the GitHub publishing thread.
- R302 M8 Swiss seeding: if seeds/pairing rules are published, seeded m8_sim run; else data check.
- R303 brainstorm: 10 untested hypotheses, each grep-checked against README; pick the top 2.
- R304-R305 run the top 2 from R303.
- R306 data check.
- R307 meta-review 17.

## 345. Round 300: milestone review (2026-12-07)
notes/MILESTONE_R300.md. tools/reproduce_scoreboard.py (32 s, mismatches none): pre-match acc .6546 / LL .6207 (Elo
.6523 / .6252), live series .7171 / .5531 (base .7099 / .5571), live map .6277 / .6451 (base .6170 / .6529), stomp
-0.00197. ~260 tests, 12 adopted, none since R225; draft family is the only consistent new skill; people/context/
external families 0 adoptions. Remaining: M8 prospective test, S19 pre-registered scoring, ranked history, snapshots.

## 346. Round 301: summary doc update + public log rows (2026-12-07)
Summary Claude Doc gains "Update, rounds 295-300" (milestone scoreboard, S19 season-start prereg, lit dive 13, M8 draft
guide, ranked snapshot pace). Round-log rows 299-301 sent to the GitHub publishing thread (public rules applied).

## 347. Round 302: M8 Swiss seeding check (2026-12-07 15:08Z)
Not published: GosuGamers M8 page lists only the format (16-team Swiss, 3 wins advance / 3 losses out, top 8 to a
double-elimination knockout, start 2026-12-17). M7's draw came out ~2025-12-12 (opening-ceremony press release), so
M8's is expected ~Dec 12-16; re-check then and run picks/m8_sim.py with seeded round-1 pairs (R244 note). MLBBHub
/events/m8 still has 0 matches. Nothing run.

## 348. Round 303: brainstorm of 10 hypotheses (2026-12-07)
notes/BRAINSTORM_R303.md, each grep-checked: 6 already covered. Selected: R304 hero meta as predator-prey (does lagged
counter-pressure from rising heroes forecast next-period hero form beyond decayed form?), R305 meta diversity (Simpson
index of recent picks) as a moderator of the favourite's edge (pre-match calibration slope by diversity).

## 349. Round 304: hero meta as predator-prey (2026-12-07)
meta_predator_prey.py -> out_meta_predator_prey.json. For each team's locked heroes, "pressure" = sum over rising heroes (14-day pick share minus 60-day share > 0.01) of rise x logit pair win rate against them. Added (team1 minus team2) to the live map draft model z=[map p, side, draft, form, counters, dm], rolling 2023-26, trained 2021 to prior year, series bootstrap. 6,642 maps; pressure is 81% correlated with hero form. dLL +0.00001 (CI -0.00019..+0.0002), every year ~0. NULL: counter-pressure from rising heroes is already inside hero form (patch-meta rate). The separate share-change forecast was not run since the signal is collinear with form.

## 350. Round 305: meta diversity as moderator of the favourite's edge (2026-12-07)
meta_diversity.py -> out_meta_diversity.json. Diversity = effective number of heroes (1/Simpson) in all picks of the 30 days before a series, all three draft layers. 3,465 rolling pre-match predictions 2019-26. Calibration slope of the ensemble by diversity tercile: low 0.93, mid 0.85, high 0.90 (flat; higher accuracy in the high tercile, 67.3 vs 64.7%, is just later years, since diversity rises 25 -> 43 heroes from 2019 to 2026). Walk-forward interaction logit(p) x diversity: dLL +0.0074 (CI +0.0025..+0.0141), worse; 2022-26 each ~0, the damage is 2020-21 when the trend extrapolates. NULL/WORSE: a varied meta does not make favourites less reliable.

## 351. Round 306: data check (2026-12-07 15:22Z)
MLBBHub: PH/ID/MY seasons still 17-18 only; /events/m8 = schedule only (matches 0, results_published false); /live empty. Liquipedia snapshots: newest still mac_update_2026-12-06b. mlbb.io ranked snapshots 12-05/06/07 files differ only by fetch (source still one distinct update, see R298). Web search: no M8 Swiss draw article yet (M7's was ~Dec 12). Nothing to run; re-check Dec 12-16.

## 352. Round 307: meta-review 17 (2026-12-07)
Rounds 300-306: 2 new tests (R304 predator-prey, draft family: null; R305 meta diversity, context family: worse), 0 adopted; the rest were milestone/doc/data/brainstorm rounds. Running total ~264 tests, 12 adopted, none since R225 (82 rounds). Data: no M8 results, no S19, no newer snapshot. Queue R308-R315 (from BRAINSTORM_R303 leftovers + new): R308 hero-meta speed x stomp term (#10: does the stomp coefficient depend on the era's median map length), R309 local-linear-trend Kalman rating velocity (#3, never tested as a trend state), R310 young-roster learning curve within a season (#7: share of players in first MPL season x season-half residual), R311 summary doc refresh 301-310, R312 data check + M8 Swiss draw, R313 lit dive 14 (evolutionary game theory of metas), R314 GitHub rows + site research_status refresh, R315 meta-review 18.

## 353. Round 308: hero-meta speed x stomp term (2026-12-07)
meta_speed_stomp.py (built from meta_predator_prey.py, pressure off) -> out_meta_speed_stomp.json. Era speed = trailing 60-day median core map length (17.0 min in 2023 -> ~15-15.7 since 2024). Stomp coefficient by speed tercile: short metas -0.37, mid -0.34, long -0.42 (flat; sign = stomp winner keeps the edge). Interaction dm x (median length - pre-2023 mean) in the live map model, rolling 2023-26: dLL +0.00014 (CI -0.00063..+0.00087), years mixed. NULL: the 16-minute stomp threshold works the same in fast and slow metas, so no era-relative threshold is needed.

## 354. Round 309: rating velocity, local-linear-trend Kalman (2026-12-07)
trend_kalman.py -> out_trend_kalman.json. EB-Kalman with a per-team slope state (strength drifts by slope x days between series; slope prior variance S0, reset per team-tournament), run through the official rolling_eval.py (engine swap); S0 = 0 reproduces out_rolling_predictions.csv exactly (0 changed rows). Rolling 2019-26 vs current ensemble, tournament bootstrap: S0 tuned per league-year from {0, 1e-5, 4e-5} +0.00024 LL (CI -0.00012..+0.00062, acc 65.46 -> 65.35%); fixed 1e-5 -0.00013 (CI -0.00049..+0.00015); fixed 4e-5 +0.00013; 1.6e-4 +0.0017 (acc -0.3 pts). NULL: no usable within-season trend; consistent with R117 (streaks = independence) and R145 (momentum hurts). Teams don't "keep improving" beyond what the level filter already captures.

## 355. Round 310: young-roster in-season learning (2026-12-07)
rookie_learning.py -> out_rookie_learning.json. Rookie = roster-card player whose first domestic MPL tournament is this one (first try with per-series "seen" sets was wrong: season cards are constant, so rookies vanished after a team's first series). Ensemble residual for rookie-heavy teams (share >= 0.4): early -3.3 pts (SE 1.8), mid -0.3, late -1.1; other teams +1.6/+0.1/+0.5. Walk-forward recalibration on 2021-26 (fit 2019+): rookie share diff + share x phase -0.0020 LL (CI -0.0038..-0.0002, every year negative), but share alone gives -0.0017, so the "learning" interaction adds only ~-0.0003. Rookie share correlates -0.57 with the frozen experienced-core index (R116) and adds -0.0003 beyond it (CI -0.0013..+0.0005; index alone -0.0022 on these rows). CONCLUSION: same experience family as the pre-registered index (which replicates here on 2021-26 walk-forward); no separate in-season learning curve. No new candidate; S19 scoring of the frozen index covers it.

## 356. Round 311: summary doc refresh (2026-12-07)
Summary doc has a new section "Update, rounds 301-310" (scoreboard unchanged; hero-meta, stomp/momentum, young-roster results; housekeeping). Last paragraph id mpy6dzx40n6.21700.

## 357. Round 312: data check + reproducibility re-run (2026-12-07 15:42Z)
Nothing new: MLBBHub seasons 17-18, /events/m8 0 matches (results_published false), /live empty, newest snapshot mac_update_2026-12-06b, no M8 Swiss draw found. tools/reproduce_scoreboard.py re-run after R304-R311: 0 mismatches, 29.6 s (no research round touched production files).

## 358. Round 313: lit dive 14, evolutionary game theory of metas (2026-12-07)
notes/LITERATURE_EGT_2026-12.md: EGTA/alpha-rank (arXiv 1803.06376, 1903.01373), Hearthstone meta cycling (HSReplay 2020, arXiv 1907.01623, 2008.07663). Card-game metas cycle through frequency-dependent payoffs; our R304/R14/R271 show no exploitable cycling in MLBB beyond hero form. One untested idea queued: R316 frequency-dependent hero form (form x pick share).

## 359. Round 314: GitHub rows + showcase site refresh (2026-12-07)
Rows 308-313 and safe files sent to the GitHub publishing thread. Showcase site dataset research_status -> version 3 (round 313, ~267 tests, 12 adopted, 0 since R200; asset /_blob/82f9eeecbf8ff13e684281ba1e05de93); CSVs in site_r314/.

## 360. Round 315: meta-review 18 (2026-12-07)
R308-R314: 3 tests (R308 meta speed x stomp null, R309 trend Kalman null, R310 rookie share = experience family, no new candidate), 0 adopted; plus doc refresh, data check (scoreboard reproduces), lit dive 14, GitHub/site refresh. Total ~267 tests, 12 adopted, none since R225 (90 rounds). Family tally since R225: draft 0/9, momentum/rating dynamics 0/6, experience (frozen index replicated twice), context 0/8. Queue (duplicates checked): R316 frequency-dependent hero form (form x pick share); R317 strength-adjusted hero form/counters (hero results minus expected from team strengths, instead of raw win rates; R140 did team residual form, not hero); R318 Ramadan effect on MPL ID/MY teams (dated calendar, vs PH/SG same days); R319 league-specific draft coefficients (pooled vs per-league weight); R320 data check; R321 lit dive 15 (opponent adjustment of item/player stats, adjusted plus-minus); R322 largest live-model misses 2025-26 (descriptive anatomy for Frenx); R323 meta-review 19.

## 361. Round 316: frequency-dependent hero form (2026-12-07)
form_share.py (built from meta_predator_prey.py) -> out_form_share.json. Popularity = mean 60-day decayed pick share of a team's 5 heroes (all layers, walk-forward; mean 0.225). Live map model, rolling 2023-26 (4,606 maps): popularity diff +0.00004 LL (CI -0.00025..+0.00034); form x popularity +0.00005 (CI -0.00006..+0.00015); both +0.00009. Last-fold coefficients have the expected negative sign (popular heroes' form slightly over-stated) but carry no out-of-sample value. NULL: replicator-style frequency dependence is too small to use; drafting popular vs off-meta heroes is not itself a signal (corr with form 0.02).

## 362. Round 317: strength-adjusted hero stats (2026-12-07)
hero_adjusted.py -> out_hero_adjusted.json. Hero form, pair counters and synergy credited with 0.5 + (y - p_map) (p_map = pre-series map probability from the rolling ensemble) instead of raw y; only 31.6% of all drafted maps have a rating (core MPL 2019+), the rest stay raw. Adjusted and raw stats correlate 0.988. Live map model, rolling 2023-26 (4,606 maps): replacing raw with adjusted form/counters -0.0003 LL (CI -0.0008..+0.0002), negative in all four years; adding both +0.0002. WEAK, consistent-sign but n.s.; watch item. Follow-up queued as R324: residualise every layer with a walk-forward Elo built inside each layer, so the other 68% of maps are adjusted too.

## 363. Round 318: strength-adjusted hero stats on all layers (2026-12-07)
hero_adjusted_all.py -> out_hero_adjusted_all.json. Walk-forward logit Elo (K 0.15, day-blocked, team keys from each layer's series.csv) gives p for 100% of drafted maps. Live map model, rolling 2023-26 (4,606 maps): replace raw with Elo-credited stats -0.0004 LL (CI -0.0014..+0.0004; 2024 positive), ensemble-where-available-else-Elo -0.0006 (CI -0.0014..+0.0002, all years <= 0), add both ~0. Tuning view 2021-22 (1,515 maps): all variants worse (+0.0003..+0.0004). NOT A CANDIDATE: the R317 sign holds in 2023-26 but fails in the tuning years and no CI excludes 0. Raw hero win rates are already good enough; strong teams don't inflate hero stats enough to matter (corr raw vs adjusted 0.96). Watch item only (adjusted variant B -0.0006).

## 364. Round 319: league-specific draft weights (2026-12-07)
league_draft_weights.py -> out_league_draft_weights.json. Live map model with form and counter terms interacted with league (MPL PH/ID/MY/SG), ridge on the interactions only. Tuning years 2021-22 pick the largest shrinkage (lam 1000; lam 1 +0.0017, 10 +0.0003, 100 +0.00003 worse than pooled), so rolling 2023-26 = pooled (+0.00001). Unshrunk weights trained to 2025 trade form against counters by league (PH form .51/counter .83, ID .07/4.0, MY .45/2.0, SG .54/3.7) - the two terms are collinear and the split is noise. NULL: drafts matter about equally in every MPL league; one pooled set of draft weights is right.

## 365. Round 320: data check + adjusted hero stats on the MSL holdout (2026-12-07 16:06Z)
Data: nothing new (MLBBHub 17-18, M8 0 matches, snapshot 06b). Robustness: mm_adjusted.py (built from mm_holdout.py) -> out_mm_adjusted.json. R318 variant B (ensemble map p where available, in-layer Elo elsewhere) vs raw hero stats, both shrink (40,10,3), live-map coefficients fitted on the 4 MPLs and applied unchanged to MSL Myanmar/Thailand 2023+ (721 maps, never used for fitting): adjusted vs raw -0.0025 LL (CI -0.0052..+0.0002), acc 68.1 -> 69.4%; Thailand -0.0065 (CI excl 0), Myanmar -0.0001, MM S4 +0.0008. Running tally for adjusted hero stats: rolling 2023-26 -0.0006 (n.s.), tuning 2021-22 +0.0003 (worse), MSL holdout -0.0025 (borderline). Stays a WATCH ITEM (added to the S19/M8 watch list conceptually: score raw vs adjusted on M8/S19 maps with no refit).

## 366. Round 321: lit dive 15, adjusted plus-minus for hero stats (2026-12-07)
notes/LITERATURE_ADJUST_2026-12.md: RAPM (basketball), Bayesian APM for Dota 2 (JQAS 2020), arXiv 2403.04873. Adjustment matters when skill gaps are large (ranked play), less among pros - consistent with R317-R320 (raw vs adjusted corr 0.96-0.99, small n.s. gains). Queued R325: RAPM-style walk-forward ridge with strength offset + hero indicators (R272 had no strength offset).

## 367. Round 322: biggest live-model misses 2025-26 (2026-12-07)
biggest_misses.py -> out_biggest_misses.json + notes/BIGGEST_MISSES_2025_26.md (copy in frenx_vs_model/). 2,366 out-of-sample drafted maps 2025-26: 80%+ calls 106, lost 9 (8.5%) vs 17.6 expected (underconfident at the top, as in R132; no recalibration). 7 of 9 big map misses are game 2 after the favourite won game 1 (51% of 80%+ calls are game 2); draft disagreed with the favourite in 44% of misses vs 25% of calls. Series misses dominated by MPL MY S17-18 (SRG lost as 94-96% favourite twice; AC Esports 3 upsets). Descriptive.

## 368. Round 323: meta-review 19 (2026-12-07)
R316-R322: 5 tests (R316 form x popularity null, R317/R318 strength-adjusted hero stats weak, R319 league draft weights null, R320 MSL holdout of adjusted stats borderline -0.0025), 0 adopted; 1 new watch item (adjusted hero stats, in frenx_vs_model/S19_M8_watchlist.md); descriptive biggest-misses note. Total ~272 tests, 12 adopted, none since R225. Draft family is the only one still producing same-sign signals. Queue: R324 Ramadan effect MPL ID/MY; R325 RAPM-style walk-forward ridge hero model with strength offset; R326 tools/watch_score.py (scores every watch item raw vs variant on new maps, no refit; M8-day ready); R327 MY S17-18 upset audit (scores/sides vs MLBBHub for the series behind the biggest misses); R328 data check; R329 lit dive 16 forecast combination / Bayesian model averaging with few data; R330 summary doc refresh 311-329; R331 meta-review 20.

## 369. Round 324: Ramadan as a league-level calendar factor (2026-12-07)
ramadan.py -> out_ramadan.json. League-level only (MPL ID/MY vs PH/SG controls); no team or player religion data used or inferred. Rolling ensemble, Ramadan dates 2019-26 hardcoded. ID/MY: 209 series in Ramadan, favourites +1.3 pts vs predicted (CI -6.4..+9.3), other days +0.5; accuracy 66.5 vs 65.6%; calibration slope 0.96 vs 0.99. Controls PH/SG: +1.8 vs -3.7 (difference CI spans 0). Map length difference-in-differences: ID/MY maps +1.0 min longer in Ramadan relative to PH/SG (17.4 vs 16.5 min; PH/SG 16.9 vs 17.0), CI -0.2..+2.4; may be season-phase timing (Ramadan often falls late in ID/MY seasons). NULL for prediction: no change in favourites' edge or calibration; slightly longer games is a hint only.

## 370. Round 325: RAPM-style hero ratings with team-strength offset (2026-12-07)
hero_rapm.py (built from hero_bt.py) -> out_hero_rapm.json. Walk-forward hero ratings with map logit = strength offset (ensemble map p where available, in-layer logit Elo elsewhere) + sum own hero ratings - opponent's, L2 shrink; (eta, lam) chosen on <=2022 in-sample = (0.01, 0) (shrink never helped). Live map model, test 2023-26 (4,606 maps): vs no draft -0.0052 LL (finds the draft signal), vs form+counter +0.0015 (CI +0.0005..+0.0024, worse), as add-on +0.0027 worse; corr with form 0.91. WORSE, same as R272 without the offset: adjusting for team strength inside a joint hero model does not beat plain shrunk win rates + pair counters. Adjusted-hero-stat family (R317/R318/R320/R325) closed apart from the M8/S19 watch item.

## 371. Round 326: tools/watch_score.py (2026-12-07)
Scores live-map watch items on maps on/after --after with coefficients fitted only before that date (2021+), series bootstrap, one-sided p; PASS = dLL < 0, p < .05, >= 60 maps. Automated: R317-R320 adjusted hero stats (variant B, replace) - reuses hero_adjusted_all.py's row builder. Rows come from out_rolling_predictions.csv (4 MPLs), so this scores S19 maps, not M8 (internationals). Other watch items (R171, R173, R174, R165, R179, R241, R145) listed as manual. Pseudo dry run --pseudo-after 2026-06-01 (NOT A TEST): 671 maps, dLL -0.0012, p 0.145 (out_watch_score_PSEUDO_NOT_A_TEST.json). notes/M8_RUNBOOK.md step 7b added.

## 372. Round 327: MPL MY S17-18 upset audit (2026-12-07)
No data errors: S18 SRG upsets match MLBBHub (hub has MY S18 only). SRG 2025-26: 36 series, 29.9 expected wins vs 31 actual; at 85%+ 19.0 expected of 21 vs 18 won - calibrated, not overrated; 2026 SRG transfers were academy/substitute moves only. All MY 85%+ favourites 2025-26: 86.1% vs 90.7% expected (n 36), small overreach consistent with R21/R151, within noise. Genuine upsets. Appended to notes/BIGGEST_MISSES_2025_26.md (copy in frenx_vs_model).

## 373. Round 328: data check + site status (2026-12-07 19:35Z)
Nothing new: MLBBHub seasons 17-18, M8 0 matches, /live empty, snapshot 06b, no M8 Swiss draw in search. Showcase site research_status -> version 4 (327 rounds, ~276 tests, 12 adopted; asset /_blob/0aa1c8f9a7e5ecf5d2f60a8c960f39f2; CSV site_r328/).

## 374. Round 329: lit dive 16, forecast combination (2026-12-07)
notes/LITERATURE_COMBINE_2026-12.md. The forecast-combination puzzle explains why R20 stacking, R113 extremizing, R218 grid averaging and R259 phase weights failed: estimated weights are noise at our sample size, and members built from results correlate above 0.95. The equal Elo+EB-Kalman logit pool is the textbook choice. Gains need a member with new information. Queued screening rule: check ensemble ambiguity (Krogh-Vedelsby) before testing new members. Nothing tested.

## 375. Round 330: summary doc refresh, rounds 311-329 (2026-12-07)
Added the section "Update, rounds 311-329" to the research summary doc: adjusted hero stats closed except the MSL watch item, biggest misses + MY audit, watch_score tool, the nulls, three lit dives, scoreboard unchanged. No code changes.

## 376. Round 331: meta-review 20 (2026-12-07)
Rounds 324-330: Ramadan null, RAPM hero ratings worse, watch_score tool, MY upset audit (genuine), data check, forecast-combination lit dive, summary doc refresh. Scoreboard unchanged (65.5 / 71.7 / 62.8), 12 adopted.
Queue: R332 ambiguity screen (Krogh-Vedelsby: out-of-sample ambiguity of Glicko, trend Kalman, gold-margin Elo, player Elo vs the Elo+EB-Kalman pool; rule = only test members with >=2x pair ambiguity); R333 data check (M8 draw, S19); R334 lit dive 17 (esports-specific prediction literature 2024-26, MOBA draft and in-game models); R335 brainstorm "new information" members passing the screen; R336 test the best brainstorm idea; R337 data check + site status; R338 GitHub/summary housekeeping; R339 meta-review 21. Dated items: M8 Swiss draw re-check Dec 12-16 then seeded m8_sim; mlbb.io re-check Dec 14; M8 runbook from Dec 17.

## 377. Round 332: ensemble ambiguity screen (2026-12-07)
ensemble_ambiguity.py -> out_ensemble_ambiguity.json. 3,492 rolling out-of-sample series. The Elo/EB-Kalman pair has logit corr 0.93 and ambiguity 0.00127. Of 7 saved candidate members (plain Kalman, EB calibrated, transfer-prior Elo/EB-Kalman, trend Kalman 1.6e-4 / 4e-5, asymmetric-K EB-Kalman), only trend Kalman q=1.6e-4 passes the 2x ambiguity rule (2.37x), but its disagreement with the pool carries no signal (corr with the pool residual 0.003), and a 3-member equal pool is worse (+0.0005 LL). The best signal is plain Kalman (0.026, 3-pool -0.0003). Lesson: ambiguity alone is not enough. Screen rule revised: ambiguity >= 2x pair AND signal corr >= 0.05. No results-only member passes; this confirms saturation. Descriptive only, nothing adopted.

## 378. Round 333: data check (2026-12-07 19:50Z)
Nothing new. No M8 Swiss draw found by web search (the M7 draw came about 5 days before the event, so expect it around Dec 12-16). Newest Mac snapshot is still mac_update_2026-12-06b, and the latest ranked snapshot is 2026-12-07.csv (the 6-hourly task). MLBBHub is reachable (200), with no new season expected before S19.

## 379. Round 334: lit dive 17, esports prediction (2026-12-07)
notes/LITERATURE_ESPORTS_2026-12.md. Draft counters > hero strength, player-champion mastery matters only in ranked, and pre-match pro models sit near 60-70% with odds as the ceiling. All of this matches our results. The extra signal sources in the literature (betting odds, minute-level telemetry) are unavailable under our rules. New-information idea: ranked hero win rates from the mlbb.io snapshots as a draft prior. It needs 30+ days of snapshots (~Jan 5) and is on the watch list.

## 380. Round 335: brainstorm of non-results signals (2026-12-07)
notes/BRAINSTORM_R335.md: 10 signals scored. Most are closed by earlier rounds (box scores, transfers, staff, schedule, patches, stakes, experience). On watch: ranked hero rates (Jan), player age (needs a Mac fetch). Chosen for R336: cross-region imports. The EB prior's 'imp' column uses league-relative strength, so the PH-to-MY/SG/ID level gap is invisible. Test splits imp into from-PH count/strength vs other.

## 381. Round 336: PH-import level shift in the season-start prior (2026-12-07)
import_gap.py -> out_import_gap.json. Only 1-5 MY/SG/ID team-seasons a year have a player arriving from MPL PH (31 in 2022-26). (A) Pre-registered split prior [core, mover, imp_other, imp_ph, ph_n]: much worse (ensemble +0.0074 LL, EB-Kalman +0.037 early phase). The 2023 fit explodes (imp_ph coef 59.6 on ~3 cases), so it overfits. Screen: diverse (2.9x) but no signal (0.009). (B) Exploratory, ph_n only on top of imp: -0.00013 LL, n.s. (CI -0.00067..0.00037), +0.2 pt accuracy. SG better, ID/MY slightly worse, 2026 worse. Not adopted. Imports are too rare to estimate a league gap from season-start data; the existing imp column already absorbs most of it.

## 382. Round 337: data check + site status (2026-12-07 20:03Z)
Nothing new: the snapshot is still mac_update_2026-12-06b and the ranked snapshot is 2026-12-07. I skipped the web search because the last check was 13 minutes earlier, and the M8 draw is expected Dec 12-16. Site dataset research_status updated to v5 (337 rounds / 278 tests / 12 adopted; site_r337/).

## 383. Round 338: housekeeping (2026-12-07)
Summary doc section "Update, rounds 330-337" added. Player-age feasibility (notes/PLAYER_AGE_FEASIBILITY.md): there are no birth dates in any cloud layer. Raw player pages exist only on the Mac (~/mlbb_data/player_cache). Next Mac session: count non-empty birth_date for MPL roster slots; test only if coverage >= 60%. No folder access was requested while Frenx is away.

## 384. Round 339: meta-review 21 (2026-12-07)
Rounds 332-338: ensemble ambiguity screen (no results-only member passes; rule = ambiguity >= 2x AND signal >= 0.05), esports lit dive (we sit where results+draft models end; ranked hero rates on the watch list for Jan), brainstorm of 10 non-results signals, PH-import level shift null, data check, site v5, summary doc, player-age feasibility (Mac-only birth dates). Scoreboard unchanged; 278 tests, 12 adopted.
Duplicate check: TrueSkill/player Bayesian (R238), Murphy decomposition (R273), first pick x draft (round 47), same-day upset waves (R201-207) and changepoint lit (R~250) are already done, so they are dropped.
Queue:
- R340: side advantage by patch. Does the blue/red edge vary by patch beyond noise (random-effects variance), and does a per-patch side term help the live map model?
- R341: hindsight-gap decomposition. The share of (model LL - hindsight LL) by phase, league and year, to direct effort.
- R342: lit dive 18 on crowd forecasts (pick'em, fan polls) as free new information, and whether any MLBB pick'em percentages are public.
- R343: the test chosen by R342, or else map length as a strength-gap signal pre-match (check for duplicates first).
- R344: data check.
- R345: brainstorm 2 (reframed questions).
- R346: GitHub rows 332-345 + site status.
- R347: meta-review 22.
Dated: M8 draw Dec 12-16, mlbb.io Dec 14, M8 runbook Dec 17.

## 385. Round 340: side advantage by patch (side_patch.py, 2026-12-07)
5,971 maps with known side, 2021-26, 44 patches with 20+ maps. Blue wins 51.7% overall. Per-patch rates are exactly as spread as binomial noise predicts: chi-square 43.4 on 43 df (p 0.46), and the between-patch SD is 0.4 pts. A walk-forward per-patch side term (shrunk to the running rate, k 20/60/150) changes live-map LL by -0.00002 to +0.00004 (CIs span 0), and its coefficient is negative. NULL. The side edge is a constant ~1.7 pts, already in the model's global side term. Patches don't move it.

## 386. Round 341: where the remaining error sits (gap_decomposition.py, 2026-12-07)
3,492 OOS series (2019-26). The ensemble LL is 0.6207 and the hindsight LL is 0.5973 (leave-one-series-out season BT, an upper bound), so the gap is 0.0233.
- **By phase:** early thirds of a tournament carry 67% of the gap (0.046/series), mid 38%, late -4% (the model matches hindsight at season end).
- **By closeness:** series that hindsight calls 80%+ lopsided carry 53%.
- **Combined:** early x lopsided alone is 53% of the whole gap (446 series; model 75.8% vs hindsight 83.9% accuracy).
- **By year:** 2019-20 account for 55% (warm-up years with little history); 2021-26 average 0.0074-0.019.
- **By league:** PH 49%, MY 37%, ID 27%. SG is negative (small tournaments make the leave-one-out BT noisy).
- **Calibration:** the early phase is calibrated (2021-26 slope 0.98; mid 0.85, late 0.83). The early gap is missing information, not miscalibration, so rescaling cannot fix it.

Direction: the only big lever left is knowing at season start which teams are clearly stronger or weaker. That needs pre-season information about rosters, scrims and form that results don't hold. It confirms finding 6 with LL shares across all leagues.

## 387. Round 342: lit dive 18, crowds and experts (2026-12-07)
notes/LITERATURE_CROWDS_2026-12.md. Crowds roughly match markets and models. Their extra value is at regime changes, i.e. our early-season gap. Small expert panels beat big crowds. MLBB pick'em percentages are not public. Pre-season power rankings are published per season (ONE Esports, thegame.ph, Hotspawn, dugout.ph and others), readable article by article via WebFetch. Rule note: rankings are human opinion, so they are research only and adoption needs Frenx's OK. R343: collect PH pre-season rankings S11-S18 and test the residual over the EB prior.

## 388. Round 343: expert pre-season power rankings (preseason_rank.py, 2026-12-07)
I read articles one at a time with WebFetch (no scraping) and found only three MPL PH seasons with a full ranking published before week 1, 2022-26: S10 (GosuGamers), S15 (Hotspawn) and S17 (Hotspawn + thegame.ph, averaged). S11's preview is unranked, S16's ranking came after week 1, and S9's list is truncated. That gives 24 team-seasons, stored as ranks + URLs only in preseason_rankings_ph.csv.
- **Experts vs the truth:** expert rank vs hindsight season strength gives Spearman 0.53 (team-bootstrap CI 0.12..0.73). Our EB prior scores 0.50 (0.15..0.73).
- **Experts vs our prior:** the two agree 0.74-0.91 per season.
- **Beyond the prior:** expert rank vs the residual after our prior is 0.28 (CI -0.14..0.56). That meets the size bar (0.25) but not the CI bar, with tiny n.
- **Per season:** S17 is where the experts beat us (0.60 vs 0.24).

Verdict: suggestive, not shown. Experts mostly know what our prior knows, plus maybe a little more. Research only (opinion data). Watch item: log the S19 pre-season ranking prospectively when published (~Feb 2027). R345 brainstorm: find ID/MY pre-season rankings to raise n.

## 389. Round 344: pre-season rankings, ID + MY added (2026-12-07)
I added pre-week-1 rankings for ID S10 and S12 (S12 is tiered) and MY S10, S11 and S17 (GosuGamers, Hotspawn), read one article at a time with WebFetch. preseason_rankings.csv now holds 8 league-seasons, 69 team-seasons. preseason_rank.py is generalised to all three leagues, with a season-block bootstrap.
- **Experts vs the truth:** Spearman 0.47 (CI 0.26..0.63), vs 0.38 (0.16..0.58) for our EB prior. Experts are somewhat better at ranking a new season.
- **Beyond the prior:** expert rank vs the residual after our prior is 0.22. The team CI is -0.01..0.42 and the season-block CI -0.03..0.46.
- **By league:** PH 0.34, ID 0.55 (n 17), MY 0.02.

The pre-registered bar (>= 0.25 with the CI excluding 0) is **not met**, but it is close. Two RRQ/RED keys were ambiguous; the choices are noted in the csv. Verdict: suggestive. This is the first non-results signal that points the right way on the season-start gap (R341). No adoption (opinion data). Watch item: log S19/MY S18/ID S19 pre-season rankings prospectively.

## 390. Round 345: data check + brainstorm 2 (2026-12-07)
Data: nothing new. notes/BRAINSTORM_R345.md lists the candidate expert inputs: off-season events, transfers, org history, pedigree, coaches. All were tested earlier and are null out of sample (R7, R219, R26/R87-90, R120, R97, R176, R182, R33, R5). Note that R341 partly repeats R213. Chosen for R346: decompose expert rank on our prior plus those proxies, to tell whether experts use public signals (already rejected) or private information (scrims), which would make the gap a data problem.

## 391. Round 346: what drives expert pre-season rankings? (expert_decomp.py, 2026-12-07)
69 ranked team-seasons in 8 league-seasons, all values standardised within season.
- **What experts track:** our EB prior explains 48% of expert rank. Adding public proxies (org's last-season strength, best returning player's carried strength, off-season international results, roster continuity) raises that to 57% (partial R2 0.19). Experts lean on continuity (coef 0.26) and star carry (0.18) beyond our prior.
- **Do those proxies predict anything?** Barely. Against the truth residual they score |rho| <= 0.12, matching the earlier null tests.
- **What's left over:** after removing prior + proxies from both, expert residual vs truth residual is 0.20 (season-block CI 0.007..0.345). That is the part of expert judgment that is not in public results and that does predict the season.

Reading: experts partly re-weight public signals, which doesn't help, and partly know something private (scrims, bootcamps), which does. Small n, and the CI barely excludes 0, so it is suggestive. It confirms the season-start gap is a data problem, not a modelling one. Action: prospective logging of pre-season rankings (watch list). Research only.

## 392. Round 347: housekeeping (2026-12-07)
GitHub rows 332-347 + safe-file list sent (/mnt/project-files/github_publish/research_rows_332-347.md). I flagged preseason_rankings.csv: it holds third-party ranks + URLs, no text. Site research_status is now v6: 347 rounds / 282 tests (+R340, R343, R344, R346) / 12 adopted (site_r347/).

## 393. Round 348: meta-review 22 (2026-12-07)
Rounds 340-347:
- side x patch null;
- gap decomposition: early-season lopsided series = 53% of the gap, early phase calibrated (extends R213);
- crowds lit;
- expert pre-season rankings: they beat our prior at ranking new seasons (0.47 vs 0.38), residual 0.22, n.s.;
- decomposition: the useful part of expert judgment looks private;
- housekeeping.

Scoreboard unchanged; 282 tests, 12 adopted. The main open thread is the season-start information gap, which looks like a data problem.

Dropped as duplicates: the lit dive on structural breaks / off-season (R223) and Swiss/tournament simulation checks (R57, R65, R66, R83).

Queue:
- R349: value of information (VOI). How much LL would better pre-season information buy? Mix the EB prior with the hindsight strength at weight a, find the a matching the experts' 0.47 rank correlation, and report the LL/accuracy gain. This puts a ceiling on what logging rankings could deliver.
- R350: prospective ranking log scaffold (notes/PRESEASON_RANKING_LOG.md + preseason_rank.py --season) for PH S19, ID S19, MY S18. No fetch until articles appear.
- R351: watch-list readiness review (table of every watch item, data needed and date).
- R352: summary doc update for rounds 338-351.
- R353: brainstorm 3, reframed questions.
- R354: date-gated data check (M8 draw from Dec 12).
- R355: test from brainstorm 3.
- R356: meta-review 23.

## 394. Round 349: value of pre-season information (voi_preseason.py, 2026-12-07)
This is an oracle ceiling, not a model. The EB-Kalman starting mean is mixed with hindsight season strength at weight a, inside the official rolling_eval (2019-26, 3,492 series).
- **Ranking quality of the starting estimate** (within-season Spearman with the truth): 0.37 at a=0, which matches the prior's 0.38 in R344. It rises to 0.60 at a=0.1, 0.73 at 0.2 and 0.93 at 0.5.
- **Ensemble LL gain:** -0.0069 at a=0.1, -0.0135 at 0.2, -0.0202 at 0.3, -0.0320 at 0.5. Accuracy 65.5 -> 66.4 / 66.8 / 67.4 / 68.5%. Most of the gain is early season (EB early -0.026 at a=0.1).
- **At expert level** (Spearman 0.47, a ~0.044 by interpolation): about -0.003 ensemble LL and +0.4 pt accuracy. That is comparable to the adopted draft gains, but the source is opinion data. A 0.2-level source (scrim-level knowledge) would be worth about +1.3 pts.

Reading: pre-season information is the single biggest lever left. Even perfect-ish knowledge (a 0.5) caps the pre-match gain at about +3 pts (68.5%). Expert rankings would buy at most about +0.4 pt. Worth logging prospectively; not worth bending the opinion-data rule for.

## 395. Round 350: prospective pre-season ranking log (2026-12-07)
notes/PRESEASON_RANKING_LOG.md (copy in frenx_vs_model/) holds the protocol for logging pre-week-1 expert rankings (WebFetch, one article at a time), freezing our EB prior the same day, and scoring after the season. Pre-registered rule: >= 12 league-seasons, rho >= 0.25 with the CI excluding 0. preseason_rank.py gains `--season "MPL PH|Season 19"` (expert / prior / truth printout); the default output is unchanged (0.221). Season starts: PH S19 not announced (odd seasons started Feb 28, 2025 and Mar 20, 2026, so expect Feb-Mar 2027), ID S19 ~Feb-Mar, MY S18 ~Mar 2027.

## 396. Round 351: watch-list readiness (2026-12-07)
notes/WATCHLIST_READINESS_2026-12.md (copy in frenx_vs_model/) lists 7 frozen tests, 10 watch items and 4 M8 runbook steps, each with its data, date, script and pass rule. Six manual watch items had no written pass rule; rules were added now, before any new data exists. Two gaps remain: a ranked-prior script (write ~Jan 5 when 30 days of snapshots exist) and a player-age parser (needs the Mac).

## 397. Round 352: summary doc update, rounds 338-351 (2026-12-07)
Research summary doc section "Update, rounds 338-351" added: side x patch null, gap decomposition, expert rankings, value-of-information ceiling, ranking log + readiness table. Scoreboard unchanged.

## 398. Round 353: brainstorm 3 (2026-12-07)
notes/BRAINSTORM_R353.md: 5 reframed questions. Four are closed by earlier rounds: Bo1 volatility (R65/R82/R105), cross-region calibration (R59/R62/R113), stable rosters (R213), and roster-conditional learning speed (R22; already built into EB-Kalman's start variance). Chosen for R355: a live-model gap decomposition against a hindsight-map oracle, to see whether live headroom is carried-over strength error or map-specific.

## 399. Round 354: where the live model's error sits (live_gap.py, 2026-12-07)
4,502 maps (2023-26, all with drafts). Live map model LL 0.6449 vs an oracle with hindsight map strength 0.6343, so the gap is 0.0105.
- **By phase:** early 71%, mid 35%, late -7%. This is the same pattern as pre-match (R341).
- **By map number:** G1 47%, G2 33%, G3+ 20%.
- **By score state:** level 74%, behind 19%, ahead 7%.
- **By league:** MY 42%.
- **Draft terms:** they help equally with or without perfect strength knowledge (-0.0077 model vs -0.0081 oracle). The gap is the same with no draft terms at all (0.0101).

Reading: the live headroom is almost entirely carried-over team-strength error from the season start. Draft information is orthogonal to strength, and the model already uses it fully. Better draft modelling cannot close the live gap; only better early-season strength knowledge can (see R349).

## 400. Round 355: meta-review 23

Rounds 348-354 point at one lever, **early-season team strength**:
- Pre-match: early-season lopsided series make up 53% of the 0.0233 LL gap to hindsight. The late-season gap is about 0.
- Live: 71% of the 0.0105 LL gap to the oracle is early-season. Draft information is orthogonal to strength and already used fully.
- Experts' pre-season rankings carry a small private signal (residual rho 0.20). Matching it is worth about -0.003 LL (+0.4 pt).
- A perfect strength oracle at a=0.5 is worth about +3 pts (68.5%). That is the cap for any pre-season prior.

Duplicate check for the new queue: role swaps (R215), week-1 game length and stomps (R43/R85) and gold (R8) are done. Tuned prior variance per league exists (line ~817), but not by league-season parity.

Queue:
- R356: literature dive 20, cold-start priors in rating and recommender systems.
- R357: off-season draft quality (hero-pool breadth and counter score in off-season events) as a season-start prior.
- R358: box-score speed in a team's first 5 series only, across all leagues, as a fast prior update (skip if it collapses to R43/R85).
- R359: prior variance by league-season parity (how bunched last season's table was).
- R360: data check, from Dec 12 (M8 draw).
- R361: GitHub rows 348-360 and site status.
- R362: brainstorm 4.
- R363: meta-review 24.

## 401. Round 356: literature dive 20, cold-start priors

notes/LITERATURE_COLDSTART_2026-12.md covers TrueSkill, Matchbox feature priors, evaluations of rating systems, and SP+/TeamRankings preseason components. Most of it has already been tested here:
- feature-based prior mean (R2, R103, R336);
- two-season mix (R27);
- headcount continuity (R26, R103);
- global early shrink (R28, R157);
- production-weighted continuity (a watch item since R223).

One idea is new: a **team-specific start variance driven by roster turnover**, the TrueSkill idea that "newer" entities should learn faster. Earlier rounds changed the prior mean or the global shrink, never a per-team start variance. R359 is widened to test turnover-scaled variance together with the parity scaling.

## 402. Round 357: off-season draft quality as a season-start prior (NULL by prior evidence, no script)

This is a duplicate of earlier rounds, so no new test was run:
- **R15 (items 52-53):** a team's draft edge (hero form plus counters of its picks) barely persists. The correlation from one tournament to the next is r 0.04-0.07 (642 team pairs). A team's decayed past draft edge adds 0.0000 LL (CI ±0.0004) to pre-series predictions.
- **R32:** pre-draft meta fit of a team's hero pool was +0.0010 LL (worse), and +0.0013 in the first 5 series.
- **R23, R133, R184, R187:** hero-pool variety, depth, entropy and overlap were all null.
- **R219:** off-season coverage is thin. 54% of 357 returning MPL team-seasons played anything off-season (median 5 series, roughly 12 maps). An off-season draft-edge estimate from about 12 maps of a trait with r below 0.1 has reliability near 0, so it cannot move a season-start prior.

The idea is closed. The draft only carries information once heroes are locked, and that is already used live (R11-R13).

## 403. Round 358: first-5 margin speed (first5_margin.py, first5_margin_check.py) NOT ADOPTED, weak hint

R43 weighted every map's Elo step by win speed all season. That was null overall and in the first 5 series. Its `n` argument was never used. This round applies the weight only while a team has played fewer than n maps of the tournament. The weight is (16 min / duration)^m, clipped 0.5-2, with n in {6, 12} and m in {0, 0.5, 1, 1.5}. Settings were chosen per league and year on the previous two years, then tested rolling 2019-26 over 3,492 series. The ensemble is Elo plus EB-Kalman, and the comparison baseline is identical to the official ensemble (max difference 8e-6).

| Slice | LL change | CI |
|---|---|---|
| All series | -0.0004 | -0.0011..+0.0003 |
| First-5 series (n 1,373) | -0.0015 | -0.0028..-0.0002 |
| First 5, 2019-22 | -0.0025 | -0.0045..-0.0006 |
| First 5, 2023-26 | -0.0007 | -0.0023..+0.0010 |
| Wider m grid (up to 3), all series | -0.0003 | n.s. |
| Wider m grid, first 5 | -0.0011 | n.s. |

The first-5 accuracy of the ensemble went from 64.6% to 64.9%. m = 1.5, the edge of the grid, was chosen for 67% of series.

Reading: fast early wins say a little about a team's true strength while its rating is still unsettled. But the gain lives mostly in 2019-22, fades in recent years, is not significant overall, and depends on the grid. It does not pass the gate. It is logged as a watch item for S19 week 1-2 (prospective: first-5 ensemble LL with and without the weight, cumulative).

## 404. Round 359: team-specific start variance (start_variance.py, out_start_variance.json) NULL

This is the TrueSkill idea from R356: teams whose rosters changed should start with a wider rating uncertainty, so they re-rate faster.

Setup:
- EB-Kalman's start variance already has a two-level split on known-player share (0.6 or more vs less).
- On top of that, each team's start variance was multiplied by (1 + bt x turnover) x parity^cp:
  - turnover = 1 - the share of the roster that came from the same previous team;
  - parity = the spread of the league's previous season relative to its earlier seasons, past data only.
- Grid: bt in {0, 0.5, 1, 2} and cp in {-1, 0, 1}, crossed with the usual (scale, q).
- rolling_eval picked the settings per league and year from the two previous years. The baseline reproduces the official predictions exactly.

Results over 2019-26 (3,492 series):

| Model | All series LL | CI | First-5 series LL |
|---|---|---|---|
| Ensemble | +0.0003 | -0.0005..+0.0011 | +0.0009 (n 1,373) |
| eb_calibrated | +0.0008 | -0.0010..+0.0027 | +0.0018 |

Ensemble accuracy went from 65.5% to 65.2%. The year-to-year signs are mixed.

Reading: the extra freedom only overfits. The existing split on known-player share already captures how uncertain a team's start is. Faster re-rating of churned teams does not close the early-season gap, consistent with R28/R157 (early shrink already priced) and R22b (faster early learning null). Closed.

## 405. Round 360: data check

Nothing new. The newest ranked snapshot is 2026-12-07.csv and the newest Mac snapshot is mac_update_2026-12-06b. MLBBHub /api/v2/events/m8 shows 0 matches (results_published false). The M8 draw is expected from Dec 12.

## 406. Round 361: housekeeping

GitHub rows 348-361 are in github_publish/research_rows_348-361.md. Site research_status updated to 361 rounds, 284 tests, 12 adopted.

## 407. Round 362: brainstorm 4 (notes/BRAINSTORM_R362.md)

Eight early-season ideas were checked against README. Four are duplicates: week-1 opponents (R224), league intercepts, venue (R26/R80), and partly playoff weighting (R67). Two are low-value: a variance bump at mid-season moves, and per-league prior slopes (overfit risk after R336/R359).

Picks:
- **R364:** stack the two first-5 hints (R27 two-season player blend plus R358 first-5 margin weighting).
- **R365:** a bought-core flag in the EB prior, separating a core bought from another org from a retained core.

## 408. Round 363: meta-review 24

Rounds 355-362: 0 adopted, 1 watch item (R358 first-5 margin weighting), 2 nulls (R357 by prior evidence, R359), plus literature dive 20 and brainstorm 4.

Running count: 284 tests, 12 adopted, 0 adopted since R200. The early-season lever stays the only open front.

Combination check for R364: two_season.TwoElo changes only `team()` (the start blend) and first5_margin.FastElo changes only `update()` (the step size). One subclass can carry both. The grid is k x regress x w x m x n, so to keep it small, fix n = 6 and use m in {0, 1, 1.5} and w in {1, 0.75, 0.5}.

Queue:
- R364: stacked first-5 hints.
- R365: bought-core flag in the EB prior.
- R366: data check, date-gated to Dec 12.
- R367: summary doc update, rounds 352-366.
- R368: literature dive 21.
- R369: meta-review 25.

## 409. Round 364: stacked first-5 hints (first5_stack.py, out_first5_stack.json) NOT ADOPTED, watch item

Setup: one Elo carries both the R27 two-season player start blend (w) and the R358 duration-weighted steps in a team's first 6 maps of a tournament (m). Grid: k x regress x w {1, 0.75, 0.5} x m {0, 1, 1.5}. Settings were chosen per league and year on the previous two years, then the model was paired with EB-Kalman and tested rolling 2019-26 over 3,492 series.

| Slice | Ensemble LL change | CI | Accuracy |
|---|---|---|---|
| All series | -0.0009 | -0.0020..+0.0004 | 65.5 -> 65.5% |
| First-5 series (n 1,373) | -0.0025 | -0.0047..-0.0002 | 64.6 -> 65.0% |
| All, 2019-22 | -0.0011 | n.s. | |
| All, 2023-26 | -0.0006 | n.s. | |
| First 5, 2019-22 | -0.0047 | -0.0090..-0.0009 | |
| First 5, 2023-26 | -0.0007 | -0.0032..+0.0019 | |

Elo alone: -0.0014 overall, -0.0043 on first-5 series. w = 0.5 was chosen for 57% of series and m = 1.5 for 54%.

Gate: the overall CI must exclude 0 and both periods must have the same sign. The signs match, but the overall CI includes 0, so the stack is **not a candidate**. Stacking roughly adds the two hints (-0.0011 and -0.0015 on first-5 series, -0.0025 together), but the gain is again concentrated in 2019-22. The R358 watch item becomes the stacked version: score it on S19 weeks 1-2, cumulatively.

## 410. Round 365: bought core vs retained core (bought_core.py, out_bought_core.json) NULL

The EB prior's 'core' feature (3+ players from the same previous team) was split two ways:
- **retained:** the previous team is the same org, by normalised team name;
- **bought:** another org.

Counts from 2019 on: 72 bought-core and 206 retained-core team-seasons. Some "bought" cases are really sponsor renames, so the split is noisy.

Fitted on all years, the two coefficients are almost equal: retained 0.707, bought 0.688 (mover 0.739, import 0.735). A carried player's strength is worth the same whichever org owns him.

Rolling 2019-26:

| Model | LL change | CI |
|---|---|---|
| Ensemble | +0.0018 | -0.0004..+0.0050 |
| eb_calibrated | +0.0039 | n.s. |

Both are worse, in every league. The extra coefficient is unstable in the early years, when bought cores are few. Consistent with R120 (org history adds nothing) and R336 (prior splits overfit). Closed.

## 411. Round 366: data check

Nothing new. Ranked snapshot 2026-12-07, Mac snapshot 2026-12-06b, MLBBHub M8 0 matches (results_published false).

## 412. Round 367: summary doc update

The Claude Doc summary gained "Update, rounds 352-366": one lever, its value (oracle about +3 pts, experts about +0.4), the cold-start ideas tested, and the stacked first-5 watch item. Next anchor: mpy6dzx40n6.28233.

## 413. Round 368: literature dive 21, in-season learning rates

notes/LITERATURE_LEARNRATE_2026-12.md covers score-driven (GAS) ratings, Koopman & Lit, adaptive Glicko-2 and changepoints. Every idea maps to something already done:
- a binary-outcome GAS update is Elo;
- inverse-Fisher scaling is the Kalman gain;
- margin outcomes were R8, R43, R358 and R364;
- RD/volatility and season shocks were R28, R35, R157, R359 and the Kalman bump;
- changepoints were R249/R255, and whole-history smoothing R99.

Nothing is queued for R370 from this dive.

## 414. Round 369: meta-review 25, reframe

The early-season lever is mined out (R341-R368). The oracle cap is about +3 pts, experts add about +0.4, every cheap prior and step-size idea has been tested, and only the stacked first-5 watch item is left. Following the standing rule (no standby, go deeper), the next block changes the question from "what adds accuracy" to "how solid, how simple and how data-hungry is what we have".

Duplicate check of the candidates:
- **Selective picking / abstention:** done (R50, R51).
- **Accuracy and standings bands:** done (R58, R157, R167, R220).
- **Biggest misses:** done.
- **Model simplification, label-noise robustness, learning curve:** untested.
- **Cross-game rating literature:** partly covered (R139 MOBA dive, R98 CS:GO pressure).

Queue:
- **R370: simplicity ladder.** Plain Elo, Elo + player carry, EB-Kalman, ensemble, then each adopted piece in turn. Find the smallest model within 0.002 LL of the full one. This helps the GitHub repo and the learning path.
- **R371: label-noise robustness.** Flip 1/2/5/10% of map results, or swap a share of roster players, and measure how fast rolling LL degrades. This shows how much data errors could be costing.
- **R372: learning curve.** Accuracy vs the number of past seasons used to fit the prior and tune settings (1, 2, 3, all). This tells us whether more history (older or other leagues) could still pay.
- **R373:** data check, date-gated to Dec 12.
- **R374:** literature dive 22, Bo3/Bo5 variance and series-format results from Dota/LoL/CS.
- **R375:** brainstorm 5 from the R370-372 results.
- **R376:** housekeeping (GitHub rows, site).
- **R377:** meta-review 26.

## 415. Round 370: simplicity ladder (simplicity_ladder.py, out_simplicity_ladder.json, notes/SIMPLICITY_LADDER.md)

Rolling 2019-26, 3,492 series. Log loss and accuracy for each rung, with the gap to the ensemble and its tournament-bootstrap CI:

| Rung | Log loss | Accuracy | Gap to ensemble (CI) |
|---|---|---|---|
| Coin flip | 0.693 | 50% | +0.073 |
| Pre-season prior only (EB mean, no learning) | 0.666 | 58.8% | +0.046 |
| In-season map win % (shrunk) | 0.656 | 64.9% | +0.036 |
| Plain Elo k=32, no carry | 0.636 | 64.6% | +0.015 |
| Tuned Elo + player carry | 0.625 | 65.3% | +0.005 (0.002..0.008) |
| EB-Kalman | 0.622 | 65.6% | +0.0017 (-0.0013..+0.0045) |
| Ensemble | 0.621 | 65.5% | 0 |

Plain in-season updating gives about 80% of the gain over a coin flip. Player carry adds 0.010, Kalman 0.003 and the ensemble 0.002.

**The smallest model within 0.002 LL of the ensemble is EB-Kalman alone.** That suits the GitHub repo and the learning path. The pre-season prior alone is weak (58.8%), but in the first 5 series it beats in-season win % (0.659 vs 0.687).

## 416. Round 371: robustness to data errors (label_noise.py, out_label_noise.json)

Method: corrupt the history the models learn from, and score them against the true series results.
- Fixed settings: Elo k=24, regress 0.7 with player carry; EB-Kalman scale 1, q 0.001, with the prior refit per year on the noisy data. The ensemble is the mean logit.
- Rolling 2019-26, 3,568 series, 3 seeds per noise level.
- Clean baseline: ensemble 0.6203 / 65.6%.

| Noise | Elo LL | EB-Kalman LL | Ensemble LL | Ensemble accuracy |
|---|---|---|---|---|
| 1% of map winners flipped | +0.0009 | +0.0021 | +0.0015 | -0.4 pt |
| 2% flipped | +0.0020 | +0.0023 | +0.0025 | -0.6 pt |
| 5% flipped | +0.0051 | +0.0047 | +0.0059 | -0.7 pt |
| 10% flipped | +0.0138 | +0.0142 | +0.0157 | -1.9 pt |
| 5% of roster players replaced by unknowns | +0.0001 | +0.0046 | +0.0012 | 0.0 |
| 20% of roster players replaced | +0.0010 | +0.0055 | +0.0018 | 0.0 |

Seed spread is about 0.001-0.002, and up to 0.009 for EB-Kalman at 10%.

Reading:
- **Result errors cost about 0.0015 LL per 1% of wrong map winners.** Cross-checks found about 0.1-0.15% disagreements (1/688 id-mpl, 0/846 official PH). That implies about 0.0002 LL lost to result errors: negligible, so more data cleaning won't buy accuracy.
- **Roster errors hurt EB-Kalman's prior** (+0.005), but the ensemble absorbs most of it, because Elo's in-season learning does not depend on rosters.

This is one more reason the equal-weight ensemble is a sensible default: its two halves fail in different ways.

## 417. Round 372: learning curve (learning_curve.py, out_learning_curve.json)

Would more history help? Variants of rolling_eval were scored on 2022-26 (2,339 series; official ensemble 65.7%). Each row gives the ensemble LL change vs official, its CI and accuracy:

| Variant | Ensemble LL change (CI) | Accuracy |
|---|---|---|
| EB prior fitted on the last 1 year only | +0.0006 (-0.0012..+0.0026) | 65.6% |
| Prior on the last 2 years | -0.0001 (±0.0016) | 66.1% |
| Prior on the last 3 years | -0.0001 (±0.0013) | 65.9% |
| Prior with 25% of teams dropped (3 seeds) | +0.0016, -0.0001, +0.0007 (mean +0.0007) | |
| Prior with 50% of teams dropped (3 seeds) | +0.0020, -0.0005, -0.0002 (mean +0.0004) | |
| Settings tuned on 1 year | -0.0011 (-0.0035..+0.0013) | 65.8% |
| Settings tuned on 3 years | +0.0009 (n.s.) | |
| Settings tuned on 4 years | +0.0015 (n.s.) | 65.4% |

Reading: the curve is flat. Halving the data behind the season-start prior costs about +0.0005 LL on average. A prior from only the last 2-3 years does as well as all history. Longer tuning windows drift slightly worse (n.s.), so recent seasons matter more than old ones.

More seasons, more old history or more leagues would not pay. This matches the R7/R13 multi-league nulls and R371 (data quality is not the bottleneck either). The model is limited by the information content of results, not by the amount of data. No change: the 2-year tuning window and the all-history prior stay.

## 418. Round 373: data check

Nothing new. Ranked snapshot 2026-12-07, Mac snapshot 06b, MLBBHub M8 0 matches.

## 419. Round 374: literature dive 22, series formats in other esports

notes/LITERATURE_FORMATS_2026-12.md. Bayes Esports (CS:GO/Dota 2 Bo3s) finds that winning map 1 raises map-2 chances given pre-match strength. That matches our +3.6 pts, which disappears once ratings update per map (strength information, not a streak), and the live model already uses it via the score. The other ideas all map to earlier rounds: previous-map margin (R101-102 stomp, adopted live), Bo1 volatility (R65/R82/R105), map independence (R1, R127 urn), exact scores (R111/R127) and sides (R340). MLBB has no map veto. Nothing queued.

## 420. Round 375: brainstorm 5, new information sources (notes/BRAINSTORM_R375.md)

Free public sources not yet used were each checked for availability, rules and likely value:
- **Patch-note text:** parked behind a signed API (R158/R160).
- **Liquipedia earnings:** redundant with results.
- **YouTube/Twitch popularity:** needs developer keys; value speculative.
- **Social media:** terms forbid scraping.
- **Solo-queue ranks:** no public source.
- **Scrims:** private.
- **Player age:** queued for the next Mac session.

Bottom line: no free, rule-respecting source plausibly adds early-season information. The remaining headroom is mostly private information. Focus shifts to prospective scoring (M8 from Dec 17, S19), the pre-season ranking log, and the learning-path and repo material.

## 421. Round 376: housekeeping

GitHub rows 362-376 are in github_publish/research_rows_362-376.md, sent to the repo thread with SIMPLICITY_LADDER.md suggested as a README section. Site research_status (v8) now reads 376 rounds, 289 tests, 12 adopted (site_r376/).

## 422. Round 377: meta-review 26

Rounds 362-376: 0 adopted, 1 watch item (R364 stacked first-5), 1 null (R365), 3 descriptives (R370 simplicity ladder, R371 label noise, R372 learning curve), 2 literature dives and 2 brainstorms. Brainstorm 5 found no free source left. Tests: about 289. Adopted: 12, none since R200.

Status: research is at diminishing returns. The value now lies in prospective scoring (M8 from Dec 17, S19 Feb-Mar) and in tooling that scores it without bugs. M8 pipeline dry runs already passed (R283: m8_score.py on M7, m8_live.py, s19_preseason.py, score_preregistered.py). The known gap (line ~1555) is that watch items have no single frozen scorer.

Next block:
- **R378:** M8 pipeline re-check. Re-run the R283 dry runs after the R355-376 changes, which touched no picks/ code; a quick confirmation.
- **R379:** s19_scorer.py, one script that scores every frozen test and watch item for a given season (dry run on S18 as if it were S19), including the R364 stacked first-5 item.
- **R380:** data check, date-gated to Dec 12.
- **R381:** learning-path outline in notes/ (kept internal; offered only in January).
- **R382:** summary doc and site.
- **R383:** meta-review 27.

Pacing: lighter rounds are fine; 1-minute chaining continues.

## 423. Round 378: M8 pipeline re-check (no code changes)

Every step passes:
- **m8_score.py on M7:** runs. Calibration bins are printed, with knockout p_ke LL 0.613.
- **m8_live.py --once:** no live or upcoming series; next M8 slot 2026-12-17T12:00Z (Data: MLBBHub).
- **s19_preseason.py --dry-run on PH S18:** runs (for example Team Liquid PH predicted rank 2.4, actual 1).
- **score_preregistered.py --after 2026-12-07:** runs; the items wait for data.
- **live_model.py --exact:** Bo3, pre 65%, at 1-0 gives 85.8%.
- **draft_helper.py form:** works (data up to 2026-11-15, 21,125 maps).
- **frenx_vs_model copies:** all 13 picks/ files are md5-identical.

## 424. Round 379: watch-item scorer for R364 (tools/watch_first5.py, out_watch_first5.json)

Frozen tests are already scored by score_preregistered.py, and live-map watch items by tools/watch_score.py. The new tools/watch_first5.py covers the one pre-match watch item (R364 stacked first-5 hints) with the same CLI (--after / --pseudo-after):
- w = 0.5, m = 1.5 and n = 6 are frozen.
- k and regress are picked per league on the two years before the cut, for both the stacked and the plain Elo, each paired with EB-Kalman.
- PASS rule: first-5 slice, dLL < 0, one-sided p < .05, at least 30 series.

Code-path checks on old data (NOT tests):

| Cut | First-5 dLL | p | n | All series dLL |
|---|---|---|---|---|
| --pseudo-after 2025-06-01 | -0.0012 | .25 | 272 | -0.0014 |
| --pseudo-after 2026-01-15 (S18 era) | +0.0006 | .56 | 174 | -0.0021 (p .20) |

--after 2026-12-07 reports "not enough data yet". The S18-era check confirms the hint was already fading, so a fail in S19 is the likely outcome.

WATCHLIST_READINESS and M8_RUNBOOK were updated with the scorer commands; copies are in frenx_vs_model/. Every frozen test and watch item now has a script or a written manual rule, except ranked_prior (about Jan 5) and player age (Mac).

## 425. Round 380: data check

Nothing new. Ranked snapshot 2026-12-07, Mac snapshot 06b, MLBBHub M8 0 matches.

## 426. Round 381: learning-path module map (internal)

notes/LEARNING_PATH_DRAFT.md gained a 10-module map tying recent rounds to the 8-week plan: simplicity ladder, plain Elo, priors and cold start, Kalman, ensembles, rolling backtests and learning curves, calibration, live models, data quality, and pre-registration. Each module has a script, an exercise and the transferable quant skill. The file stays internal (excluded from GitHub) until it is offered in January.

## 427. Round 382: summary doc update

The summary doc gained "Update, rounds 367-381": simplicity, robustness, saturation, no free sources left, tooling ready. Next anchor: mpy6dzx40n6.29628.

## 428. Round 383: meta-review 27 (plan to the M8 draw, Dec 12)

Most of the trigger's candidates have already been run:
- **(a) Which seasons are predictable:** R167 balance (Noll-Scully vs accuracy, r 0.75, 58 seasons) and R168 early balance (null).
- **(c) International gap:** league offsets, R59/R62/R113, cross-region 71-73%.
- **(d) Selective picking:** R50/R51.
- **(e) Forecasting-competition lessons:** R113.
- **(f) Reproducibility:** R204 tools/reproduce_scoreboard.py, R300 re-run with no mismatches.
- **Match slot / time of day:** R163.

The one genuinely new question is (b): do model residuals autocorrelate within a team's season beyond what the Kalman/Elo updates absorb? If they do, the drift q is too small or there is a missed "trend" state (trend_kalman was null). It is a cheap diagnostic.

Queue:
- **R384:** within-season team residual autocorrelation (lag-1 to lag-3 series residuals per team-season, ensemble vs Elo vs EB, permutation test).
- **R385:** reproducibility re-run (tools/reproduce_scoreboard.py) after R355-383. Light: no model files changed, but it confirms nothing drifted.
- **R386:** brainstorm 6, Frenx-style out-of-the-box hypotheses, each checked against README.
- **R387-388:** whatever R386 yields, or a deeper literature dive if nothing survives.
- **R389:** data check, gated to Dec 12 or later (M8 draw, then seeded m8_sim).
- **R390:** meta-review 28.

## 429. Round 384: within-season residual autocorrelation (residual_autocorr.py, residual_feedback.py) CANDIDATE (small)

**(a) Diagnostic.** Each team-season gives a sequence of that team's series residuals (516 team-seasons, 6,939 team-series, 2019-26 rolling). The pooled lag-1 autocorrelation is tested against a within-team-season permutation null:

| Slice | Elo | EB-Kalman | Ensemble | Null / p |
|---|---|---|---|---|
| All series | +0.022 | +0.019 | +0.018 | null about 0, p .06-.09 |
| **First 5 series** | +0.078 | +0.057 | **+0.064** | null +0.014, **p .001** |
| Later series | | | -0.004 | p .82 |

Lags 2 and 3 are slightly negative and n.s. By league (ensemble lag-1): MY +0.050 (p .03), ID +0.031 (p .08), PH 0.003, SG -0.078 (n.s.).

Reading: early in a tournament, a team that beat (or fell short of) its prediction in one series tends to do the same in the next. Ratings adapt too slowly in weeks 1-2. Later in the season the residuals are white noise.

**(b) Fix test.** For a series where either team has played fewer than 5 series, add c x (team A's last residual - team B's last residual) to the ensemble logit. c was tuned on 2019-21 (c = 0.1), then scored on 2022-26 (2,339 series, tournament bootstrap):

| Test | LL change | CI |
|---|---|---|
| All series | **-0.0008** | -0.0016..-0.0000 |
| Early series (n 918) | **-0.0021** | -0.0040..-0.0000 |
| Expanding-window c (0.1-0.3) | -0.0012 | |
| c = 0.05 | -0.0004 | -0.0008..-0.0000 |
| c = 0.15 | -0.0011 | n.s. |
| c = 0.2 | -0.0014 | n.s. |

By year: 2022 +0.0005, 2023 -0.0014, 2024 -0.0019, 2025 +0.0001, 2026 -0.0014. Accuracy 65.7% -> 65.8%.

Verdict: a small out-of-sample gain whose CI only just excludes 0. Unlike R364 it holds in 2023-26, and it is the residual-level version of the same early-season under-adaptation. It is not adopted into the default: it is one of about 290 tests, below Holm, and needs a prospective check. **Pre-registered for S19 with c = 0.1 frozen:** first-5 slice, dLL < 0, one-sided p < .05, at least 30 series. A scorer will be added to tools/ next round. Watch-list entry added.

## 430. Round 385: R384 added to the S19/M8 watch scorer + reproducibility re-run

tools/watch_first5.py gained a second item (output key `r384`): early residual feedback with c = 0.1 frozen, applied
walk-forward to the ensemble from out_rolling_predictions.csv when either team has played < 5 series of the
tournament. Same PASS rule as the R364 item (first-5 dLL < 0, one-sided tournament-bootstrap p < .05, >= 30 series).
Dry runs: --pseudo-after 2026-01-15 (NOT A TEST, data overlaps selection) first-5 -0.0036 (p .057, n 175), all
series -0.0014; R364 item on the same window +0.0006. --after 2026-12-07: not enough data yet. Reproducibility:
tools/reproduce_scoreboard.py, mismatches none. WATCHLIST_READINESS row + R385 section added (copy in frenx_vs_model/).

## 431. Round 386: robustness of R384 early residual feedback (residual_feedback_robust.py)

c tuned on 2019-21 only (grid 0-.5), scored 2022-26 (2,339 series, 918 early), tournament bootstrap.
- Base (ensemble, lag-1, early only): c .1, all -0.00082 (CI -0.0016..-0.0000), early -0.0021 (CI excl 0).
- (i) EB-Kalman base: c .1, all -0.00072, early -0.0019 (CIs touch 0): same sign, slightly weaker.
- (ii) 2-series memory: tunes to c = 0 (no gain). The signal is lag-1 only, as the autocorrelation said.
- (iii) all series, c .1: all -0.0002 (later series give the gain back). Decaying c (tuned .3): all -0.0005,
  early -0.0032, CIs span 0. Early-only stays best.
- (iv) per league at c .1: ID -0.0011 and MY -0.0023 (CIs excl 0), PH -0.0007 (n.s.), SG +0.0020 (n.s., wrong sign).
- (v) joint with R364 stack (2022-26, watch_first5 machinery with pseudo-after 2022-01-01): early series vs plain-Elo
  ensemble R364 -0.0001, R384 -0.0017, both -0.0018. Both vs R364 -0.0017; both vs R384 -0.0001. R384 carries the
  information; R364 adds nothing beyond it.
Verdict: R384 holds up in shape (lag-1, early only, either base), small and not uniform across leagues (SG opposite).
Stays a frozen S19/M8 watch item (c = 0.1). R364 is effectively superseded by R384. Nothing adopted.

## 432. Round 387: brainstorm 6, why early residuals persist (notes/BRAINSTORM_R387.md)

Nine hypotheses for the R384 signal, each with the data in hand to test it and a duplicate check (R22, R117/R233,
R27/R87, R9/R160, R4). Skip psychology/momentum (duplicate). Queue: R388 map-margin residual + series-vs-map
under-reaction + cross-tournament lag; R389 off-season turnover x feedback + per-league persistence; R390 data check
Dec 12+; R391 meta-review 28.

## 433. Round 388: what carries the R384 signal? (residual_margin.py) NULL for all alternatives

Frame of R384 (ensemble, early = either team < 5 series, c tuned 2019-21, scored 2022-26, 2,339 series, 918 early).
Map-share expectation: q inverted from the series p under first-to-n, expected share by exact path enumeration.
- Series residual (R384, reference): c .1, all -0.00082 (CI -0.0016..-0.0001), early -0.0021 (CI excl 0).
- (a) Map-share residual: tunes to c = 0. Corr with the series residual .90 on early series; the map margin adds nothing.
- (b) Series + map together: map c = 0, same as R384.
- (c) Cross-tournament carry (last residual of the previous tournament, first series of the next; 177 test series):
  c .1 tuned, +0.0003 on all (CI +0.0001..+0.0006), worse. Surprises do not carry over the off-season break.
- (d) Cumulative residual c/(1+n) on all series (series-level k bump): c .3, +0.0006 all, -0.0005 early, n.s.
Reading: the signal is not general under-reaction (H1) or map margin (H2), and it resets between tournaments (H7).
It is specifically the last series result inside a tournament's early weeks. Nothing changes; R384 stays the frozen
watch item. Next R389 turnover x feedback + per-league persistence.

## 434. Round 389: off-season turnover x residual feedback, per-league persistence (residual_turnover.py) NULL

Frame of R384 (918 early series 2022-26). Turnover = share of roster-card players not on the same team name's previous
card in that league (new teams 1.0; mean on early series .60).
- c = c0 + c1*turnover tuned on 2019-21: c0 .1, c1 0 (identical to R384). H4 not supported.
- R384 gain by turnover tercile: low (<.5) -0.0032 (CI excl 0), mid -0.0021, high (>=.7) -0.0014 (both CIs span 0).
  If anything the feedback works best for stable rosters, the opposite of H4.
- Per league (early lag-1 residual autocorrelation / R384 early gain / Round-1 persistence):
  ID .12 / -0.0034 (CI excl 0) / .97; MY .18 / -0.0052 (CI excl 0) / .83; PH .09 / -0.0022 (n.s.) / .97;
  SG -.09 / +0.0032 (n.s.) / .64. SG, the least persistent league, is the one with negative autocorrelation (H3 fits
  for SG only; MY > ID does not follow persistence). Descriptive, four leagues.
Nothing changes; R384 stays the frozen watch item at c .1 for all leagues (no per-league tuning: too few seasons).

## 435. Round 390: data check (2026-12-07 22:37Z), nothing new

MLBBHub /events/m8: results_published False, matches 0. MLBBHub seasons per region (/regions/{ph,id,my}/seasons):
17-18 only (no S19). mlbb.io snapshots: files 12-05..12-07, still the single source update. Newest data-thread ZIP
is r142 (no newer snapshot). Web search: no M8 Swiss draw result yet (M7's draw was Dec 12-13, 2025), so re-check
from Dec 12. No code or model changes.

## 436. Round 391: meta-review 28

R384-R390: one small candidate (R384 early residual feedback, c .1, frozen watch item scored by tools/watch_first5.py),
R364 superseded by it (R386), robustness passed in shape (R386), mechanism narrowed to the last series result early in a
tournament (R388 map margin / carry / k bump all null; R389 turnover null, SG reverses), R387 brainstorm, R390 nothing new.
Scoreboard unchanged (pre 65.5, live series 71.7, live map 62.8). GitHub rows 377-391 sent
(github_publish/research_rows_377-391.md).
Queue: R392 SG mean-reversion (league-sign term tuned 2019-21 only; watch item if any), R393 R384 at internationals
(early Swiss/group series, MSC/M-series), R394 R384 inside the live map model (series-level residual as a G1 prior
shift), R395 summary doc section 382-394, R396 site research_status v9, R397 lit dive 23 (rating lag vs genuine form,
"hot hand" in rating systems), R398 data check (Dec 12+ items), R399 meta-review 29.

## 437. Round 392: league-specific sign of the R384 feedback (residual_sg.py) NULL for SG

Per-league c tuned on 2019-21 (grid -.3..+.3), scored on early series 2022-26 (tournament bootstrap).
- MPL SG has no 2019-21 data (league starts 2022 in our set), so no SG-specific c can be tuned honestly; it falls back
  to the pooled .1. SG early lag-1 autocorrelation by year: 2022 -.24, 2023 +.12, 2024 -.04, 2025 -.23, 2026 +.02.
  The sign flips, so it is not a stable mean-reversion pattern. Pre-registration rule (negative c on 2019-21 AND same
  sign on 2022-26) cannot be met: no SG watch item.
- ID tunes to c .2 on 2019-21: -0.0062 vs base, -0.0028 vs pooled c .1 (CI excl 0). MY and PH tune to .1 (= pooled).
  Per-league c overall vs pooled: -0.0007 (CI -0.0014..-0.0000), driven by ID alone.
- On 2022-26 every league except SG would have liked c .3 (descriptive only, test-set choice): the frozen c .1 is
  conservative, not overfit.
- ID/MY/PH autocorrelation positive in 13 of 15 league-years 2022-26 (excluding SG).
Decision: keep the single frozen c .1 for all leagues (one hypothesis, no per-league forking). Note the ID c .2 hint in
the watch list as secondary, unscored.

## 438. Round 393: R384 early residual feedback at internationals (intl_r384.py) NULL

Walk-forward intl series odds from the R93 NL engine (pooled k32, regress .9, k_off 16). Residuals per team inside each
MSC/M event; early = either team < 3 (or < 5) series in the event. Train 2019-21: 198 series; test 2022-26: 394 series in
9 events.
- c tuned on intl 2019-21: 0 for both E=3 and E=5 (no gain in training).
- Frozen domestic c .1 on 2022-26: all +0.0003 (E3) / +0.0005 (E5), early slice +0.0013 / +0.0011; one-sided p .61-.74.
The effect does not travel to internationals (also consistent with R83-84: intl Elo already over-reacts inside an
event). No M8 watch item; R384 stays domestic-only (S19).

## 439. Round 394: R384 inside a live map model (live_r384.py) same sign, not significant

Map rows from map winners (2019-21 train 2,874 maps, 2022-26 test 6,088). Baseline live map model = pre-series map chance
(inverted from the ensemble series p) + 0.15 * score difference (tuned 2019-21). Draft/stomp terms left out (orthogonal
to pre-series strength, R143/R354).
- G1 only: c .2 tuned, -0.0003 all maps (CI spans 0), early maps -0.0009.
- All maps: c .1 tuned (= frozen domestic c), -0.00046 all maps (CI -0.0009..+0.00004), early maps -0.0013 (CI spans 0).
Applying the nudge at every map beats G1 only, so the score state does not fully absorb it, but the gain is too small
to call. No live-tool change; when R384 is scored on S19 (watch_first5.py), the live map slice can be added later.

## 440. Round 395: summary doc section "Update, rounds 382-394"

Plain-language section added to the summary doc (R384 candidate, pre-registration, stress tests R386-R394, data status,
session gap Dec 8-13, scoreboard unchanged). Next anchor: its last paragraph.

## 441. Round 396: showcase site research_status v9

datasets/research_status -> v9: 396 rounds, ~296 tests (+7: R384, R386, R388, R389, R392, R393, R394), 12 adopted,
next event M8 (Dec 17). CSV in site_r396/research_status.csv.

## 442. Round 397: literature dive 23, rating lag vs genuine form (notes/LITERATURE_RATINGLAG_2026-12.md)

Kalman innovation-whiteness tuning, coloured process noise (arXiv 2604.21644), score-driven ratings, hot-hand studies.
Positive lag-1 innovation autocorrelation = filter too slow OR coloured noise; when short-lived (lag-1 only, R386) the
right fix is an AR(1) innovation term = R384, not a bigger Q (R22/R359/R388 nulls agree). Nothing new to test; queued a
whiteness diagnostic (R400: lag-1 autocorr of R384-adjusted residuals at c .1 vs .3, diagnostic only).

## 443. Round 398: data check (2026-12-13 14:18Z), nothing new

MLBBHub /events/m8: matches [], results_published False. Hub seasons 17-18 only. mlbb.io: second distinct update
(created 2026-12-12 20:04Z) saved as ranked_snapshots/2026-12-13.csv. Newest data-thread ZIP still r142. Web: no M8
wildcard or Swiss draw published (format only: 10-team wildcard Bangkok from Dec 17, 16-team Swiss Jan 3-10).
M8 self-wake Dec 17 01:00Z stays as is.

## 444. Round 399: meta-review 29

R392-R398: 3 tests (R392 SG sign null, R393 internationals null, R394 live map same sign n.s.), summary doc 382-394,
site v9, lit dive 23 (R384 = AR(1) innovation fix; nothing new), data check (nothing new). Scoreboard unchanged
(pre 65.5, live series 71.7, live map 62.8). R384 remains the only open candidate, frozen for S19 (domestic).
Queue: R400 whiteness diagnostic (lag-1 autocorr of R384-adjusted early residuals at c .1/.2/.3, diagnostic only),
R401 M8 readiness re-run before Dec 17, R402 brainstorm 7 (non-strength angles; duplicate check), R403-R404 top two,
R405 data check Dec 16+, R406 GitHub rows 392-405, R407 meta-review 30.

## 445. Round 400: whiteness diagnostic for R384 (whiteness_r384.py) DIAGNOSTIC

Lag-1 autocorrelation of each team's consecutive early-series residuals after the R384 nudge, minus a within-team
permutation null (1000 reps). Excess autocorrelation / p / early-series LL:
| c | 2019-21 | 2022-26 |
|---|---|---|
| 0 | +.029 / .17 / .6571 | +.062 / .001 / .6203 |
| .1 | +.016 / .28 / .6564 | +.050 / .015 / .6182 |
| .2 | +.004 / .43 / .6565 | +.037 / .047 / .6168 |
| .3 | -.008 / .60 / .6573 | +.025 / .12 / .6160 |
- In 2019-21 (the tuning years) the autocorrelation was small and c .1-.2 already whitens it; in 2022-26 it is twice as
  strong and only c ~.3 whitens it (and gives the best early LL). The effect has grown over time, so the frozen c .1 is
  conservative for current seasons.
- Recursive feedback (residuals of the adjusted prediction) = plain feedback to 4 decimals.
Diagnostic only: c stays frozen at .1 for the S19 test (changing it now would use the test years). If R384 passes on
S19, re-tune c on 2022-26+S19 before any adoption.

## 446. Round 401: M8 readiness re-run (2026-12-13), all pass

On snapshot mac_update_2026-12-06b: m8_model.py reproduces m8_teams.csv / m8_matrix.csv byte for byte (6 LOW-confidence
teams still unrated, rosters blank); m8_sim.py runs (3,000-sim check; shipped 20,000-sim m8_sim.csv restored);
m8_score.py reports no M8 series yet (expected); dryrun_m7.py pick-log scorer runs; m8_live.py --replay on an S18 hub
Bo5 walks map by map with draft and exact-score odds; watch_first5.py (R364 + R384 items) and score_preregistered.py
report not enough data. frenx_vs_model copies of live/draft/M8 tools identical. No fixes needed.

## 447. Round 402: brainstorm 7, non-strength angles (notes/BRAINSTORM_R402.md)

10 ideas; 7 duplicates (fatigue R69, same-day waves R201-207, rest R4, slot R163, patches R6/R9/R160/R340, side
R109/R179/R340, stakes R178, Bo5/7 states R251). Picks: R403 asymmetric / magnitude-dependent R384 feedback, R404 day
of week. Parked: surprise weighted by opponent rating certainty (needs per-team variance output).

## 448. Round 403: asymmetric / magnitude-dependent R384 feedback (residual_asym.py) NULL vs R384

Each team's own last residual r enters through f(r); tuned 2019-21, scored on 918 early series 2022-26.
- (a) sign split: 2019-21 picks positive surprises only (c_pos .3, c_neg 0): -0.0028 vs base (CI spans 0), -0.0007 vs
  R384 (n.s.). On 2022-26 the best split is symmetric (.3/.3), so the asymmetry does not replicate.
- (b) magnitude power: c .3, k 2 (big surprises weigh more): -0.0034 vs base (CI just excl 0), -0.0014 vs R384
  (CI -0.0028..+0.0002). Best hint of the three, but ~60 variants were searched.
- (c) big vs small split: big .1 / small .2: +0.0001 vs R384.
Nothing beats the frozen R384 reliably; R384 unchanged. The k=2 hint and R400's c ~.3 point the same way (stronger
feedback on current data); revisit only if R384 passes on S19.

## 449. Round 404: day of week (day_of_week.py) NULL

95.6% of domestic series 2019-26 are played Fri-Sun (Fri 798, Sat 1,371, Sun 1,170; Mon-Thu 153), so "weekend vs weekday"
is not a usable split. Favourites: Fri won 65.7% vs 66.3% predicted (slope .97), Sat 64.6% vs 65.9% (slope .87), Sun
66.1% vs 67.1% (slope .88); Mon-Thu 67.3% vs 65.1% (n 153).
Weekend term logit*(1+b*weekend): b -.1 tuned on 2019-21 = an almost global shrink (the R21/R132 overconfidence family);
2022-26 -0.0007 (CI -0.0023..+0.0010), no league significant. Null; Saturday's lower slope is descriptive only.

## 450. Round 405: data check (2026-12-13 14:37Z), nothing new

MLBBHub /events/m8: 0 matches; newest data-thread ZIP r142; mlbb.io snapshots unchanged since 12-13.

## 451. Round 406: GitHub rows 392-405

github_publish/research_rows_392-405.md written and sent to the GitHub mirror thread (safe files: residual_sg, intl_r384,
live_r384, whiteness_r384, residual_asym, day_of_week + outputs; BRAINSTORM_R402, LITERATURE_RATINGLAG_2026-12).

## 452. Round 407: meta-review 30

R400-R406: 2 tests (R403 asymmetry null, R404 day of week null), 1 diagnostic (R400 whiteness: current seasons want
c ~.3), M8 tools ready (R401), brainstorm 7 (7 of 10 duplicates), data check, GitHub rows 392-405. Scoreboard
unchanged; R384 the only open candidate. Results-only and non-strength angles are close to exhausted until M8/S19.
Queue (deeper, no standby): R408 uncertainty-weighted feedback (export per-team EB-Kalman variance in the rolling run;
weight each surprise by the team's own rating variance = Kalman-gain-like R384; parked R402#10), R409 power for R384 on
S19/S20 (how many seasons to detect -0.002 on early series; extends R210), R410 lit dive 24 (early-event form in
Dota/LoL/CS forecasting), R411 combined season-start stack check (R384 + transfer priors R87 + two-season memory R27,
all frozen, 2022-26), R412 data check Dec 16, R413 M8 day-1 run (self-wake Dec 17 01:00Z), R414 summary doc
395-413, R415 meta-review 31.

## 453. Round 408: uncertainty-weighted surprise feedback (null)

rolling_eval_var.py reproduces the EB-Kalman leg of the rolling run exactly (3,492/3,492 series, 0 mismatches at 5
decimals) and records each team's posterior variance at prediction time (out_rolling_var.csv; median .18, p10-p90
.11-.33). residual_var.py weights each stored R384 surprise by (own variance/mean)^g and (mean/opponent variance)^h.
Tuned on 2019-21 the best is g = h = 0 (plain R384, c .15 vs frozen .1: 2022-26 early -0.0008 vs R384, CI
-0.0018..+0.0002). Own-variance weighting hurts (g 1: +0.0014, CI excludes 0); opponent certainty adds nothing (h 1:
-0.0001). So the surprise signal is not a Kalman-gain gap (the filter already scales by variance); it is the AR(1)
noise found in R397/R400. R384 vs none on these 918 early series: -0.0021 (CI -0.0040..-0.0001). Nothing changes; c
stays frozen at .1 for S19.

## 454. Round 409: power of the R384 check

r384_power.py resamples 2022-26 tournaments per league into pseudo-years (2 MPL seasons per league per year, ~185 early
series) and applies watch_first5.py's rule (dLL < 0, one-sided tournament-bootstrap p < .05). At the observed early
effect (-0.0021) power is .33 after 1 year, .41 after 2, .48 after 3, .57 after 4; at -0.0013 .21-.33; at -0.0008
~.15; at 0 the false-alarm rate is .04-.08. Effect -0.0030 reaches .80 after 3 years. The R384 item is real-sized but
too small to confirm quickly: keep scoring cumulatively, and treat an S19 fail as uninformative.

## 455. Round 410: literature dive 24, early-event form

notes/LITERATURE_EARLYFORM_2026-12.md: score-driven ratings (margin updates), adaptive Glicko-2 for football (form
adds ~0.005% Brier; RD raised at season starts/transfers), LoL psychological momentum (72.0 -> 72.1%), EsportsBench,
Aldous on Elo lag (too-small K -> autocorrelated errors, the R384 mechanism), Elo-history trend features. All covered
by earlier rounds (R8/R9, R22, R43, R117, R309, R359, R388, R408). Nothing queued.

## 456. Round 411: season-start stack (season_start_stack.py) CANDIDATE, pre-registered as S4

On 2022-26 domestic series, no retuning: S1 transfer-filled priors (R87-88), S2 two-season memory (R27, two_season.py
unchanged, md5 e8921aa3), R384 feedback (c .1). Each alone vs the ensemble on early series: S1 -0.0040 (CI excl 0),
S2 -0.0017 (n.s.), R384 -0.0021. Stacked (logit deltas added, R384 on the stack's own residuals): early -0.0077
(CI -0.0118..-0.0039, one-sided p < .001, n 918), all series -0.0027 (CI -0.0048..-0.0006); accuracy 65.7 -> 66.1%
(all). The three gains add up almost exactly (sum of singles -0.0078 early, -0.0027 all) and their early deltas are
uncorrelated (|r| <= .05): they fix different teams. Power for the stack on early series: ~.48 after half a year,
~.64 after one year (S19+S20), ~.88 after two. Caveat: each part was selected from ~300 tests, so this is a stronger
pre-registration (notes/PREREGISTERED_S19.md item S4), not an adoption. Default model unchanged.

## 457. Round 412: S4 added to the S19 scorer

tools/watch_first5.py now scores the pre-registered S4 season-start stack under key s4 (early series main, all
series secondary, same PASS rule, frozen season_start_stack.py md5 3bd85855 executed up to its scoring section).
Extra step on a new snapshot: rolling_eval_transfer.py /tmp/r88 and copy its csv to
out_rolling_predictions_transfer_r88.csv (runbook S19 section). Code-path check --pseudo-after 2026-01-15 (NOT a
test): early -0.0062 (p .038), all -0.0023; --after 2026-12-07: not enough data yet.

## 458. Round 414: summary doc update, rounds 395-413

Summary doc section "Update, rounds 395-413" added (plain language: nulls, R409 power, R411 season-start stack
candidate pre-registered as S4). Next anchor mpy6dzx40n6.32278.

## 459. Round 415: meta-review 31

R408-R414: 1 candidate (R411 season-start stack, pre-registered as S4 and wired into watch_first5.py), 1 null test
(R408), 1 power study (R409: R384 alone needs years), 1 lit dive (R410, nothing new), summary doc 395-413. GitHub rows
406-415 sent (github_publish/research_rows_406-415.md). Scoreboard unchanged. Lesson: weak season-start parts that fix
different teams add up; the season-start gap (53% of pre-match headroom, R341) is still the one lever.
Queue: R416 data check (Dec 16, scheduled), R413 M8 day 1 (Dec 17, scheduled), R417 stack anatomy (which teams/series
gain: transfer-filled, high turnover, league, favourite vs underdog; does any part hurt a subgroup), R418 per-league and
per-year stability of the stack (sign by year, leave-one-league-out), R419 fourth part: frozen experienced-core index
(item 1 coefficients) added to the stack on early series, additivity check, R420 stack priors in the live map model
(early-tournament maps only, frozen live coefs), R421 how much of the R349 pre-season-information oracle gap the stack
closes, R422 lit dive 25 (winner's curse when stacking selected effects; shrinkage of combined candidates), R423 site
research_status v10 + GitHub rows 416-423, R424 meta-review 32.

## 460. Round 417: anatomy of the season-start stack (stack_anatomy.py)

918 early series 2022-26. Each part works where its mechanism says it should (division of labour):
- Transfer priors (S1) carry their gain on the 20% of series with the biggest transfer fill (-0.0178, CI excl 0; 89% of
  S1's gain) and on low-continuity teams (known < .6: -0.0109); ~0 elsewhere.
- R384 feedback carries its gain on stable rosters (known >= .6: -0.0029, CI excl 0) and second splits (-0.0029);
  ~0 for high-turnover teams.
- Two-season memory (S2) is spread thin, mostly first splits (-0.0031, CI excl 0).
- The stack gains when the favourite wins (-0.0118) and is neutral on upsets (+0.0002); R384 alone costs a little on
  upsets (+0.0042, CI touches 0): it sharpens, it does not foresee upsets.
- By league: MY -0.0131 and SG -0.0106 (CI excl 0), ID -0.0036 and PH -0.0023 (n.s.). PH gains least (most stable,
  most predictable league). No part significantly hurts any subgroup.

## 461. Round 418: stability of the season-start stack (stack_stability.py)

Early series 2022-26: negative in 5/5 years (2023 -0.0132 and 2024 -0.0147 CI excl 0; 2022 -0.0021, 2025 -0.0020,
2026 -0.0062), 22/29 league-year cells negative; leave-one-league-out -0.0055..-0.0093 and leave-one-year-out
-0.0058..-0.0093, all CIs exclude 0. Broad, not one lucky league or year (2023-24 strongest). All series: 4/5 years
negative, LOYO all <= -0.0017. Pre-selection years 2019-21 (R384's c tuned there): early -0.0021 n.s. (2019 +0.0019),
all ~0; the gain is a 2022+ phenomenon, in line with R400 (feedback effect grew) and denser transfer records later.
Verdict: robust within the modern era; S4 pre-registration stands.

## 462. Round 419: experienced-core index as a fourth stack part (stack_core.py)

Item 1 term computed by score_preregistered.py's own loop (in memory, file untouched); its coefficients were fit on
2019-23, so 2022-23 is in-sample. Early series 2022-26: core alone -0.0005 (n.s.), stack -0.0077, stack+core -0.0079
(wider CI). All series: core -0.0016 (n.s.), stack -0.0027, stack+core -0.0040 (CI excl 0); out-of-sample 2024-26 all
series core -0.0008 (n.s.), stack+core -0.0041 vs stack -0.0035. Deltas nearly uncorrelated (r .07-.08), additive.
Verdict: the core index is a whole-season signal, not a season-start one; it adds nothing on early series, so S4
stays three parts. Item 1 remains its own pre-registered item (scored on all S19 series).

## 463. Round 420: S4 stack as the live model's prior (live_stack.py)

Simple live map model (live_r384.py form; score coefficient b 0.15 tuned 2019-21 with the ensemble prior, frozen).
Replacing the ensemble prior by the S4 stack, 2022-26: all maps -0.0013 LL (CI -0.0024..-0.0003, n 6,088), early-series
maps -0.0041 (CI -0.0065..-0.0020, n 2,176); series winner after game 1: early series 82.9 -> 83.1%, LL -0.0025
(CI excl 0), all series 79.4 -> 79.6% (-0.0007 n.s.). The season-start gain carries into live play, mostly at game 1
and fades as maps are played. Same signal as S4, not independent evidence; added to PREREGISTERED_S19.md as S4-live
(scored with S4). Live tools unchanged.

## 464. Round 421: how much of the season-start gap S4 closes (stack_gap.py) + S4-live scorer

Hindsight oracle as R341 (leave-one-series-out Bradley-Terry within the tournament). 2022-26 early series: ensemble
LL 0.6203, S4 0.6126, hindsight 0.5923 -> S4 closes 27.5% of the early gap (accuracy 65.7 -> 66.2%, hindsight 69.4%).
Most of it in lopsided matchups (hindsight 65-80%: 38.5% closed; 80+: 24.5%); close matchups have no gap to close.
Later series: gap only 0.0024, S4 changes ~nothing. Overall S4 gain = 0.87x the R349 value of expert-level pre-season
information, from results and transfers alone. tools/watch_first5.py gains key s4_live (frozen live_stack.py form);
pseudo-check 2026-01-15 (NOT a test): early maps -0.0030 (p .041), all maps -0.0013.

## 465. Round 422: winner's curse for the season-start stack (winners_curse.py, lit dive 25)

notes/LITERATURE_WINNERSCURSE_2026-12.md. Each S4 part was kept because it looked good on 2022-26, so its gain is
inflated. Conditional (truncated-normal) MLE given selection z > c: c 1.0 -> stack early -0.0052 (raw -0.0077),
one-year power .33 (2 years .56, 3 years .73); c 1.5 -> -0.0020, power ~.1-.17; c 2.0 collapses to ~0. Realistic
expected true early gain: about 30-70% of the raw figure (-0.002 to -0.005). S4 stays frozen, scored cumulatively;
the one-year power quoted in R411 (.64) is optimistic, expect a verdict after 2-3 years.

## 466. Round 423: site research_status v10 + GitHub rows 416-423

Showcase site dataset research_status -> v10 (423 rounds, ~304 tests, 12 adopted; open: S4 season-start stack
pre-registered), CSV in site_r423/. GitHub rows 417-423 sent (github_publish/research_rows_416-423.md).

## 467. Round 424: meta-review 32

R415-R423: the S4 season-start stack was dissected (R417 parts fix different teams; R418 broad across 2022-26 years and
leagues, ~0 in 2019-21; R420 carries into live early maps; R421 closes 27.5% of the early gap, ~0.87x expert
pre-season info), one null (R419 core index as 4th part), and corrected for selection (R422: expect ~30-70% of the raw
gain; 1-year power .1-.33). Site v10 and GitHub rows 417-423. Scoreboard unchanged (nothing adopted).
Lessons: (1) frozen weak parts that fix different teams add up - look for complements, not new single signals;
(2) always discount selected effects before quoting power; (3) the season-start gap remains the lever, but results,
transfers, roles (R215), coaches (R5/R147/R217) and off-season activity (R219) are used up.
Queue (duplicates checked): R425 S4 at internationals (2022-26 MSC/M early stage, frozen parts with intl engine as
far as they apply), R426 shrinkage-optimal part weights (James-Stein toward 0 with the R422 correction; a frozen S4b
only if pre-registered before S19 data), R427 notes/CASE_STUDY_S4.md (internal learning-path case study: find, check,
correct a weak-signal stack), R428 lit dive 26 (player-value priors such as Transfermarkt-style ratings in football
as the analogue of our transfer priors; what MLBB proxy could exist), R429 summary doc 414-428 (anchor
mpy6dzx40n6.32278), R430 data check after M8 day 1 (Dec 18+), R431 meta-review 33. Scheduled: R416 data check Dec 16,
R413 M8 day 1 Dec 17.

## 468. Round 425: does S4 apply at internationals? (intl_stack.py) No, by construction

Per international series-side 2022-26 linked to a domestic team by shared players (435 of 808), the home team had
played a median 17 series of its current domestic tournament before the event; only 2.8% had fewer than 5, 88.5% had
10+. S4's transfer priors and two-season memory act only in a team's first few domestic series and are ~0 later (R418),
and R384 alone is null at internationals (R393: +0.0005, CI spans 0). Nothing to test at MSC/M; S4 stays domestic.

## 469. Round 426: part weights for the S4 stack (stack_weights.py) - equal weights stay

Weights fit on 2019-21 only (grid): transfer priors 1, two-season memory 0, R384 1.5 (2019-21 LL 0.6197 vs 0.6203 for
equal weights). On 2022-26 it is slightly worse than equal weights (early +0.0009, all +0.0004, CIs span 0). Weights
from the R422 winner's-curse ratios (.83/.10/.83; uses 2022-26 outcomes, not eligible) are worse by construction on
2022-26 (early +0.0022). Equal weights (1,1,1) remain the best simple choice, as in the forecast-combination
literature; no S4b pre-registered.

## 470. Round 427: case study note for the learning path (internal)

notes/CASE_STUDY_S4.md: the S4 season-start stack as a worked example (problem, three weak parts, stacking, checks,
winner's-curse discount, pre-registration, power, lessons, 5 exercises; exercise 3 answer 1.79 verified). Pointer added
to notes/LEARNING_PATH_DRAFT.md. Internal until January (not for GitHub yet).

## 471. Round 428: literature dive 26, player-value priors

notes/LITERATURE_PLAYERVALUE_2026-12.md: Transfermarkt vs Elo in UEFA (equal pool best, value matters for roster
moves - matches our ensemble and transfer priors), PandaSkill role-normalised player ratings (LoL), HLTV rating. Free
MLBB proxies: only box scores (MLBBHub S17-18, id-mpl.com ID S9-S18). Queued R432: role-normalised production-weighted
returning share (ID, id-mpl.com) as a complement to S4 on early series (watch item since R223, now testable for ID).

## 472. Round 429: summary doc update, rounds 414-428

Summary doc section "Update, rounds 414-428" (what holds up, what does not, the winner's-curse discount, case study,
ID production-continuity test queued). Next anchor mpy6dzx40n6.34583.

## 473. Round 432: production-weighted returning share, MPL ID (prod_continuity.py) NULL

id-mpl.com box scores (632 player-tournaments with >= 5 games). List slots are not role-ordered, so the role proxy is
within-team gold rank (mean shares .25/.22/.19/.17/.16); production = gold + damage share above the rank mean.
Features at each ID season start (Liquipedia roster cards, names normalised): returning production on the same team,
returning production from anywhere in MPL ID, returning headcount. On top of the frozen S4 stack, ID early series with
both teams having prior production (n 193; fit on 2022-23, test 2024-26 n 141): ret_same +0.0059 (CI spans 0),
ret_any -0.0011 (CI spans 0), headcount +0.036 (worse); leave-one-season-out all positive (worse). Coefficients come out
negative (more returning production -> slightly worse), i.e. noise. Production-weighted continuity adds nothing to S4
in ID; the R223 watch item can be closed for ID (PH/MY still lack multi-season box scores).

## 474. Round 433: brainstorm 8 (notes/BRAINSTORM_R433.md)

10 ideas scored against closed families; 5 duplicates or near-duplicates. Chosen: R434 S4 calibration on early series
(does the stack over-sharpen?), R435 S4 decision value (favourite flips) and format scope (Bo1/Bo3/Bo5, regular vs
playoff). Candidate R436: S4 priors in the standings simulation.

## 475. Round 434: is the S4 stack well calibrated early? (stack_calibration.py) Yes

2022-26 early series (n 918): recalibration slope ensemble 1.02 (CI .84-1.20), S4 1.03 (CI .87-1.19); ECE .050 both;
intercept +0.17 for both (the known team1-listing bias, pre-registered item 3). Reliability by favourite band: S4 50-60%
pred .55/actual .58, 60-70 .65/.64, 70-80 .75/.72, 80+ .86/.89 - honest within noise. By league the slopes move
together (ID .90/.90, MY 1.30/1.34, PH 1.18/1.18, SG .78/.80): S4 sharpens without changing calibration. No shrink
needed; the half-shrink diagnostic is moot (and equals R426's weight 0.5, which was worse).

## 476. Round 435: what does the S4 stack change in decisions, and where does it work? (stack_decisions.py)
- Flips: on early series (2022-26, first 5 per team-season) S4 changes the favourite on 43/918 (4.7%); S4 right on 24 (55.8%, CI .41-.70). All series: 76 flips, 55.3% right. MY 20 flips at 60%; ID/PH/SG 50-56%.
- Format, early: Bo3 -0.0066 LL (CI -0.0113..-0.0025), regular season -0.0080 (CI excl 0); playoff (n 14) and Bo5 (n 11) too small, n.s.; unknown best-of (bo=0, n 106) -0.0148 n.s.
- Format, all series: Bo3 -0.0025 (CI excl 0), Bo5 -0.0007 n.s., Bo7 (n 51) -0.0100 (CI excl 0), regular -0.0027 (CI excl 0), playoff -0.0028 n.s.
- Verdict: S4's value is sharpening probabilities in regular-season Bo3, not flipping picks (flips barely better than a coin). No scope restriction added to the pre-registration.

## 477. Round 436: does S4 improve season standings forecasts? (standings_s4.py) No clear change
- MPL PH/ID/MY regular seasons 2022-26 (25 seasons). Per model, one frozen strength per team fitted (ridge) on its logits for the early series, whole regular season simulated 20,000x.
- Spearman expected vs actual wins: ens 0.617, S4 0.625 (diff +0.008, CI -0.019..+0.040; S4 strictly better in 6 seasons, worse in 5, rest tied).
- Playoff-qualification Brier: ens 0.1543, S4 0.1522 (diff -0.0021, CI -0.0074..+0.0036; S4 lower in 17/25).
- Later-series log loss of the frozen strengths: -0.0003 (CI -0.0051..+0.0048).
- Verdict: direction favours S4 but season-level effect is far inside noise; the S4 gain is per-series early sharpening, it does not translate into a measurably better table. Diagnostic only (early logits are rolling for both).

## 478. Round 431: meta-review 33
- Rounds 408-436: S4 (transfer priors + two-season memory + early residual feedback) is the only live candidate. It is pre-registered for S19, scored automatically (tools/watch_first5.py keys s4, s4_live), calibrated, stable 2022-26, not useful at internationals, and works by sharpening regular-season Bo3 odds rather than flipping picks; season tables barely move (R436). Selection-corrected gain ~half the raw figure; verdict needs 2-3 seasons.
- Scoreboard unchanged (nothing adopted).
- Queue: R437 GitHub rows 413 + 424-436 (file + pointer), R438 summary doc 429-436, R439 S19 transfer-prior dry run on the newest transfers snapshot (pipeline readiness for S4 when S19 rosters land), R440 lit dive 27 (dynamic paired-comparison models with covariates for season starts), R441 brainstorm 9, R442 meta-review 34. Scheduled: R416 data check Dec 16 00:30Z, R413 M8 day 1 Dec 17 01:00Z; R430 data check after M8 day 1.

## 479. Round 437: GitHub rows 424-436
- /mnt/project-files/github_publish/research_rows_424-436.md sent to the GitHub thread (rows 424-429, 431-436 + safe files). Rounds 413, 416, 430 not yet run; next batch.

## 480. Round 438: summary doc update, rounds 429-437
- Section "Update, rounds 429-437" added to the research summary doc (R432, R434-436, R431). Scoreboard unchanged.

## 481. Round 439: S19 transfer-prior dry run (s19_prior_dryrun.py) Pipeline works
- Runs the round-87 transfer-filled engine over the whole snapshot, then projects each MPL PH/ID/MY S18 team into S19 from its last S18 lineup plus dated transfers after the S18 final day. Output out_s19_prior_dryrun.json.
- Runs end-to-end: PH 8/8 teams get a prior, ID 9/9, MY 7/8 (IG has fewer than 3 rated players). Moves picked up so far: PH 2 departures (AP.Bren, Twisted Minds), ID none, MY 4 teams changed (e.g. Loleal RRQ Tora -> Team Rey, Garyy Team Flash -> RRQ Tora). One joining player has no rating.
- Gap: the transfers snapshot ends 2026-12-04, before the main off-season window (after M8, Jan-Feb 2027), so this table is not an S19 forecast. Re-run after the Mac updater refreshes Player Transfers pages in January, and when S19 team pages list rosters. No claims.

## 482. Round 440: literature dive 27, dynamic paired comparisons with covariates (notes/LITERATURE_DYNPC_2026-12.md)
- Glicko/Glickman-Stern, Cattelan-Varin-Firth, Koopman-Lit, spectral/covariate BT and KenPom/TeamRankings/EvanMiya preseason methods are all covered by earlier rounds.
- One untested idea: KenPom finds the preseason rating keeps value late in the season. Our models use the prior only as a starting state. Queued R441 persistent prior anchor (mean-revert toward the S4 pre-season prior). Brainstorm 9 -> R442, meta-review 34 -> R443.

## 483. Round 441: persistent prior anchor (persistent_anchor.py) CANDIDATE
- Idea (lit dive 27, KenPom): keep the pre-season rating in the forecast all season, not only as the starting state. Prior = round-87 transfer-filled engine rating at each team's first series of the tournament (player carries + transfers, no results of that tournament). Anchored logit = (1 - w) S4 + w prior-only logit once both teams have played >= k series.
- Tuned 2019-21 over w {0,.05,.1,.2,.3} x k {0,5,10}: best w 0.1, k 10. Test 2022-26 vs S4: all series -0.0019 LL (CI -0.0031..-0.0007), late series (both >= 10 played, n 645) -0.0068 (CI -0.0111..-0.0025); early unchanged by construction. Fixed w .1 from series 1: all -0.0020 (CI excl 0), early -0.0010 n.s.
- Not just shrinkage: plain 10% shrink of the S4 logit gives -0.0029 late on test and ~0 on 2019-21, the anchor -0.0068 / -0.0027. Late gain negative every test year 2022-26 (-0.011..-0.003) and in PH, ID, MY. Late accuracy 66.4 -> 66.7%, all 66.05 -> 66.14%.
- Reading: in-season ratings drift too far from what the roster says; pulling 10% back toward the roster prior helps once the season is under way. Next R442 robustness (leave-one-league/year, w/k surface, on the plain ensemble, overlap with the late-season overconfidence of round 9, power), then pre-registration decision. Brainstorm 9 -> R443, meta-review 34 -> R444.

## 484. Round 442: robustness of the persistent prior anchor (anchor_robust.py) HOLDS, pre-registered A441
- Frozen w .1 from 10 series, late series 2022-26: leave-one-league-out -0.0049..-0.0084, leave-one-year-out -0.0056..-0.0077, all CI excl 0.
- Surface (all test series): every w 0.05-0.3 x k 0-10 negative (-0.0009..-0.0038); k 15 fades (~-0.0003). Larger w with k 10 looks better on test (w .3 -0.0038) but w stays frozen at the 2019-21 choice.
- On the plain ensemble: late -0.0068, all -0.0019 (same as on S4, so independent of S4).
- Not a calibration fix: late slope rescale tuned 2019-21 (b .96) gives -0.0014 n.s.; anchor + rescale -0.0056 (rescale adds nothing).
- Regular late -0.0068 (n 444, CI excl 0), playoffs -0.0066 (n 201, CI just incl 0).
- Prior without transfer fill (plain carried player ratings): identical (-0.0067), so the signal is the roster-based prior itself, not the transfers.
- Power at the observed effect: .46 after one year, .71 after two, .85 after three; winner's curse applies (best of 15 configs).
- Pre-registered as A441 in notes/PREREGISTERED_S19.md (late series, cumulative). Note: earlier 'PL' substring flag bug avoided here (sid codes contain 'MPL'; use endswith).

## 485. Round 443: automatic S19 scorer for A441 (tools/watch_first5.py key a441)
- Late series (both teams >= 10 series in the tournament) after --after, scored vs S4 and vs the plain ensemble, >= 40 series, one-sided tournament bootstrap; frozen persistent_anchor.py data step.
- Code-path check, NOT a test (2026 is inside the evidence period): --pseudo-after 2026-01-01 vs S4 -0.0077 (p .09, n 154, 70.1 -> 71.4%), vs ensemble -0.0095 (p .009).
- Runbook and WATCHLIST_READINESS updated (copies in frenx_vs_model/).

## 486. Round 444: brainstorm 9 (notes/BRAINSTORM_R444.md)
- Chosen next: R446 is the anchor just a too-high late learning rate (lower late k / process noise vs anchor), R447 one prior-weight curve w(n) over the season (+ anchor by roster stability/league, + standings view), R448 anchor in the live map model (only if R447 holds); then R445 meta-review 34. Dropped: anchor at internationals.

## 487. Round 446: is the anchor just a too-high late learning rate? (late_k_vs_anchor.py) No
- Own-league Elo with k x m (m 1/.75/.5) once both teams have 10+ series, (k, regress, m) picked per league-year as rolling_eval.py does (m = 1 reproduces the csv Elo exactly). Lower late k is often chosen (m .5 in 16 of 29 league-years) but the swapped ensemble gains nothing on late series 2022-26 (-0.0006, CI -0.0025..+0.0011).
- The A441 anchor adds the same on top of the late-k ensemble (-0.0068, CI excl 0) as on the plain one (-0.0068).
- Late residual lag-1 autocorrelation (ensemble, within team-tournament) -0.027 (se .031): no late form to protect, no over-reaction pattern either.
- Reading: the anchor is not a learning-rate fix. The roster prior carries information that a season of results does not fully replace (consistent with persistence 0.97 in PH/ID: last season's roster is still informative in week 8).

## 488. Round 447: one prior-weight curve over the season (anchor_curve.py) A441 stays
- Bucket weights tuned 2019-21 zigzag (0-4: .2, 5-9: 0, 10-14: .2, 15+: 0); test 2022-26 all -0.0032 vs S4 but only -0.0014 (CI incl 0) vs A441, and the zigzag is not credible (noise in the tuning years).
- Smooth w(n) = w_inf(1 - exp(-n/tau)) tuned 2019-21 lands on w_inf .1, tau 1 (= a constant 10% from the second series): test equal to A441 (+0.0001).
- Where the anchor works (frozen A441): n 10-14 -0.0073 (CI excl 0), 15+ -0.0047 (n 139, n.s.); early buckets have no anchor gain beyond S4. By league late: MY -0.0155 (CI excl 0), PH -0.0049, ID -0.0049 (both CI just incl 0), SG has almost no late series (n 3).
- Verdict: no simpler or better curve; A441 frozen as pre-registered. Next R448 anchor in the live map model.

## 489. Round 448: A441 anchor in the live map model (live_anchor.py) passes through, pre-registered A441-live
- Live map model of R420 (inverse series p + 0.15 x score difference, frozen) with the A441-anchored prior vs the S4 prior, 2022-26: late-series maps -0.0021 (CI -0.0033..-0.0008, n 1,956, acc 60.6 -> 60.7%), all maps -0.0007 (CI excl 0).
- Added A441-live to notes/PREREGISTERED_S19.md and key a441_live to tools/watch_first5.py (pseudo 2026, NOT a test: -0.0013, p .16, n 465).

## 490. Round 445: meta-review 34
- Rounds 437-448: second candidate found. A441 persistent prior anchor (R441) keeps 10% of the roster-based pre-season prior in the forecast once both teams have 10+ series: robust across leagues/years and on the plain ensemble (R442), not a learning-rate fix (R446), no better weight curve (R447), passes into the live map model (R448). Pre-registered A441 and A441-live with automatic scorers. S4 covers the start of a season, A441 the second half.
- Scoreboard unchanged (nothing adopted until S19 evidence).
- Queue: R449 S4 + A441 combined season view (LL/accuracy by season phase vs ensemble, one table), R450 GitHub rows 437-448, R451 summary doc 438-448, R452 site research_status v11, R453 brainstorm 10, R454 meta-review 35. Scheduled R416 (Dec 16 00:30Z), R413 (Dec 17 01:00Z), R430 after M8 day 1.

## 491. Round 449: S4 + A441 combined, season view (season_view.py) DIAGNOSTIC
- 2022-26, 2,339 series, combined (S4 early, A441 anchor from 10 series) vs the current default ensemble:
  - 0-4 series: LL 0.6203 -> 0.6126 (-0.0077, CI excl 0), acc 65.7 -> 66.2%
  - 5-9: 0.6075 -> 0.6090 (+0.0015, n.s.), acc 65.5 -> 65.6% (the gap between the two items; S4's R384 part is off and the anchor not yet on)
  - 10-14: 0.6439 -> 0.6360 (-0.0079, CI excl 0), acc 65.6 -> 66.0%
  - 15+: 0.6145 -> 0.6095 (-0.0050, n 139, n.s.), acc 67.6 -> 69.1%
  - All: 0.6208 -> 0.6163 (-0.0045, CI -0.0069..-0.0023), acc 65.7 -> 66.1%
- By league (all phases): MY -0.0092 (CI excl 0), PH -0.0042 (CI excl 0), SG -0.0048 and ID -0.0009 (n.s.).
- Both parts were selected from many tests; realistic gain is smaller (R422 winner's curse). Site table: site_r449/season_view.csv. Not adopted; S19 decides.

## 492. Round 450: GitHub rows 437-449
- /mnt/project-files/github_publish/research_rows_437-449.md sent to the GitHub thread (413/416/430 pending).

## 493. Round 451: summary doc update, rounds 438-450
- Section "Update, rounds 438-450" added (S19 dry run, lit 27, A441 anchor, combined season view). Scoreboard unchanged.

## 494. Round 452: site research_status v11
- Showcase site dataset research_status -> v11 (452 rounds, ~316 tests, 12 adopted; open: S4 and A441 pre-registered for S19). CSV site_r452/research_status.csv.

## 495. Round 453: brainstorm 10 (notes/BRAINSTORM_R453.md)
- Next: R455 is the 5-9 series hole noise, R456 better prior inside the anchor (EB-Kalman start mean, S2 memory blend), R457 anchor in late-season playoff odds; then R454 meta-review 35. Dropped: SG/MDL anchor. January transfers refresh stays with the January data check.

## 496. Round 455: the 5-9 series hole (gap_5_9.py) REAL, not noise
- Anchor w .1 on the 5-9 slice slightly hurts in both periods (2019-21 +0.0024, 2022-26 +0.0009, both n.s.).
- Bootstrapping the R447 bucket fit on 2019-21 (200 tournament resamples): 5-9 gets w 0 in 82% of resamples (mean w .01), 15+ in 96% (mean .003), while 0-4 (mean .21) and 10-14 (mean .20) almost never get 0. The zigzag is stable, not noise.
- On 5-9 S4 = S12 exactly (R384 is off from 5 series on), and S12 / S1 / S2 are all slightly worse than the ensemble there (+0.0015 / +0.0010 / +0.0005, n.s.).
- Reading: the pre-season prior is informative at the very start and again around series 10-14, but not at 5-9 or 15+. Open question for R458: what happens at 10-14 (second round-robin leg / rematches, mid-season break, patches, roster changes)? A441 stays frozen (its k 10 start fits this shape).

## 497. Round 456: which prior inside the anchor? (anchor_prior.py) A441's prior is best or tied
- Late series, anchor form frozen (w .1 from 10 series); dLL vs S4, 2019-21 / 2022-26:
  - TP transfer-filled pooled engine (A441): -0.0027 / -0.0068 (2022-26 CI excl 0)
  - plain pooled engine: -0.0024 / -0.0067
  - previous edition's final rating of the same team name: -0.0025 / -0.0060
  - TP with regress .7: -0.0023 / -0.0056
  - own-league engine (regress .7): -0.0017 / -0.0055
- Every reasonable roster/team prior works; the pooled player-carry prior with light regression (A441) is best. EB-Kalman and two-season-memory priors skipped (not cheaply exposed). A441 unchanged.

## 498. Round 457: A441 in late-season playoff odds (anchor_playoff_odds.py) No change
- 21 MPL PH/ID/MY regular seasons 2022-26, simulated from the point where both teams have 10+ series (earlier results fixed), 20,000 runs, A441-anchored vs S4 probabilities.
- Playoff-qualification Brier -0.0001 (CI -0.0017..+0.0014; lower in 10, higher in 10 seasons); Spearman of final wins -0.002 (CI -0.014..+0.007; the json 'better/worse' counts for Spearman are sign-reversed, 1 and 1 seasons differ).
- Reading: by the time the anchor switches on, the table is mostly decided; its per-series gain does not move playoff odds. Diagnostic only.

## 499. Round 458: why does the prior help at 10-14 series? (anchor_why.py) Not explained by schedule tags
- 2019-26, n >= 5. Anchor dLL vs S4: 5-9 +0.0014 (n 1,184), 10-14 -0.0065 (CI excl 0, n 752), 15+ -0.0014 (n 172). Results fall on the prior's side of S4 at 10-14 (toward-prior +0.046), not at 5-9 (-0.009).
- The 10-14 gain is present in every subset: rematches (-0.0061, CI excl 0) and first meetings (-0.0097), long gaps (-0.0079) and none (-0.0061, CI excl 0), after a patch (-0.0073, CI excl 0) and without (-0.0062, CI excl 0), regular (-0.0061, CI excl 0) and playoff (-0.0096, CI excl 0). At 5-9 none of the subsets show a gain.
- Reading: no schedule, break or patch story. Simplest account: by 10-14 series S4 has drifted furthest from the roster prior on first-half results (the anchor pulls back), while at 5-9 the drift is still small. Left as an open description; A441 unchanged.

## 500. Round 454: meta-review 35
- Rounds 449-458 characterised the S4 + A441 pair: combined -0.0045 LL vs ensemble on 2022-26 (R449). The prior is useful at 0-4 and 10-14 series but not at 5-9 or 15+, a stable shape (R455) that schedule, breaks and patches don't explain (R458). A441's roster prior is the best of five (R456). No effect on late playoff odds (R457).
- Scoreboard unchanged; both items await S19.
- Queue: R459 lit dive 28 (in-season rating drift / over-reaction vs priors), R461 smoke test of reproduce_scoreboard + watch scripts on the current snapshot, R462 internal case study notes/CASE_STUDY_A441.md (learning path, not GitHub until January), R463 brainstorm 11, R464 meta-review 36. R460 = the scheduled R416 data check (Dec 16 00:30Z); R413 M8 day 1 (Dec 17 01:00Z) unchanged.

## 501. Round 465 (Frenx's idea): do teams with nothing at stake play differently? (nothing_at_stake.py) No measurable effect
- Fact check: in our Liquipedia snapshot (to Dec 6) Team Falcons Academy won MDL PH Season 8 (final 4-1 vs Team Fuego, Oct 30) with no forfeit or disqualification recorded. A disqualification after the snapshot, or in another event, can't be checked from here yet.
- MPL PH/ID/MY regular seasons 2019-26: each team tagged before every series as eliminated / clinched / live from results so far and the remaining schedule (series wins only, approximate).
- 182 series with exactly one team out of contention: that team won 2.0 points less often than the model said (CI -8.8..+4.7), n.s. Eliminated teams (n 22): +5.9 points (CI -16..+28). Clinched teams (n 160): -3.1 (CI -9.8..+3.3). A cross-validated shift for "nothing at stake" makes log loss worse (+0.0044).
- Dead-rubber series (both teams decided, n 129) are a little less predictable (model right 62.0% vs 66.8% when both are live, n.s. at this size).
- Verdict: no usable effect in MPL. Eliminated-team samples are tiny because most teams qualify (6 of 8 or 8 of 9). MDL and the Falcons case need newer data.

## 502. Round 459: literature dive 28, in-season drift vs priors (notes/LITERATURE_DRIFT_2026-12.md)
- KenPom's preseason-weight finding is A441; state-space AR(1) strength (Lopez-Matthews-Baumer, Glickman-Stern) covered by EB-Kalman/S2/A441; market over-reaction studies agree with our R384/R446 findings (no late over-reaction in our models).
- One idea queued: R466 anchor strength by prior certainty (roster continuity), research only.

## 503. Round 461: smoke test of the S19 scorers
- reproduce_scoreboard.py: csv identical, no mismatches (20 s). watch_first5.py --after 2026-12-07: every key incl. s4, s4_live, a441, a441_live "not enough data yet" (6 s). watch_score.py: n_test 0 (7 s). score_preregistered.py: 11 items "not enough data yet", international variants via picks/m8_score.py (5 s).
- Only snag: score_preregistered.py fails under python -I (common.py not on the path); runbook now says how to run it. No code changes.

## 504. Round 466: anchor strength by roster continuity (anchor_continuity.py) Null
- Continuity = share of a team's first-series roster with a carried rating (test mean .72; 2019-21 tercile cuts .6/.8). A441 late gain by the lower continuity of the two teams, 2022-26: low -0.0098, mid -0.0059, high -0.0062 (only high CI excl 0, largest n); 2019-21 shows no clear order either.
- Split weights tuned 2019-21 (w .1 low/mid, .25 high): test -0.0099 vs S4, but a uniform w .25 does better (-0.0128) and the split is worse than it (+0.0030, n.s.). So continuity is not what matters; the test years simply like a larger w than 2019-21 chose.
- A441 stays frozen at w .1 (choosing w on 2022-26 would be peeking); noted that the frozen weight may be conservative, which S19-S21 will show.

## 505. Round 462: internal case study notes/CASE_STUDY_A441.md
- Learning-path case study for the anchor (idea from KenPom, test design, alternative explanations, 5-9 hole, pre-registration, power, exercises with checked answers). Pointer in notes/LEARNING_PATH_DRAFT.md. Internal until January.

## 506. Round 463: brainstorm 11
notes/BRAINSTORM_R463.md. Next: R467 MDL anchor replication (out-of-domain check of A441's idea), R468 A441b
(w .25) exploratory watch key, R469 M8 scoring list, then R464 meta-review 36.

## 507. Round 467: MDL anchor replication (mdl_anchor.py, out_mdl_anchor.json)
Out-of-domain check of A441 on MDL ID/PH: frozen w .1 from 10 series hurts late series +0.0029 LL (CI +0.00001..
+0.0062, n 193); tuned w .5 worse (+0.023). MDL Elo keeps little across seasons (regress .3), so the start prior is
uninformative there. Anchor = league-specific roster information, not a general rating fix; A441 unchanged.

## 508. Round 468: exploratory watch key a441b (tools/watch_first5.py)
Anchor w .25, reported beside frozen A441, never a pass criterion (chosen after seeing 2022-26). Pseudo 2026 -0.0144
vs S4 (p .11, not a test). PREREGISTERED_S19.md exploratory appendix + WATCHLIST_READINESS row.

## 509. Round 469: notes/M8_SCORING_LIST.md
One-page list of M8-scorable items (commands, min n) and domestic-only items that are N/A at M8. Scripts verified.

## 510. Round 464: meta-review 36
0 adopted since R454; scoreboard unchanged. GitHub rows 450-469 sent. Queue R470 summary doc, R471 site v12, R472 lit
dive 29 transportability, R473 brainstorm 12, R474 prior carry by league-year, R475 meta-review 37.

## 511. Round 470: summary doc "Update, rounds 451-469" (next anchor mpy6dzx40n6.39702)

## 512. Round 476: audit fixes (P0) after Frenx's independent audit
Future roster years removed from international home leagues; invented map orders replaced by order-independent
updates (maps_known); new prospective test (tools/prospective_test.py: >= 5 tournaments, cluster t + bootstrap, Holm,
checkpoints only); timestamped prediction ledger (tools/freeze_predictions.py); year ranges reach 2027 (common.END_YEAR).
New scoreboard (fixed pipeline): pre-match Elo 65.12% / 0.6258, ensemble 65.49% / 0.6209; live series 71.7%, live map
62.8%. Accuracy and log loss reported separately per league in notes/SCOREBOARD.md; selective-pick claim corrected.
MLBB_LEGACY=1 reproduces the old numbers exactly. 2019-26 is development data from now on.

## 513. Rounds 477-478: audit fixes P1 (exact_reconcile.py, out_exact_reconcile.json)
One consistent live distribution (urn shape rescaled to the series chance; same exact-score LL as the urn). Best-of
inferred from the score where missing (869 series). New scoreboard: pre-match 65.52% / 0.6207; live series 71.92%,
map 62.37% on 4,797 states. Draft order unverified but unused by adopted models; same-day cutoff documented; engine
consolidation planned (notes/ENGINE_CONSOLIDATION.md); tests/test_audit_fixes.py.

## 514. Round 479: engines consolidated into v2/mlbbpred/ (audit P1)
Live tools import canonical code; frozen scripts run only via md5-checked run_frozen; 9 regression tests;
scoreboard reproduces exactly (fixed and legacy). See notes/ENGINE_CONSOLIDATION.md.

## 515. Round 480: P2 batch 1, verified lineups and substitutions; published-commit check
Published commit 8f46878 (round 479) re-verified from a fresh clone: 9 tests pass, scoreboard reproduces exactly,
MLBB_END_YEAR=2027 runs with an empty prospective block. One leftover fixed: picks/m8_viewing_pack.py printed urn
exact scores that did not sum to its Bo3/Bo5 odds; now rescaled (max error 4e-16 over 342 pairs), test added (10 pass).
Lineups: tools/p2_lineups.py, notes/P2_LINEUPS.md - 5,593 map lineups, cross-source agreement 740/740, 602 dated
lineup changes, unknowns flagged. No model change.

## 516. Round 481: new priorities (Frenx 2026-12-13) preregistered; player availability audit; H-P1 negative
notes/PREREG_NEW_PRIORITIES_R481.md fixes rules, overlaps with earlier rounds, and the H-P1 spec before running.
Availability (tools/p2_player_audit.py): no source has announced starters; every per-map lineup is observed after play.
Forecast-time proxy = last lineup seen on an earlier day: available for 79-99% of series sides where per-map data exists
(MPL ID S9-S18, PH S17-18, MY S18), exactly right for game 1 in 56-80% (ID) and 88-93% (PH/MY 2026), mean 4.4-4.9 of 5
players right. Roster-card names match only ~3.4-4.4 of 5 game-1 starters by spelling (name linking, not absence).
Roles: MLBBHub lane field only for MY S18. H-P1 (tools/p2_player_model.py, one run): shrunk player Elo on top of the
ensemble, same 610 eligible series 2024-26 (2023 skipped: no earlier eligible year for beta): LL 0.6210 vs 0.6196
(+0.0014, CI -0.0003..+0.0030), acc 67.9 vs 67.4, calibration slope .85 vs .90. ID +0.0022 (CI excl 0, worse); PH 2026
-0.0017 and MY +0.0014 rest on 1-2 tournaments (insufficient evidence). Coverage 610 of 1,406 domestic 2024-26
series (none for PH/MY before 2026, none for SG). Verdict: negative, recorded; replicates R154/R235.

## 517. Round 482: second audit by Frenx - 10 bugs confirmed and fixed (notes/AUDIT2_FIXES.md)
Bo1/Bo2 series maths, M8 live Bo1 lookup (was 50% for all 342 pairs), checkpoint validation (no fake PASS), ledger
enforced in the M8 scorer (hash + event), illegal map orders quarantined (1 series), frozen-only M8 aggregates, live
input validation, configurable P2 data paths, missing-ledger verify, test runner. 20 regression tests. Scoreboard:
ensemble 65.55% / 0.6205 (was 65.52 / 0.6207); Elo 65.15 / 0.6254; PH ens 66.89 / 0.6024, Elo 67.58 / 0.6077;
live series 71.95% / 0.5519 on 4,795 states. Legacy mode still byte-identical to r913.

## 518. Round 483: REL-1 end-to-end M8 dry run (reliability, no modelling)
Clean copy of r925: m8_model -> m8_sim -> freeze (temp ledger, event M8, first match 2026-12-17T12:00Z) -> verify (0
problems) -> m8_score (no M8 results yet) -> m8_live replay of 60 saved MLBBHub matches (0 failures). The fixed
series maths moves M8 ratings by up to 6 Elo points (intl Bo1/Bo2); 6 of 19 teams still have no rated players (rating
0, LOW confidence: roster slots blank). m8_sim.series rejects bad formats/probabilities; m8_live --pre refuses bad
values cleanly; m8_model writes the map chance to 4 dp (Bo1 reads it). 3 new tests (23 pass); scoreboard unchanged.

## 519. Round 484: player-level step C - lineup familiarity (H-P2) negative; player priority closed for now
Overlap check: roles testable only for MY S18 (41 series, gap recorded); hero experience (R16, R236), hero synergy
(R13) and lineup continuity (R8, R233) already null, not repeated. New: familiarity from dated per-map lineups (R114
used season cards). tools/p2_familiarity.py, one run, same 610 series as H-P1: LL 0.6207 vs 0.6196 (+0.0011, CI
-0.0013..+0.0035), acc 67.05 vs 67.38, calibration slope .86 vs .90; ID +0.0013 (CI spans 0); PH/MY 1-2 tournaments
(insufficient). Negative. Player-level work waits for new data (announced starters, per-map roles). Also fixed: the
R482 path change had left a shadowed variable in p2_player_model.py (crashed on the last line); end-to-end test added
(24 pass; skipped where the lineup data is absent). CI on the public repo green for 5093c35 and 427d37e (REL-2).

## 520. Round 485: playstyle step A - profiles are not stable enough for clusters (descriptive)
tools/p2_style_profiles.py (spec in notes/PREREG_NEW_PRIORITIES_R481.md): 6 profile features from earlier-day maps
(180-day decay), scaling and k-means (k 4) fitted per window. On disjoint 6-month windows (13 cut-offs 2021-26, 364
team pairs): same-team profile r .11 vs -.02 for different teams, cluster agreement ARI median .00 -> stability gate
failed; no clusters or style labels. Only map duration (.23) and hero-pool breadth (.25) persist at all. (A first run
on overlapping windows showed r ~.93; that was window overlap, corrected before any outcome was used.) 25 tests pass.

## 521. Round 486: playstyle step B - continuous style differences add nothing (negative)
tools/p2_style_test.py, one run: six z-scaled profile differences + league intercepts on the ensemble, fitted on
earlier years, 2023-26 (1,464 series, 32 tournaments): LL +0.0027 (CI -0.0017..+0.0073), accuracy 64.9 vs 66.1%,
calibration slope .89 vs .95; PH +0.0016 (CI spans 0). Playstyle priority closed: profiles are unstable (R485) and do
not add information beyond strength. 26 tests pass.


## 522. Round 487: masked-hero draft learning step A - the self-supervised model learns draft structure (gate passed)
tools/p3_masked_hero.py, spec fixed first (notes/PREREG_NEW_PRIORITIES_R481.md, Priority 3). Hide one of the 10 heroes
of an unordered draft and predict it from the other 9; map results are never used (unlike round 159's win-label
pretraining). Quarterly refits 2023-26 on 41,056 deduplicated maps of all layers dated before each cut-off (274 maps
with a repeated hero dropped as data errors); 76,915 masked heroes on core-layer test maps. Masked log loss: frequency
4.355, co-occurrence (PMI) 3.764, embedding 3.359 (top-5 16.6 / 40.9 / 47.9%). Embedding vs PMI -0.405 (tournament CI
-0.439..-0.367, 60 tournaments); MPL PH -0.405 (CI -0.501..-0.290); better in every league and year. This is
intrinsic only: knowing which hero fits a draft is not yet evidence about who wins. Step B (pre-specified) adds the
draft-fit score to the live locked-draft model next round. 27 tests pass; scoreboard reproduces (no mismatches).

## 523. Round 488: masked-hero step B - draft "fit" does not predict winners (negative; priority 3 closed)
tools/p3_draft_fit.py, one run as pre-specified: draft-fit = pseudo-likelihood of each side's heroes under the round 487
self-supervised model, A minus B, added to the live map model (prior, score, side, form, counter, stomp), rolling by
year on 4,785 rows 2023-26: LL +0.0001 (CI -0.0002..+0.0004), accuracy unchanged 62.8%, PH +0.0003 (CI spans 0),
coefficient ~0; draft-fit alone 49.6% map accuracy. The model learns draft structure (R487) but conventional drafts
are not more likely to win. All three new priorities are now closed as negative (player-level R481/R484, playstyle
R485-486, masked-hero R487-488). 28 tests pass; scoreboard reproduces.

## 524. Round 489: M8 freeze rehearsal finds a team-name gap (fixed before the freeze)
Reliability work, no modelling. A full rehearsal of the Dec 16 freeze (copy of the work tree, temporary ledger) ran
clean, but MLBBHub now names the 10 wildcard teams and only 6 of the 20 scheduled wildcard group matches had a forecast:
Saigon Phantom and Tenacity were missing from the Liquipedia snapshot, and "Leon Esports" / "Titan Esports Club" are
named differently there ("Leon Esports TH", "titan esports club ar"). picks/m8_model.py gained --participants (official
names; exact matches first, then prefix matches of 6+ characters, each snapshot name used once; default unchanged) and
picks/m8_participants.csv now holds the MLBBHub wildcard names. Rehearsal: 20/20 matches covered, sim + freeze + verify
clean (0 problems). The Dec 16 freeze task now refreshes participants and checks coverage. New test (29 pass);
scoreboard reproduces. Data: MLBBHub (mpl.mlbbhub.com).

## 525. Round 490: M8 scoring path from MLBBHub + name matching + PH split (reliability)
Checking the scorer against the real freeze showed three gaps: m8_score.py read results only from the Liquipedia
snapshot (which arrives here only with a new Mac snapshot), matched frozen ratings by exact casefolded name (so
Liquipedia's 'Leon Esports TH' would have missed the frozen 'Leon Esports' and silently become retrospective), and had
no PH split. Added --hub (MLBBHub events/m8 JSON; completed, decided, format-legal results only), normalised + unique
6+ character prefix lookup, a ph column and PH/other summary lines. On M7 the old and new scorer give identical rows.
End-to-end test with a temporary ledger (30 tests pass); scoreboard reproduces. Data: MLBBHub (mpl.mlbbhub.com).
