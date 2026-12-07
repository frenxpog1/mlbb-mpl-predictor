# Bracket completeness and forecast information boundaries

Updated November 29, 2026. This extends CONTINUATION_REPORT.md. It does not rerun model evaluation or admit new training rows.

See [S2_PLAYOFF_RECOVERY.md](S2_PLAYOFF_RECOVERY.md) for the later completed ten-series, 26-map outcome subset and stronger graded S4 round support.

## The consequential data finding

The [official Season 2 day-1 report](https://mpl.mobilelegends.com/2018/ph/news/the-mpl-ph-season-2-grand-finals-is-heating-up/) describes six playoff series. The [official day-2 report](https://mpl.mobilelegends.com/2018/ph/news/cignal-ultra-is-the-new-king-of-the-mpl-ph/) describes four more. All nine playoff series currently in the original CSV agree with nine of those score claims, but the tenth series, Cignal Ultra 3–1 Bren Esports in the grand final, has no representation. [Contemporary Dugout reporting](https://www.dugout.ph/2019/01/cignal-ultra-captures-mlbb-league-title.html) independently reports that final score and its three consecutive Cignal wins after losing game 1.

The CSV does contain Bren 2–0 Cignal on the same date. The official account identifies that as the upper-bracket final, preceding the lower-bracket and grand finals. Therefore changing its score to 1–3 would erase a real, separately reported series. The appropriate research operation is a separately sourced missing-fixture candidate with its own round identity. No UUID, lineup, start time, draft or map-by-map row was invented for the missing fixture, and nothing was inserted into raw CSVs.

For Season 4, a [contemporary October 8 report with an October 6 event dateline](https://pinoygamer.ph/articles/sunsparks-wins-mobile-legends-bang-bang-professional-league-philippines-season-4.7454/) gives Sunsparks 3–2 ONIC in the grand final. The original CSV instead has only a 2–1 playoff record for that pair/date. Unlike S2, this pass has not established that existing row's exact round from a complete authoritative bracket. The status is consequently absent final-score representation, with missing-versus-truncated/misrecorded fixture unresolved. It must not be silently converted into either a new fixture or a score correction.

| Review | Result | Admission |
|---|---|---|
| S2 primary report claims | Ten distinct series rounds; nine original score agreements; one missing grand final | Separate evidence only |
| S4 grand-final claim | 3–2 score absent from the original pair/date records | Needs round reconciliation |
| S5 previous score review | Remains 52/55; remaining three opening-week scores not corroborated anew | Frozen training inputs unchanged |
| Opening-week S5 dates | Previous five disagreements remain | No primary match-date certification added |
| Exact 2026 tournament patches | Still zero confirmed assignments | Patch features remain disabled |

`data/evidence/early_playoff_round_claims.csv` stores eleven claims, their rounds, grades and URLs. `outputs/continuation/early_playoff_round_review.csv` retains every candidate original ID alongside score comparison. `bracket_completeness.json` records coverage. Agreement of a score does not certify the original row's absent round label. A complete bracket audit needs both the fixture count and round identity, not just a table of familiar opponents.

## A missing class of patch/context data

The [MOONTON September 4, 2025 announcement](https://en.moonton.com/news/237.html) describes four battlefield variants: Dangerous Grass changes cover; Broken Walls changes paths and objective access; Flying Cloud provides a base-area movement mechanism; Expanding Rivers changes mobility. Its public update announcement is not proof of a particular tournament build.

The [MPL Malaysia September 17, 2025 announcement](https://my.mpl.mobilelegends.com/news/en-mpl-malaysia-s16-week-1-recap-teammas-mlbb-sea-games-2025-athletes-glitter-after-declaring-gold-medal-ambitions) says its week 2 would introduce four variants alongside Indonesia and the Philippines, and describes random selection during hero selection, with teams and viewers learning together. This supports collecting variant and reveal timing. It does not assign a variant or exact patch to a PH fixture, prove uniform selection odds, or establish that the same rules persisted into 2026.

These two primary source observations are recorded in `data/evidence/battlefield_context_sources.json`. They are general announcements, not eligible fixture observations. Unknown exact patch versions and known-at timestamps remain empty. No full article text or inferred numerical team-strength weight is stored.

## Probability and game-theory learning note

A forecast before draft and one after a battlefield reveal condition on different information. Evaluating them as if they had the same inputs overstates what the earlier forecast knew. An actual map variant cannot be used in a historical pre-reveal prediction simply because the match record contains it later.

For a before-reveal scenario, the law of total probability gives:

P(win | I) = sum over m of P(win | I, map=m) P(map=m | I).

Here I is information actually available at the cutoff. Random selection alone does not establish equal probabilities. `map_scenario_summary` requires explicit supplied weights that sum to one; without weights it reports only minimum/maximum conditional scenario values. These bounds assume the supplied states cover the relevant possibilities. The helper is mathematical scaffolding, not a fitted model, official map distribution, uncertainty interval or current team forecast.

For illustration only, conditional values 0.20 and 0.80 with assumed weights 0.75 and 0.25 give 0.35. With unknown weights, the supplied-state bounds are 0.20–0.80 and the code returns no weighted estimate. None of these illustrative numbers are measured MLBB performance.

In a draft game tree, the map draw is a chance event and hero selections are strategic decisions. Their ordering and available information matter. Solving a game-theory example does not supply empirical payoffs, draft equilibria or player psychology. Those require properly scoped observations and validation.

## Code and validation

`forecast_context.py` implements a narrow context admission check: a fixture/game must match, the forecast stage must be after reveal, the source must be a reviewed primary fixture observation, and a timezone-aware known-at time must be no later than the forecast cutoff. A general developer or league announcement fails this fixture gate even though it is a primary source. The helper checks metadata consistency; it cannot automatically prove the source claim true.

`bracket_completeness.py` gathers all date/team-pair candidate rows before comparing scores. It does not overwrite any row and does not deduplicate away a real same-day rematch. Seven new tests pass, covering S2 rematches/missing final, the unresolved S4 record, fixture/round isolation, future or missing information times, before-reveal exclusion, unknown map weights and invalid mixtures. The eighteen previously passing integration/research tests were not rerun because no existing pipeline or inference path changed. No new accuracy claim is made.

Run from repository root:

```sh
python3 v2/bracket_completeness.py
python3 v2/evidence_extension_tests.py
```

## Research queue after this pass

- S5 Blacklist–STI, BSB–Omega and Execration–ONIC: web searches again yielded mostly wiki summaries and later-season matches. They were not promoted to contemporary confirmation. Reupload leads include [Omega–BSB game 3](https://www.youtube.com/watch?v=PxDKxAh2hx0) and [Execration–ONIC game 1](https://www.youtube.com/watch?v=oaYjGL2mK0Q); titles/descriptions alone do not certify their winners or series scores.
- S5 dates: retain publication/event distinction and obtain the actual opening broadcast schedule or frames. The previously found secondary dates remain candidates.
- S1–4: the S2 playoff subset now has primary coverage of all ten rounds, but the other early fixtures remain incompletely verified. S4 requires a full bracket before repair.
- Exact patches: current searches returned ranges and secondary fixture claims, including the already-known contradictory May 27 S17 versions. No new primary exact-version assignment was found. The old 2018 meta-shift article returned 404 and was not treated as read evidence; the S1 finals article redirected to an inaccessible endpoint.
- Battlefield data: collect actual fixture/game variant, observation time and reveal stage from attributable match records. Evaluate any feature in a separate chronological ablation only after coverage and availability are established.

The dataset has real completeness defects. These findings support retaining the cautious v2 rebuild and its evidence gates; they do not establish that a more complex model will repair missing fixtures or that current predictions are profitable or prospectively validated.
