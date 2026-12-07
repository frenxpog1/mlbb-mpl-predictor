# Is the dataset legitimate?

**Verdict: the frozen series outcomes are credible enough for a limited historical baseline. The entire project dataset is not fully verified, complete or suitable for every claimed feature.** There is no basis from this audit to call all the data fabricated, and no basis to certify every field as true. A good model score or a passing software test cannot settle factual source quality.

Audited December 4, 2026. No model was fitted, no training population changed and no raw/canonical evidence row was corrected in this pass.

## What was checked against external records

Re-read the league's displayed match results for S7 and S9–18, extracted 715 fixture observations and compared them with the 779-row frozen table. **715/715 agree** on the participating source team codes, displayed month/day and oriented final score. Matching used season, month/day and unordered team pair before inspecting the score, so a wrong score would be reported rather than excluded from the comparison.

The 715 checks cover about 91.8% of the frozen sample. All 64 S8 fixtures remain **not freshly rechecked**: the accessible S8 archive homepage returned banners rather than a match table, and its schedule URL was inaccessible. A previously saved fingerprint is retained but is not an independent rereading of those rows. Missing access is not a finding that S8 is false.

Sources are the official league homepage for [S18](https://ph-mpl.com/) and archive homepages for [S7](https://ph-mpl.com/s7), [S9](https://ph-mpl.com/s9), [S10](https://ph-mpl.com/s10), [S11](https://ph-mpl.com/s11), [S12](https://ph-mpl.com/s12), [S13](https://ph-mpl.com/s13), [S14](https://ph-mpl.com/s14), [S15](https://ph-mpl.com/s15), [S16](https://ph-mpl.com/s16) and [S17](https://ph-mpl.com/s17). The saved factual extraction includes source URLs, retrieval date, line locations and retrieval references. It excludes unrelated page prose. Some tool views are cached; retrieval now does not prove historic availability.

**Scope of agreement:** source-displayed team codes, month/day and score. These archive result headers do not independently certify each original calendar year, actual first-map/end timestamp, original team display name, franchise continuity, player identity, full draft or patch build. Archive standings and logos can reflect later labels. The [official developer announcement](https://en.moonton.com/news/367.html) separately anchors S18 to August–October 2026; this was not a systematic year audit of all earlier seasons. Official pages can also contain mistakes, so agreement is source corroboration rather than a proof that an event happened exactly as recorded.

Separately reopened the [Blacklist–STI contemporary report](https://www.dugout.ph/2020/03/blacklist-intl-sweeps-sti-to-open-mpl.html): it supports Blacklist's 2–0 series result. That supports the new S5 claim, not an automatic repair of its disputed calendar date. S5's 54 reviewed scores include different evidence grades, including a secondary results database; they are not all newly primary-certified results.

## Which data can be trusted for which use?

| Layer or field | Finding | Verdict |
|---|---|---|
| Frozen pre-series file | 779 fixtures; no duplicate fixture keys/IDs; 715 freshly agree with league results, 64 not freshly rechecked | Supported for bounded retrospective outcome research |
| Exploratory merged file | 906 series including 73 S6 rows and 54 S5 claims; date/identity guesses explicitly flagged | Separate sensitivity population; not upgraded to fully verified data |
| Original raw series/maps | 1,059 series and 2,340 maps; linked map winners agree with their teams and complete parent scores | Internally consistent labels do not establish completeness |
| Missing original maps | 339 absent rows across 151 series against original declared scores | Incomplete; count excludes fixtures missing entirely |
| Original drafts | 11 malformed/non-unique five-hero team sets; separate source comparisons also expose conflicts | Review/exclude affected draft features until adjudicated |
| Original player rosters | All 2,340 maps have at least one empty roster | Cannot substantiate actual-player strength/synergy from raw rosters |
| Separate participant layer | 3,410 linked slots, two blank heroes; one source map has two conflicting team-draft comparisons | Exploratory historical evidence; not certified upcoming lineups |
| Original timestamps | All 1,059 raw series timestamps are midnight; 651 frozen rows lack a scheduled start | Date-only chronology; unsuitable as exact event/availability times |
| Score-derived early maps | 233 forced outcomes and 106 unknown orders among 339 rows; not admitted | Derived information, not independent observed matches |
| Exact tournament patches | Zero confirmed fixture assignments; Project NEXT rows remain guessed-version candidates | Patch-performance features unsupported |
| Human psychology | No direct measurements in these audited layers | No justified mental-state inference |

The source-versus-raw draft comparison contains 254 exact hero-set agreements, ten alias candidates, two missing-hero comparisons and two substantive conflicts, across 268 comparisons. These are **comparisons**, not 268 independent source certifications. Another opening-report comparison names Granger where the raw Geek Fam draft contains Claude. Neither version was silently accepted as the correction.

Raw data include 18 tied/unfinished series records. Sixteen S1 draws may be valid under their original format; two S17 0–0 rows are not completed binary targets. None enters the frozen binary-outcome sample. This is why rejecting all ties as fake would also be wrong.

## Remaining weaknesses in the audit trail

For older frozen seasons, the recovery process reconciled raw date/team/score tuples against stored FNV fingerprints. A fingerprint is a transfer/reconciliation checksum. It is not a complete archived source document, a cryptographic authenticity guarantee or independent row-level proof. This pass now supplies inspectable primary agreement for 715 rows; S8 still needs a separate source capture or attributable fixture-by-fixture corroboration.

Three new files are outside the existing admission report's registered layers: the S1–S3 derived maps, the S2 regular-season observations and the patch candidates. That is a report-coverage gap, **not evidence they entered the selected model**. Before any future merge, register them, preserve grades, and reconcile repeated evidence for the same map. A report-only gate does not prevent another script from opening a held file.

The S4 grand-final/legacy-round problem, BSB–Omega's remaining S5 score claim, opening-date disagreements, participant placeholders and fixture-specific patch gaps remain unresolved. Their existence makes a blanket label such as “complete verified dataset” misleading.

## Decision and next action

Keep the frozen series baseline as a clearly scoped historical research dataset; retain an explicit S8 not-rechecked status. Do not pool all CSVs and call the result verified. Resolve or quarantine the 11 raw draft anomalies before using those drafts, collect attributable player/roster and timing evidence before claiming those factors, and keep guessed patches and inferred map orders separate. An entirely new model architecture would not repair these evidence problems.

Files: [row-level primary comparisons](../outputs/dataset_audit_2026-12-04/fresh_primary_comparisons.csv), [draft anomalies](../outputs/dataset_audit_2026-12-04/raw_draft_anomalies.csv), [map shortfalls](../outputs/dataset_audit_2026-12-04/raw_map_shortfalls.csv), [structural checks](../outputs/dataset_audit_2026-12-04/structural_checks.csv), [curated-file inventory](../outputs/dataset_audit_2026-12-04/curated_file_inventory.csv) and [full audit with input hashes](../outputs/dataset_audit_2026-12-04/audit.json).

Reproduce with `python3 v2/dataset_legitimacy_audit.py` and `python3 v2/dataset_audit_tests.py`. Six comparison tests pass, including deliberately wrong scores and ambiguous fixtures. Those tests check audit behavior; they do not themselves verify the real-world facts. Existing inputs remain byte-for-byte unchanged.
