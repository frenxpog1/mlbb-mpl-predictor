# Literature dive 2: luck, regression, rating methods (round 189, 2026-12-07)

## What the literature says
- **EsportsBench** (Thorrez 2025, arXiv 2502.10985): Elo, Glicko, TrueSkill, mElo (Elo2k) and pairwise models compared
  on StarCraft, Hearthstone, chess, Go and others by log loss. Elo-family wins 7 of 8 datasets; sparse data favours
  simple, low-regret updates; the learning rate needs tuning. MLBB is not included. Our ensemble (Elo + EB-Kalman,
  TrueSkill-like) is already this family. Our pair-specific H2H test (round 169, null) covers mElo's non-transitive
  idea in spirit.
- **Luck is hard to beat** (Aoki, Assuncao, Vaz de Melo 2017, arXiv 1706.02447): skill coefficient = (observed
  minus luck-only variance of standings) / observed variance, 1,503 seasons in 4 sports. Luck is large even in
  strong leagues, which is why rich feature models rarely beat simple ratings. Our round 167 (Noll-Scully balance
  explains accuracy r .75) is the same finding for MLBB; our round 1 ceilings (PH ~74%) fit it.
- **Temporalized Massey** (arXiv 1702.00585): margin-based rating updated after each match with 1/m weights; Serie A
  70.2% vs Elo 69.5% (n.s.). Tested here (below).
- **Margin-of-victory Elo / Bradley-Terry with margins**: our earlier gold-margin Elo (round 8) and map-share
  residual / Kalman map ratings (2026-12-04) already use margins.

## Tested this round (massey_temporal.py)
Temporal Massey on map margin per org (memory cap M tuned on 2021-22: 80). Alone 63.1% vs ensemble 66.2% (rolling
2023-26, 1,865 series), blend -0.0002 LL (CI -0.0010..+0.0005). NULL: margins are already in our ratings.

## Untested ideas left (low expected value)
1. Learning-rate schedule per team (EsportsBench's sqrt(aN/(t+b))): close to our round 22 faster-early Elo (null)
   and EB-Kalman's variance; skip unless a new league starts.
2. Skill coefficient per season as an online confidence shrink: needs end-of-season variance (hindsight); round
   168 showed early-season balance is unreadable. Skip.
3. Rating-system tuning by penalised loss (EsportsBench): our tuning on 2021-22 then rolling test already guards.

Sources: https://arxiv.org/html/2502.10985v1 · https://ar5iv.labs.arxiv.org/html/1706.02447 · https://arxiv.org/pdf/1702.00585
