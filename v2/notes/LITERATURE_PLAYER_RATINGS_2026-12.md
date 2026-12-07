# Literature dive 7: player-level rating systems for team esports (round 238, 2026-12-07)

Sources skimmed:
- Herbrich, Minka, Graepel, "TrueSkill: A Bayesian Skill Rating System" (NeurIPS 2006; microsoft.com/en-us/research/publication/trueskilltm-a-bayesian-skill-rating-system/)
- Minka, Cleven, Zaykov, "TrueSkill 2: An improved Bayesian skill rating system" (2018; microsoft.com/en-us/research/publication/trueskill-2-improved-bayesian-skill-rating-system/)
- "PandaSkill - Player Performance and Skill Rating in Esports: Application to League of Legends" (arXiv 2501.10049)
- "Skill Issues: An Analysis of CS:GO Skill Rating Systems" (arXiv 2410.02831)
- arXiv 2106.11397, 1702.06253, 2006.13763, 2401.05451 (team-game skill models)

What they do:
1. TrueSkill-style systems rate players, sum (or average) them into a team, and update each player by the team result.
   They were built for matchmaking: many random teammates, so a player's own skill can be separated from teammates'.
2. TrueSkill 2 gains mostly by adding *extra per-player evidence* (kills, quitting, squad play, experience) - not by
   the team-sum structure itself.
3. PandaSkill (LoL pros) rates players from per-game performance scores, region-aware; it predicts game outcomes
   about as well as team-based baselines - its value is ranking individuals, not better match prediction.
4. The CS:GO analysis finds rating-system choice matters less than sample size and how often the data refresh.

Why our tests (R13, R154, R235) favour team ratings:
- Pro MLBB rosters are stable inside a season (R234: 14 mid-series subs in two seasons; R233: deviations change nothing).
  With fixed fives, player ratings are just the team rating split five ways, with five times the noise.
- Separation needs players moving between teams; that happens only between seasons - exactly where our headroom is
  (R213), and where roster carry was already tested (R26 retention, R87-89 transfer priors, R100, R129: null or n.s.).
- Per-player performance evidence (TrueSkill 2 style) maps to box-score shares, which R8/R226 showed measure role,
  not strength.

Untested idea worth a round? Checked against README: hybrid team + roster-continuity carry = R26/R87/R89 (done).
Nothing new to queue. Revisit when S19 lineups exist for PH/MY/ID (MLBBHub), so player carry can be tested on a
season boundary with real lineups (cumulative scoring, PREREGISTERED_S19.md watch list).
