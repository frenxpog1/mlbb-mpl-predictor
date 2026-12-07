"""Round 22: how fast does the model learn a season? (2026-12-05)
For every rolling-test series (ensemble, 2019-26), k = fewer of the two teams' earlier series in this tournament.
Per k-bin: model accuracy/log loss vs the hindsight limit (season Bradley-Terry fitted on all OTHER series of the
tournament, leave-one-series-out; hindsight_local.fit). The gap per bin shows where the remaining error lives.
"""
import collections, csv, json, math
import numpy as np
from common import HERE, events, ll
import backtest as bt
from hindsight_local import fit

ev = events(); E = {e['sid']: e for e in ev}
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
by_t = collections.defaultdict(list)
for e in ev:
    if e['sid'] in R: by_t[e['tournament']].append(e)
cells = collections.defaultdict(lambda: dict(n=0, acc_m=0, ll_m=0., acc_h=0, ll_h=0.))
for t, ss in by_t.items():
    teams = sorted({x for e in ss for x in e['teams']}); idx = {x: i for i, x in enumerate(teams)}
    seen = collections.Counter()
    for e in ss:
        k = min(seen[e['teams'][0]], seen[e['teams'][1]])
        A, B, Y, W = [], [], [], []
        for o in ss:
            if o is e: continue
            for m in o['maps']: A.append(idx[o['teams'][0]]); B.append(idx[o['teams'][1]]); Y.append(m == 1); W.append(1.)
        th = fit(np.array(A), np.array(B), np.array(Y, float), np.array(W), len(teams))
        q = bt.series_p(1 / (1 + math.exp(-(th[idx[e['teams'][0]]] - th[idx[e['teams'][1]]]))), e['bo'])
        p = float(R[e['sid']]['ensemble']); y = int(R[e['sid']]['y'])
        b = '0' if k == 0 else '1-2' if k <= 2 else '3-5' if k <= 5 else '6+'
        c = cells[b]; c['n'] += 1; c['acc_m'] += (p > .5) == y; c['ll_m'] += ll(p, y); c['acc_h'] += (q > .5) == y; c['ll_h'] += ll(q, y)
        for x in e['teams']: seen[x] += 1
out = {b: dict(n=c['n'], model_acc=round(c['acc_m'] / c['n'], 3), hindsight_acc=round(c['acc_h'] / c['n'], 3),
               gap_pts=round(100 * (c['acc_h'] - c['acc_m']) / c['n'], 1), model_ll=round(c['ll_m'] / c['n'], 4), hindsight_ll=round(c['ll_h'] / c['n'], 4))
       for b, c in sorted(cells.items(), key=lambda kv: ['0', '1-2', '3-5', '6+'].index(kv[0]))}
(HERE / 'out_learning_speed.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
