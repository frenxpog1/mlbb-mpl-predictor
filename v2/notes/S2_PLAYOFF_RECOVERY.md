# Season 2 playoff recovery: usable source-backed outcome tables

Updated November 29, 2026.

## What is now recovered

A separate curated subset now contains all ten playoff series and 26 ordered map winners described by the two official league reports. Nine series link to existing CSV rows; Cignal Ultra's 3–1 grand-final victory over Bren has no original series row. The original games.csv has zero Season 2 map rows, so all 26 winners are newly supplemented facts, not confirmations of existing map labels.

Read the new tables:

- `data/curated/s2_primary_playoff_series.csv`: ten series with distinct source-round identifiers, reported names/scores, event dates, source links and original IDs where present.
- `data/curated/s2_primary_playoff_map_results.csv`: 26 ordered winners with source lineage. No blue/red sides, durations, drafts or players are invented.
- `data/evidence/s2_primary_map_sequences.csv`: the manually interpreted official game sequences from which the tables are regenerated.
- `outputs/continuation/s2_primary_recovery.json`: exact coverage, original-input hashes and limits.

These are primary league narrative observations, not video-frame certification. The final's sequence is Bren, Cignal, Cignal, Cignal. The earlier same-day upper final remains a distinct Bren 2–0 Cignal series. Source-round keys are locally derived identifiers, explicitly labelled; they are not invented official match IDs.

## Sources

[Official day 1, January 12, 2019](https://mpl.mobilelegends.com/2018/ph/news/the-mpl-ph-season-2-grand-finals-is-heating-up/) describes six series and their individual games. [Official day 2, January 13](https://mpl.mobilelegends.com/2018/ph/news/cignal-ultra-is-the-new-king-of-the-mpl-ph/) describes four further series. Outcome sequences are manually read from those narratives and checked against final scores and series stopping rules. No full article text is distributed.

## What this fixes and what it does not

The missing grand final is now represented in the new source-backed subset. The original CSV and frozen experiments remain preserved. The new tables are usable as an outcome-only research subset, but are not automatically concatenated into the existing benchmark or trained model. This avoids silently changing the evaluated population and team identity policy.

Season 2 regular-season matches remain outside this verified subset. Playoff-only data selects stronger teams and cannot represent a whole season without qualification. Exact starting times, end times and historical information-availability timestamps are unknown. Dates are event days; within-day series ordering must not be guessed from UUIDs. For a future historical study, use an explicitly documented daily information boundary unless actual chronology is independently recovered.

The team keys are season-scoped. Bren Esports and the separately competing Aether Main are different teams in these reports; a historical rebrand story must not merge them in this tournament. Cross-season roster continuity remains a separate research problem.

## Season 4: stronger evidence, still a graded repair candidate

[GGWP's 2023 retrospective](https://www.ggwp.id/esports/moba/daftar-juara-mpl-ph-00-ck54p-4kbtq5) and [VCGamers' 2024 retrospective](https://www.vcgamers.com/news/en/list-of-12-mpl-ph-champions-from-time-to-time/) explicitly describe Sunsparks defeating ONIC 2–1 in an upper final and 3–2 in the grand final. They support the interpretation of two distinct rounds, but their provenance independence is not established and they are not contemporary official brackets. The existing 2–1 record therefore remains unchanged; the 3–2 contemporary final claim remains separately recorded.

A promising [ONE Esports search result](https://www.oneesports.ph/mobile-legends/listahan-ng-mga-mpl-ph-champions/) did not prove the upper final: its 2–1 mention was an intermediate grand-final score before the comeback. The full paragraph, rather than its snippet, resolves that ambiguity. `data/evidence/s4_round_support.json` preserves both accepted retrospective support and this rejected interpretation. Multiple sites repeating a claim do not automatically establish independent confirmation.

## Reproduction and testing

From the repository root:

```sh
python3 v2/recover_s2_playoffs.py
python3 v2/s2_recovery_tests.py
```

Eight new tests pass. They cover source/sequence lineage, all 26 outcomes, distinct same-day rematches, no games after a series has been clinched, conflicts with supplied original observations, unknown fields, deterministic output and no mutation of original inputs. The recovery manifest confirms original and frozen datasets are unchanged. No model was trained, no accuracy was measured, and no prospective prediction was logged in this pass.

The earlier S5 score coverage remains 52/55; its three unresolved opening-week scores, five date disagreements, exact tournament patch assignments, most early-season fixtures and visual draft certification remain open. This recovery completes the sourced S2 playoff subset, not all early-season data.
