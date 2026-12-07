# S8 unresolved-result review completed

December 4, 2026. This resolves the eight previously uncovered playoff results and the historical score/date corroboration task for all 64 S8 fixtures. It does not recover missing player/draft/patch information or certify a fresh official results-table extraction.

## Results

| Date (2021) | Match | Supported score |
|---|---|---|
| 10-21 | Nexplay EVOS–RSG PH | 3–0 |
| 10-21 | Omega–ECHO | 3–1 |
| 10-22 | ONIC PH–Nexplay EVOS | 3–0 |
| 10-22 | Omega–Blacklist | 3–1 |
| 10-23 | Blacklist–Nexplay EVOS | 3–0 |
| 10-23 | ONIC PH–Omega | 3–0 |
| 10-24 | Blacklist–Omega | 3–1 |
| 10-24 | Blacklist–ONIC PH | 4–1 |

All eight playoff reports agree with the frozen baseline. Together with 54 agreeing regular-season table entries and two regular-season match reports supporting the baseline over conflicting table claims, there is attributable contemporary support for 64/64 historical series scores and dates. This is source coverage, not 64 independent publishers or guaranteed truth.

The original queue explicitly allows an “attributable contemporary result” as an alternative to an archived league fixture. The canonical repair queue now closes 64 fixture-score/date reviews under that alternative and records its source URLs and exact resolution scope. It retains `primary_results_table_rechecked=False`. The full official S8 results-table extraction remains unavailable; the score/date tasks no longer depend on obtaining that particular source.

## What changed in code and evidence

- Retained ten manually reviewed narrative claims (eight playoff fixtures and two regular-season conflicts), with source snapshots, dated attribution and exact text anchors. The offline reader checks the article heading, report date, anchor, valid teams, series format and source hash. Anchor checks protect extraction reproducibility; they are not an automatic proof of every manually interpreted claim.
- Registered all 66 S8 source claims (56 table + ten reports) in the admission report: 64 corroborations and two conflicting table claims quarantined. They produce a 64-fixture coverage ledger; they do not become new training matches.
- Regenerating field-quality views now retains the 64 scoped resolutions. Draft, missing-map and participant tasks are unaffected.
- Admission report now covers 17 layers / 6,621 mixed evidence rows, with nine quarantined claims in total and zero newly admitted training rows. These counts are not independent fixtures.

## What remains open

356 tasks remain in the priority queue: 339 missing-original-map tasks, 14 draft reviews and three participant-map reviews. The queue is not an exhaustive inventory of every missing historical roster, exact start time or patch assignment.

The two S17 Tracyy hero cells remain blank in their original source; the associated maps remain excluded. Renewed targeted searches for S5 BSB–Omega did not provide an inspectable outcome source; that score and its opening-week date concern stay unresolved. Search-result snippets or inferred standings were not promoted into verified outcomes. Exact patch assignments and broader roster/time gaps also remain open.

## Validation

48 relevant checks passed: eight recovery tests, ten field-quality tests, 17 admission tests, seven merged-model behavioral checks and six prior source-comparison tests. Tests cover reversed team order, conflicting scores, duplicate parent ambiguity, missing source anchors, coverage completeness, prohibition on promoting reports to primary evidence, and restricting queue closure to the historical-result scope.

Protected SHA-256 checks confirm raw matches/maps and curated series/participants are unchanged. No model fitting or new accuracy experiment was performed.

## Sources

- https://tiebreakertimes.com.ph/tbt/nexplay-breaks-curse-sweeps-rsg-to-advance-to-mpl-ph-second-round
- https://tiebreakertimes.com.ph/tbt/omega-boots-out-echo-sets-up-showdown-with-blacklist-in-mpl-ph-round-two
- https://tiebreakertimes.com.ph/tbt/onic-outclasses-nxpe-advances-to-mpl-ph-8-winners-final/222681
- https://www.dugout.ph/2021/10/omega-esports-takes-revenge-vs-rivals.html
- https://tiebreakertimes.com.ph/tbt/blacklist-advances-to-mpl-ph-lower-final-tapes-ohebs-hand-for-good-measure/222826
- https://tiebreakertimes.com.ph/tbt/onic-punches-mpl-ph-grand-final-ticket-gains-m3-slot
- https://tiebreakertimes.com.ph/tbt/blacklist-gets-chance-to-protect-mpl-ph-crown-boots-out-omega
- https://tiebreakertimes.com.ph/tbt/blacklist-international-protects-the-mpl-ph-crown/223087

Regular-season conflict sources and original table: see [the preceding recovery notes](EVIDENCE_RECOVERY_2026-12-04.md).

Learning point: “resolved” needs a field and a source standard. A date/score can be corroborated while its draft and actual roster remain unknown. Keeping those decisions separate prevents one supported field from laundering unsupported features.
