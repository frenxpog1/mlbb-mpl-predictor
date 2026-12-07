# Frenx vs the model: honest pick log (started 2026-12-05)

Goal: measure how well Frenx predicts, compared with the model, on the SAME matches, picked BEFORE they start.
The gap tells us what knowledge the model is missing (and which of it is real).

## Rules (what keeps it honest)
1. Log every match you pick **before it starts**, one row each, in `frenx_picks.csv`. Fill `logged_at_utc` and
   `match_start_utc`. Rows logged after the start are dropped by the scorer.
2. Pick **every match of a stage** you follow (e.g. all of an MPL PH week), not only the ones you feel sure about.
   Choosing only easy matches inflates accuracy; the scorer reports coverage so this is visible.
3. `frenx_confidence`: how sure you are that your pick wins the series, 50-99 (50 = coin flip, 90 = 9 in 10).
4. `reason_tags` (pipe-separated, pick what applies): `lineup` (who will actually play / subs / import),
   `form` (recent results, scrims you heard about), `meta` (patch suits their heroes/style), `matchup` (styles clash),
   `coach` (staff change), `motivation` (must-win, already qualified), `gut`.
5. Do not edit a row after the match. Fill `winner` and `score` after it ends.
6. `model_prob_a` is filled by Claude/Codex from the frozen model at logging time (chance team_a wins the series).

## What gets scored (`python -I score_picks.py frenx_picks.csv`)
- Accuracy, Brier score and log loss for Frenx and for the model on the same matches.
- Calibration: when Frenx says 80%, does he win about 80%?
- Disagreements: matches where Frenx and the model pick different teams, who was right, McNemar test.
- Accuracy by reason tag on disagreements: which kind of knowledge beats the model.
- How many more matches are needed before the gap is statistically clear.

## What to expect
About 250 (if the true rate is near 80%) to 385 (near 50-70%) scored matches are needed to pin an accuracy down to +-5 points; trends show much earlier. Even knowing every team's true season strength
perfectly (in hindsight) gives about 74% on MPL PH 2023-26 series, so sustained 80-90% would mean Frenx knows
something beyond strength (lineups, form, meta fit) - exactly what we want to find and add to the model.

## M8 World Championship (2026-12-17 to 2027-01-23)
- `python -I picks/m8_model.py --fill <your frenx_picks.csv>` (from v2/) writes `picks/m8_teams.csv` (model rating
  per M8 team) and `picks/m8_matrix.csv` (every pair: chance for team_a in one map, Bo3, Bo5, Bo7), and fills
  `model_prob_a` in pick rows that have it empty. Model: frozen international Elo with league offsets (66.0% on
  2022-26 internationals; settings k=32, regress 0.9, k_off 16). It never sees Frenx's picks.
- Until Liquipedia lists M8 rosters, a team's rating comes from its latest team under the same name (marked
  "team name match"). Teams last seen only at MSC/M-series carry the 'unknown' home offset, which is less reliable.
  Teams with no recent history are LOW (rating 0 = average). Rerun after the Mac updater refreshes the M8 page.
- Log picks before each match starts (UTC). Fill winner/score after. Then `python -I picks/score_picks.py <file>`.
