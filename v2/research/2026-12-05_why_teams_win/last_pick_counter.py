"""R288: last-pick counter value on likely draft-order maps (R277+R280). Counter pairs (blue hero x red hero, logit shrunk
pair win rate, walk-forward) split into (a) red's last pick R5 x blue's five (5 pairs), (b) blue's B4/B5 x red's first
four (8 pairs), (c) the other 12 pairs; each part a per-pair mean so coefficients compare per pair. Draft-only model
form + 3 parts vs form + single counter (leave-one-tournament-out, tournament bootstrap). Loader from flex_timing.py.
Out: out_last_pick_counter.json.
"""

import csv, json, math, collections, random
import numpy as np
import datetime as dt
from common import HERE
from draft_features import lg, State, Dec
from hero_alias import canon
D = HERE.parents[1] / 'data/multi_league'
LAYERS = [D / 'mac_update_2026-12-05/liquipedia_2026-12-05', D / 'mac_update_2026-12-06/liquipedia_extra',
          D / 'mac_update_2026-12-06b/liquipedia_more']
dt_ = {r['tournament'] for r in csv.DictReader(open(HERE / 'out_pick_order_check.csv', encoding='utf-8')) if r['verdict'].startswith('draft')}
dt_ |= {r['tournament'] for r in csv.DictReader(open(HERE / 'out_pick_order_layers.csv', encoding='utf-8')) if r['verdict'].startswith('draft')}
M = []; seen = set()
for S in LAYERS:
    ser = {s['series_id']: s for s in csv.DictReader(open(S / 'series.csv', encoding='utf-8'))}
    for m in csv.DictReader(open(S / 'maps.csv', encoding='utf-8')):
        s = ser.get(m['series_id']); k = (m['series_id'], m['game_number'])
        if not s or not s['date'] or m['winner'] not in ('1', '2') or k in seen: continue
        a = [canon(h.strip().casefold()) for h in m['team1_picks'].split('|') if h.strip()]
        b = [canon(h.strip().casefold()) for h in m['team2_picks'].split('|') if h.strip()]
        if len(a) != 5 or len(b) != 5: continue
        seen.add(k)
        bans = [canon(h.strip().casefold()) for h in (m['team1_bans'] + '|' + m['team2_bans']).split('|') if h.strip()]
        M.append(dict(day=dt.date.fromisoformat(s['date'][:10]).toordinal(), t=s['tournament'], a=a, b=b, bans=bans,
                      y=int(m['winner'] == '1'), side=m['team1_side'].lower(), ka=s['team1_key'], kb=s['team2_key'], sid=k))
M.sort(key=lambda m: (m['day'], m['sid']))
def rank(v): o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.] * len(v); [r.__setitem__(i, float(j)) for j, i in enumerate(o)]; return r
def spear(x, y):
    if len(set(y)) < 2: return 0.
    rx, ry = np.array(rank(x)), np.array(rank(y)); return float(np.corrcoef(rx, ry)[0, 1])
role_ct = collections.defaultdict(collections.Counter)
for m in M:
    if m['day'] >= 738521:
        for p in (m['a'], m['b']):
            for i, h in enumerate(p): role_ct[h][i] += 1
def ent(c):
    n = sum(c.values()); return -sum(v / n * math.log(v / n) for v in c.values() if v)
FLEX = {h: ent(c) for h, c in role_ct.items() if sum(c.values()) >= 20}
st = State(shrink=(40, 10, 3)); pres = Dec(90); tot = Dec(90); pend = []; cur = None; R = []; P = []
for m in M:
    if m['day'] != cur:
        for p in pend:
            st.update(p['a'], p['b'], p['y'], p['day']); tot.add('n', p['day'], 1)
            for h in set(p['a'] + p['b'] + p['bans']): pres.add(h, p['day'], 1)
        pend = []; cur = m['day']
    if m['t'] in dt_ and m['side'] in ('blue', 'red'):
        n = tot.get('n', m['day'])[1]
        if n > 50 and all(h in FLEX for h in m['a'] + m['b']):
            pr = lambda h: pres.get(h, m['day'])[1] / n
            bl, rd_ = (m['a'], m['b']) if m['side'] == 'blue' else (m['b'], m['a'])
            yb = m['y'] if m['side'] == 'blue' else 1 - m['y']
            for hs in (bl, rd_):
                for i, h in enumerate(hs): P.append((i, FLEX[h], pr(h)))
            fo = sum(lg(st.hero_rate(h, m['day'])[0]) for h in bl) - sum(lg(st.hero_rate(h, m['day'])[0]) for h in rd_)
            co = sum(lg(st.pair_rate(x, z, m['day'])[0]) for x in bl for z in rd_) / 25
            Q = [[lg(st.pair_rate(x, z, m['day'])[0]) for z in rd_] for x in bl]
            pa = sum(Q[i][4] for i in range(5)) / 5; pb = sum(Q[i][j] for i in (3, 4) for j in range(4)) / 8
            pc = sum(Q[i][j] for i in range(3) for j in range(4)) / 12
            R.append(dict(t=m['t'], y=yb, fo=fo, co=co, pa=pa, pb=pb, pc=pc))
    pend.append(m)
def fitlr(X, y, l2=1e-3):
    w = np.zeros(X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-X @ w)); g = X.T @ (p - y) + l2 * w; H = (X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return w
y = np.array([r['y'] for r in R], float); T = np.array([r['t'] for r in R])
X0 = np.array([[1., r['fo'], r['co']] for r in R]); X1 = np.array([[1., r['fo'], r['pa'], r['pb'], r['pc']] for r in R])
def cv(X):
    out = np.zeros(len(R))
    for t in set(T):
        tr = T != t; w = fitlr(X[tr], y[tr]); out[~tr] = 1 / (1 + np.exp(-X[~tr] @ w))
    out = np.clip(out, 1e-6, 1 - 1e-6); return -(y * np.log(out) + (1 - y) * np.log(1 - out))
L0, L1 = cv(X0), cv(X1); d = L1 - L0
byt = collections.defaultdict(list)
for i, t in enumerate(T): byt[t].append(i)
random.seed(5); ts = list(byt); bs = sorted(d[[i for t in random.choices(ts, k=len(ts)) for i in byt[t]]].mean() for _ in range(1000))
w1 = fitlr(X1, y); w0 = fitlr(X0, y)
bw = []
for _ in range(300):
    ii = [i for t in random.choices(ts, k=len(ts)) for i in byt[t]]; bw.append(fitlr(X1[ii], y[ii])[2:])
bw = np.array(bw)
res = dict(maps=len(R), tournaments=len(set(T)), ll_single_counter=round(float(L0.mean()), 4), ll_split=round(float(L1.mean()), 4),
           delta=round(float(d.mean()), 4), ci=[round(bs[25], 4), round(bs[974], 4)],
           coef_single_counter_per25=round(float(w0[2]), 3),
           coef_per_pair_mean=dict(R5_last=round(float(w1[2]), 3), B4B5_vs_first4=round(float(w1[3]), 3), other=round(float(w1[4]), 3)),
           coef_ci90=dict(R5_last=[round(float(np.quantile(bw[:, 0], .05)), 3), round(float(np.quantile(bw[:, 0], .95)), 3)],
                          B4B5_vs_first4=[round(float(np.quantile(bw[:, 1], .05)), 3), round(float(np.quantile(bw[:, 1], .95)), 3)],
                          other=[round(float(np.quantile(bw[:, 2], .05)), 3), round(float(np.quantile(bw[:, 2], .95)), 3)]),
           note='per-pair-mean coefs: a part with n pairs equals single counter (sum/25) when coef = n/25 * single coef; equal per-pair value means coef ratio 5:8:12.')
(HERE / 'out_last_pick_counter.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
