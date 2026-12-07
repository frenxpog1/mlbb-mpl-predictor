# Data sources, licenses and what is (not) published

| Source | Used for | License / terms | In this repo |
| --- | --- | --- | --- |
| [Liquipedia Mobile Legends](https://liquipedia.net/mobilelegends/) (free MediaWiki API, slow polite fetch) | Series and map results, drafts, bans, sides, rosters, staff, transfers, 2017-2026, all regions | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), attribution to Liquipedia contributors | Yes: `v2/data/multi_league/` (adapted; stays CC BY-SA 3.0) |
| [MLBBDex / achedon12/mlbb](https://github.com/achedon12/mlbb) | Early esports and patch data | MIT for code/text; its data is Liquipedia and Mobile Legends community wiki material under CC BY-SA | Yes: `v2/data/external/dex/` with the original LICENSE, NOTICE and PROVENANCE |
| [Mobile Legends community wiki](https://mobilelegends.fandom.com) and Liquipedia patch pages | Patch history | CC BY-SA | Yes: `v2/data/patches/` |
| **MLBBHub** ([mpl.mlbbhub.com](https://mpl.mlbbhub.com/)) public MPL API | Per-game lineups, box scores, drafts for MPL PH/ID/MY S17-S18 | Used with the owner's permission, credit required: **Data: MLBBHub (mpl.mlbbhub.com)** | Aggregate research results only; fetch raw data with `v2/tools/mlbbhub_fetch.py` |
| Pre-season power rankings (GosuGamers, Hotspawn, thegame.ph articles) | Expert-ranking tests, rounds 343-346 | Editorial content of each outlet | Only our transcribed team ranks with source name and article URL (`preseason_rankings*.csv`); no article text |
| id-mpl.com (MPL Indonesia official match pages) | Per-map lineups, gold and kills, S9-S18 | No redistribution grant | Not published; aggregate research results only |
| mlbb.io hero statistics | Ranked hero snapshots | No published terms | Not published; `v2/tools/mlbbio_snapshot.py` |
| Official MPL PH stats pages and older v1 scraped CSVs | v1 model and early v2 evidence recovery | No redistribution grant | Not published |

Data we chose not to use: sites whose robots.txt or terms disallow automated access (for example ph-mpl.com season pages, OpenDota for AI crawlers, Polymarket outside its builder program, and video platforms for mass VOD download). We never bypass blocks.

## Attribution

If you reuse data from `v2/data/`, credit "Liquipedia Mobile Legends contributors" and keep it under CC BY-SA 3.0. Any output built on MLBBHub data must show "Data: MLBBHub (mpl.mlbbhub.com)".
