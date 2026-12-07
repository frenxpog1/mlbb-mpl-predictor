# Literature dive 17: esports match prediction (round 334, 2026-12-07)

## What the literature reports
- **Draft-only models (Dota 2 / LoL).** Logistic regression, factorisation machines and hero-embedding networks trained on public or ranked matches reach about 55-60% from the draft alone. Pro-match draft-only accuracy is lower, because pro drafts are balanced on purpose. Gains come from hero-vs-hero interactions more than from hero strength alone (e.g. DraftRec, arXiv 2204.12750; BPCoach, arXiv 2311.05912, on pro drafting).
- **Player-champion experience** (arXiv 2108.02799, LoL ranked): player mastery and recent champion win rate raise ranked-game prediction to about 75%. That signal comes from huge solo-queue samples where skill varies widely between players. In pro play, skill differences sit mostly at team level.
- **Pre-match pro models** (paired-comparison/Elo, Bradley-Terry, odds-based studies; e.g. arXiv 1711.06498 and a 2026 preprint on pre-game paired-comparison modelling of pro LoL maps, arXiv 2609.08060, title only, not read in full). Reported pre-match accuracies cluster around 60-70%, and bookmaker odds are the hardest benchmark to beat. Rating models alone come close to the odds.
- **In-game win probability** (Dota/LoL gold- and objective-based models, and the momentum-forecasting paper arXiv 2001.11274). These are very accurate late in the game but add little before about 10 minutes. The draft gives a small, stable shift on top.

## Mapping to our results
| Literature | Ours |
|---|---|
| Draft interactions (counters) beat hero strength alone | R11-14: hero form + team-wide counters adopted for live map (61.7 -> 62.8%); hero form = patch meta |
| Synergy embeddings help in ranked | synergy null (R13), pick order null (R134/295) |
| Player-champion mastery helps (ranked) | player-hero records null (R16): pro players are all experienced on meta heroes |
| Pre-match ratings near the odds ceiling | pre-match 65.5%; empirical ceiling ~71-74% given perfect season strength |
| In-game state dominates late | live series 71.7%; score + pre-series p is almost everything (R10) |

We are where the literature says a results+draft model ends up. The two published sources of extra signal we lack are (a) **betting odds**, which are not free and are excluded by Frenx's rules, and (b) **in-game telemetry** (gold/objectives by minute), which is not available for MLBB pro matches. id-mpl end-of-game gold added nothing (R8).

## One testable idea (new information)
**Ranked-meta hero strength as a draft prior.** Ranked hero win/pick rates from the mlbb.io daily snapshots (collected since 2026-12-06) are information that is *not* derived from pro results. The literature's ranked-data models suggest it carries hero-strength signal, and pro hero form (R14) is meta-driven. Test once 30+ daily snapshots exist (about 2027-01-05, covering M8): add a ranked hero-WR feature to the live-map model on M8/S19 maps. Run the R332 screen first (ambiguity >= 2x and signal >= 0.05 vs current draft features). Added to the watch list. It cannot be backtested now, because there is no ranked history before Dec 6.

Status: notes only. Nothing tested.
