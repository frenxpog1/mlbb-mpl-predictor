# Multi-league layer, step 2: Liquipedia (2026-12-05)

Built by `v2/liquipedia_import.py` from `data/external/liquipedia/liquipedia_cache_2026-12-04.zip` (568 pages, fetched with `liquipedia_slow_fetch.py` on Frenx's Mac, Liquipedia api.php, CC BY-SA 3.0, every row keeps page + revision id). Nothing is admitted to training.

Rebuild: unzip the cache, then `python -I liquipedia_import.py <cache folder>`; tests: `python -I liquipedia_import_tests.py <cache folder>`.

## What's in it (main stages only; qualifiers kept separately via `stage_type`)
| League | Played series | With map winners + drafts |
|---|---|---|
| MPL ID S1–S18 | 1,262 | 1,260 |
| MPL PH S1–S18 | 1,131 | 978 (S1–S3 mostly score-only) |
| MPL MY S7–S18 | 751 | 751 |
| MPL MY/SG S1–S6 | 340 | 54 (S1–S5 score-only) |
| MPL SG S1–S12 | 428 | 416 |
| International: MSC 2017–2026, M1–M7 | 602 | 602 |

Per-tournament detail: `coverage.csv`. All rows incl. qualifiers: 5,180 played series, 11,460 maps.

## Checks
- **Independent:** MPL PH S6–S18 vs our official ph-mpl.com set: all 846 series found, 0 missing either side. 843 match on day + teams + score; 3 (S6 1, S12 2) match on day + score with team keys resolved by name (`ph_official_crosscheck.csv`).
- **Parser:** agrees with the MLBBDex layer on ID/MY/PH S18 and M7 exactly; MSC 2026 has 1 extra series here (the third-place match ONIC ID 3-0 Falcons PH, which the mirror dropped). The mirror's 54 vs 50 MSC 2026 count is explained by 4 walkovers.
- Flagged for review (`checks.csv`): 3 series where the listed score disagrees with map winners; 2 Bo5 series stopped at 1-2; 4 same-day same-score pairs (likely real bracket rematches); 38 qualifier/SG series without a readable date; 156 series with an ambiguous timezone (CST/AST/PST, affects order within a day only).

## Known gaps
- PH S1–S3 and MY/SG S1–S5: series scores only on Liquipedia.
- Team identity is by Liquipedia team key per page (e.g. `blck`, `blacklist international`); keys for the same team differ across seasons. Resolving them needs Liquipedia team templates (next fetch). Players are linked through TeamCard rosters by name.
- M6 Showmatch page not returned (irrelevant).
