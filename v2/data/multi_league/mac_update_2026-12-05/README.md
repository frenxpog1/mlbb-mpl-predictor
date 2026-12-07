# Mac updater snapshot, 2026-12-05 (copied back from ~/mlbb_data on Frenx's Mac)

Produced by `update_all.py` (two runs: 11:55-12:16 and 12:19-12:51 Manila, exit 0, no 429/403 or API errors).
The earlier folders `liquipedia_2026-12-05/` and `identity_2026-12-05/` one level up are left as they were, so
every research result built on them (r13-r21) still reproduces. This folder is the newer, larger snapshot.

| | earlier layer (r15) | this snapshot |
|---|---|---|
| tournament pages | 568 | 1,215 (core 1,183 incl. qualifiers; extra 265 in scope) |
| player pages | 1,001 + redirects (identity fetch) | 6,934 |
| core played series / maps | 5,180 / 11,460 | 6,797 / 14,908 |
| main-stage series with both rosters | 4,175 / 4,514 | 5,159 / 5,564 |

Core layer (`liquipedia_2026-12-05/`, same schema): now also MPL Cambodia (497 played), MENA (482), Brazil (279),
LATAM (191), Myanmar (168). Seasons not named "Season N" (e.g. MENA 2022) have a blank season. In this snapshot
"Latam" and "LATAM" are still separate league labels; liquipedia_import.py now maps both to "MPL LATAM" (next run).

Extra layer (`liquipedia_extra/`, same schema, from liquipedia_extra_import.py): 3,340 played series, 6,977 maps,
9,301 roster rows. kind: development (MDL ID 1,218, MDL PH 532, MDL LATAM 24), third_party (Snapdragon Pro
Series 1,136, ESL 20), circuit (MCT 182), national (SEA Games 120, SIBOL 108). Esports World Cup has no pages of
its own on the MLBB wiki: the EWC MLBB events are MSC/2024 and MSC/2025, already in the core layer.

Checks:
* PH S6-S18 vs official ph-mpl.com fixtures: all 846 series matched; the 2 "FLAG" seasons (S6, S12) are the
  known same-day team-key ambiguity (nxps, Black) matched on day+score, unchanged from r10.
* Unreadable dates: core 177 (mostly MENA/Brazil/LATAM/SG qualifiers), extra 513 (mostly Snapdragon open
  qualifiers and SEA Games qualifiers). All are "no_date": the date is missing on Liquipedia, not a parser miss.
* Timezone ambiguous: core 444, extra 9. Duplicates: core 5, extra 7. Winner below majority: core 5, extra 7.
* dex_crosscheck.csv is empty here because the dex layer is not on the Mac.

Statistics subpages are not parsed (Lua-generated numbers, not in the wikitext).
The contact address is redacted from run_2026-12-05.log. Nothing is admitted to training.
