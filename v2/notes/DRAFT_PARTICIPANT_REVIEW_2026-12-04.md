# Disputed drafts and participant maps — review, December 4, 2026

Question: can the 12 open draft reviews and three open participant-map reviews in the priority queue be resolved from original scorecards, attributable reports or inspectable broadcast frames?

**Short answer: none could be resolved, so all 15 stay excluded.** The TNC–TWIS April 18 game-1 record now has stronger evidence for its exclusion. No hero, player, ban or winner was changed or added. The register is [outputs/draft_review_2026-12-04/review_register.csv](../outputs/draft_review_2026-12-04/review_register.csv). For each item it lists the exact map, every source tried with its result, the retrieval window, the decision and the evidence still needed.

## What the sources allowed

| Source | Result from this environment |
|---|---|
| Official league site `ph-mpl.com` (schedules and match pages, S6/S9/S17) | **Refused by the site's robots.txt** for automated fetching. Not bypassed. An earlier capture of the S17 schedule data (Nov 29) is preserved in `data/evidence/s17_scoreboards.txt` and its dictionary |
| Liquipedia S4 and S9 main pages | Loaded, but show hero lists only for playoffs. None of the disputed regular-season maps appear |
| Liquipedia S5, S6, S4/S9 regular-season subpages, ArkAngel match list | Fetch failed |
| mlbbhub.com (fan site, source not named) | Loaded for TNC–TWIS and RORA–TWIS. Each renders one scoreboard with no game label, and no bans or sides |
| Fragster MDL PH roster article (Feb 16, 2024) | Loaded |
| Broadcast VODs | Not decoded in this pass |

## Findings

**S4–S9 drafts (11 maps: records 118, 125, 127, 154, 157, 211, 218, 418, 437, 475, 1017).** No reachable source shows these regular-season drafts. Record 211 keeps the existing contemporary-report conflict (Granger in the report, Claude in the raw draft) from the S5 opening review. Duplicate heroes in the raw data were not "repaired" by guessing which slot is wrong.

**S17 TNC–TWIS, April 18, game 1 (draft 2261 and participant map `tnc-twis-20260418:1`).** The two stored versions still disagree. Two new observations point to the official game-1 scoreboard being attached to the wrong match:

1. Its ten listed players (TNC: Kise, Neeko, Coconathz, Venoza, Dustin; TWIS: Aizawa, Lalush, MANILABOY, NATHZGOD, YukTzy) appear on **no other map** in the 338 complete S17–S18 maps. Games 2 and 3 of the same series use TNC's and TWIS's regular players (3Mar, Bennyqt, Ch4knu, LanceCy, Zaida; Caloy, Lansu, MPtheKing., Owl., Sionnn).
2. A February 2024 Fragster roster article lists YukTzy and Aizawa on ECHO Proud, a development-league (MDL PH Season 3) team, not either MPL team.

The mlbbhub page shows the same ten players and heroes. Because it names no source and probably mirrors the league data, it does not count as independent support. These points make the official game-1 version unreliable. They do **not** confirm the legacy version (TNC: Uranus, Hayabusa, Yve, Freya, Khaleed; TWIS: Arlott, Harley, Zhuxin, Claude, Hilda), which has no corroboration. The map stays excluded from hero and roster history. Its winner (TWIS, from the separate map supplement) is a different field and is unaffected.

**S17 RORA–TWIS, May 2, games 2 and 3 (`rora-twis-20260502:2/3`).** Nothing new. The mlbbhub page renders only a scoreboard identical to the stored game 1. The caption-corroborated Khaleed candidates in `outputs/continuation/hero_candidates.csv` remain candidates; a caption is not a decoded frame.

## What would close these

- **Fastest route:** a person opens the official `ph-mpl.com` match pages in a normal browser and saves them, as HTML or screenshots, into the project. The robots.txt refusal applies to automated fetching, so pages a person saves themselves can be used. The register lists each fixture. Liquipedia regular-season match details saved the same way would also help for S4–S9.
- For TNC–TWIS game 1, a broadcast frame or attributable report naming the game-1 heroes and players.
- For RORA–TWIS, decoded frames at the existing VOD offsets (6:18:11 and 6:46:56) showing Tracyy's hero.

## Validation and limits

Only new files were written: the register, this note, and the consolidated STATUS. Raw `games.csv`, curated observations, the repair queue and every model bundle are unchanged; the queue still lists 354 open tasks. No code changed, so no model or chronology test needed rerunning. All 16 behavioral test files had already passed on this snapshot in the recorded runtime. The roster-consistency check is an internal-consistency argument, not proof of which match the scoreboard came from. The Fragster article is from 2024 and does not establish where those players were in April 2026.

## Follow-up the same afternoon: direct capture attempt

Frenx asked for a scraping approach. Allowing `ph-mpl.com`, `liquipedia.net` and `mlbbhub.com` in the environment's network settings removed the network block. Everything was fetched at low volume with an honest user agent. What each site allowed:

- **`ph-mpl.com`:** its robots.txt disallows every season path (`Disallow: /`, allowing only a few top-level pages). The season match pages were therefore **not fetched**; this session's safety check also refused the request. The robots.txt file is saved.
- **Liquipedia:** plain page requests for the S4, S5, S6, S9 and S17 regular-season pages returned **429/403**: this cloud IP is rate-limited, and Liquipedia says scrapers must use its API instead. No content was captured, and requests stopped there.
- **MLBBHub:** allowed. Both S17 match pages were captured with all three games' embedded data and are saved with SHA-256 hashes in `data/evidence/captures_2026-12-04/`. `parse_mlbbhub_capture.py` reads them offline. MLBBHub mirrors the official player and hero rows and adds bans, sides and draft data that it attributes to Liquipedia (CC BY-SA 3.0). It has no pages for seasons before S17.

What the captures add:

- **TNC–TWIS game 1:** the same ten anomalous players. Games 2 and 3 carry Liquipedia-sourced bans and sides, but game 1 has none attached. That fits Liquipedia's game-1 draft *not* matching the official rows, but it is suggestive only, because the Liquipedia record itself was not seen. Still excluded.
- **RORA–TWIS games 2 and 3:** Tracyy's hero is `null` in the mirrored data, and no Liquipedia draft is attached to those two games. Still excluded.
- **S4–S9:** nothing reachable.

**Remaining routes:**
1. Liquipedia's own API with a registered, identifiable client. It covers S4–S17 regular-season drafts and is the supported way to get this data automatically.
2. Frenx saving the Liquipedia or official match pages from a normal browser into the project.
3. Decoded broadcast frames.
