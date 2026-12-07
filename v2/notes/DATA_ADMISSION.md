# Which evidence may enter the model?

Updated November 30, 2026. Implemented: a report-only admission audit. It does not merge supplements or replace training loaders. Other scripts do not automatically consume this report.

Run from the repository root:

```sh
python3 v2/data_admission.py
python3 v2/admission_tests.py
```

Outputs are [the readable report](../outputs/data_admission/REPORT.md), [row-level decisions](../outputs/data_admission/decisions.csv) and [input hashes/counts](../outputs/data_admission/manifest.json). Every observation retains its source layer, CSV row number, evidence grade, source URLs and explicit reasons. Multiple attributed URLs are parsed separately while preserving the original field. A usable URL is not independent source verification.

| Decision | Observation rows | Meaning |
|---|---:|---|
| Retained existing baseline | 779 | Existing frozen experiment selection; no new certification |
| Duplicate existing baseline | 779 | Extended-file copies of already-counted fixtures |
| Review required | 3,865 | Separate outcomes or exploratory participant facts; no automatic admission |
| Quarantined | 7 | Six unresolved S4 observations plus one S5 partial-draft comparison conflict |
| Corroboration only | 64 | 52 S5 score reviews plus 12 opening map/draft comparisons; no new fixtures |

The 5,494 rows mix series, maps, participant slots and corroborating claims. They are not 5,476 independent matches. Neither the 779 duplicate views nor the corroborating reviews increase the number of training fixtures. New training rows admitted: **zero**. Patch-assignment and numeric-change layers each contain zero rows; the report exposes that absence rather than treating it as verification.

The retained baseline is pinned to its existing reviewed file hash. A changed snapshot requires an explicit review of the checkpoint; it cannot silently become the old baseline. Series checks cover identity, dates, sources, finite nonnegative integer scores, distinct teams, duplicate IDs/keys and conflicting extended labels. Map sequences are checked against linked fixtures, game numbering, participating winners, final scores and available date/season fields. Participant observations require season/fixture/date/team linkage; blanks are preserved. Review status never invents a current roster or a psychological measurement.

For the separate historical series baseline, day-level freezing is an existing modeling assumption. Retaining its rows does not establish precise pre-event information availability. No candidate is certified as a prospective feature. Patch rows remain subject to the separate fixture/cutoff-specific resolver in patch_features.py; a release date or a self-declared confirmation field cannot bypass that resolver.

## What should be reviewed next?

1. Review the 73 additional S6 series as a separate extension experiment. Retain the six archive-dispute resolutions and their source decisions; do not overwrite the 779-row diagnostic sample. Additional evidence does not make reused S18 untouched.
2. Establish the S4 old-row round identity before deciding whether to add or repair a final. Keep inferred map order separate from individually observed winners.
3. Resolve the three missing S5 score reviews and exact-date disagreements. Existing 52 score agreements do not settle these gaps.
4. Reconcile early-season team identities and chronology before using the ten S2 series/26 primary narrative winners as model inputs. Recent 341 map outcomes retain secondary grades and belong to a different target task.
5. Collect fixture-specific official patch assignments and independently attributable availability times. The 3,410 participant slots remain exploratory historical observations, not a verified upcoming lineup.

Strengths: prevents duplicate counting, exposes unresolved evidence and preserves reproducible decisions. Weaknesses: it audits the registered layers only, does not inspect source pages anew, cannot detect a fixture absent from every source, and does not establish causality or complete historical coverage. Reviewers must still adjudicate aliases, reschedules, omitted matches and source dependence. Unknown/unsupported evidence stays out of automatic promotion; this implementation has no automatic promotion path.

Validation: 17 behavioral tests include malformed targets, duplicate/conflicting identities, incomplete/wrong map sequences, multiple sources, participant linkage, frozen-file drift, output isolation, deterministic complete inventory and unchanged input bytes. Models and protected raw/frozen files remain unchanged; no training, accuracy comparison or prospective record was created in this pass.

The [opening-week source review](S5_OPENING_REVIEW.md) extends this audit to 12 registered layers. Its five date-window observations remain review-required; an announced weekend does not establish actual fixture dates. Seventeen admission and seven opening-review tests pass for the extension.
