"""R293 strength-controlled rerun (team map volume + shrunk decayed win rate in base and test). R287: flex-pick timing on likely draft-order maps (R277+R280). Flex = entropy of a hero's role-slot distribution in
2023+ role-ordered pick lists (>=20 picks). Per team-map: mean flex of the team's first two picks (early flex hides roles).
Does blue-minus-red early flex predict the map beyond form+counters (draft-only, leave-one-tournament-out, tournament
bootstrap)? And do flex heroes go earlier at equal presence (OLS of within-team pick position on standardized flex and
presence)? Loader copied from draft_discipline.py (R286). Out: out_flex_timing_sc.json.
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
vol_ = Dec(365); wins = Dec(365); st = State(shrink=(40, 10, 3)); pres = Dec(90); tot = Dec(90); pend = []; cur = None; R = []; P = []
for m in M:
    if m['day'] != cur:
        for p in pend:
            st.update(p['a'], p['b'], p['y'], p['day']); tot.add('n', p['day'], 1)
            for h in set(p['a'] + p['b'] + p['bans']): pres.add(h, p['day'], 1)
            wins.add(p['ka'], p['day'], p['y']); wins.add(p['kb'], p['day'], 1 - p['y'])
        pend = []; cur = m['day']
    if m['t'] in dt_ and m['side'] in ('blue', 'red'):
        n = tot.get('n', m['day'])[1]
        if n > 50 and all(h in FLEX for h in m['a'] + m['b']):
            pr = lambda h: pres.get(h, m['day'])[1] / n
            bl, rd_, kb_, kr_ = (m['a'], m['b'], m['ka'], m['kb']) if m['side'] == 'blue' else (m['b'], m['a'], m['kb'], m['ka'])
            yb = m['y'] if m['side'] == 'blue' else 1 - m['y']
            for hs in (bl, rd_):
                for i, h in enumerate(hs): P.append((i, FLEX[h], pr(h)))
            fo = sum(lg(st.hero_rate(h, m['day'])[0]) for h in bl) - sum(lg(st.hero_rate(h, m['day'])[0]) for h in rd_)
            co = sum(lg(st.pair_rate(x, z, m['day'])[0]) for x in bl for z in rd_) / 25
            ef = lambda hs: (FLEX[hs[0]] + FLEX[hs[1]]) / 2
            vl = lambda k_: math.log1p(wins.get(k_, m['day'])[1]); wr = lambda k_: lg((wins.get(k_, m['day'])[0] + 5) / (wins.get(k_, m['day'])[1] + 10))
            R.append(dict(t=m['t'], y=yb, fo=fo, co=co, sv=vl(kb_) - vl(kr_), sw=wr(kb_) - wr(kr_), f=ef(bl) - ef(rd_)))
    pend.append(m)
def fitlr(X, y, l2=1e-3):
    w = np.zeros(X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-X @ w)); g = X.T @ (p - y) + l2 * w; H = (X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return w
y = np.array([r['y'] for r in R], float); T = np.array([r['t'] for r in R])
X0 = np.array([[1., r['fo'], r['co'], r['sv'], r['sw']] for r in R]); X1 = np.c_[X0, [r['f'] for r in R]]
def cv(X):
    out = np.zeros(len(R))
    for t in set(T):
        tr = T != t; w = fitlr(X[tr], y[tr]); out[~tr] = 1 / (1 + np.exp(-X[~tr] @ w))
    out = np.clip(out, 1e-6, 1 - 1e-6); return -(y * np.log(out) + (1 - y) * np.log(1 - out))
L0, L1 = cv(X0), cv(X1); d = L1 - L0
byt = collections.defaultdict(list)
for i, t in enumerate(T): byt[t].append(i)
random.seed(5); ts = list(byt); bs = sorted(d[[i for t in random.choices(ts, k=len(ts)) for i in byt[t]]].mean() for _ in range(1000))
A = np.array(P); Z = np.c_[np.ones(len(A)), (A[:, 1] - A[:, 1].mean()) / A[:, 1].std(), (A[:, 2] - A[:, 2].mean()) / A[:, 2].std()]
beta = np.linalg.lstsq(Z, A[:, 0], rcond=None)[0]
fl = np.array(list(FLEX.values()))
res = dict(maps=len(R), tournaments=len(set(T)), heroes_with_flex=len(FLEX), flex_mean=round(float(fl.mean()), 3), flex_max=round(float(fl.max()), 3),
           ll_base=round(float(L0.mean()), 4), ll_with_early_flex=round(float(L1.mean()), 4), delta=round(float(d.mean()), 4), ci=[round(bs[25], 4), round(bs[974], 4)],
           coef_early_flex_full=round(float(fitlr(X1, y)[5]), 3),
           pick_position_ols_per_sd=dict(flex=round(float(beta[1]), 3), presence=round(float(beta[2]), 3)),
           note='pick position 0-4 within team; negative = earlier. Flex from 2023+ role lists applied to 2020-22 maps.')
(HERE / 'out_flex_timing_sc.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
