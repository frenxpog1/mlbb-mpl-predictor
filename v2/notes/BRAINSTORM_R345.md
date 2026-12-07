# Brainstorm R345: what do experts know at season start that we don't? (2026-12-07)

**Context:**
- R341: half of the remaining gap is early-season lopsided series. (This repeats R213's finding that the headroom is returning teams whose strength changed over the off-season. R341 adds LL shares across all leagues.)
- R343-344: experts rank new seasons better than our EB prior (0.47 vs 0.38). Their edge beyond the prior is 0.22, n.s.

**Data check (20:28Z):** nothing new. Snapshot mac_update_2026-12-06b, ranked 2026-12-07, MLBBHub 200. Web search skipped (last done 38 min ago; the draw is expected Dec 12-16).

## Candidate expert inputs, checked against past rounds
| Candidate | Already tested? | Status |
|---|---|---|
| Off-season events (MPLI, Snapdragon, MCT...) | R7 carry null; R219 off-season activity null | closed |
| Star transfers / roster moves | R26, R87-90 transfer priors null; core index adopted | mostly closed |
| Org history / brand | R120 org history null OOS; R97 sister orgs null; R176 rebrands null | closed |
| Pedigree (finals, titles) | R182 null; R33 map MVPs null | closed |
| Coach changes | R5 null | closed |
| Scrim results, bootcamp form, insider info | no data (private) | not testable |
| Recency of last-season form (playoff run vs regular season) | partly (phase weights R259 null) | open, descriptive |

Every proxy we can build from public results has been tried and failed out of sample. So the expert edge, if real, most likely comes from non-public information: scrims, bootcamps, word of mouth.

## Chosen for R346 (descriptive, cheap)
**Decompose expert rank.** On the 69 ranked team-seasons, regress expert rank on our EB prior plus the closed proxies (org's last-season strength, last-season playoff finish/phase-late strength, off-season international results, star index = sum of carried strength of the top player).
- If those proxies explain the expert residual (partial R2 >= 0.15), experts are just using public signals we already rejected.
- If they don't, the expert edge is private information. Then the only route is prospective logging of rankings (already on the watch list), and the season-start gap is a data problem, not a modelling one.

No adoption either way.
