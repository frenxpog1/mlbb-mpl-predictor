"""Round 112: game theory of drafting. No pick-order field exists (maps.csv: picks/bans only; picks in role order from
2023, round 14), so first-pick/last-pick value can't be measured directly (side = first pick was null in round 12).
Instead each locked draft is scored against the best response it could have made: for each role slot (pick position,
maps from 2023), hero value = logit hero form + mean logit counter rate vs the 5 opposing picks (draft_features State,
strict earlier days, shrink 40/10); alternatives = the 30 heroes most often picked in that slot before, minus all bans
and picks of the map. Gap = sum over slots of (best alternative value - picked value). Test: gap difference (A-B) as a
live map term on top of draft form/counter + stomp (stomp_robust rows), rolling by year 2024-26 (training from 2023)."""
import collections, json, math, datetime as dt
import numpy as np
from common import HERE
from draft_features import State, lg
from hero_alias import canon
import stomp_robust as S
from live_calibration import fit
EX = S.EXTRA; START = dt.date(2023, 1, 1).toordinal()
import csv
bans = {}
for snap in (S.SNAP, EX):
    for m in csv.DictReader(open(snap / 'maps.csv', encoding='utf-8')):
        bans[(m['series_id'], int(m['game_number']))] = [canon(h.strip().casefold()) for h in (m['team1_bans'] + '|' + m['team2_bans']).split('|') if h.strip()]
maps = S.allc; st = State(shrink=(40, 10, 3)); slot = [collections.Counter() for _ in range(5)]
F = {}; cur = None; pend = []
def val(h, opp, d): return lg(st.hero_rate(h, d)[0]) + sum(lg(st.pair_rate(h, y, d)[0]) for y in opp) / 5
for m in maps:
    d = m['day']
    if d != cur:
        for a, b, y, dd in pend:
            st.update(a, b, y, dd)
            if dd >= START:
                for i in range(5): slot[i][a[i]] += 1; slot[i][b[i]] += 1
        pend = []; cur = d
    if d >= START + 120:
        ex = set(m['a']) | set(m['b']) | set(bans.get((m['sid'], m['g']), []))
        gaps = []
        for mine, opp in ((m['a'], m['b']), (m['b'], m['a'])):
            g = 0.
            for i in range(5):
                pool = [h for h, _ in slot[i].most_common(30) if h not in ex]
                if not pool: continue
                best = max(val(h, opp, d) for h in pool); g += max(best - val(mine[i], opp, d), 0.)
            gaps.append(g)
        F[(m['sid'], m['g'])] = gaps
    pend.append((m['a'], m['b'], m['y'], d))
X = [x for x in S.X if x['year'] >= 2023 and (x['sid'][0], x['g']) in F]
for x in X: x['gap'] = F[(x['sid'][0], x['g'])]
def roll(Z):
    P = []
    for yr in (2024, 2025, 2026):
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P, [round(float(v), 4) for v in fit(np.array([Z(x) for x in X]), np.array([x['y'] for x in X]))]
base, cb = roll(lambda x: x['z'] + [x['d']]); gp, cg = roll(lambda x: x['z'] + [x['d'], x['gap'][0] - x['gap'][1]])
nod, _ = roll(lambda x: x['z'][:3] + [x['d']]); gnod, cgn = roll(lambda x: x['z'][:3] + [x['d'], x['gap'][0] - x['gap'][1]])
gl = [g for x in X for g in x['gap']]
won_more_gap = np.mean([(x['gap'][0] > x['gap'][1]) == (x['y'] == 0) for x in X if x['gap'][0] != x['gap'][1]])
out = dict(n_maps=len(X), gap_mean=round(float(np.mean(gl)), 3), gap_sd=round(float(np.std(gl)), 3),
           team_with_smaller_gap_won=round(float(won_more_gap), 4),
           gap_on_top_of_draft=dict(coefs_full=cg, **S.cmp(base, gp)), gap_without_draft_terms=dict(coefs_full=cgn, **S.cmp(nod, gnod)))
(HERE / 'out_draft_game.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
