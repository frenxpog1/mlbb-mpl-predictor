"""Round 209 (D1): luck ceilings with uncertainty. Same hindsight oracle as hindsight.py (Bradley-Terry on all other
maps of the same tournament, leave-one-series-out) for decided domestic series 2023-26. Cluster bootstrap over
tournaments (5,000 draws): 90% intervals for each league's ceiling accuracy and for the gap to the rolling ensemble;
pairwise league differences (is PH's ceiling credibly above ID's?)."""
import collections, csv, json, math
import numpy as np
from common import HERE, LEAGUES, events
import backtest as bt
from hindsight import bt_fit
ev = events(); ens = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))}
rows = collections.defaultdict(list)   # league -> (tournament, hind_correct, ens_correct)
for lg in LEAGUES:
    by_t = collections.defaultdict(list)
    for e in ev:
        if e['league'] == lg and e['kind'] == 'domestic' and e['day'][:4] >= '2023': by_t[e['tournament']].append(e)
    for t, ss in by_t.items():
        teams = sorted({x for e in ss for x in e['teams']})
        for e in ss:
            if e['s1'] == e['s2'] or e['sid'] not in ens: continue
            th = bt_fit([(o['teams'][0], o['teams'][1], int(w == 1)) for o in ss if o is not e for w in o['maps']], teams)
            q = bt.series_p(1 / (1 + math.exp(-(th[e['teams'][0]] - th[e['teams'][1]]))), e['bo']); y = e['s1'] > e['s2']
            rows[lg].append((t, int((q > .5) == y), int((ens[e['sid']] > .5) == y)))
rng = np.random.default_rng(209); B = 5000; boot = {}
out = {}
for lg, R in rows.items():
    ts = sorted({r[0] for r in R}); by = {t: np.array([(r[1], r[2]) for r in R if r[0] == t]) for t in ts}
    draws = []
    for _ in range(B):
        pick = rng.choice(len(ts), len(ts)); arr = np.vstack([by[ts[i]] for i in pick]); draws.append(arr.mean(axis=0))
    d = np.array(draws); boot[lg] = d[:, 0]
    a = np.array([(r[1], r[2]) for r in R]).mean(axis=0)
    out[lg] = dict(n=len(R), tournaments=len(ts), ceiling=round(float(a[0]), 3), ceiling_90=[round(float(np.quantile(d[:, 0], .05)), 3), round(float(np.quantile(d[:, 0], .95)), 3)],
                   model=round(float(a[1]), 3), gap=round(float(a[0] - a[1]), 3), gap_90=[round(float(np.quantile(d[:, 0] - d[:, 1], .05)), 3), round(float(np.quantile(d[:, 0] - d[:, 1], .95)), 3)])
L = list(rows); out['pairwise_ceiling_diff'] = {}
for i in range(len(L)):
    for j in range(i + 1, len(L)):
        diff = boot[L[i]] - boot[L[j]]
        out['pairwise_ceiling_diff'][f'{L[i]} - {L[j]}'] = dict(diff=round(float(np.mean(diff)), 3), ci90=[round(float(np.quantile(diff, .05)), 3), round(float(np.quantile(diff, .95)), 3)], p_le_0=round(float((diff <= 0).mean()), 3))
(HERE / 'out_ceiling_ci.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
