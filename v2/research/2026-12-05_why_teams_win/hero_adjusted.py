"""R317 strength-adjusted hero stats (built from R304 meta_predator_prey.py). Hero form / pair counters credited with
0.5 + (y - p_map) instead of y, where p_map = pre-series map probability from the rolling ensemble (core MPL series
2019+); maps without a rating (other layers, earlier years) keep raw y. Same decay/shrink (40,10,3). Original R304
docstring follows. R304: hero meta as predator-prey. Counter-pressure of a hero at day d = sum over currently rising heroes j (14-day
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
PM = {}
for _r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    _e = E.get(_r['sid'])
    if _e and _e['bo'] in (1, 3, 5, 7): PM[_r['sid']] = map_p(float(_r['ensemble']), _e['bo'])
class AdjState(State):
    def update(self, a, b, y, d, p=None):
        c = y if p is None else 0.5 + (y - p)
        for hs, win in ((a, c), (b, 1 - c)):
            for h in hs: self.hero.add(h, d, win)
            for i, x in enumerate(hs):
                for z in hs[i + 1:]: self.syn.add(tuple(sorted((x, z))), d, win)
        for x in a:
            for z in b:
                self.pair.add((x, z), d, c); self.pair.add((z, x), d, 1 - c)
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
st = State(shrink=(40, 10, 3)); st2 = AdjState(shrink=(40, 10, 3)); feat = {}; pend = []; cur = None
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
            st.update(*p[:4]); st2.update(*p[:4], PM.get(p[4])); S14.add('__n__', p[3], 1); S60.add('__n__', p[3], 1)
            for h in p[0] + p[1]: S14.add(h, p[3], 1); S60.add(h, p[3], 1); HEROES.add(h)
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day'])
    pr = tuple(st2.features(m['a'], m['b'], m['day'])[:2])
    feat[(m['sid'], m['g'])] = (f[0], f[1], pr)
    pend.append((m['a'], m['b'], m['y'], m['day'], m['sid']))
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
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], pr=pr))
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

X = [x for x in X if x['year'] >= 2021]
base, b0 = roll(lambda x: x['z'], X)
rep, b1 = roll(lambda x: x['z'][:3] + [x['pr'][0], x['pr'][1]] + x['z'][5:], X)
both, b2 = roll(lambda x: x['z'] + [x['pr'][0], x['pr'][1]], X)
fo = np.array([x['z'][3] for x in X]); fa = np.array([x['pr'][0] for x in X])
cov = sum(1 for m in allc if m['sid'] in PM) / len(allc)
out = dict(rows=len(X), share_of_all_maps_residualised=round(cov, 3), corr_form_raw_adj=round(float(np.corrcoef(fo, fa)[0, 1]), 3),
           corr_counter_raw_adj=round(float(np.corrcoef([x['z'][4] for x in X], [x['pr'][1] for x in X])[0, 1]), 3),
           replace_vs_base=cmp(base, rep), add_vs_base=cmp(base, both), last_fold_add=[round(float(v), 3) for v in b2[-2:]])
(HERE / 'out_hero_adjusted.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
