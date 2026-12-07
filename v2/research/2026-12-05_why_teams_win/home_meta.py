"""Round 164 (Frenx-style): own-league meta comfort at internationals. For each map, per league pick counts over the
previous 90 days (domestic maps of that league only, core+extra, earlier days). hm = mean own-league pick share of
team1's 5 heroes (team1's home league) minus the same for team2 (its home league). Added to the live map model as
adopted; fitted on domestic rolling rows (hm on domestic maps = same league for both teams, i.e. a pure 'popular
heroes' term), tested on internationals 2022-26 (and a domestic rolling check). Built from side_meta.py.
--- original docstring of the template: Round 138: side x meta concentration. Meta concentration per day = share of all picks taken by the 10 most-picked
heroes over the previous 60 days (core+extra, earlier days only), standardised on the training years. Terms: side
(team1 blue = +1, red = -1, already in the model) x concentration, and side x counter (blue picks first, so its picks
can be countered more). Live map model as adopted (pre-series map logit, score, side, form, counter, stomp); rolling
2023-26 (tuning view 2021-22), series bootstrap; internationals 2022-26."""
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
win = collections.deque(); LC = collections.defaultdict(collections.Counter); LT = collections.Counter()
HOME = {e['sid']: e.get('homes') for e in ev}
def share(lgname, hs):
    t = LT[lgname]
    return sum(LC[lgname][h] for h in hs) / t if t else 0.
for m in allc:
    if m['day'] != cur:
        for p in pend:
            st.update(*p[:4]); lgn = p[4]
            if lgn: win.append((p[3], lgn, p[0] + p[1])); LC[lgn].update(p[0] + p[1]); LT[lgn] += 10
        while win and win[0][0] < m['day'] - 90:
            d0, lgn, hs = win.popleft(); LC[lgn].subtract(hs); LT[lgn] -= 10
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day'])
    ev_ = E.get(m['sid']); hm_ = HOME.get(m['sid']) if ev_ else None
    if ev_ and hm_ and all(hm_): hmv = share(hm_[0], m['a']) - share(hm_[1], m['b'])
    else: hmv = 0.
    feat[(m['sid'], m['g'])] = (f[0], f[1], hmv)
    dl = ev_['league'] if ev_ and ev_['kind'] == 'domestic' else None
    pend.append((m['a'], m['b'], m['y'], m['day'], dl))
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
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], cc=cc, sd=sd, co=co))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
VARS = {'home_meta': 1}
def Zf(var, mu=None):
    if var == 'base': return lambda x: x['z']
    m = mu if mu is not None else (0.5, 0.1)
    def Z(x):
        t = []
        t.append((x['cc'] - m[0]) / m[1])
        return x['z'] + t
    return Z
def roll(var, years=range(2023, 2027), data=None):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; Z = Zf(var, (np.mean([x['cc'] for x in tr]), np.std([x['cc'] for x in tr])))
        b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P
def cmp(A, B):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = ll(pb, x['y']) - ll(pa, x['y']); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rng = random.Random(164); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
out = {'n_maps': len(X)}
out['tune_2021_22'] = {v: cmp(roll('base', range(2021, 2023)), roll(v, range(2021, 2023)))['dLL'] for v in VARS}
base = roll('base')
for v in VARS: out[v] = cmp(base, roll(v))
mu = (np.mean([x['cc'] for x in X]), np.std([x['cc'] for x in X]))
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
(HERE / 'out_home_meta.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
# intl-specific: does home-meta diff explain residuals of the base model on international maps? (base fit on domestic)
hmz = np.array([(x['cc'] - mu[0]) / mu[1] for x, _ in IA]); res = np.array([x['y'] - p for x, p in IA]); pp = np.array([p for _, p in IA])
q = np.quantile(hmz, [1 / 3, 2 / 3])
out['intl_resid_by_tercile'] = {n: dict(n=int(m.sum()), win=round(float(np.mean([x['y'] for (x, _), k in zip(IA, m) if k])), 3), pred=round(float(pp[m].mean()), 3))
    for n, m in (('low', hmz <= q[0]), ('mid', (hmz > q[0]) & (hmz <= q[1])), ('high', hmz > q[1]))}
# leave-one-tournament-out coefficient on intl maps (offset = base logit)
tour = [E[x['sid']]['tournament'] for x, _ in IA]; off = np.log(pp / (1 - pp)); Y = np.array([x['y'] for x, _ in IA])
def f1(idx):
    b = 0.
    for _ in range(30):
        qq = 1 / (1 + np.exp(-(off[idx] + b * hmz[idx]))); g = np.sum((Y[idx] - qq) * hmz[idx]) - b; h = np.sum(qq * (1 - qq) * hmz[idx] ** 2) + 1; b += g / h
    return b
P2 = np.empty(len(IA)); bs_ = {}
for t in set(tour):
    tr = np.array([u != t for u in tour]); b = f1(tr); bs_[t] = round(float(b), 3); P2[~tr] = 1 / (1 + np.exp(-(off[~tr] + b * hmz[~tr])))
out['intl_loto'] = cmp(IA, [(x, float(p)) for (x, _), p in zip(IA, P2)]); out['intl_loto_coefs'] = bs_
out['intl_full_coef'] = round(float(f1(np.ones(len(IA), bool))), 3)
(HERE / 'out_home_meta.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: out[k] for k in ('intl_resid_by_tercile', 'intl_loto', 'intl_full_coef')}, indent=1))
