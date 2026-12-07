# Mac updater snapshot, 2026-12-06 06:30-06:50 Manila (copied back from ~/mlbb_data on Frenx's Mac)

Same layout as ../mac_update_2026-12-05/ plus a new `transfers/` folder. Earlier snapshots are left untouched.

* Core layer: 6,797 played series / 14,908 maps (unchanged since Dec 5). Latest played series: 2026-11-15
  07:00 UTC (MPL Cambodia S11); no newer results existed on Liquipedia at fetch time. Latam/LATAM now one
  label, "MPL LATAM" (191 played incl. 36 qualifier series).
* M8 World Championship: 185 roster rows now filled; its 70 series are all still no_result (not played yet).
* Extra layer: 3,340 played series / 6,977 maps (unchanged).
* NEW transfers/: 8,950 dated moves from 70 "Player Transfers/<year>/<month or quarter>" pages, 2017-07-26 to
  2026-12-04 (template "Transfer Row": date, name, flag, team1 = from, team2 = to, pos, ref). One row has no
  date/player/team (flagged). 6 pages have no rows: 2016 Q3/Q4, 2017 Q1/Q2 (empty) and 2025 Q3/Q4 (index pages;
  2025 moves are on the monthly pages). The position ("pos": exp/jgl/roam/mid/gold/coach/analyst...) is inside
  the params JSON in this snapshot; the parser now also writes it as a `position` column (next run).
* Flags unchanged: core date_readable 177, timezone 444, duplicates 5, winner below majority 5, score vs maps 3,
  PH official 2 (known same-day key ambiguity; all 846 PH series still matched).
Contact address redacted from the log. Nothing is admitted to training.
