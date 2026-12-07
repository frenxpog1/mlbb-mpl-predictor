# Free-source scan 3 (round 196, 2026-12-07)

Goal: any free, rule-respecting source with dated matches + drafts, pick order, per-series lineups or player stats
beyond what we have (Liquipedia via the Mac, id-mpl.com, mlbb.io ranked snapshots). Earlier scans: round 124
(pick order), memory notes on MLBBHub / ph-mpl.com.

| Source | What it has | Rules | Verdict |
|---|---|---|---|
| mlbbhub.com (/mpl/{region}/drafts, /mpl/m8, /api/stats) | MPL per-game drafts, season ban stats, ranked hero stats JSON; M8 live sections read from mlbbesports.com | NEW: agents.md + llms.txt welcome agents, robots allows public pages, "no rate limit". BUT Terms (Oct 2026) s.04: "Automated scraping, data mining, or extraction ... without written permission is strictly prohibited." | Still blocked for MPL data: terms win over agents.md. Frenx already emailed them for permission (12-06); if they say yes, drafts/pick order are the prize. Ranked /api/stats only duplicates mlbb.io. |
| bo3.gg/mlbb | Tournament pages incl. M8, matches | robots: /api/ and deeper match-detail paths disallowed; AI training opt-out, AI input allowed; cloud proxy blocks host | Match details sit behind disallowed paths: not usable. |
| gosugamers.net M8 page | Schedule/results | not checked further (results only, Liquipedia has them) | Nothing new. |
| github ridwaanhall/api-mobilelegends (BSD-3) | Wrapper over official MPL ID/PH/MY/KH sites + Moonton game services | Its PH data comes from ph-mpl.com, which disallows bots | Not used: would route around ph-mpl.com's robots. |
| Kaggle (via baselight): MPL ID S10, MPL KH S6 | Small single-season match tables | Kaggle licences vary | Subsets of Liquipedia data we already have. |
| Hugging Face z4fL/mpl_s14_dataset | MPL S14 (checked in round 124) | - | Nothing new. |
| mlbbesports.com | Third-party live M8 data (named in MLBBHub agents.md) | Unchecked: search finds no own pages; host not reached | Watch: check robots/terms if it shows up with match pages. |

Conclusion: no new usable source. The one real opening is MLBBHub's written permission (already requested by
Frenx); their new agents.md suggests they may be open to it. Pick order and per-series lineups stay unavailable.
Sources: https://mlbbhub.com/llms.txt · https://mlbbhub.com/agents.md · https://mlbbhub.com/terms ·
https://bo3.gg/robots.txt · https://github.com/ridwaanhall/api-mobilelegends · https://huggingface.co/datasets/z4fL/mpl_s14_dataset
