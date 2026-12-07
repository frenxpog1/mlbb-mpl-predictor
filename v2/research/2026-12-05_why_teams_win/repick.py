"""Round 174: same-hero re-pick inside a series. From the previous map of the same series (team1/team2 fixed per
series): rw = heroes a team re-picks after winning with them, rl = re-picked after losing with them, st = heroes a team
takes from the opponent who just beat it with them. Terms team1 minus team2, each alone and all three. Live map
model as adopted, rolling 2023-26, series bootstrap, tuning 2021-22, internationals 2022-26. Built from side_meta.py.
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
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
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
    feat[(m['sid'], m['g'])] = (f[0], f[1], conc_day[m['day']])
    pend.append((m['a'], m['b'], m['y'], m['day']))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
PK = {(m['sid'], m['g']): (set(m['a']), set(m['b']), m['y']) for m in core}
def rep(k):
    p = PK.get((k[0], k[1] - 1)); c = PK.get(k)
    if not p or not c: return (0, 0, 0)
    pa, pb, py = p; a, b, _ = c
    rw = (len(a & pa) if py == 1 else 0) - (len(b & pb) if py == 0 else 0)
    rl = (len(a & pa) if py == 0 else 0) - (len(b & pb) if py == 1 else 0)
    st = (len(a & pb) if py == 0 else 0) - (len(b & pa) if py == 1 else 0)
    return (rw, rl, st)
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
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], cc=rep(k), sd=sd, co=co))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
VARS = {'repick_win': [0], 'repick_loss': [1], 'stolen': [2], 'all3': [0, 1, 2]}
def Zf(var, mu=None):
    if var == 'base': return lambda x: x['z']
    return lambda x: x['z'] + [x['cc'][i] for i in VARS[var]]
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
    ids = list(by); rng = random.Random(174); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
out = {'n_maps': len(X), 'share_maps_with_repick_or_steal': round(float(np.mean([any(x['cc']) for x in X])), 3), 'mean_abs': [round(float(np.mean([abs(x['cc'][i]) for x in X])), 3) for i in range(3)]}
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
(HERE / 'out_repick.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
