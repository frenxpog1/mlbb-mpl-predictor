# Biggest live-model misses, 2025-26 (round 322)

Out-of-sample: the live map model is refitted each year on earlier years only (2021+), as in the official rolling test. Maps with a known draft only.

Maps 2025-26: 2366. Calls of 80%+: 106, lost 9 (8.5%); a calibrated model expects 17.6 (16.6%).

| Confidence band | Maps | Predicted | Actual |
|---|---|---|---|
| 0.5-0.6 | 1071 | 54.9% | 54.8% |
| 0.6-0.7 | 794 | 64.7% | 65.7% |
| 0.7-0.8 | 395 | 73.9% | 72.2% |
| 0.8-1.0 | 106 | 83.4% | 91.5% |

## 20 most confident wrong map calls

| Date | League | Teams (favourite first) | Game | Score before | Fav chance | Draft agreed with fav? | After a stomp? |
|---|---|---|---|---|---|---|---|
| 2025-10-05 | MPL MY | srg.og vs gamesmy kelantan | 2 | +1 | 87% | no | no |
| 2026-09-18 | MPL PH | team liquid ph vs tnc pro team | 2 | +1 | 87% | yes | no |
| 2026-09-04 | MPL MY | selangor red giants vs rrq tora | 2 | +1 | 86% | no | yes |
| 2025-05-28 | MPL PH | onic philippines vs twisted minds ph | 3 | +2 | 85% | yes | no |
| 2026-09-13 | MPL PH | team falcons ph vs aurora gaming ph | 2 | +1 | 85% | yes | yes |
| 2026-05-23 | MPL ID | alter ego vs rrq hoshi | 2 | +1 | 83% | yes | yes |
| 2026-05-16 | MPL MY | selangor red giants vs team vamos | 2 | -1 | 82% | yes | no |
| 2026-09-12 | MPL MY | selangor red giants vs rrq tora | 2 | +1 | 81% | no | yes |
| 2026-10-11 | MPL PH | aurora gaming ph vs twisted minds ph | 1 | 0 | 81% | no | no |

## 10 most confident wrong pre-match series calls (ensemble)

| Date | Tournament | Favourite | Underdog | Fav chance | Result |
|---|---|---|---|---|---|
| 2026-09-04 | MPL/Malaysia/Season 18 | selangor red giants | rrq tora | 96% | 1-2 |
| 2026-05-09 | MPL/Malaysia/Season 17 | selangor red giants | ac esports | 94% | 1-2 |
| 2026-10-17 | MPL/Malaysia/Season 18 | team rey | ac esports | 90% | 1-2 |
| 2025-09-29 | MPL/Philippines/Season 16 | onic philippines | ap.bren | 87% | 0-2 |
| 2026-04-26 | MPL/Indonesia/Season 17 | onic | geek fam id | 87% | 1-2 |
| 2026-05-16 | MPL/Malaysia/Season 17 | selangor red giants | team vamos | 87% | 0-2 |
| 2026-10-22 | MPL/Philippines/Season 18 | team liquid ph | aurora gaming ph | 87% | 1-3 |
| 2025-05-11 | MPL/Singapore/Season 9 | team flash | absolute zero | 87% | 0-1 |
| 2026-08-29 | MPL/Philippines/Season 18 | team falcons ph | omega esports | 86% | 1-2 |
| 2026-10-18 | MPL/Malaysia/Season 18 | team vamos | ac esports | 86% | 1-2 |

## Patterns in the 80%+ misses vs all 80%+ calls

| Feature | Misses | All 80%+ calls |
|---|---|---|
| after_stomp:False | 5 (56%) | 52 (49%) |
| after_stomp:True | 4 (44%) | 54 (51%) |
| draft_agrees:False | 4 (44%) | 26 (25%) |
| draft_agrees:True | 5 (56%) | 80 (75%) |
| game:1 | 1 (11%) | 32 (30%) |
| game:2 | 7 (78%) | 54 (51%) |
| game:3 | 1 (11%) | 16 (15%) |
| league:MPL ID | 1 (11%) | 11 (10%) |
| league:MPL MY | 4 (44%) | 43 (41%) |
| league:MPL PH | 4 (44%) | 52 (49%) |
| side_fav:blue | 5 (56%) | 66 (62%) |
| side_fav:red | 4 (44%) | 40 (38%) |

## Reading
- The model's 80%+ map calls were actually right 91.5% of the time in 2025-26, better than the 83.4% it claimed. So there were fewer big misses than expected (9 against about 18). Round 132 found the same underconfidence, but the recalibrations fitted on earlier years made things worse, so nothing changes.
- Most big map misses come in game 2 after the favourite already won game 1 (7 of 9 misses, while game 2 makes up 51% of all 80%+ calls). The trailing team adjusts, so a bounce-back after losing game 1 is the typical upset.
- Big misses happen about twice as often when the draft disagrees with the favourite (44% of misses vs 25% of calls). Watch the draft at 80%+.
- The series misses are dominated by MPL MY S17-18, with Selangor Red Giants losing as a 94-96% favourite twice and AC Esports pulling three upsets. The Singapore and Malaysia favourites have been overrated before (rounds 21 and 151).

## Audit of the MPL MY upsets (round 327)
- **Data:** the S18 upsets match MLBBHub exactly: RRQ Tora 2-1 SRG on 2026-09-04 and Team Vamos 2-0 SRG on 2026-10-16. MLBBHub has no MY S17, so the S17 upsets rest on Liquipedia alone, and their scores agree with the rest of the season's results. No data errors were found.
- **Was SRG overrated?** No. Across 36 SRG series in 2025-26 the model expected 29.9 wins and SRG won 31. When SRG was favoured by 85% or more, it was expected to win 19.0 of 21 and won 18. SRG won S17 and S18 while losing very few series, so 94-96% was a fair reading of how dominant they were. Their roster changes in 2026 were academy moves and a substitute, nothing in the main lineup.
- **League check:** all MPL MY favourites at 85%+ in 2025-26 won 86.1% against 90.7% expected (36 series). That is a slight overreach but within noise, in the same direction as the earlier finding that MY/SG favourites are a little overrated (rounds 21 and 151).
- **Verdict:** these were genuine upsets. A 95% favourite should still lose about 1 in 20, and SRG played enough series for that to happen twice.
