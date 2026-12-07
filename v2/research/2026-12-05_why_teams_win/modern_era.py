"""Round 149: robustness - hero stats from the modern era only. Hero form and counter stats rebuilt from maps on or after
2022-01-01 (variant 'from2022') or 2023-01-01 ('from2023') only (core+extra, earlier days only as before), replacing the
adopted all-history stats in the live map model. Rolling 2023-26 (the 2023 fold trains on 2021-22 rows whose modern
stats are thin or empty), series bootstrap; internationals 2022-26."""
import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, lg, SNAP, State
from live_calibration import fit
from hero_alias import canon_maps
from intl_name_link import NL
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
ev = events(); E = {e['sid']: e for e in ev}
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
st = State(shrink=(40, 10, 3)); feat = {}; pend = []; cur = None
import datetime
C22, C23 = datetime.date(2022, 1, 1).toordinal(), datetime.date(2023, 1, 1).toordinal()
s22, s23 = State(shrink=(40, 10, 3)), State(shrink=(40, 10, 3))
for m in allc:
    if m['day'] != cur:
        for p in pend:
            st.update(*p)
            if p[3] >= C22: s22.update(*p)
            if p[3] >= C23: s23.update(*p)
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day'])
    f22 = s22.features(m['a'], m['b'], m['day']); f23 = s23.features(m['a'], m['b'], m['day'])
    feat[(m['sid'], m['g'])] = (f[0], f[1], {'from2022': f22[:2], 'from2023': f23[:2]})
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
            fo, co, cc = feat[k]; sd = side.get(k, 0)
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], alt=cc))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
VARS = {'from2022': 1, 'from2023': 2}
def Zf(var, mu=None):
    if var == 'base': return lambda x: x['z']
    def Z(x):
        z = list(x['z']); z[3], z[4] = x['alt'][var]; return z
    return Z
def roll(var, years=range(2023, 2027), data=None):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; Z = Zf(var)
        b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P
def cmp(A, B):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = ll(pb, x['y']) - ll(pa, x['y']); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rng = random.Random(149); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
out = {'n_maps': len(X)}
base = roll('base')
for v in VARS: out[v] = cmp(base, roll(v))
for v in VARS: out[v + '_2024_26_only'] = cmp(roll('base', range(2024, 2027)), roll(v, range(2024, 2027)))
mu = None
fb = {v: fit(np.array([Zf(v, mu)(x) for x in X]), np.array([x['y'] for x in X])) for v in ['base'] + list(VARS)}
out['full_coefs'] = {v: [round(float(c), 3) for c in b] for v, b in fb.items()}
eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); I = []
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2022' and e['bo'] in (3, 5, 7) and e['s1'] != e['s2']:
            I += rows(e['sid'], e, eng.predict(e), int(e['day'][:4]))
    for e in g: eng.update(e)
pr = lambda b, Z, x: 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))
IA = [(x, pr(fb['base'], Zf('base', mu), x)) for x in I]
out['intl_2022_26'] = {v: cmp(IA, [(x, pr(fb[v], Zf(v, mu), x)) for x in I]) for v in VARS}
(HERE / 'out_modern_era.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
