"""Round 146: shrink each hero's form toward its role-class win rate instead of 50%. Role class = the hero's modal
slot in Liquipedia's role-ordered pick lists (from 2023; earlier days use whatever slots were seen so far), learned
from earlier days only. Role-class rate = decayed (90-day) win rate of all picks in that class. Form for hero h =
logit((w_h + 2*s*r_class) / (g_h + 2*s)) with s = 40 (current shrink, prior r_class instead of 0.5). Live map model as
adopted; rolling 2023-26, series bootstrap; internationals 2022-26. Also reports how far class rates sit from 50%."""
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
slots = collections.defaultdict(collections.Counter); cls = Dec(90); dev = []
def hclass(h): return slots[h].most_common(1)[0][0] if slots[h] else None
def crate(c, d):
    if c is None: return 0.5
    w, g = cls.get(c, d); return (w + 50) / (g + 100)
def role_form(a, b, d):
    def f(hs):
        t = 0.
        for h in hs:
            w, g = st.hero.get(h, d); r = crate(hclass(h), d); t += lg((w + 40 * 2 * r) / (g + 80))
        return t
    return f(a) - f(b)
for m in allc:
    if m['day'] != cur:
        for p in pend:
            st.update(*p[:4])
            for hs, wn in ((p[0], p[2]), (p[1], 1 - p[2])):
                for j, h in enumerate(hs):
                    if p[3] >= 738521: slots[h][j] += 1
                    c = hclass(h)
                    if c is not None: cls.add(c, p[3], wn)
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day'])
    rf = role_form(m['a'], m['b'], m['day'])
    if m['day'] >= 738521: dev += [abs(crate(c, m['day']) - .5) for c in range(5)]
    lowg = min(st.hero.get(h, m['day'])[1] for h in m['a'] + m['b'])
    feat[(m['sid'], m['g'])] = (f[0], f[1], (rf, lowg))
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
            if cc[0] is None: continue
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], rf=cc[0], low=cc[1] < 20))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
VARS = {'role_prior': 1}
def Zf(var, mu=None):
    if var == 'base': return lambda x: x['z']
    def Z(x):
        z = list(x['z']); z[3] = x['rf']; return z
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
    ids = list(by); rng = random.Random(146); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
out = {'n_maps': len(X), 'class_rate_abs_dev_from_50': dict(mean=round(float(np.mean(dev)), 4), p90=round(float(np.quantile(dev, .9)), 4)), 'maps_with_low_sample_hero_2023_26': sum(1 for x in X if x['year'] >= 2023 and x['low'])}
out['tune_2021_22'] = {v: cmp(roll('base', range(2021, 2023)), roll(v, range(2021, 2023)))['dLL'] for v in VARS}
base = roll('base')
for v in VARS:
    rv = roll(v); out[v] = cmp(base, rv)
    out[v + '_low_sample_maps'] = cmp([p for p in base if p[0]['low']], [p for p in rv if p[0]['low']])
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
(HERE / 'out_role_shrink.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
