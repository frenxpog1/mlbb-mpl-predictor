# Literature dive: MOBA draft and match-outcome prediction (round 139, 2026-12-07)

Purpose: find features or methods from published work (2020-26) that this programme has not tested, and benchmark our
numbers. Sources are listed at the end; claims are as reported by the papers (not re-run here).

## What the literature reports
| Work | Game / data | Features | Result | Our view |
|---|---|---|---|---|
| Pre-game paired-comparison model of pro LoL maps (arXiv 2609.08060) | 5,135 pro maps 2024-26, 6 leagues + 3 internationals | stable team strength (ridge/BLUP-shrunk) + EWMA of each team's recent **same-side** results + first-pick flag; no player features | walk-forward Brier 0.2207 (log loss ~0.637); time-ordered splits; random CV ruled out as leakage; more end-game stats in the form update made it **worse**; Polymarket only slightly better (+0.009 Brier) | Same design as our ensemble (stable strength + shrinkage). Our live map model with draft: Brier 0.222-0.233 by league (round 132) - comparable. **Untested here: team-specific same-side form.** |
| MSC 2025 MLBB (JAIC, Polibatam) | MSC 2025 (Liquipedia API + replays), train on qualifiers, test on main event | draft: synergy, hero strength, patch impact; in-game snapshots: gold, kills, turrets, objectives | draft-only <= 57%; in-game snapshots 84-88% | Draft-only accuracy matches ours (live map with draft ~62%, pre-match map ~60%). In-game snapshots are partly the outcome itself; no free per-minute MLBB data. |
| Player-champion experience (arXiv 2108.02799) | 5,000 LoL ranked games | champion mastery points, player ranked win rate on the champion | 75% (ranked, possible season-long leakage) | Ranked-only, likely leakage; our pro player-hero records were null (round 16). Ranked per-player mastery is not available for MLBB pros. |
| BPCoach (arXiv 2311.05912) | KPL 2022, 1,182 games | draft sequence, patch adaptability, synergy/counters (model); player/team/style left to experts | hero-only win model 56% accuracy, AUC 0.57 | Confirms draft-only signal is weak; pick order matters for drafting decisions (not in our data, round 124). |
| Art of Drafting / DraftRec / MCTS drafting (arXiv 1806.10130, 2204.12750, 2012.10171) | Dota/HoK ranked | hero embeddings, synergy and counter networks, tree search | recommendation quality, ranked data | Best-response gap tested in round 112 (same info as form+counters); hero factorisation round 80 null. |
| Dota 2 outcome models (arXiv 2106.01782 and others) | Dota ranked/pub | hero one-hot, synergy/counter matrices, in-game state | 60-70% draft-only on pubs; higher in-game | Pub data; pro samples far smaller. |

## Mapping to this programme
Already tested here (null or adopted): hero strength/form (adopted r41), counters (adopted r42), synergy (r49 null),
patch-aware hero rates (r50, same as decayed form), hero embeddings/factorisation (r80 null), bans (r46, r119, r133
null), player-hero records (r16 null), end-of-game stats in ratings (r30, r37, r89 null - same finding as the LoL paper),
shrunk stable strength + form (r3 ensemble, r103 hierarchical Bayes), first pick / side (r12, r40, r75, r138 null),
calibration slope (r105, r132).

Untested, with expected value given our data:
1. **Team-specific same-side form** (EWMA of each team's recent blue-side and red-side results separately): cheap;
   league-wide side effects were null, but a team-level side split is new. EV low-medium. -> round 140.
2. Market benchmark (prediction markets/bookmaker odds): no free MLBB odds archive (round 54-59 search). Parked.
3. Ranked per-player hero mastery: no free source for MLBB pros. Parked.
4. In-game time snapshots (gold/kills at 5/10 min): not available (MPL ID pages have end totals only). Parked.

## Benchmark takeaway
Published pro-level results land where we are: draft-only map accuracy in the high 50s / low 60s and pre-game Brier
~0.22. Big in-game accuracies come from mid-game state, which is information we do not have. Nothing in the
literature points to a large untested pre-match signal for MLBB with free data.

## Sources
- https://arxiv.org/pdf/2609.08060
- https://jurnal.polibatam.ac.id/index.php/JAIC/article/view/11658
- https://ar5iv.labs.arxiv.org/html/2108.02799
- https://arxiv.org/pdf/2311.05912
- https://arxiv.org/pdf/1806.10130
- https://arxiv.org/pdf/2204.12750
- https://arxiv.org/pdf/2012.10171
- https://arxiv.org/pdf/2106.01782
