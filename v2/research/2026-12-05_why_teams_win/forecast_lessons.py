"""Round 113: forecasting-competition lessons on the rolling predictions 2022-26 (tournament bootstrap vs ensemble).
(1) Extremizing (Satopaa et al. 2014; Baron et al. 2014): ensemble logit x a, a fitted on earlier years (pooled and per
league). (2) More, diverse members (M4/M5: combinations beat single methods): equal-weight logit mean of elo, eb_kalman
and kalman. (3) Robust combination: median of the three logits. (4) Logit-mean vs probability-mean of elo/eb_kalman."""
import collections, csv, json, math, random
import numpy as np
from common import HERE
R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv')))
lg = lambda p: math.log(min(max(p, 1e-6), 1 - 1e-6) / (1 - min(max(p, 1e-6), 1 - 1e-6))); sg = lambda x: 1 / (1 + math.exp(-x))
ll = lambda p, y: -math.log(p if y else 1 - p)
def fit_a(rows):
    best = min(np.arange(0.6, 1.61, 0.02), key=lambda a: sum(ll(sg(a * lg(float(r['ensemble']))), int(r['y'])) for r in rows)); return float(best)
T = [r for r in R if r['year'] >= '2022']; V = {}; A = {}
for name, pool in (('extremize_pooled', True), ('extremize_league', False)):
    P = []
    for r in T:
        k = (r['year'], '' if pool else r['league'])
        if k not in A: A[k] = fit_a([q for q in R if q['year'] < r['year'] and (pool or q['league'] == r['league'])])
        P.append(sg(A[k] * lg(float(r['ensemble']))))
    V[name] = P
L3 = lambda r: [lg(float(r[m])) for m in ('elo', 'eb_kalman', 'kalman')]
V['mean3'] = [sg(sum(L3(r)) / 3) for r in T]; V['median3'] = [sg(float(np.median(L3(r)))) for r in T]
V['probmean2'] = [(float(r['elo']) + float(r['eb_kalman'])) / 2 for r in T]
def cmp(P):
    by = collections.defaultdict(list)
    for r, p in zip(T, P): by[r['tournament']].append(ll(p, int(r['y'])) - ll(float(r['ensemble']), int(r['y'])))
    ts = list(by); rnd = random.Random(113); n = len(T)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    yrs = collections.defaultdict(list)
    for r, p in zip(T, P): yrs[r['year']].append(ll(p, int(r['y'])) - ll(float(r['ensemble']), int(r['y'])))
    return dict(dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())},
                acc=round(sum((p > .5) == int(r['y']) for r, p in zip(T, P)) / n, 4))
out = dict(n=len(T), ensemble_acc=round(sum((float(r['ensemble']) > .5) == int(r['y']) for r in T) / len(T), 4),
           extremize_factors={f'{k[0]}/{k[1]}': round(v, 2) for k, v in A.items()}, **{k: cmp(v) for k, v in V.items()})
(HERE / 'out_forecast_lessons.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
