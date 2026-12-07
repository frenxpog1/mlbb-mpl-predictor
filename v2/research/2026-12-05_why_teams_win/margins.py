"""Round 111: reframed targets. (a) Exact series score (Bo3/Bo5/Bo7, domestic, rolling ensemble 2022-26): independent
maps at the series-implied map chance q vs beta-mixed q (overdispersion, concentration kappa fitted on 2019-21) vs
'momentum' (map chance after a win shifted by +delta logit, fitted 2019-21). Log loss of the exact-score outcome and
calibration of the sweep rate. (b) Map length (core maps.csv minutes): rolling linear model by year with |map logit|,
league, both teams' pace (mean of their previous maps' minutes, 180-day window, shrunk to league mean with 10 maps);
R2 on 2022-26. Does pace difference predict the map winner beyond the map logit? (rolling logistic, series bootstrap)."""
import collections, csv, json, math, random, datetime as dt
import numpy as np
from scipy.stats import beta as B
from common import HERE, events
from live_states import map_p
from draft_features import SNAP
from live_calibration import fit
ev = events(); E = {e['sid']: e for e in ev}
R = [r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv')) if E[r['sid']]['bo'] in (3, 5, 7) and E[r['sid']]['maps']]
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
def score_dist(q, need, delta=0.):
    # probability of each final (a, b) with map chance shifted by delta after each map win by that team (momentum)
    out = collections.defaultdict(float)
    def go(a, b, last, pr):
        if a == need or b == need: out[(a, b)] += pr; return
        qq = q if last is None else sg(lg(q) + (delta if last == 1 else -delta))
        go(a + 1, b, 1, pr * qq); go(a, b + 1, 0, pr * (1 - qq))
    go(0, 0, None, 1.); return out
G = np.linspace(0.005, 0.995, 199)
def mix_dist(q, need, kappa):
    w = B.pdf(G, kappa * q, kappa * (1 - q)); w /= w.sum(); out = collections.defaultdict(float)
    for g, wi in zip(G, w):
        for k, v in score_dist(g, need).items(): out[k] += wi * v
    return out
X = []
for r in R:
    e = E[r['sid']]; need = e['bo'] // 2 + 1; a = b = 0
    for w in e['maps']:
        if a == need or b == need: break
        a += w == 1; b += w != 1
    if a != need and b != need: continue
    X.append(dict(year=int(r['year']), need=need, q=map_p(float(r['ensemble']), e['bo']), s=(a, b), t=r['tournament']))
LL = lambda d, s: -math.log(max(d.get(s, 0.), 1e-9))
tr = [x for x in X if x['year'] <= 2021]; te = [x for x in X if x['year'] >= 2022]
grid_k = (5, 10, 20, 40, 80, 160); grid_d = (-0.3, -0.15, 0., 0.15, 0.3)
tk = {k: np.mean([LL(mix_dist(x['q'], x['need'], k), x['s']) for x in tr]) for k in grid_k}
td = {d: np.mean([LL(score_dist(x['q'], x['need'], d), x['s']) for x in tr]) for d in grid_d}
kb, db = min(tk, key=tk.get), min(td, key=td.get)
base = [LL(score_dist(x['q'], x['need']), x['s']) for x in te]; mixd = [LL(mix_dist(x['q'], x['need'], kb), x['s']) for x in te]; momd = [LL(score_dist(x['q'], x['need'], db), x['s']) for x in te]
def boot(a, b):
    by = collections.defaultdict(float); bn = collections.Counter()
    for x, u, v in zip(te, a, b): by[x['t']] += v - u; bn[x['t']] += 1
    T = list(by); rnd = random.Random(111); n = len(te)
    bs = sorted(sum(by[t] for t in c) / sum(bn[t] for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(d=round(sum(by.values()) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
b3 = [x for x in te if x['need'] == 2]
sweep_pred = np.mean([score_dist(x['q'], 2)[(2, 0)] + score_dist(x['q'], 2)[(0, 2)] for x in b3]); sweep_act = np.mean([x['s'] in ((2, 0), (0, 2)) for x in b3])
out = dict(n_test=len(te), tune_kappa={str(k): round(v, 4) for k, v in tk.items()}, tune_delta={str(k): round(v, 4) for k, v in td.items()}, kappa=kb, delta=db,
           base_ll=round(float(np.mean(base)), 4), mix_vs_base=boot(base, mixd), momentum_vs_base=boot(base, momd),
           bo3_sweep=dict(n=len(b3), predicted=round(float(sweep_pred), 3), actual=round(float(sweep_act), 3)))
print(json.dumps(out, indent=1), flush=True)
# (b) map length
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try: mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
Rm = {r['sid']: r for r in R}; org = lambda t: t.split('|', 1)[1]
hist = collections.defaultdict(list); lgm = collections.defaultdict(list); M = []
D = lambda s: dt.date.fromisoformat(s[:10]).toordinal()
for e in ev:
    d0 = D(e['day']); new = []
    for i, w in enumerate(e['maps'], 1):
        du = dur.get((e['sid'], i))
        if not du or du <= 3: continue
        L = e['league']; lm = np.mean(lgm[L][-400:]) if lgm[L] else 17.
        def pace(t):
            h = [x for dd, x in hist[org(t)] if d0 - dd <= 180]; return (sum(h) + 10 * lm) / (len(h) + 10)
        if e['sid'] in Rm:
            r = Rm[e['sid']]; q = map_p(float(r['ensemble']), e['bo'])
            M.append(dict(sid=e['sid'], year=int(r['year']), league=L, gap=abs(lg(q)), z=lg(q), pa=pace(e['teams'][0]), pb=pace(e['teams'][1]), lm=lm, y=int(w == 1), du=du))
        new.append(du)
    for du in new:
        lgm[e['league']].append(du)
        for t in e['teams']: hist[org(t)].append((d0, du))
LEAG = sorted({m['league'] for m in M})
feat = lambda m: [m['gap'], m['pa'] + m['pb'], m['lm']] + [int(m['league'] == l) for l in LEAG[1:]]
r2 = {}; pred = []
for yr in range(2022, 2027):
    trn = [m for m in M if m['year'] < yr]; tst = [m for m in M if m['year'] == yr]
    Xa = np.array([[1] + feat(m) for m in trn]); b, *_ = np.linalg.lstsq(Xa, np.array([m['du'] for m in trn]), rcond=None)
    pred += [(m, float(np.array([1] + feat(m)) @ b)) for m in tst]
y = np.array([m['du'] for m, _ in pred]); p = np.array([v for _, v in pred]); lm_only = np.array([m['lm'] for m, _ in pred])
out['map_length'] = dict(n=len(pred), mean_min=round(float(y.mean()), 2), sd=round(float(y.std()), 2), r2=round(float(1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()), 3),
                         r2_league_mean_only=round(float(1 - ((y - lm_only) ** 2).sum() / ((y - y.mean()) ** 2).sum()), 3),
                         full_coefs=[round(float(v), 3) for v in np.linalg.lstsq(np.array([[1] + feat(m) for m in M]), np.array([m['du'] for m in M]), rcond=None)[0][:4]])
def roll(Z):
    P = []
    for yr in range(2022, 2027):
        trn = [m for m in M if m['year'] < yr]; b = fit(np.array([Z(m) for m in trn]), np.array([m['y'] for m in trn]))
        P += [(m, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(m)))))) for m in M if m['year'] == yr]
    return P
A_, B_ = roll(lambda m: [m['z']]), roll(lambda m: [m['z'], m['pa'] - m['pb']])
ll = lambda p, y: -math.log(p if y else 1 - p); by = collections.defaultdict(list)
for (m, a), (_, b) in zip(A_, B_): by[m['sid']].append(ll(b, m['y']) - ll(a, m['y']))
ids = list(by); rnd = random.Random(1111); n = sum(map(len, by.values()))
bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rnd.choice(ids) for _ in ids] for _ in range(2000)))
out['pace_predicts_winner'] = dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                                   coef=[round(float(v), 4) for v in fit(np.array([[m['z'], m['pa'] - m['pb']] for m in M]), np.array([m['y'] for m in M]))])
(HERE / 'out_margins.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: out[k] for k in ('map_length', 'pace_predicts_winner')}, indent=1))
