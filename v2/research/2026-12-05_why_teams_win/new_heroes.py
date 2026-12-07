"""Round 166: brand-new heroes in pro play. First appearance of each hero in any drafted map (core+extra+more
layers). new30/new60 = number of team1 heroes within 30/60 days of their first pro appearance minus team2's. If new
heroes are released strong, the 50% shrink prior in hero form is too low and the term is positive. Live map model as
adopted, rolling 2023-26, series bootstrap; tuning view 2021-22; internationals 2022-26. Built from side_meta.py.
--- template docstring: Round 138: side x meta concentration. Meta concentration per day = share of all picks taken by the 10 most-picked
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
MORE = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
first = {}
for m in canon_maps(sorted(core + load_maps(EXTRA) + load_maps(MORE), key=lambda m: m['day'])):
    for h in m['a'] + m['b']: first.setdefault(h, m['day'])
st = State(shrink=(40, 10, 3)); feat = {}; pend = []; cur = None
win = collections.deque(); cnt = collections.Counter(); conc_day = {}
for m in allc:
    if m['day'] != cur:
        for p in pend:
            st.update(*p); win.append((p[3], p[0] + p[1])); cnt.update(p[0] + p[1])
        while win and win[0][0] < m['day'] - 60:
            d0, hs = win.popleft(); cnt.subtract(hs)
        tot = sum(v for v in cnt.values() if v > 0)
        conc_day[m['day']] = sum(v for _, v in cnt.most_common(10)) / tot if tot else 0.
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day'])
    nw = lambda hs, W: sum(m['day'] - first[h] < W for h in hs)
    feat[(m['sid'], m['g'])] = (f[0], f[1], (nw(m['a'], 30) - nw(m['b'], 30), nw(m['a'], 60) - nw(m['b'], 60), nw(m['a'] + m['b'], 60)))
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
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], cc=cc, sd=sd, co=co))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
VARS = {'new30': 0, 'new60': 1}
def Zf(var, mu=None):
    if var == 'base': return lambda x: x['z']
    m = mu if mu is not None else (0.5, 0.1)
    def Z(x):
        t = []
        t.append(x['cc'][VARS[var]])
        return x['z'] + t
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
    ids = list(by); rng = random.Random(166); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
out = {'n_maps': len(X), 'maps_with_new60_hero': sum(x['cc'][2] > 0 for x in X), 'heroes_first_seen_2023_26': sum(d >= 738521 for d in first.values())}
out['tune_2021_22'] = {v: cmp(roll('base', range(2021, 2023)), roll(v, range(2021, 2023)))['dLL'] for v in VARS}
base = roll('base')
for v in VARS: out[v] = cmp(base, roll(v))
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
(HERE / 'out_new_heroes.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
