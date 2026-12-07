"""Round 271: intransitivity / style cycles beyond a 1-D rating.
(a) Triangle test: within each domestic tournament, the directed graph 'A beat B' (latest meeting) - count cyclic
    triangles vs 500 simulations where each series outcome is redrawn from its ensemble probability.
(b) Rolling blade-chest-style term: each team gets a 2-D vector v; extra logit = a*(v_i x v_j) (skew-symmetric, rank 2),
    fitted walk-forward within the tournament on residuals of the ensemble logit (L2 penalty lam), only on
    earlier series. lam chosen on 2021-22, tested 2023-26 per league; series bootstrap CI. Report only.
"""
import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, events, ll
EV = {e['sid']: e for e in events()}
rows = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = EV[r['sid']]
    if e['kind'] == 'international': continue
    rows.append(dict(sid=r['sid'], league=r['league'], year=int(r['year']), tour=e['tournament'], day=e['day'],
                     t1=e['teams'][0], t2=e['teams'][1], y=int(r['y']), p=float(r['ensemble'])))
pos = {sid: i for i, sid in enumerate(EV)}
rows.sort(key=lambda r: (r['day'], pos[r['sid']]))
T = collections.defaultdict(list)
for r in rows: T[r['tour']].append(r)
lg = lambda p: math.log(p / (1 - p))
# (a) triangles
def cycles(series, outcome):
    last = {}
    for r, y in zip(series, outcome):
        a, b = r['t1'], r['t2']; last[frozenset((a, b))] = (a, b) if y else (b, a)
    beat = collections.defaultdict(set)
    for w, l in last.values(): beat[w].add(l)
    teams = sorted({t for k in last for t in k}); c = 0
    for x, y_, z in itertools.combinations(teams, 3):
        if (y_ in beat[x] and z in beat[y_] and x in beat[z]) or (z in beat[x] and y_ in beat[z] and x in beat[y_]): c += 1
    return c
rng = random.Random(271); tri = {}
for L in ('MPL PH', 'MPL ID', 'MPL MY', 'MPL SG', 'all'):
    ts = [t for t, s in T.items() if s[0]['year'] >= 2023 and (L == 'all' or s[0]['league'] == L)]
    act = sum(cycles(T[t], [r['y'] for r in T[t]]) for t in ts)
    sims = [sum(cycles(T[t], [rng.random() < r['p'] for r in T[t]]) for t in ts) for _ in range(300)]
    sims.sort(); m = sum(sims) / len(sims)
    tri[L] = dict(tournaments=len(ts), actual=act, sim_mean=round(m, 1), sim_90=[sims[15], sims[284]],
                  p_ge=round(sum(s >= act for s in sims) / len(sims), 3))
# (b) blade-chest residual term
def fit(prev, lam, iters=150, lr=0.1):
    teams = sorted({t for r in prev for t in (r['t1'], r['t2'])}); ix = {t: i for i, t in enumerate(teams)}
    V = np.random.default_rng(len(prev)).normal(0, .1, (len(teams), 2))
    i1 = np.array([ix[r['t1']] for r in prev]); i2 = np.array([ix[r['t2']] for r in prev])
    base = np.array([lg(min(max(r['p'], 1e-4), 1 - 1e-4)) for r in prev]); y = np.array([r['y'] for r in prev], float)
    for _ in range(iters):
        a, b = V[i1], V[i2]; s = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
        q = 1 / (1 + np.exp(-np.clip(base + s, -30, 30))); g = (q - y) / len(prev)
        G = np.zeros_like(V)
        np.add.at(G, i1, g[:, None] * np.stack([b[:, 1], -b[:, 0]], 1))
        np.add.at(G, i2, g[:, None] * np.stack([-a[:, 1], a[:, 0]], 1))
        V -= lr * (G + lam * V / len(prev)); np.clip(V, -2, 2, out=V)
    return ix, V
def run(lam, years):
    out = []
    for t, s in T.items():
        if s[0]['year'] not in years: continue
        for k, r in enumerate(s):
            prev = s[:k]; p = r['p']
            if len(prev) >= 10:
                ix, V = fit(prev, lam)
                if r['t1'] in ix and r['t2'] in ix:
                    a, b = V[ix[r['t1']]], V[ix[r['t2']]]
                    p = 1 / (1 + math.exp(-max(-30, min(30, lg(min(max(r['p'], 1e-4), 1 - 1e-4)) + a[0] * b[1] - a[1] * b[0]))))
            out.append(dict(r, q=p))
    return out
tune = {lam: run(lam, {2021, 2022}) for lam in (1., 5., 20., 80.)}
tsc = {lam: round(sum(ll(x['q'], x['y']) - ll(x['p'], x['y']) for x in v) / len(v), 5) for lam, v in tune.items()}
best = min(tsc, key=tsc.get)
test = run(best, {2023, 2024, 2025, 2026})
def boot(xs):
    d = [ll(x['q'], x['y']) - ll(x['p'], x['y']) for x in xs]; r2 = random.Random(2711)
    bs = sorted(sum(r2.choice(d) for _ in d) / len(d) for _ in range(1000))
    acc = lambda k: sum((x[k] > .5) == x['y'] for x in xs) / len(xs) * 100
    return dict(n=len(xs), d_ll=round(sum(d) / len(d), 5), ci95=[round(bs[25], 5), round(bs[975], 5)],
                acc_ens=round(acc('p'), 1), acc_bc=round(acc('q'), 1))
res = dict(triangles_2023_26=tri, tune_2021_22=tsc, lam=best,
           test_2023_26={L: boot([x for x in test if L == 'all' or x['league'] == L]) for L in ('MPL PH', 'MPL ID', 'MPL MY', 'MPL SG', 'all')})
(HERE / 'out_intransitive.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
