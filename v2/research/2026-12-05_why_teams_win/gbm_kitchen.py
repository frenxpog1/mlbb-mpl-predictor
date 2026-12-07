"""Round 42: kitchen-sink machine learning (2026-12-06).
Gradient boosting (sklearn HistGradientBoosting, shallow, strong regularisation) and an L2 logistic on every
pre-series feature available: rolling model logits (Elo, Kalman, EB-Kalman, ensemble), round-3 features (meta fit,
meta win rate, pool, rest, back-to-back, form, international experience), series played this tournament by each team
(min/max), best-of, phase, league one-hot, team1 flag history. Rolling: train on all earlier years (all 4 leagues),
test year Y (2019-26). Compared with the ensemble by log loss, tournament bootstrap.
"""
import collections, csv, json, math, random
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from common import HERE, LEAGUES, events, ll
import features_test as ft
lg = lambda p: math.log(max(1e-6, min(1 - 1e-6, p)) / (1 - max(1e-6, min(1 - 1e-6, p))))
ev = events(); R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
F = ft.compute(ev)
cnt = collections.Counter(); rows = []
for e in ev:
    if e['sid'] in R and e['s1'] != e['s2']:
        r = R[e['sid']]; f = F.get(e['sid'], {k: 0. for k in ft.FEATS})
        na, nb = cnt[e['teams'][0]], cnt[e['teams'][1]]
        x = [lg(float(r[k])) for k in ('elo', 'kalman', 'eb_kalman', 'ensemble')] + [f[k] for k in ft.FEATS] + \
            [min(na, nb), max(na, nb), na - nb, e['bo'], float(r['phase'] == 'late')] + [float(e['league'] == L) for L in LEAGUES]
        rows.append(dict(t=e['tournament'], yr=int(e['day'][:4]), y=int(e['s1'] > e['s2']), p=float(r['ensemble']), x=x))
    for t in e['teams']: cnt[t] += 1
X = np.array([r['x'] for r in rows]); Y = np.array([r['y'] for r in rows]); yr = np.array([r['yr'] for r in rows])
pg = np.zeros(len(rows)); pl = np.zeros(len(rows)); test = np.zeros(len(rows), bool)
for Yr in range(2019, 2027):
    tr, te = yr < Yr, yr == Yr
    if te.sum() == 0 or tr.sum() < 200: continue
    g = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.03, max_iter=200, min_samples_leaf=40, l2_regularization=1.0, random_state=42)
    g.fit(X[tr], Y[tr]); pg[te] = g.predict_proba(X[te])[:, 1]
    mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9
    l = LogisticRegression(C=0.5, max_iter=2000); l.fit((X[tr] - mu) / sd, Y[tr]); pl[te] = l.predict_proba((X[te] - mu) / sd)[:, 1]
    test |= te
V = [dict(r, g=pg[i], l=pl[i]) for i, r in enumerate(rows) if test[i]]
def cmp(k):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(r[k], r['y']) - ll(r['p'], r['y']))
    rng = random.Random(42); ts = list(by)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(d_ll=round(sum(sum(v) for v in by.values()) / len(V), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)],
                acc=round(sum((r[k] > .5) == r['y'] for r in V) / len(V), 4))
out = dict(n=len(V), ensemble_acc=round(sum((r['p'] > .5) == r['y'] for r in V) / len(V), 4),
           ensemble_ll=round(sum(ll(r['p'], r['y']) for r in V) / len(V), 4), gbm=cmp('g'), logistic=cmp('l'))
(HERE / 'out_gbm_kitchen.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
