"""R294: pick-sequence weights WITH team strength. Core-layer MPL maps in likely draft-order tournaments (R277) that are in
the rolling test (out_rolling_predictions.csv, no hindsight). Strength = logit of map_p(ensemble series p, bo) for blue.
Map model: a + b*strength + form/counter on heroes known after snake pick k (k=0..10), leave-one-tournament-out.
Gain over strength-only per k and shares (compare R282 draft-only). Also R288 split (R5 x blue five / B4,B5 x red first
four / other, per-pair means) with strength. Hero stats walk-forward over core+extra+more (aliases, shrink 40/10).
Out: out_draft_sequence_strength.json.
"""
import csv, json, collections, random
import numpy as np
from common import HERE, events
from draft_features import load_maps, lg, State
from hero_alias import canon_maps
from live_states import map_p
D = HERE.parents[1] / 'data/multi_league'
LAYERS = [D / 'mac_update_2026-12-05/liquipedia_2026-12-05', D / 'mac_update_2026-12-06/liquipedia_extra',
          D / 'mac_update_2026-12-06b/liquipedia_more']
dt_ = {r['tournament'] for r in csv.DictReader(open(HERE / 'out_pick_order_check.csv', encoding='utf-8')) if r['verdict'].startswith('draft')}
E = {e['sid']: e for e in events()}
P = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
allm = []; seen = set(); core = set()
for li, S in enumerate(LAYERS):
    for m in load_maps(S):
        k = (m['sid'], m['g'])
        if k not in seen:
            seen.add(k); allm.append(m)
            if li == 0: core.add(k)
allm = canon_maps(sorted(allm, key=lambda m: (m['day'], m['sid'], m['g'])))
SN = [('B', 0), ('R', 0), ('R', 1), ('B', 1), ('B', 2), ('R', 2), ('R', 3), ('B', 3), ('B', 4), ('R', 4)]
st = State(shrink=(40, 10, 3)); pend = []; cur = None; R = []
for m in allm:
    if m['day'] != cur:
        for p in pend: st.update(*p)
        pend = []; cur = m['day']
    e = E.get(m['sid'])
    if (m['sid'], m['g']) in core and e and e['tournament'] in dt_ and m['sid'] in P and m['side'] in ('blue', 'red') and e['bo'] in (1, 3, 5, 7):
        p1 = min(max(map_p(P[m['sid']], e['bo']), 1e-4), 1 - 1e-4) if e['bo'] > 1 else min(max(P[m['sid']], 1e-4), 1 - 1e-4)
        blue1 = m['side'] == 'blue'
        bl, rd_ = (m['a'], m['b']) if blue1 else (m['b'], m['a']); yb = m['y'] if blue1 else 1 - m['y']
        s = lg(p1) if blue1 else -lg(p1)
        hr = lambda h: lg(st.hero_rate(h, m['day'])[0]); pr = lambda x, z: lg(st.pair_rate(x, z, m['day'])[0])
        fb = [hr(h) for h in bl]; fr = [hr(h) for h in rd_]; Q = [[pr(x, z) for z in rd_] for x in bl]
        feats = []
        for k in range(11):
            kb = sum(1 for sd, i in SN[:k] if sd == 'B'); kr = k - kb
            feats.append((sum(fb[:kb]) - sum(fr[:kr]), sum(Q[i][j] for i in range(kb) for j in range(kr)) / 25))
        split = (sum(Q[i][4] for i in range(5)) / 5, sum(Q[i][j] for i in (3, 4) for j in range(4)) / 8,
                 sum(Q[i][j] for i in range(3) for j in range(4)) / 12)
        R.append(dict(t=e['tournament'], y=yb, s=s, f=feats, sp=split))
    pend.append((m['a'], m['b'], m['y'], m['day']))
def fitlr(X, y, l2=1e-3):
    w = np.zeros(X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-X @ w)); g = X.T @ (p - y) + l2 * w; H = (X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return w
y = np.array([r['y'] for r in R], float); T = np.array([r['t'] for r in R])
def cv(X):
    o = np.zeros(len(R))
    for t in set(T):
        tr = T != t; w = fitlr(X[tr], y[tr]); o[~tr] = 1 / (1 + np.exp(-X[~tr] @ w))
    o = np.clip(o, 1e-6, 1 - 1e-6); return -(y * np.log(o) + (1 - y) * np.log(1 - o))
Xk = lambda k: np.array([[1., r['s'], *r['f'][k]] for r in R]) if k else np.array([[1., r['s']] for r in R])
L = [cv(Xk(k)) for k in range(11)]; base = L[0].mean(); full = base - L[10].mean()
byt = collections.defaultdict(list)
for i, t in enumerate(T): byt[t].append(i)
random.seed(4); ts = list(byt)
d = L[0] - L[10]; bs = sorted(d[[i for t in random.choices(ts, k=len(ts)) for i in byt[t]]].mean() for _ in range(1000))
Xs = np.array([[1., r['s'], r['f'][10][0], *r['sp']] for r in R]); ws = fitlr(Xs, y); w1 = fitlr(Xk(10), y)
bw = np.array([fitlr(Xs[ii], y[ii])[3:] for ii in ([i for t in random.choices(ts, k=len(ts)) for i in byt[t]] for _ in range(300))])
ds = cv(Xs) - L[10]
res = dict(maps=len(R), tournaments=sorted(set(T)), strength_only_ll=round(base, 4), full_draft_gain=round(full, 4),
           full_ci=[round(bs[25], 4), round(bs[974], 4)],
           steps=[dict(after=(['none'] + [f'{s}{i + 1}' for s, i in SN])[k], gain=round(base - L[k].mean(), 4),
                       share=round((base - L[k].mean()) / full, 2) if full > 0 else None) for k in range(11)],
           counter_coef_single=round(float(w1[3]), 3),
           split_per_pair_coefs=dict(R5_last=round(float(ws[3]), 3), B4B5_vs_first4=round(float(ws[4]), 3), other=round(float(ws[5]), 3)),
           split_equal_value_expect=[round(float(w1[3]) * n / 25, 3) for n in (5, 8, 12)],
           split_ci90=[[round(float(np.quantile(bw[:, j], .05)), 3), round(float(np.quantile(bw[:, j], .95)), 3)] for j in range(3)],
           split_vs_single_ll=round(float(ds.mean()), 4),
           compare_r282_draft_only_shares_B1_R5step=[.37, .28])
(HERE / 'out_draft_sequence_strength.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
