"""R289: pick denial on likely draft-order maps (R277+R280). Team comfort = decayed (365-day half-life) count of a team's
earlier picks of a hero (walk-forward, team keys per layer). Denial of a pick = log1p(opponent comfort) - log1p(own
comfort) of the hero taken. Blue's B2-B3 and red's R3-R4 (the middle pairs, after both sides have shown picks); variant
over all five picks. Does blue-minus-red denial predict the map beyond form+counters (draft-only, leave-one-tournament-
out, tournament bootstrap)? R119 tested denial by bans only. Loader from draft_discipline.py. Controls: team map volume (log1p decayed maps) and shrunk decayed win rate,
since comfort counts grow with games played and the draft-only model has no team strength. Out: out_pick_denial.json.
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
com = Dec(365); wins = Dec(365); st = State(shrink=(40, 10, 3)); pres = Dec(90); tot = Dec(90); pend = []; cur = None; R = []
for m in M:
    if m['day'] != cur:
        for p in pend:
            st.update(p['a'], p['b'], p['y'], p['day']); tot.add('n', p['day'], 1)
            for h in set(p['a'] + p['b'] + p['bans']): pres.add(h, p['day'], 1)
            for k_, hs_ in ((p['ka'], p['a']), (p['kb'], p['b'])):
                com.add((k_, '__maps__'), p['day'], 1)
                for h in hs_: com.add((k_, h), p['day'], 1)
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
            cm = lambda k_, h: math.log1p(com.get((k_, h), m['day'])[1])
            den = lambda hs, me, op, idx: sum(cm(op, hs[i]) - cm(me, hs[i]) for i in idx) / len(idx)
            dm = den(bl, kb_, kr_, (1, 2)) - den(rd_, kr_, kb_, (2, 3)); da = den(bl, kb_, kr_, range(5)) - den(rd_, kr_, kb_, range(5))
            opp_top = lambda hs, op, idx: sum(cm(op, hs[i]) > 0 for i in idx) / len(idx)
            own = lambda hs, me: sum(cm(me, h) for h in hs) / 5; opp = lambda hs, op: sum(cm(op, h) for h in hs) / 5
            vol = lambda k_: math.log1p(com.get((k_, '__maps__'), m['day'])[1])
            wr = lambda k_: lg((wins.get(k_, m['day'])[0] + 5) / (wins.get(k_, m['day'])[1] + 10))
            R.append(dict(t=m['t'], y=yb, fo=fo, co=co, dm=dm, da=da, own=own(bl, kb_) - own(rd_, kr_), opp=opp(bl, kr_) - opp(rd_, kb_),
                          vol=vol(kb_) - vol(kr_), wr=wr(kb_) - wr(kr_), ot=(opp_top(bl, kr_, (1, 2)) + opp_top(rd_, kb_, (2, 3))) / 2))
    pend.append(m)
def fitlr(X, y, l2=1e-3):
    w = np.zeros(X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-X @ w)); g = X.T @ (p - y) + l2 * w; H = (X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return w
y = np.array([r['y'] for r in R], float); T = np.array([r['t'] for r in R])
X0 = np.array([[1., r['fo'], r['co']] for r in R])
X0s = np.c_[X0, [[r['vol'], r['wr']] for r in R]]
def cv(X):
    out = np.zeros(len(R))
    for t in set(T):
        tr = T != t; w = fitlr(X[tr], y[tr]); out[~tr] = 1 / (1 + np.exp(-X[~tr] @ w))
    out = np.clip(out, 1e-6, 1 - 1e-6); return -(y * np.log(out) + (1 - y) * np.log(1 - out))
byt = collections.defaultdict(list)
for i, t in enumerate(T): byt[t].append(i)
random.seed(5); ts = list(byt); L0 = cv(X0); res = dict(maps=len(R), tournaments=len(set(T)), ll_base=round(float(L0.mean()), 4),
    share_mid_picks_opponent_had_played=round(float(np.mean([r['ot'] for r in R])), 3))
for nm_, keys in (('middle_picks', ['dm']), ('all_picks', ['da']), ('own_and_opp_comfort', ['own', 'opp']), ('strength_proxy_only', ['vol', 'wr']),
                  ('all_picks_plus_strength', ['vol', 'wr', 'da']), ('own_opp_plus_strength', ['vol', 'wr', 'own', 'opp'])):
    X1 = np.c_[X0, [[r[k] for k in keys] for r in R]]; d = cv(X1) - L0
    bs = sorted(d[[i for t in random.choices(ts, k=len(ts)) for i in byt[t]]].mean() for _ in range(1000))
    if 'strength' in nm_ and nm_ != 'strength_proxy_only':
        d = cv(X1) - cv(X0s); bs = sorted(d[[i for t in random.choices(ts, k=len(ts)) for i in byt[t]]].mean() for _ in range(1000))
        res[nm_ + '_vs_strength_proxy'] = dict(delta=round(float(d.mean()), 4), ci=[round(bs[25], 4), round(bs[974], 4)])
        d = cv(X1) - L0; bs = sorted(d[[i for t in random.choices(ts, k=len(ts)) for i in byt[t]]].mean() for _ in range(1000))
    res[nm_] = dict(delta=round(float(d.mean()), 4), ci=[round(bs[25], 4), round(bs[974], 4)], coef=[round(float(c), 3) for c in fitlr(X1, y)[3:]])
(HERE / 'out_pick_denial.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
