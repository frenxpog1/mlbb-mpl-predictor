# Continuation: historical evidence and review integration

Updated November 29, 2026.

The original v2 workspace is accessible again. The earlier continuation ZIP has been restored under `research/2026-11-29/MLBB-continuation/` and integrated as a separate evidence review. None of the frozen training files or model bundles was modified. This report supersedes the unresolved-hero and S5 status in the earlier follow-up where applicable.

See [BRACKET_AND_CONTEXT_REPORT.md](BRACKET_AND_CONTEXT_REPORT.md) for the later S2 missing-final discovery, S4 absent final score and battlefield information-boundary work. The S5 counts below remain unchanged.

## Results of this pass

| Scope | Result | What is still unproved |
|---|---|---|
| Season 5 series scores | 52 of 55 distinct original series corroborated by contemporary reports: 42 regular-season and all 10 playoffs | Three opening-week scores lack a contemporary claim in this pass; exact event dates are not certified by these score checks |
| Opening-week dates | All five original dates disagree with a separate Esports Charts schedule by one day | Keep disagreement evidence; do not assume publication date equals event date or silently rewrite chronology |
| Two Tracyy hero blanks | Both local official blank fields link uniquely to the Khaleed candidates from official broadcast caption notes | Caption-grade candidates, not decoded-frame certification; original blanks preserved |
| April 18 TNC–TWIS game 1 | Nine hero-set observations agree with original picks | Arlott and full player assignments unverified; existing whole-map roster exclusion stays in force |
| Exact tournament patches | No new fixture-confirmed version | Patch features remain gated off |
| Forecast performance | No new model evaluation or future outcome | No prospective performance claim |

`outputs/continuation/manifest.json` records source-input hashes and confirms protected inputs were unchanged. Eight new integration tests and ten existing research tests passed. The previous eight standalone supplement tests remain available in the restored packet, but were not rerun as part of this pass.

## Sources and field-level findings

Contemporary reporting is useful evidence for directly reported outcomes, not an error-free substitute for official event records. The extracted facts below remain separate from source narrative, player psychology and dates.

- Week 2: [PinoyGamer, March 10](https://pinoygamer.ph/articles/mobile-legends-professional-league-philippines-season-5-week-2-results.8221/) supplies eight series scores and a March 6–8 window.
- Week 3: [PinoyGamer, March 17](https://pinoygamer.ph/articles/mpl-philippines-season-5-week-3-results.8264/) supplies eight outcomes. A BO3 sweep denotes 2–0. Exact day/order claims are not admitted by the review.
- Week 4: [PinoyGamer, May 4](https://pinoygamer.ph/articles/mobile-legends-professional-league-philippines-week-4-results.8920/) supplies eight outcomes. Its reused week-3 wording is not imported as a date.
- Week 5: [PinoyGamer, May 11](https://pinoygamer.ph/articles/mpl-philippines-regular-season-week-5-season-5-results.8959/) supplies eight outcomes. Its reused week-3 wording is also excluded.
- Week 6: [PinoyGamer, May 18](https://pinoygamer.ph/articles/mpl-philippines-season-5-week-6-results.9005/) supplies eight outcomes, including Sunsparks 2–1 ONIC.
- Opening matches: [Dugout's Bren report](https://www.dugout.ph/2020/02/bren-opens-mpl-ph-season-5-with-win.html) reports Bren 2–1 Sunsparks; [its ULVL report](https://www.dugout.ph/2020/02/ulvl-sweeps-geekfam-to-open-mpl-ph.html) reports ULVL 2–0 Geek Fam. Both were published February 29 and describe opening-day matches.
- Playoff day 1: [Tiebreaker Times upper-bracket report](https://tiebreakertimes.com.ph/tbt/karltzy-posts-monster-line-sets-up-bren-esports-sunsparks-showdown-in-mpl-upper-bracket-finals) supports Bren 2–1 Execration and Sunsparks 2–1 ONIC. [Its lower-bracket report](https://tiebreakertimes.com.ph/tbt/honda-beast-carries-blacklist-international-mpl-lower-bracket-semis/184880) supports Omega 2–0 ULVL and Blacklist winning the deciding third game against BSB.
- Playoff day 2: [Inquirer's recap](https://esports.inquirer.net/22385/gearing-up-for-the-leagues-first-ever-two-time-champion-mpl-ph-s5-playoffs-day-2-recap) supplies four outcomes: ONIC 2–1 Omega, Execration 2–0 Blacklist, Sunsparks 2–0 Bren and ONIC 2–0 Execration. Its post-midnight publication date is May 31; that does not make the matches May 31. [Tiebreaker Times' May 30 report](https://tiebreakertimes.com.ph/tbt/jaypee-stamps-class-over-bren-esports-leads-sunsparks-to-second-straight-mpl-finals) corroborates the latter two scores.
- Playoff day 3: [Tiebreaker Times lower final](https://tiebreakertimes.com.ph/tbt/onic-ph-stuns-bren-esports-advances-to-mpl-grand-finals/184931) reports ONIC 2–1 Bren; [grand final report](https://tiebreakertimes.com.ph/tbt/ex-onic-ph-player-greed_-lifts-sunsparks-to-mpl-back-to-back/184934) reports Sunsparks 3–1 ONIC.
- Date disagreement: [Esports Charts](https://escharts.com/tournaments/mobile-legends/mpl-ph-season-5/schedule) places the two opening matches on February 29 and the remaining three week-1 matches on March 1. The original CSV uses February 28 and 29. This is a scoped secondary disagreement, not a corrected primary timeline. All five records are in `data/evidence/s5_opening_date_disagreements.csv`.

Some scores are explicitly printed; others follow from a complete game narrative, such as splitting the first two games and winning the deciding third. `s5_contemporary_score_claims.csv` labels those derivations. No score was inferred from standings alone. The three unreviewed scores are Blacklist–STI, BSB–Omega and Execration–ONIC, all in opening week. Wiki/search summaries were leads, not promoted as contemporary confirmations.

## Why the join matters

A verification routine that selects a match by its expected score can conceal incorrect labels: it filters out disagreements before comparing them. `continue_research.py` instead joins by season, stage, team pair and source date window, requires exactly one fixture, then compares oriented scores. Reversing team perspective reverses both scores. Ambiguous matches, wrong windows and score conflicts remain visible. The S5 team aliases reconcile contemporary labels to original CSV names only; they do not establish permanent franchise continuity across seasons.

A weekly recap proves at most its attributed score claim and temporal scope. It does not certify the exact date, starting five, draft, kills, or patch. The output therefore has separate `score_agrees` and `exact_event_date_verified` fields, and no S5 rows are admitted to either frozen training dataset. Date errors can change rest features, daily information boundaries and which patch might have been in force even when the winner is right.

## Broadcast integration and psychology limits

The restored packet contains four official-video links and timestamped caption observations, with automatic-transcription limitations. `outputs/continuation/hero_candidates.csv` preserves each raw blank alongside candidate Khaleed and records no exact availability timestamp. All candidates remain excluded from training and pre-series use. Draft/team hero observations cannot repair a player assignment through list position.

The May 2 substitution and later interview are observable, attributable events. They do not measure confidence, tilt, motivation or brain state. Even if a substitution preceded a win, stronger causal analysis needs repeated observations, appropriate controls and information availability. A single anecdote cannot supply a psychological model weight.

## Reproduce and remaining work

From the repository root:

```sh
python3 v2/continue_research.py
python3 v2/continuation_tests.py
python3 v2/research_tests.py
```

Next priorities are the three remaining S5 scores and primary opening-week dates, followed by individually sourced S1–4 fixtures; decoded VOD frames for disputed player/draft details; primary fixture-scoped patch indicators and complete applicable patch notes. Prospective validation needs genuinely future fixtures and forecasts recorded before they occur. None can be manufactured from a historical replay.
