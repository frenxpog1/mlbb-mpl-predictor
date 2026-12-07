# Mac updater snapshot, 2026-12-06 07:38-08:20 Manila: third layer "liquipedia_more"

Copied back from ~/mlbb_data on Frenx's Mac. Earlier snapshots untouched. Core and extra layers are the same as
../mac_update_2026-12-06/ (6,797 and 3,340 played series). The transfers folder was not included in this export:
use ../mac_update_2026-12-06/transfers/ (unchanged, 8,950 rows).

NEW liquipedia_more/ (liquipedia_more_import.py; same series/maps/rosters/checks/coverage schema, plus a `tier`
column on series): every other MLBB tournament on Liquipedia. Found by listing the tier categories (Tournaments
1,764 roots; S 53, A 306, B 617, C 526, D 288, Qualifier 570, Monthly 53, Weekly 74, Showmatch 29; "Misc" and
"Female" returned 0, so those category names don't exist on this wiki) plus all 10,235 article titles to find
each root's subpages; pages already in the core/extra layers and Statistics pages were excluded.
2,223 new pages fetched.

* 1,327 tournaments, 460 event families (league = first title segment), 22,915 played series, 32,902 maps,
  20,682 maps with full drafts (2023: 4,192; 2024: 4,648; 2025: 4,540; 2026: 4,009).
* By tier (played series): S 398, A 2,456, B 9,688, C 7,581, D 2,792.
* Largest families: IESF 888, Liga Esports Nasional 832, MLBB Continental Championships 789, MTC Turkiye 614,
  MLBB Academy League 570, BetBoom Rise of Legends 552, Last Victory 524, SURGE 458 ...
* Checks: 2,965 played series without a date on Liquipedia (date_readable FLAG), timezone ambiguous 475,
  winner below majority 120, score vs map wins 48, duplicates 46, non-contiguous game numbers 11, partial drafts 8.
* Team names are Liquipedia keys per tournament; no identity linking to the core layer yet (rosters.csv has
  39,362 rows for that). Lower tiers include amateur and open events: weight or filter by tier.
* more_roots.json: root title -> categories, as used for this run.
The contact address is redacted from the log. Nothing is admitted to training.
