"""Round 142: can the locked draft predict map length (pace)? Each hero's pace = decayed (half-life 180 days), shrunk
(k=20 pseudo-maps) average of map-minute residuals (minutes minus the running mean), from earlier days only, core+extra
maps that have durations in core. Map pace = mean over the 10 picked heroes. Part A: rolling 2023-26 linear regression
of minutes on [strength gap |map logit|, draft pace] vs strength gap only (R2, MAE). Part B: does predicted pace change
who wins? Terms added to the adopted live map model: pace x pre-series map logit (does a fast draft amplify the
favourite?) and pace x counter. Series bootstrap; internationals 2022-26."""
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
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try: mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
HL, KP = 180., 20.; HP = collections.defaultdict(lambda: [0., 0., None]); gm = [0., 0.]
def hval(h, day):
    a = HP[h]
    if a[2] is None: return 0.
    f = 0.5 ** ((day - a[2]) / HL); return a[0] * f / (a[1] * f + KP)
def hadd(h, r, day):
    a = HP[h]; f = 0.5 ** ((day - a[2]) / HL) if a[2] is not None else 0.
    a[0] = a[0] * f + r; a[1] = a[1] * f + 1; a[2] = day
for m in allc:
    if m['day'] != cur:
        for p in pend:
            st.update(*p[:4])
            if p[4] is not None:
                mu = gm[0] / gm[1] if gm[1] else p[4]; r = p[4] - mu
                for h in p[0] + p[1]: hadd(h, r, p[3])
                gm[0] += p[4]; gm[1] += 1
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day'])
    hs = m['a'] + m['b']; pace = sum(hval(h, m['day']) for h in hs) / len(hs) if hs else 0.
    feat[(m['sid'], m['g'])] = (f[0], f[1], pace, gm[0] / gm[1] if gm[1] else 15.)
    pend.append((m['a'], m['b'], m['y'], m['day'], dur.get((m['sid'], m['g']))))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
def rows(sid, e, mpp, year):
    out = []; mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0; lastw = None
    for i, w in enumerate(e['maps']):
        k = (sid, i + 1)
        if sa >= need or sb >= need: break
        if k in feat:
            d = dur.get((sid, i)) if i else None
            dm = (-1 if lastw == 1 else 1) * max(0., (16 - d) / 4) if d and lastw is not None else 0.
            fo, co, pc, gmu = feat[k]; sd = side.get(k, 0)
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], pc=pc, mp=mp, co=co, mins=dur.get(k), gmu=gmu))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
VARS = {'pace_x_logit': 1, 'pace_x_counter': 2, 'both': 3}
def Zf(var, mu=None):
    if var == 'base': return lambda x: x['z']
    m = mu if mu is not None else (0., 1.)
    def Z(x):
        t = []; pz = (x['pc'] - m[0]) / m[1]
        if VARS[var] & 1: t.append(pz * x['mp'])
        if VARS[var] & 2: t.append(pz * x['co'])
        return x['z'] + t
    return Z
def roll(var, years=range(2023, 2027), data=None):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; Z = Zf(var, (np.mean([x['pc'] for x in tr]), np.std([x['pc'] for x in tr])))
        b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P
def cmp(A, B):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = ll(pb, x['y']) - ll(pa, x['y']); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rng = random.Random(142); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
out = {'n_maps': len(X)}
def partA():
    res = {}; D = [x for x in X if x['mins']]
    for name, cols in (('strength_only', lambda x: [abs(x['mp'])]), ('strength_pace', lambda x: [abs(x['mp']), x['pc']]), ('pace_only', lambda x: [x['pc']])):
        err = []; tot = []
        for yr in range(2023, 2027):
            tr = [x for x in D if x['year'] < yr]; te = [x for x in D if x['year'] == yr]
            A = np.array([[1.] + cols(x) for x in tr]); b = np.linalg.lstsq(A, np.array([x['mins'] - x['gmu'] for x in tr]), rcond=None)[0]
            for x in te:
                p = x['gmu'] + np.array([1.] + cols(x)) @ b; err.append(x['mins'] - p); tot.append(x['mins'] - np.mean([t['mins'] for t in te]))
        e = np.array(err); res[name] = dict(n=len(e), mae=round(float(np.mean(np.abs(e))), 3), r2=round(float(1 - np.sum(e ** 2) / np.sum(np.array(tot) ** 2)), 4), coefs=[round(float(c), 3) for c in b])
    pc = np.array([x['pc'] for x in D]); mn = np.array([x['mins'] for x in D]); q = np.quantile(pc, [.2, .8])
    res['minutes_by_pace_fifth'] = dict(fastest=round(float(mn[pc <= q[0]].mean()), 2), slowest=round(float(mn[pc >= q[1]].mean()), 2), all=round(float(mn.mean()), 2))
    res['stomp_share_by_pace_fifth'] = dict(fastest=round(float((mn[pc <= q[0]] < 13.3).mean()), 3), slowest=round(float((mn[pc >= q[1]] < 13.3).mean()), 3))
    return res
out['partA_minutes'] = partA()
out['tune_2021_22'] = {v: cmp(roll('base', range(2021, 2023)), roll(v, range(2021, 2023)))['dLL'] for v in VARS}
base = roll('base')
for v in VARS: out[v] = cmp(base, roll(v))
mu = (np.mean([x['pc'] for x in X]), np.std([x['pc'] for x in X]))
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
(HERE / 'out_draft_pace.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
