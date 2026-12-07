"""R319 league-specific draft weights (built from R308/R304 meta_predator_prey.py; pressure disabled). R304: hero meta as predator-prey. Counter-pressure of a hero at day d = sum over currently rising heroes j (14-day
minus 60-day decayed pick share > 1 pt) of rise_j x logit shrunk pair rate(hero vs j), walk-forward on core+extra layers
(as draft_timing.py). Team pressure = sum over its 5 heroes; feature = team1 minus team2. Added to the adopted live map
model z=[map prior, score diff, side, form, counter, stomp]; rolling 2023-26 (train 2021-prior years), series bootstrap.
Out: out_meta_predator_prey.json.
"""

import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, lg, SNAP, State, Dec
from live_calibration import fit
from hero_alias import canon_maps
from intl_name_link import NL
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
ev = events(); E = {e['sid']: e for e in ev}
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
st = State(shrink=(40, 10, 3)); feat = {}; pend = []; cur = None
S14, S60 = Dec(14), Dec(60)
VAR_SUB = {}
def subsets(m):
    r = random.Random(hash((m['sid'], m['g'])) & 0xffffffff); a, b = m['a'], m['b']; o = {}
    for k in (1, 2, 3, 4):
        o['rand%d' % k] = (r.sample(a, min(k, len(a))), r.sample(b, min(k, len(b))))
    if len(a) == 5 and len(b) == 5:
        for j in range(5): o['drop_slot%d' % (j + 1)] = (a[:j] + a[j + 1:], b[:j] + b[j + 1:])
    return o
def pressure(hs, d):
    n14 = S14.get('__n__', d)[1]; n60 = S60.get('__n__', d)[1]
    if n14 < 20 or n60 < 50: return 0.
    rise = {h: S14.get(h, d)[1] / n14 - S60.get(h, d)[1] / n60 for h in HEROES}
    top = [h for h, r in rise.items() if r > 0.01]
    return sum(sum(rise[j] * lg(st.pair_rate(h, j, d)[0]) for j in top if j != h) for h in hs)
HEROES = set()
for m in allc:
    if m['day'] != cur:
        for p in pend:
            st.update(*p); S14.add('__n__', p[3], 1); S60.add('__n__', p[3], 1)
            for h in p[0] + p[1]: S14.add(h, p[3], 1); S60.add(h, p[3], 1); HEROES.add(h)
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day'])
    pr = 0.
    feat[(m['sid'], m['g'])] = (f[0], f[1], pr)
    pend.append((m['a'], m['b'], m['y'], m['day']))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try: mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
def rows(sid, e, mpp, year):
    out = []; mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0; lastw = None
    for i, w in enumerate(e['maps']):
        k = (sid, i + 1)
        if sa >= need or sb >= need: break
        if k in feat:
            d = dur.get((sid, i)) if i else None
            dm = (-1 if lastw == 1 else 1) * max(0., (16 - d) / 4) if d and lastw is not None else 0.
            fo, co, pr = feat[k]; sd = side.get(k, 0)
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], pr=pr, day=e['day'], lg=e['league']))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
import datetime
assert datetime.date(2023, 1, 1).toordinal() == 738521
def roll(Z, rows):
    P = []
    for yr in range(2023, 2027):
        tr = [x for x in rows if x['year'] < yr and x['year'] >= 2021]
        b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in rows if x['year'] == yr]
    return P, b
def cmp(A, B):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = ll(pb, x['y']) - ll(pa, x['y']); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rng = random.Random(304); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})


LGS = ['MPL PH', 'MPL ID', 'MPL MY', 'MPL SG']
def fitp(Z, y, lam, k0):
    Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1]); L = np.zeros(len(b)); L[:] = 1e-2; L[1 + k0:] = lam
    for _ in range(40):
        p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - L * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + np.diag(L)
        b += np.linalg.solve(H, g)
    return b
def zi(x):
    z = list(x['z']); ex = []
    for l in LGS: d = float(x['lg'] == l); ex += [x['z'][3] * d, x['z'][4] * d]
    return z + ex
def rollp(rows, lam, years):
    P = []; B = None
    for yr in years:
        tr = [x for x in rows if 2019 <= x['year'] < yr] if years[0] < 2023 else [x for x in rows if 2021 <= x['year'] < yr]
        B = fitp(np.array([zi(x) for x in tr]), np.array([x['y'] for x in tr], float), lam, 6)
        P += [(x, 1 / (1 + math.exp(-(B[0] + B[1:] @ np.array(zi(x)))))) for x in rows if x['year'] == yr]
    return P, B
def rollbase(rows, years):
    P = []
    for yr in years:
        tr = [x for x in rows if 2019 <= x['year'] < yr] if years[0] < 2023 else [x for x in rows if 2021 <= x['year'] < yr]
        b = fit(np.array([x['z'] for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x['z']))))) for x in rows if x['year'] == yr]
    return P
LL = lambda P: float(np.mean([ll(p, x['y']) for x, p in P]))
tb = rollbase(X, [2021, 2022]); tune = {lam: round(LL(rollp(X, lam, [2021, 2022])[0]) - LL(tb), 5) for lam in (1, 10, 100, 1000)}
lam = min(tune, key=tune.get)
B0 = rollbase(X, [2023, 2024, 2025, 2026]); P1, B1 = rollp(X, lam, [2023, 2024, 2025, 2026])
wts = {}
for i, l in enumerate(LGS):
    wts[l] = dict(form=round(float(B1[4] + B1[7 + 2 * i]), 3), counter=round(float(B1[5] + B1[8 + 2 * i]), 3), n_test=sum(1 for x, _ in P1 if x['lg'] == l))
_, Bfree = rollp(X, 1e-2, [2026])
free = {l: dict(form=round(float(Bfree[4] + Bfree[7 + 2 * i]), 3), counter=round(float(Bfree[5] + Bfree[8 + 2 * i]), 3)) for i, l in enumerate(LGS)}
out = dict(rows=len([x for x in X if x['year'] >= 2023]), tuning_dLL_by_lambda=tune, lam=lam, league_vs_pooled=cmp(B0, P1),
           pooled_last_fold=dict(form=round(float(B1[4]), 3), counter=round(float(B1[5]), 3)), league_weights_shrunk=wts, league_weights_unshrunk_train_to_2025=free)
(HERE / 'out_league_draft_weights.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
