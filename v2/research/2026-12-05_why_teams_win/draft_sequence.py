"""R282: in-draft win probability along the REAL pick sequence, on likely draft-order maps (R277 + R280 verdicts).
Strength-free draft model (lower tiers cannot be linked to team ratings): blue-win logit = a + b*form + c*counter, where
after snake pick k (B1,R1,R2,B2,B3,R3,R4,B4,B5,R5) form = sum of logit shrunk hero rates over heroes known so far
(blue minus red) and counter = sum over known blue x red pairs of logit pair rate / 25. Stats walk-forward over all three
layers (core+extra+more, hero aliases, shrink 40/10, a day sees only earlier days). Coefficients per k fitted
leave-one-tournament-out. Report map LL gain vs side-only baseline at each k, as a share of the full-draft gain;
compare with R144 (random k heroes per side on the live model: 16/35/54/75%). Out: out_draft_sequence.json.
"""
import csv, json, math, collections, random
import numpy as np
from common import HERE
from draft_features import load_maps, lg, State
from hero_alias import canon_maps
D = HERE.parents[1] / 'data/multi_league'
LAYERS = [D / 'mac_update_2026-12-05/liquipedia_2026-12-05', D / 'mac_update_2026-12-06/liquipedia_extra',
          D / 'mac_update_2026-12-06b/liquipedia_more']
dt_ = {r['tournament'] for r in csv.DictReader(open(HERE / 'out_pick_order_check.csv', encoding='utf-8')) if r['verdict'].startswith('draft')}
dt_ |= {r['tournament'] for r in csv.DictReader(open(HERE / 'out_pick_order_layers.csv', encoding='utf-8')) if r['verdict'].startswith('draft')}
tour = {}
for S in LAYERS:
    for s in csv.DictReader(open(S / 'series.csv', encoding='utf-8')): tour[s['series_id']] = s['tournament']
allm = []; seen = set()
for S in LAYERS:
    for m in load_maps(S):
        k = (m['sid'], m['g'])
        if k not in seen: seen.add(k); allm.append(m)
allm = canon_maps(sorted(allm, key=lambda m: (m['day'], m['sid'], m['g'])))
SN = [('B', 0), ('R', 0), ('R', 1), ('B', 1), ('B', 2), ('R', 2), ('R', 3), ('B', 3), ('B', 4), ('R', 4)]
st = State(shrink=(40, 10, 3)); pend = []; cur = None; R = []
for m in allm:
    if m['day'] != cur:
        for p in pend: st.update(*p)
        pend = []; cur = m['day']
    if tour.get(m['sid']) in dt_ and m['side'] in ('blue', 'red'):
        bl, rd_ = (m['a'], m['b']) if m['side'] == 'blue' else (m['b'], m['a'])
        yb = m['y'] if m['side'] == 'blue' else 1 - m['y']
        hr = lambda h: lg(st.hero_rate(h, m['day'])[0]); pr = lambda x, z: lg(st.pair_rate(x, z, m['day'])[0])
        fb = [hr(h) for h in bl]; fr = [hr(h) for h in rd_]; P = [[pr(x, z) for z in rd_] for x in bl]
        feats = []
        for k in range(11):
            kb = sum(1 for s, i in SN[:k] if s == 'B'); kr = k - kb
            feats.append((sum(fb[:kb]) - sum(fr[:kr]), sum(P[i][j] for i in range(kb) for j in range(kr)) / 25))
        R.append(dict(t=tour[m['sid']], y=yb, f=feats))
    pend.append((m['a'], m['b'], m['y'], m['day']))
def fitlr(X, y, l2=1e-3):
    w = np.zeros(X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-X @ w)); g = X.T @ (p - y) + l2 * w; H = (X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return w
y = np.array([r['y'] for r in R], float); T = np.array([r['t'] for r in R])
def cv_ll(k):
    X = np.array([[1., *r['f'][k]] for r in R]) if k else np.ones((len(R), 1))
    out = np.zeros(len(R))
    for t in set(T):
        tr = T != t; w = fitlr(X[tr], y[tr]); out[~tr] = 1 / (1 + np.exp(-X[~tr] @ w))
    out = np.clip(out, 1e-6, 1 - 1e-6); return -(y * np.log(out) + (1 - y) * np.log(1 - out)), out
L = [cv_ll(k) for k in range(11)]
base = L[0][0].mean(); full = base - L[10][0].mean()
random.seed(3); idx = list(range(len(R)))
def boot(k):
    d = L[0][0] - L[k][0]; v = [];
    byt = collections.defaultdict(list)
    for i, t in enumerate(T): byt[t].append(i)
    ts = list(byt)
    for _ in range(500):
        s = [i for t in random.choices(ts, k=len(ts)) for i in byt[t]]; v.append(d[s].mean())
    v.sort(); return [round(v[12], 4), round(v[487], 4)]
res = dict(maps=len(R), tournaments=len(set(T)), blue_win=round(y.mean(), 3), base_ll=round(base, 4), full_gain=round(full, 4),
           full_ci=boot(10), acc_full=round(float(((L[10][1] > .5) == y).mean()), 3), acc_base=round(float(((L[0][1] > .5) == y).mean()), 3),
           steps=[dict(after=(['none'] + [f'{s}{i + 1}' for s, i in SN])[k], gain=round(base - L[k][0].mean(), 4),
                       share=round((base - L[k][0].mean()) / full, 2) if full > 0 else None) for k in range(11)],
           r144_random_k_share={1: .16, 2: .35, 3: .54, 4: .75})
(HERE / 'out_draft_sequence.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
