"""R293 strength-controlled rerun (team map volume + shrunk decayed win rate in base and test). R286: draft discipline on likely draft-order maps (R277 + R280). Per team and map, adherence = -Spearman(own pick
position 1..5, as-of-date hero presence), presence = decayed (90-day half-life) share of earlier maps where the hero was
picked or banned (all layers, walk-forward, a day sees earlier days only). High adherence = took the most contested heroes
first. Does blue-minus-red adherence predict the map beyond the draft-only form+counter model (R282 setup, leave-one-
tournament-out, tournament bootstrap)? Team trait: split-half (odd vs even maps within team-tournament) correlation.
Out: out_draft_discipline_sc.json.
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
vol_ = Dec(365); wins = Dec(365); st = State(shrink=(40, 10, 3)); pres = Dec(90); tot = Dec(90); pend = []; cur = None; R = []
for m in M:
    if m['day'] != cur:
        for p in pend:
            st.update(p['a'], p['b'], p['y'], p['day']); tot.add('n', p['day'], 1)
            for h in set(p['a'] + p['b'] + p['bans']): pres.add(h, p['day'], 1)
            wins.add(p['ka'], p['day'], p['y']); wins.add(p['kb'], p['day'], 1 - p['y'])
        pend = []; cur = m['day']
    if m['t'] in dt_ and m['side'] in ('blue', 'red'):
        n = tot.get('n', m['day'])[1]
        if n > 50:
            pr = lambda h: pres.get(h, m['day'])[1] / n
            bl, rd_, kb_, kr_ = (m['a'], m['b'], m['ka'], m['kb']) if m['side'] == 'blue' else (m['b'], m['a'], m['kb'], m['ka'])
            yb = m['y'] if m['side'] == 'blue' else 1 - m['y']
            adh = lambda hs: -spear(list(range(5)), [pr(h) for h in hs])
            fo = sum(lg(st.hero_rate(h, m['day'])[0]) for h in bl) - sum(lg(st.hero_rate(h, m['day'])[0]) for h in rd_)
            co = sum(lg(st.pair_rate(x, z, m['day'])[0]) for x in bl for z in rd_) / 25
            vl = lambda k_: math.log1p(wins.get(k_, m['day'])[1]); wr = lambda k_: lg((wins.get(k_, m['day'])[0] + 5) / (wins.get(k_, m['day'])[1] + 10))
            R.append(dict(t=m['t'], y=yb, fo=fo, co=co, sv=vl(kb_) - vl(kr_), sw=wr(kb_) - wr(kr_), ab=adh(bl), ar=adh(rd_), kb=kb_, kr=kr_))
    pend.append(m)
def fitlr(X, y, l2=1e-3):
    w = np.zeros(X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-X @ w)); g = X.T @ (p - y) + l2 * w; H = (X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return w
y = np.array([r['y'] for r in R], float); T = np.array([r['t'] for r in R])
X0 = np.array([[1., r['fo'], r['co'], r['sv'], r['sw']] for r in R]); X1 = np.c_[X0, [r['ab'] - r['ar'] for r in R]]
def cv(X):
    out = np.zeros(len(R))
    for t in set(T):
        tr = T != t; w = fitlr(X[tr], y[tr]); out[~tr] = 1 / (1 + np.exp(-X[~tr] @ w))
    out = np.clip(out, 1e-6, 1 - 1e-6); return -(y * np.log(out) + (1 - y) * np.log(1 - out))
L0, L1 = cv(X0), cv(X1); d = L1 - L0
byt = collections.defaultdict(list)
for i, t in enumerate(T): byt[t].append(i)
random.seed(5); ts = list(byt); bs = sorted(d[[i for t in random.choices(ts, k=len(ts)) for i in byt[t]]].mean() for _ in range(1000))
wfull = fitlr(X1, y)
# raw: blue win rate by adherence diff tercile
ad = X1[:, 3]; q = np.quantile(ad, [1 / 3, 2 / 3])
terc = {lab: round(float(y[m_].mean()), 3) for lab, m_ in (('low', ad <= q[0]), ('mid', (ad > q[0]) & (ad <= q[1])), ('high', ad > q[1]))}
# team trait split-half
TT = collections.defaultdict(list)
for r in R: TT[(r['t'], r['kb'])].append(r['ab']); TT[(r['t'], r['kr'])].append(r['ar'])
xs, ys = [], []
for v in TT.values():
    if len(v) >= 10: xs.append(np.mean(v[0::2])); ys.append(np.mean(v[1::2]))
res = dict(maps=len(R), tournaments=len(set(T)), mean_adherence=round(float(np.mean([r['ab'] for r in R] + [r['ar'] for r in R])), 3),
           ll_base=round(float(L0.mean()), 4), ll_with_adherence=round(float(L1.mean()), 4), delta=round(float(d.mean()), 4),
           ci=[round(bs[25], 4), round(bs[974], 4)], coef_adherence_full=round(float(wfull[5]), 3), blue_win_by_adherence_diff_tercile=terc,
           team_trait_split_half_r=round(float(np.corrcoef(xs, ys)[0, 1]), 3), team_tournaments=len(xs))
(HERE / 'out_draft_discipline_sc.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
