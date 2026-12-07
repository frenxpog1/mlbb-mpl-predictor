"""Round 134: uncertainty-aware draft term. The adopted live model uses fixed weights on hero form and counters
(after global shrinkage 40/10). Here the weights may depend on how much evidence a map's draft has:
  nh = log1p(mean decayed games of the 10 picked heroes), np = log1p(mean decayed games of the 25 hero pairs);
terms added: form*nh_c, counter*np_c (centred on the training mean), plus nh_c, np_c main effects (variant 'full').
Live map model as adopted (pre-series map logit, score, side, form, counter, stomp); rolling 2023-26, series
bootstrap; tuning view 2021-22; internationals 2022-26 with domestic-fit coefficients."""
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
for m in allc:
    if m['day'] != cur:
        for p in pend: st.update(*p)
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day'])
    gh = np.mean([st.hero.get(h, m['day'])[1] for h in m['a'] + m['b']])
    gp = np.mean([st.pair.get((x, y), m['day'])[1] for x in m['a'] for y in m['b']])
    feat[(m['sid'], m['g'])] = (f[0], f[1], math.log1p(gh), math.log1p(gp))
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
            fo, co, nh, npp = feat[k]
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, side.get(k, 0), fo, co, dm], fo=fo, co=co, nh=nh, np=npp))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
def Zf(var, mu):
    def Z(x):
        a, b = x['nh'] - mu[0], x['np'] - mu[1]
        if var == 'base': return x['z']
        if var == 'interact': return x['z'] + [x['fo'] * a, x['co'] * b]
        if var == 'full': return x['z'] + [x['fo'] * a, x['co'] * b, a, b]
    return Z
def roll(var, years=range(2023, 2027), data=None):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; mu = (np.mean([x['nh'] for x in tr]), np.mean([x['np'] for x in tr])); Z = Zf(var, mu)
        b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P
def cmp(A, B):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = ll(pb, x['y']) - ll(pa, x['y']); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rng = random.Random(134); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
out = {'n_maps': len(X)}
out['tune_2021_22'] = {v: cmp(roll('base', range(2021, 2023)), roll(v, range(2021, 2023)))['dLL'] for v in ('interact', 'full')}
base = roll('base')
for v in ('interact', 'full'): out[v] = cmp(base, roll(v))
mu = (np.mean([x['nh'] for x in X]), np.mean([x['np'] for x in X]))
fb = {v: fit(np.array([Zf(v, mu)(x) for x in X]), np.array([x['y'] for x in X])) for v in ('base', 'interact', 'full')}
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
out['intl_2022_26'] = {v: cmp(IA, [(x, pr(fb[v], Zf(v, mu), x)) for x in I]) for v in ('interact', 'full')}
(HERE / 'out_draft_uncertainty.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
