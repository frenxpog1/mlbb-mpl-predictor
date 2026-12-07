# M8 viewing pack (odds per likely knockout matchup)

Model: m8_model.py ratings (team-name fallback while Liquipedia M8 player slots are blank, so treat as
provisional; rosters add ~5 pts at internationals, round 90). Rerun `python picks/m8_model.py`,
`python picks/m8_sim.py`, then this script, once rosters land (M8_RUNBOOK.md).

Title odds (m8_sim, sd 150): Team Spirit 22%, Aurora Gaming PH 15%, Aurora Gaming 15%, Team Falcons PH 11%, Natus Vincere 5%, Bigetron By Vitality 5%, Guangzhou Gaming 5%, Selangor Red Giants 4%

Reading: "Bo3" = series win chance for the first team; "noise" = same with rating noise sd 75 (round 59,
better for group/Swiss; knockouts were calibrated without it, round 85). Bo3 exact scores use the beta urn
(more 2-0s, round 111/127). Knockout first round is Bo3, later rounds Bo5, final Bo7.

| Matchup (A vs B) | Map A | Bo3 A (noise) | Bo3 2-0 / 2-1 / 1-2 / 0-2 | Bo5 A (noise) | Bo5 3-0 / 3-1 / 3-2 / 2-3 / 1-3 / 0-3 |
|---|---|---|---|---|---|
| Team Spirit vs Aurora Gaming PH | 55% | 58% (57%) | 33%/24%/20%/22% | 60% (58%) | 17%/23%/20%/16%/15%/9% |
| Team Spirit vs Aurora Gaming | 56% | 58% (57%) | 33%/25%/20%/22% | 60% (58%) | 17%/23%/20%/16%/15%/9% |
| Team Spirit vs Team Falcons PH | 60% | 65% (63%) | 39%/26%/18%/18% | 69% (66%) | 22%/26%/21%/14%/11%/6% |
| Team Spirit vs Natus Vincere | 69% | 78% (74%) | 50%/26%/13%/11% | 83% (78%) | 33%/31%/19%/8%/6%/3% |
| Team Spirit vs Bigetron By Vitality | 69% | 77% (74%) | 50%/26%/13%/12% | 82% (78%) | 33%/31%/19%/9%/6%/3% |
| Team Spirit vs Guangzhou Gaming | 70% | 78% (74%) | 50%/26%/13%/11% | 83% (78%) | 34%/31%/19%/8%/6%/3% |
| Team Spirit vs Selangor Red Giants | 72% | 81% (77%) | 53%/25%/12%/10% | 86% (81%) | 37%/31%/18%/7%/5%/2% |
| Aurora Gaming PH vs Aurora Gaming | 50% | 50% (50%) | 27%/23%/23%/27% | 50% (50%) | 13%/19%/19%/19%/19%/12% |
| Aurora Gaming PH vs Team Falcons PH | 55% | 58% (57%) | 33%/24%/21%/22% | 60% (58%) | 17%/23%/20%/16%/15%/9% |
| Aurora Gaming PH vs Natus Vincere | 65% | 71% (68%) | 44%/26%/16%/15% | 76% (72%) | 27%/29%/20%/11%/9%/4% |
| Aurora Gaming PH vs Bigetron By Vitality | 64% | 71% (68%) | 43%/26%/16%/15% | 75% (71%) | 26%/28%/20%/11%/9%/5% |
| Aurora Gaming PH vs Guangzhou Gaming | 65% | 71% (69%) | 44%/26%/16%/15% | 76% (72%) | 27%/29%/20%/11%/9%/4% |
| Aurora Gaming PH vs Selangor Red Giants | 67% | 75% (72%) | 47%/26%/14%/13% | 80% (75%) | 30%/30%/20%/10%/7%/4% |
| Aurora Gaming vs Team Falcons PH | 55% | 57% (56%) | 33%/24%/21%/22% | 59% (57%) | 17%/22%/20%/17%/15%/9% |
| Aurora Gaming vs Natus Vincere | 64% | 71% (68%) | 44%/26%/16%/15% | 76% (71%) | 27%/29%/20%/11%/9%/5% |
| Aurora Gaming vs Bigetron By Vitality | 64% | 70% (68%) | 43%/26%/16%/15% | 75% (71%) | 26%/28%/20%/11%/9%/5% |
| Aurora Gaming vs Guangzhou Gaming | 64% | 71% (68%) | 44%/26%/16%/15% | 76% (71%) | 27%/29%/20%/11%/9%/4% |
| Aurora Gaming vs Selangor Red Giants | 67% | 74% (72%) | 47%/26%/14%/13% | 80% (75%) | 30%/30%/20%/10%/7%/4% |
| Team Falcons PH vs Natus Vincere | 60% | 64% (62%) | 38%/25%/18%/18% | 68% (64%) | 21%/26%/21%/14%/12%/7% |
| Team Falcons PH vs Bigetron By Vitality | 59% | 64% (62%) | 37%/25%/19%/19% | 67% (64%) | 21%/25%/21%/14%/12%/7% |
| Team Falcons PH vs Guangzhou Gaming | 60% | 65% (63%) | 38%/25%/18%/18% | 68% (65%) | 21%/26%/21%/14%/12%/6% |
| Team Falcons PH vs Selangor Red Giants | 62% | 68% (66%) | 41%/26%/17%/16% | 72% (68%) | 24%/27%/21%/12%/10%/5% |
| Natus Vincere vs Bigetron By Vitality | 50% | 49% (49%) | 27%/23%/23%/28% | 49% (49%) | 12%/18%/19%/19%/19%/13% |
| Natus Vincere vs Guangzhou Gaming | 50% | 50% (50%) | 27%/23%/23%/27% | 50% (50%) | 13%/19%/19%/19%/19%/12% |
| Natus Vincere vs Selangor Red Giants | 53% | 54% (54%) | 30%/24%/22%/25% | 55% (54%) | 15%/21%/20%/18%/17%/11% |
| Bigetron By Vitality vs Guangzhou Gaming | 51% | 51% (51%) | 28%/23%/22%/27% | 51% (51%) | 13%/19%/19%/19%/18%/12% |
| Bigetron By Vitality vs Selangor Red Giants | 53% | 55% (54%) | 31%/24%/21%/24% | 56% (55%) | 15%/21%/20%/17%/16%/10% |
| Guangzhou Gaming vs Selangor Red Giants | 53% | 54% (54%) | 30%/24%/22%/25% | 55% (54%) | 15%/21%/20%/18%/17%/11% |

Ratings used: Team Spirit 347, Aurora Gaming PH 309, Aurora Gaming 308, Team Falcons PH 273, Natus Vincere 204, Bigetron By Vitality 208, Guangzhou Gaming 204, Selangor Red Giants 185

Live during a series: `python picks/live_model.py` (score, previous map minutes, draft) beats these
pre-series lines once map 1 is played (round 54: ~79% after G1).

## Reading a draft (rounds 177, 243, 281, 288, 294)
- The draft is a small edge on top of team strength: about 1 point per map on average, about 5 points in a
  decider (1-1 in Bo3, 2-2 in Bo5), where it matters most.
- Favourite (70%+) whose draft also looks better won 83.5% of domestic maps; with a worse-looking draft
  64.9% (draft_agreement_cheatsheet.md).
- The last two bans of each team usually hit a role the opponent has not filled yet (75% vs 42% by chance):
  they tell you what each side fears for the final picks.
- The final counter pick (red's last) weighed most in older draft-only data, but this was not confirmed once
  team strength is included (too few maps). Treat it as colour, not a signal.
