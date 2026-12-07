"""Round 137: hero flex value. Picks are listed in role order from 2023 (~90%), so each hero's slot distribution
(decayed counts per pick slot, 180-day half-life, core+extra, strictly earlier days) gives a flex score = normalised
entropy of its slot shares (0 = one role, 1 = all five). Terms: mean flex of a team's 5 picks (A-B) and flex x counter
(A-B flex times the counter feature). Live map model as adopted (pre-series map logit, score, side, form, counter,
stomp). Only maps from 2023 on; leave-one-year-out within 2023-26 (fit on the other three years), series bootstrap;
internationals 2023-26 with coefficients fitted on all domestic 2023-26 maps."""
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
import datetime as _dt
st = State(shrink=(40, 10, 3)); feat = {}; pend = []; cur = None
slot = collections.defaultdict(lambda: Dec(180)); D23 = _dt.date(2023, 1, 1).toordinal()
def flex(h, d):
    c = np.array([slot[h].get(k, d)[1] for k in range(5)])
    if c.sum() < 3: return 0.5
    p = c / c.sum(); p = p[p > 0]; return float(-(p * np.log(p)).sum() / math.log(5))
for m in allc:
    if m['day'] != cur:
        for a, b, y, d in pend:
            st.update(a, b, y, d)
            if d >= D23:
                for hs in (a, b):
                    for k, h in enumerate(hs): slot[h].add(k, d, 1)
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day'])
    if m['day'] >= D23:
        fx = np.mean([flex(h, m['day']) for h in m['a']]) - np.mean([flex(h, m['day']) for h in m['b']])
        feat[(m['sid'], m['g'])] = (f[0], f[1], fx)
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
            fo, co, fx = feat[k]
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, side.get(k, 0), fo, co, dm], fx=fx, fxc=fx * co))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
VARS = {'flex': ['fx'], 'flex_x_counter': ['fxc'], 'both': ['fx', 'fxc']}
def Zf(var, mu=None):
    return (lambda x: x['z']) if var == 'base' else (lambda x: x['z'] + [x[k] for k in VARS[var]])
def roll(var, years=range(2023, 2027), data=None):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] != yr and x['year'] >= 2023]; Z = Zf(var)
        b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P
def cmp(A, B):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = ll(pb, x['y']) - ll(pa, x['y']); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rng = random.Random(137); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
out = {'n_maps': len(X)}
base = roll('base')
for v in VARS: out[v] = cmp(base, roll(v))
mu = None
fb = {v: fit(np.array([Zf(v, mu)(x) for x in X if x['year'] >= 2023]), np.array([x['y'] for x in X if x['year'] >= 2023])) for v in ['base'] + list(VARS)}
out['full_coefs'] = {v: [round(float(c), 3) for c in b] for v, b in fb.items()}
eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); I = []
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2023' and e['bo'] in (3, 5, 7) and e['s1'] != e['s2']:
            I += rows(e['sid'], e, eng.predict(e), int(e['day'][:4]))
    for e in g: eng.update(e)
pr = lambda b, Z, x: 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))
IA = [(x, pr(fb['base'], Zf('base', mu), x)) for x in I]
out['intl_2023_26'] = {v: cmp(IA, [(x, pr(fb[v], Zf(v, mu), x)) for x in I]) for v in VARS}
(HERE / 'out_hero_flex.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
