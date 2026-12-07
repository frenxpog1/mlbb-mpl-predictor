# Prospective pre-season ranking log (set up round 350, 2026-12-07)

**Why:**
- R343-346: expert pre-season rankings rank new seasons better than our EB prior (0.47 vs 0.38, 69 team-seasons). Their residual over the prior is 0.22 (n.s.), and the useful part looks like private information.
- R349 (oracle ceiling): expert-level pre-season information is worth about +0.4 pt pre-match. That is low priority but cheap to collect.
- Research only: this is opinion data, and Frenx's rule keeps opinion out of model inputs without his OK.

## Protocol (per new MPL PH / ID / MY season)
1. In the 1-2 weeks before week 1, search for a full pre-season ranking: ONE Esports, Hotspawn, GosuGamers, thegame.ph, Dot Esports, dugout.ph, esports.gg.
   - Keep only articles published **before the first match day** that rank every team (tiers are allowed, in article order).
   - Read each with WebFetch, one article at a time. No scraping and no copied text.
2. Append the rows to `research/2026-12-05_why_teams_win/preseason_rankings.csv`. Columns: league, season, source, url, published, rank, team_key, note. Map team_key to rows_with_end keys once the tournament exists in the data.
3. The same day, freeze our own EB prior ranking for that season:
   ```
   python3 preseason_rank.py --season "MPL PH|Season 19"
   ```
   Save the printout under research/2026-12-05_why_teams_win/preseason_frozen/.
4. After the regular season, rerun `--season` to score expert vs prior vs hindsight truth. Then rerun the default pooled analysis.
5. Decision rule (pre-registered): pooled residual rho >= 0.25 with the season-block CI excluding 0, over >= 12 league-seasons. If it is met, propose to Frenx (research only) a blended season-start prior and its test. Otherwise keep logging.

## Expected season starts (verify nearer the time)
- **MPL PH S19:** not announced as of 2026-12-07. Odd-numbered seasons started 2025-02-28 (S15) and 2026-03-20 (S17), so expect Feb-Mar 2027.
- **MPL ID S19:** expect ~Feb-Mar 2027.
- **MPL MY S18:** expect ~Mar 2027.

## Log
| Date | League | Season | Source | Published | Status |
|---|---|---|---|---|---|
| (none yet) | | | | | |
