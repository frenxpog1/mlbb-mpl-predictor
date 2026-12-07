"""Round 115: lane matchups as a unit. From 2023 picks are listed in role order (slot i = role i, ~90%, round 14).
Lane rate = decayed (365-day) win rate of hero x in slot i vs hero y in the opposing slot i, shrunk with k pseudo-games
(k 10/20/40); feature = sum over slots of logit(lane rate). Strict earlier days; core+extra maps, canon names.
Live map term on top of draft form + team-wide counters + stomp (stomp_robust rows), rolling 2024-26 trained on
2023+; plus without the team-wide counters (does lane replace them?)."""
import json, math, datetime as dt
import numpy as np
from common import HERE
from draft_features import Dec, lg
import stomp_robust as S
from live_calibration import fit
START = dt.date(2023, 1, 1).toordinal(); KS = (10, 20, 40)
lane = Dec(365); F = {}; cur = None; pend = []
for m in S.allc:
    d = m['day']
    if d != cur:
        for a, b, y, dd in pend:
            for i in range(5): lane.add((i, a[i], b[i]), dd, y); lane.add((i, b[i], a[i]), dd, 1 - y)
        pend = []; cur = d
    if d >= START + 120:
        vals = []
        for k in KS:
            s = 0.
            for i in range(5):
                w, g = lane.get((i, m['a'][i], m['b'][i]), d); s += lg((w + k) / (g + 2 * k))
            vals.append(s)
        F[(m['sid'], m['g'])] = vals
    if d >= START: pend.append((m['a'], m['b'], m['y'], d))
X = [x for x in S.X if x['year'] >= 2023 and (x['sid'][0], x['g']) in F]
for x in X: x['ln'] = F[(x['sid'][0], x['g'])]
def roll(Z):
    P = []
    for yr in (2024, 2025, 2026):
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P, [round(float(v), 4) for v in fit(np.array([Z(x) for x in X]), np.array([x['y'] for x in X]))]
base, _ = roll(lambda x: x['z'] + [x['d']]); out = dict(n=len(X))
for j, k in enumerate(KS):
    P, c = roll(lambda x, j=j: x['z'] + [x['d'], x['ln'][j]]); out[f'lane_k{k}_on_top'] = dict(coef=c, **S.cmp(base, P))
noc, _ = roll(lambda x: x['z'][:4] + [x['d']])  # form only, no team-wide counter
for j, k in enumerate(KS):
    P, c = roll(lambda x, j=j: x['z'][:4] + [x['d'], x['ln'][j]]); out[f'lane_k{k}_instead_of_counters_vs_formonly'] = dict(coef=c, **S.cmp(noc, P))
out['team_counters_vs_formonly'] = S.cmp(noc, base)
(HERE / 'out_lanes.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
