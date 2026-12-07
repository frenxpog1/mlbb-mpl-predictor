"""Round 202: upset-rate persistence (regimes). Domestic rolling ensemble series 2021-26, favourite residual
r = y_fav - p_fav. For each series, m_W = mean residual of the same league's series in the previous W days
(W = 7, 14, 28; earlier days only). (1) correlation of r with m_W; (2) term o + b*m_W*sign(o), ridge-1, rolling
2023-26 (W chosen on 2021-22 tuning), series bootstrap."""
import collections, csv, json, math, random, datetime as dt
import numpy as np
from common import HERE, ll, events
ev = {e['sid']: e for e in events()}
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]; p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4); y = int(r['y']); f = p >= .5
    R.append(dict(y=y, p=p, o=math.log(p / (1 - p)), year=int(r['year']), lg=r['league'], d=dt.date.fromisoformat(e['day'][:10]).toordinal(),
                  res=(y if f else 1 - y) - (p if f else 1 - p)))
R.sort(key=lambda x: x['d']); bylg = collections.defaultdict(list)
for x in R: bylg[x['lg']].append(x)
for lg, xs in bylg.items():
    for x in xs:
        for W in (7, 14, 28):
            v = [z['res'] for z in xs if x['d'] - W <= z['d'] < x['d']]; x[f'm{W}'] = float(np.mean(v)) if len(v) >= 3 else 0.
R = [x for x in R if x['year'] >= 2021]; rng = random.Random(202)
def fit1(xs, k):
    b = 0.
    for _ in range(30):
        g = h = 0.
        for x in xs:
            v = x[k] * (1 if x['o'] >= 0 else -1); q = 1 / (1 + math.exp(-(x['o'] + b * v))); g += (x['y'] - q) * v; h += q * (1 - q) * v * v
        h += 1.; b += (g - b) / h
    return b
def roll(years, k):
    P = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr] or R[:1], k)
        P += [(x, 1 / (1 + math.exp(-(x['o'] + b * x[k] * (1 if x['o'] >= 0 else -1))))) for x in R if x['year'] == yr]
    return P
def cmp(P):
    d = [ll(p, x['y']) - ll(x['p'], x['y']) for x, p in P]; bs = sorted(np.mean([rng.choice(d) for _ in d]) for _ in range(2000))
    return dict(n=len(d), dLL=round(float(np.mean(d)), 5), ci=[round(float(bs[50]), 5), round(float(bs[1949]), 5)])
out = {'corr': {W: round(float(np.corrcoef([x['res'] for x in R], [x[f'm{W}'] for x in R])[0, 1]), 4) for W in (7, 14, 28)}}
out['tune_2022'] = {W: cmp(roll([2022], f'm{W}'))['dLL'] for W in (7, 14, 28)}
best = min(out['tune_2022'], key=out['tune_2022'].get); out['W'] = best
out['rolling_2023_26'] = cmp(roll(range(2023, 2027), f'm{best}')); out['rolling_all_W'] = {W: cmp(roll(range(2023, 2027), f'm{W}'))['dLL'] for W in (7, 14, 28)}
(HERE / 'out_upset_regime.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
