# League patterns and PH international dominance (2026-12-05)

Frenx asked: each country has its own MPL; find how each league wins, and why PH teams dominate internationals.
Descriptive only; nothing feeds the model. `build.py` (loader, assigns each international team a home league from its
players' domestic rosters within +-1 year), `analyze.py` -> `findings.json`. Write-up: Claude Doc
"How MLBB leagues win, and why PH dominates internationals" (private doc).

Headlines: PH 132/170 series vs other regions (77.6%), M2–M7 all PH. PH domestic games are longer (median 16:31 vs
15:37 others; +54 s, CI 31–70 s) with a narrower hero pool (91 vs 97–101 heroes/season). At internationals PH wins
62.6% of maps right after losing one vs 46.8% for ID/MY/SG (diff CI 5–27 pts) and 76% of decider maps; ID drops to
41–47% in games 3–4. Not supported: league parity differences, side effects.
Limits: 455/1,204 international slots without a region; no strength adjustment except where noted; small cells.
