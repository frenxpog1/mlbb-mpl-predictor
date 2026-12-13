# Brainstorm 11 (Round 463, 2026-12-13)

State: two frozen pre-registered candidates (S4 early season, A441 late season) plus live variants, all scored by
tools/watch_first5.py. Recent nulls: nothing-at-stake (R465), anchor by continuity (R466). Scoreboard unchanged.

## Options considered
1. **M8 prospective items.** S4 and A441 do not apply at internationals (R425, median 17 domestic series before an
   event; A441 needs a tournament-internal count). What M8 can still score: the M8 pick tool (series picks vs
   the market-free baseline), the live game-1 rule, draft helper live map model, league offsets. Worth one round to
   write a one-page "what M8 scores" list so day-1 work is mechanical. -> **R469**.
2. **A441b (w .25).** R466 showed test years prefer a larger anchor weight than the frozen .1. Choosing .25 after
   seeing 2022-26 is a forking path, so it cannot be a confirmatory item. Decision: **yes, but only as an
   exploratory secondary key** (watch_first5 key a441b), reported next to A441 and never used to call a pass. The
   frozen A441 stays the only confirmatory anchor item. -> **R468**.
3. **MDL as an out-of-domain check of the anchor idea.** liquipedia_extra has MDL ID 2020-26 (~1,220 series) and
   MDL PH 2023-26 (~540) with rosters. The TP transfer engine does not cover academy players well, so test the
   general form: in-season Elo blended .9/.1 with the team's start-of-season prior (carried rating) once both teams
   have 10+ series, tuned on MDL ID 2020-21, tested 2022-26 + MDL PH. A replication in a different league tier
   is real evidence the anchor is structural, not an MPL quirk. -> **R467**.
4. Data checks: R416 is already scheduled (Dec 16), M8 day 1 Dec 17.

## Chosen
R467 MDL anchor replication, R468 A441b exploratory key, R469 M8 scoring list; then R464 meta-review 36.
