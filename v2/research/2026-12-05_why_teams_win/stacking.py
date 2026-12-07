"""Round 20: stacking the rating models (2026-12-05).
Inputs: round-3 rolling predictions (out_rolling_predictions.csv): own-league Elo, Kalman, EB-Kalman, each made
walk-forward with settings from earlier years. Stacker = logistic regression on their logits (+ league dummies in
one variant), fitted only on years before the test year (rolling), test 2021-26. Compared with the equal-weight
ensemble (mean logit of Elo and EB-Kalman). Tournament bootstrap; Holm over the variants.
"""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll

lg = lambda p: math.log(min(max(p, 1e-6), 1 - 1e-6) / (1 - min(max(p, 1e-6), 1 - 1e-6)))


def fit(Z, y, lam=1e-1):
    Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - lam * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
        b += np.linalg.solve(H, g)
    return b


R = [dict(r, y=int(r['y']), year=int(r['year'])) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))]
LG = sorted({r['league'] for r in R})
feats = {'stack 3 models': lambda r: [lg(float(r['elo'])), lg(float(r['kalman'])), lg(float(r['eb_kalman']))],
         'stack 3 models + league': lambda r: [lg(float(r['elo'])), lg(float(r['kalman'])), lg(float(r['eb_kalman']))] + [float(r['league'] == L) for L in LG[1:]],
         'stack 3 models x league': lambda r: sum(([lg(float(r[m])) * (r['league'] == L) for m in ('elo', 'kalman', 'eb_kalman')] for L in LG), [])}
res = collections.defaultdict(list)
for yr in range(2021, 2027):
    tr = [r for r in R if r['year'] < yr]; te = [r for r in R if r['year'] == yr]
    for name, f in feats.items():
        b = fit(np.array([f(r) for r in tr]), np.array([r['y'] for r in tr]))
        for r in te:
            p = 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(f(r))))); res[name].append(dict(t=r['tournament'], y=r['y'], p=p))
    for r in te: res['ensemble'].append(dict(t=r['tournament'], y=r['y'], p=float(r['ensemble'])))
out = dict(test='2021-26', models={})
cands = [k for k in res if k != 'ensemble']; pv = {}
for name, rows in res.items():
    o = dict(n=len(rows), acc=round(sum((r['p'] > .5) == r['y'] for r in rows) / len(rows), 4), ll=round(sum(ll(r['p'], r['y']) for r in rows) / len(rows), 4))
    if name != 'ensemble':
        by = collections.defaultdict(list)
        for a, b in zip(res['ensemble'], rows): by[a['t']].append(ll(b['p'], b['y']) - ll(a['p'], a['y']))
        rng = random.Random(20); ts = list(by)
        bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
        o['d_ll'] = round(sum(sum(v) for v in by.values()) / len(rows), 4); o['ci95'] = [round(bs[50], 4), round(bs[1950], 4)]
        pv[name] = 2 * min(sum(x <= 0 for x in bs), sum(x >= 0 for x in bs)) / len(bs)
    out['models'][name] = o
order = sorted(pv, key=pv.get)
for i, k in enumerate(order): out['models'][k]['p_holm'] = round(min(1, pv[k] * (len(order) - i)), 3)
(HERE / 'out_stacking.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
