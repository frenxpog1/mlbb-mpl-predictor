"""Round 136: tier-weighted hero statistics. Core + extra maps weight 1; third-layer (liquipedia_more, deduped as in
round 73) maps weighted by tournament tier: S=A=1, B in {0.5,1}, C in {0,0.25,0.5}, D/unknown in {0,0.25}. Weighted
decayed hero form and counters (shrink 40/10, half-lives 90/365) feed the adopted live map model (pre-series map logit,
score, side, form, counter, stomp). Weights chosen on 2021-22 (fit on earlier years), then rolling 2023-26 vs the
adopted statistics (weights C=D=B=0 = core+extra only), series bootstrap; internationals 2022-26."""
import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, lg, rd, SNAP
from live_calibration import fit
from hero_alias import canon_maps
from intl_name_link import NL
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
MORE = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'
core = load_maps(); extra = load_maps(EXTRA); more = load_maps(MORE)
tier = {s['series_id']: (s['tier'][:1] if s['tier'] else '?') for s in rd(MORE / 'series.csv')}
key = lambda m: (m['day'], tuple(sorted(m['a'])), tuple(sorted(m['b'])))
have = {key(m) for m in core + extra} | {(d, b, a) for d, a, b in (key(m) for m in core + extra)}
more = [m for m in more if key(m) not in have]
for m in core + extra: m['t'] = 'core'
for m in more: m['t'] = tier.get(m['sid'], '?')
ALL = canon_maps(sorted(core + extra + more, key=lambda m: (m['day'], m['sid'], m['g'])))
class WDec:
    def __init__(s, half): s.k = math.log(2) / half; s.v = {}
    def get(s, key, day):
        if key not in s.v: return 0., 0.
        w, g, d = s.v[key]; f = math.exp(-s.k * (day - d)); return w * f, g * f
    def add(s, key, day, win, wt):
        w, g = s.get(key, day); s.v[key] = (w + wt * win, g + wt, day)
def walk_w(W):
    hero, pair = WDec(90), WDec(365); feat = {}; pend = []; cur = None
    hr = lambda h, d: (lambda w, g: (w + 40) / (g + 80))(*hero.get(h, d))
    prr = lambda x, y, d: (lambda w, g: (w + 10) / (g + 20))(*pair.get((x, y), d))
    for m in ALL:
        if m['day'] != cur:
            for a, b, y, d, wt in pend:
                for hs, win in ((a, y), (b, 1 - y)):
                    for h in hs: hero.add(h, d, win, wt)
                for x in a:
                    for z in b: pair.add((x, z), d, y, wt); pair.add((z, x), d, 1 - y, wt)
            pend = []; cur = m['day']
        if m['t'] == 'core':
            d = m['day']; form = lambda hs: sum(lg(hr(h, d)) for h in hs)
            feat[(m['sid'], m['g'])] = (form(m['a']) - form(m['b']), sum(lg(prr(x, y, d)) for x in m['a'] for y in m['b']) / 25)
        wt = 1. if m['t'] in ('core', 'S', 'A') else W.get(m['t'], W['D'])
        if wt > 0: pend.append((m['a'], m['b'], m['y'], m['day'], wt))
    return feat
ev = events(); E = {e['sid']: e for e in ev}
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try: mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')))
eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); ipre = {}
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2022' and e['bo'] in (3, 5, 7) and e['s1'] != e['s2']: ipre[e['sid']] = eng.predict(e)
    for e in g: eng.update(e)
def rows(feat, sid, e, pre, year):
    out = []; mp = lg(min(max(map_p(pre, e['bo']), 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0; lastw = None
    for i, w in enumerate(e['maps']):
        k = (sid, i + 1)
        if sa >= need or sb >= need: break
        if k in feat:
            d = dur.get((sid, i)) if i else None
            dm = (-1 if lastw == 1 else 1) * max(0., (16 - d) / 4) if d and lastw is not None else 0.
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, side.get(k, 0)] + list(feat[k]) + [dm]))
        sa += w == 1; sb += w != 1; lastw = w
    return out
def build(feat):
    X = []
    for r in R:
        e = E[r['sid']]
        if e['bo'] in (3, 5, 7): X += rows(feat, r['sid'], e, float(r['ensemble']), int(r['year']))
    I = []
    for sid, p in ipre.items(): I += rows(feat, sid, E[sid], p, int(E[sid]['day'][:4]))
    return X, I
def roll(X, years):
    P = {}
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([x['z'] for x in tr]), np.array([x['y'] for x in tr]))
        for x in X:
            if x['year'] == yr: P[(x['sid'], len(P))] = (x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x['z'])))))
    return list(P.values())
mll = lambda P: sum(ll(p, x['y']) for x, p in P) / len(P)
def cmp(A, B):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = ll(pb, x['y']) - ll(pa, x['y']); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rng = random.Random(136); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
GRID = [dict(B=b, C=c, D=d) for b in (0.5, 1.) for c in (0., .25, .5) for d in (0., .25)]
res = {}; base = dict(B=0., C=0., D=0.)
for W in [base] + GRID:
    nm = 'B%.2g_C%.2g_D%.2g' % (W['B'], W['C'], W['D']); X, I = build(walk_w(W))
    res[nm] = dict(W=W, X=X, I=I, tune=mll(roll(X, (2021, 2022)))); print(nm, round(res[nm]['tune'], 5), flush=True)
bn = 'B0_C0_D0'; best = min((k for k in res if k != bn), key=lambda k: res[k]['tune'])
out = dict(n_more_maps=len(more), tune_2021_22={k: round(v['tune'], 5) for k, v in res.items()}, chosen=best)
A = roll(res[bn]['X'], range(2023, 2027))
for k in (best, 'B1_C0.5_D0.25', 'B1_C0_D0'):
    if k in res: out['test_vs_core_extra__' + k] = cmp(A, roll(res[k]['X'], range(2023, 2027)))
fb = fit(np.array([x['z'] for x in res[bn]['X']]), np.array([x['y'] for x in res[bn]['X']])); fk = fit(np.array([x['z'] for x in res[best]['X']]), np.array([x['y'] for x in res[best]['X']]))
pr = lambda b, x: 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x['z']))))
out['intl_2022_26__' + best] = cmp([(x, pr(fb, x)) for x in res[bn]['I']], [(x, pr(fk, x)) for x in res[best]['I']])
(HERE / 'out_tier_weights.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
