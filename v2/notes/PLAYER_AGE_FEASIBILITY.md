# Player age feasibility (round 338, 2026-12-07)

**Question:** can roster age (from player birth dates) feed the season-start prior? The idea: aging curves bring information that results don't contain (BRAINSTORM_R335 #7).

**What the cloud copy has:**
- No birth dates. The parsed layers (rosters.csv, player_identity.csv, transfers.csv) keep name, flag and country only.
- /home/user/work/lpcache holds tournament pages only.
- grep 'birth' matches only team names.

**Where the data would be:**
- The raw Liquipedia player pages (6,934 pages, fetched 2026-12-05/06) live on Frenx's Mac at ~/mlbb_data/player_cache/.
- The Infobox player template has a `birth_date` field, but many MLBB player pages leave it blank. Coverage is unknown until counted.
- No folder on the Mac is connected to this thread right now. I didn't open an access prompt for a feasibility check while Frenx is away.

**Next step (Mac, no new fetch):**
1. During the next Mac session (data-expansion thread or a Remote Control run), grep player_cache for `|birth_date=` and count non-empty values for players with MPL appearances 2019-26. This is a local parse with no new requests, so it falls under the existing updater rules.
2. If coverage is at least 60% of MPL roster slots, add a parsed column `birth_date` to player_identity.csv.
3. Test the mean roster age and the age-change delta in the EB prior with a rolling origin, like R336.
4. Below 60%, close the idea: missing data would be non-random, because famous players are the ones with filled pages.

**Prior expectation:** small. The experience/rookie share (R310) already overlaps age, and MLBB pro careers are short (about 18-26). Rank: low-medium.
