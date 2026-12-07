# Is the data correct?

**Latest follow-up:** [FOLLOWUP_REPORT.md](FOLLOWUP_REPORT.md) records all 341 recovered secondary winner labels, 73 resolved S6 series, expanded patch extraction, stronger validation and the new forecast ledger. The original official observation layer and earlier experiment remain preserved.

**Update November 29, 2026:** This document describes the original map-model snapshot. See [DATA_RECOVERY_REPORT.md](DATA_RECOVERY_REPORT.md) for the additional source-reconciled series and scoreboards through October 25. The original model bundle was not refreshed.

Checked November 29, 2026. Answer: some important totals are verified, many fine-grained fields are still unverified. “Internally consistent” is weaker than “correct.”

## Evidence levels

| Level | What was checked | Result |
| --- | --- | --- |
| File integrity | Retrieved v1 files versus Git blob hashes | All 41 source files matched during acquisition |
| Structure | Fixture IDs, map numbers, team identities, winners, seasons, dates, score totals | 906 series / 2,340 maps pass; 153 summaries lack maps |
| Coverage | Complete seasonal history | No Season 2 maps; early seasons sparse; playable data ends May 17, 2026 |
| Aggregate truth | All eight teams' Season 17 regular-season series and map totals | 8/8 match the season-specific official data page |
| Individual observations | Every map draft, duration, side, patch and starting lineup | Not certified; lineups are empty throughout |
| Current relevance | Results after the snapshot cutoff | Missing from v2's input snapshot |

## Season-specific source comparison

The verified reference is [Season 17 data](https://ph-mpl.com/s17/data). Eight compact reference rows are saved in official_s17_reference.csv, with check date and source URL. analyze.py compares those rows with the local match/map totals. This comparison does not independently authenticate every underlying map. Aggregate agreement could coexist with offsetting errors.

The [Season 17 schedule](https://ph-mpl.com/s17/schedule) also confirms that the two May 27 playoff fixtures have completed scores, while the local summary still records 0–0 and has no maps. Treat these as unfinished local records; do not infer their missing map details from the final score.

Source hygiene matters: the [Season 17 home page](https://ph-mpl.com/s17) showed a standings widget inconsistent with its dedicated data page during this check. The [current data page](https://ph-mpl.com/data) is now Season 18. A URL or filename containing “official” is not enough to establish season or observation date. The old local official-stat CSV is an earlier snapshot and differs from the final Season 17 reference. That may reflect its earlier capture time, rather than fabricated results.

## What v2 does with uncertainty

- Uses the consistent map records and quarantines summaries without maps.
- Computes team-level history only; it never credits assumed players with wins.
- Leaves historical team names distinct. This sacrifices continuity at rebrands but prevents unverified identity merges.
- Uses prior-day history for cross-series information; exact within-day times cannot be recovered by sorting IDs.
- Uses only results and explicit series state for model features. Drafts are descriptive in the scouting report; patches and psychological scores are excluded from training until validated.

## Collection contract for the next snapshot

| Field | Evidence to retain | Why |
| --- | --- | --- |
| fixture_id | Stable source fixture URL/ID | Repeat meetings must stay distinct |
| scheduled_start, actual_start, actual_end | Timestamp and time zone from source/VOD | Correct ordering and rest windows |
| map_number, blue_team, red_team, winner | Map detail page or VOD timestamp | Correct labels and perspectives |
| starting_players | Five observed players with source | Distinguish starters from season roster |
| picks, bans, draft_order | Screenshot/VOD and observer ID | Draft model and legal action order |
| patch_version | Tournament/map source | Avoid mixed or ranged patch labels |
| objectives and gold timeline | Replay or timestamped annotation | Study macro decisions and actual comebacks |
| observed_at, source_url, source_season | Dated source snapshot | Reproduce the information available then |
| correction_log | Old value, new value, reason, evidence | Auditable repair |

Keep an explicit missing value if evidence is absent. If two sources disagree, retain both observations and flag the conflict. For psychology, the collection design needs prospective questionnaires/interviews or carefully defined public behavioral annotations; results alone do not measure anxiety or attention.

## Remaining work

The rebuild runs on the existing snapshot and includes an external aggregate cross-check. It has not reconstructed all missing historical maps or refreshed the dataset through November. That requires additional source observations. No invented rows or automatic “corrections” were applied to make scores look better.
