# Follow-up: completed gaps and remaining evidence requirements

Updated November 29, 2026. This is the current status; earlier notes describe the preceding snapshot.

## Recovered evidence

| Gap | Result | Evidence limit |
| --- | --- | --- |
| 341 unknown map winners | All 341 now have attributed winner labels in map_results.csv: 169 S17 and 172 S18 | Secondary evidence reconciled to official series scores; official scoreboard winner fields themselves remain blank |
| S18 sides, bans and duration | Retrieved for all 172 maps; 344 team-map draft comparisons | 311 match after formatting normalization; 33 require explicit spelling/abbreviation alias candidates; no substantive pick-set conflicts in this overlap |
| S6 archive disagreement | All 73 series represented in a separate resolved layer, producing 852 extended series across S6–18 | 67 agree with the official schedule; six use contemporary reports that agree with the original data and disagree with today's archive |
| Historical roster context | 51 registered S18 roster slots, alongside 3,410 actual scoreboard participant slots already recovered | Registered roster, actual participant, role and future starting lineup are distinct facts |
| Patch archive coverage | 340 indexed versions; 18 with detailed archived notes; 134 note sections and 1,029 extracted hero-change rows | Secondary extraction, unclassified competitive scope; indexing is not full text or developer verification |
| Model freshness | A separate series rating baseline is fitted on the 779 S7–18 fixtures through October 25 | This does not update the original map model or incorporate current confirmed roster/patch information |
| Prospective logging | Implemented actual-time, append-only forecast and separate outcome commands | No prospective result or future fixture is fabricated |

The 166 S17 winner sequences come from [MLBB Meta Advisor](https://www.mlbbadvisor.com/tournaments/mpl-ph-s17). Three missing March 22 ONIC–Falcons labels are corroborated by [Astra's match report](https://astra.juanclick.org/article/onic-falls-short-against-flcn-in-mpl-s17) and [EsportsResults' explicit map results](https://esportsresults.com/match/mlbb/1383236/onic-ph-vs-team-falcons-ph). The S18 archive is attributed to Liquipedia via MLBBDex; its original JSON and exact Git blob hashes are preserved. Every map sequence agrees with its official final series score. Score agreement alone cannot independently certify the sequence, so source grades remain visible.

Many archived S18 matches omit dates. Those fixtures are linked only when team codes, score and the complete series of both teams' pick sets uniquely match an official fixture, with explicit alias candidates recorded. Dates are taken from the official fixture after that linkage, not guessed from list order. All source values remain available.

## What the Season 6 discrepancies teach us

The official archive displays Blacklist–ONIC as 2:-2, ONIC–Bren as 0:0 and Execration–Aura as 1:1. Other rows disagree about a lost map or even the winner. [ONE Esports' contemporary Week 4 report](https://www.oneesports.gg/mobile-legends/mpl-ph-s6-week-5-blacklist-international-rise-through-the-ranks/) and [Week 5 report](https://www.oneesports.gg/mobile-legends/mpl-ph-week-5-bren-esports-and-aura-ph-lead-the-league/) resolve four cases. [Tiebreaker Times' October 2 report](https://tiebreakertimes.com.ph/tbt/nxp-deals-arch-rival-execration-heartbreak-mpl-ph/190900) supports NXP 2–1 Execration. Its [October 23 report](https://tiebreakertimes.com.ph/tbt/onic-ph-ends-auras-reign-in-mpl-ph) supports Aura 0–3 ONIC, opposite the present official archive row.

All six resolutions agree with the original CSV. That is evidence for retaining those original outcomes, not evidence that every original field is correct. The raw archive, original CSV and corrected interpretation remain separate. The main S7–18 experiment stays frozen; the 852-row extended dataset is used in a named sensitivity check.

## Completed validation

Forty independent synthetic label shuffles rebuild the outcome-dependent history and refit all five logistic feature groups across rolling Seasons 12–18. Mean shuffled accuracies are 49.68%–49.89%. An isolated, deliberately forbidden outcome feature reaches 100%; it is absent from real models. This illustrates why an impressive score can be produced by leakage. These controls are useful diagnostics, not proof that every possible leakage path is absent.

Week-block bootstrap intervals for S18 and season-block intervals for earlier development still do not establish a clear probability improvement from extra factors. There are only nine latest-season week blocks and six earlier season blocks, so uncertainty remains approximate. Sensitivity checks add corroborated S6 history, reset all history each season, and remove all roster observations. None is selected based on the latest-season score. See outputs/validation_controls/RESULTS.md and SENSITIVITY.md.

Ten research tests pass, covering source transfers, all 341 winner sequences, S6 corrections, patch evidence/time gates, future-information isolation, outcome-free scenario queries, perspective reversal, and the forecast ledger. The original seven map-pipeline tests passed in the preceding run. Synthetic ledger entries exist only in temporary tests; the real prospective CSVs remain empty apart from headers.

## Reading team patterns

outputs/series_research/TEAM_EVIDENCE_S18.md covers all eight teams, with series results, map results, side splits, sample sizes and historical matchup questions. It does not label tactical or psychological weaknesses from win/loss alone. Opponent strength, side selection, draft and actual decision evidence are needed to explain a pattern. A recorded last lineup is not automatically the next starting five.

## Later continuation

See [CONTINUATION_REPORT.md](CONTINUATION_REPORT.md) for the newer field-level status: contemporary reports corroborate 52/55 S5 scores; all five opening-week dates have a secondary schedule disagreement; both Tracyy blanks now have caption-corroborated Khaleed candidates; nine April 18 hero picks have caption support. Raw data and training gates remain unchanged. The following list records the preceding checkpoint.

## Still unresolved, with concrete requirements

- **Exact tournament patches:** 64 S17 fixtures now have secondary exact-version claims, but one fixture has contradictory patch claims. No exact assignment has developer/league evidence sufficient for the current gate. Official briefings or attributable VOD version indicators are required. Patch features remain disabled.
- **All historical patch text:** the 340-entry archive has detailed content for only 18 versions. Ten full developer articles were inspected earlier. Most indexed historical versions lack retrieved full text. Neither archive metadata dates nor a public update date proves tournament deployment. Several archive dates conflict with other sources and are preserved as unverified.
- **Two blank hero slots:** rechecked the official page; both Tracyy slots use the league logo placeholder with no hero label. The old draft lists Khaleed in both maps, but that remains a candidate until VOD or another attributable draft source confirms it.
- **One conflicting map's roster/draft:** TNC–Twisted Minds, April 18 game 1, remains excluded from roster features. Independent map/VOD evidence is needed to choose between conflicting observations.
- **Seasons 1–5:** comprehensive fixture/score verification remains unavailable in retrieved evidence. The S5 official schedule rendered empty and direct independent wiki access encountered human verification/403 restrictions. A versioned archive or individually attributable reports/VODs is needed; unverified historical rows are not promoted automatically.
- **Prospective performance:** software can record future forecasts now, but real performance requires confirmed future events to occur. Historical replays cannot supply that evidence.

No claim that all historical data and patches are complete is justified yet. The new evidence, audit code, control results and attribution are saved so each remaining claim can be checked.
