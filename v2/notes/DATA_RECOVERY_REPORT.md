# Data recovery and verification report

**Latest follow-up:** [FOLLOWUP_REPORT.md](FOLLOWUP_REPORT.md) records all 341 recovered secondary winner labels, 73 resolved S6 series, expanded patch extraction, stronger validation and the new forecast ledger. The original official observation layer and earlier experiment remain preserved.

Checked November 29, 2026. This extends the original snapshot; it does not silently replace it.

## What was recovered

| Layer | Coverage | What verification means |
| --- | --- | --- |
| Completed series | 779, Seasons 7–18 | Date, normalized team keys and final scores reconcile with the official season schedule observations |
| Latest fixtures | 64 in Season 17; 64 in Season 18 | All completed fixtures shown in those schedules, including playoffs |
| Scoreboards | 341 maps: 169 in S17, 172 in S18 | Player/hero entries observed on official fixture pages; not independent certification |
| Player/hero slots | 3,410; 74 distinct literal player names | Five participant slots per team/map; names are not a validated identity registry |
| Latest recovered fixture date | October 25, 2026 | Dataset cutoff, not proof that no later event exists |
| Map winners | 0 recovered from these scoreboards | All 341 winner fields remain blank; kills, gold and final series results do not establish the individual map winner |

S17 adds 35 playoff scoreboards absent from the original map snapshot. S18 is entirely new to that snapshot. The original map model bundle still ends on May 17, 2026; the new pre-series research is a separate experiment.

## Problems retained visibly

Of 268 overlapping S17 team-map hero-set comparisons, 254 match exactly. Ten differ by the literal names `Wu/Zetian` and `Zetian`; these are alias candidates, not automatically merged facts. Two source slots have blank hero names. Two team-map comparisons in `tnc-twis-20260418`, game 1, substantively disagree with the old records. Both versions remain available. That map's participants are excluded from the exploratory historical roster features.

Season 6 does not reconcile: the official page yielded 73 schedule rows but only 70 completed fixtures. Its results are excluded from the strict series dataset. Seasons 1–5 remain uncertified in this pass; Season 5's schedule rendered empty. An independent archive required human verification and was not retrieved. This is not a complete verified history of MPL.

Scheduled times are not actual game start/end times. Where available, the schedule timezone is explicitly Asia/Manila. Daily feature freezing avoids claiming an order the timestamps cannot support. Scoreboard table order does not establish blue/red side; summary positions are stored without that assumption.

Historical source pages can display newer team branding. Season-specific label reconciliation enables result comparisons, but does not establish franchise, organization or player continuity. Different literal team codes remain separate in the series experiment. Reconciliation against one official source can detect disagreement with the snapshot; it cannot prove the source itself is error-free.

## Files and reproduction

Run from the repository root:

```sh
python3 v2/recover_data.py
python3 v2/patch_features.py
python3 v2/series_research.py
python3 v2/research_tests.py
```

- `data/evidence/`: compact source observations, dictionaries, schedules and reconciliation fingerprints.
- `data/curated/verified_series.csv`: strict series-result layer with source URLs and verification scope.
- `data/curated/map_observations.csv`: source-observed maps with unknown winners left blank.
- `data/curated/player_hero_observations.csv`: observed participants, not pre-announced future lineups.
- `data/curated/draft_reconciliation.csv`: every comparison and discrepancy classification.
- `data/curated/coverage.json`: counts, limitations and SHA-256 evidence-file hashes.

FNV fingerprints check transfer/reconciliation consistency; they are not cryptographic proof of source truth. SHA-256 hashes make local evidence changes detectable. Original CSV files are preserved.

## Remaining collection priorities

1. Obtain explicit map win/loss evidence from official result labels or attributable VODs; reconcile with the series score.
2. Confirm tournament patch versions and eligibility restrictions for each fixture, with effective times and sources.
3. Recover historical starting rosters and substitute/role changes. Keep announcement time separate from actual participation.
4. Resolve source conflicts with independent official evidence, preserving both observations and the correction rationale.
5. Extend older-season coverage and record retrieval failures. Unknown values must remain unknown.
6. Add timed objectives, gold trajectories, bans and side selection only when their definitions and availability are consistent.

Read PATCH_RESEARCH.md for patch gaps and RESEARCH_PROTOCOL.md for which information can legally enter each prediction.
