# Literature dive 8: forecasting Swiss and double-elimination formats (round 244, 2026-12-07)

Sources skimmed:
- Sziklai, Biró, Csató, "The efficacy of tournament designs" (arXiv 2103.06023): compares round-robin, knockout and Swiss
  designs by how often the strongest team wins / rankings match strength, via Monte Carlo on Elo-like strengths.
- "The efficacy-competitiveness frontier in the Swiss system" (arXiv 2610.01997): pairing rules trade off how reliably
  the best teams advance against how many matches are competitive.
- major-pickems-sim (docs.rs crate): community CS2 Major Swiss simulator - Buchholz/seed-based pairing, Bo1 except
  advancement/elimination Bo3, rating-based win chances.
- Monte Carlo simulation of chess tournament classification systems (academia.edu): tie-break rules matter for final
  places, little for who clears a threshold.

What they recommend, and how picks/m8_sim.py compares:
1. Parameter uncertainty: simulate with uncertain strengths, not point ratings (the 'frozen ratings' trap) - m8_sim
   already draws one rating shock per team per simulation (sd 150, R58; R242 Swiss check: sd 75-150 best on M6).
2. Pairing: real Swiss events pair within the same record by seed or Buchholz (strength of schedule); m8_sim pairs at
   random within record groups. The designs papers show pairing changes *how often the strongest teams meet early*;
   its effect on a single team's 3-0/3-3 odds is second-order next to rating uncertainty, mainly for the top seeds
   (seeded pairing protects them a little early). Worth adding only if the M8 Swiss seeding is published.
3. Bo1 variance: Bo1 rounds dominate Swiss uncertainty; m8_sim already uses Bo1 except Bo3 at 2 wins or 2 losses
   (M7 rule). Our intl Bo1 predictability is ~61% (R82) - matches what the sim implies.
4. Double elimination: the main lever is again rating uncertainty; bracket placement matters most for the final
   seeds - m8_sim shuffles the 8 qualifiers (actual M-series uses Swiss record seeding). Minor.

Changes before M8: none required. Optional: seeded first-round Swiss pairing and record-based knockout seeding once
the M8 page shows seeds (no new fetch now; the cached M7 data has match results, not the pairing rules).
Data-fix queue (from R242): M7 Swiss has one team under two keys (srg.og / selangor red giants, dfyg /
dianfengyaoguai) with < 3 shared roster players - fix identity linking before using M7 in intl tests.
