# Evidence recovery follow-up — December 4, 2026

Question: can original sources close the quality-control repair tasks without guessing missing values?

## S8 regular-season review

Parsed all 56 regular-season result rows from the saved ONE Esports table using explicit S8-only display aliases. Compared exact calendar date, both team codes and the score assigned to each team against the frozen 64-fixture S8 baseline. Reversed display order does not reverse the winner. No training or feature experiment was run.

54 rows agree. Two table rows disagree:

| Event | Stored score | Results table | Follow-up |
|---|---|---|---|
| August 27: ONIC–ECHO | 2–0 | 2–1 | Tiebreaker Times match narrative explicitly reports ONIC's 2–0 sweep |
| September 11: ONIC–RSG | 1–2 | 2–1 | Tiebreaker Times and a league-hosted syndicated report support RSG's 2–1 win |

Keep stored scores unchanged. Preserve the contradictory table claims so another review can reproduce the decision. The league-hosted report credits a journalist and links Spin.ph; hosting alone does not make it an independent official results feed. Its publication date is September 14, not the event date. The Tiebreaker Times report supplies September 11.

The remaining ten records without agreement with this table consist of the two disputed rows plus eight playoff fixtures outside this table's scope. This does not mean ten stored scores are wrong. All 64 fresh league-results recheck tasks stay open. A companion repair-queue progress file records secondary corroboration without marking these primary-source tasks resolved.

Sources:
- https://www.oneesports.gg/mobile-legends/mpl-ph-season-8-schedule-results/
- https://tiebreakertimes.com.ph/tbt/onic-ph-dominates-echo-to-open-mpl-ph-8
- https://tiebreakertimes.com.ph/tbt/iy4knu-rsg-deal-onic-ph-first-loss-in-mpl-ph
- https://ph-mpl.com/news/rsg-ph-denies-onic-phs-split-push-strategy-and-ends-their-unbeaten-run

## Missing S17 heroes

Fetched the original RORA–TWIS page successfully with verified HTTPS. Its two Tracyy rows still have empty hero text and the generic league-logo image rather than an identifiable hero asset. The earlier participant observations label these maps 2 and 3. This recheck confirms two blank player cells; it does not independently infer map numbers from their order in the page. Neither hero can be safely recovered from those cells. Keep both whole maps excluded under the complete-map policy.

Source: https://ph-mpl.com/s17/data/match/rora-twis-20260502

## Implementation and validation

`recovery_review.py` reproduces the comparisons offline from saved source captures, validates season-specific team labels/results, preserves ambiguity and disagreements, and writes a progress view under `outputs/recovery_2026-12-04/`. Unknown labels fail instead of silently becoming guessed franchise identities. `s8_conflict_followup.json` records manually reviewed narrative claims and their source limitations.

Four new behavioral tests cover source-table completeness, reversed team order, score conflicts, duplicate parent ambiguity, unknown labels and preservation of the observed discrepancies. SHA-256 checks confirm original matches/maps and curated series/participants remain unchanged. No model fitting, new independent matches, accuracy improvement or completed primary-results certification is claimed.

Learning point: even a reputable results table can contain errors. Agreement is evidence, not a guarantee; preserve source claims separately and adjudicate conflicts with event-specific reporting. Missing source fields must remain missing until attributable evidence supplies them.


## December 4, 2026 — S8 resolution update

Update: the subsequent S8_RESULT_RESOLUTION_2026-12-04.md supersedes the earlier ten-uncovered/64-open queue status. All eight playoffs and two table conflicts now have retained narrative-source claims; all 64 historical score/date tasks close via the queue's explicit contemporary-result alternative. Fresh official full-table extraction remains incomplete.
