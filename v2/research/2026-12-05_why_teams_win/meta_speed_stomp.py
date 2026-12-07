"""R308 (built from R304 meta_predator_prey.py; pressure disabled). R304: hero meta as predator-prey. Counter-pressure of a hero at day d = sum over currently rising heroes j (14-day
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
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
st = State(shrink=(40, 10, 3)); feat = {}; pend = []; cur = None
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
            st.update(*p); S14.add('__n__', p[3], 1); S60.add('__n__', p[3], 1)
            for h in p[0] + p[1]: S14.add(h, p[3], 1); S60.add(h, p[3], 1); HEROES.add(h)
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day'])
    pr = 0.
    feat[(m['sid'], m['g'])] = (f[0], f[1], pr)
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
            fo, co, pr = feat[k]; sd = side.get(k, 0)
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], pr=pr, day=e['day']))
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

# --- R308: trailing 60-day median map length (core maps.csv, all series with known day) ---
import bisect, statistics
DL = sorted((datetime.date.fromisoformat(E[s_]['day']).toordinal(), v) for (s_, g_), v in dur.items() if s_ in E and 3 < v < 60)
Dd = [d for d, _ in DL]
def medlen(day):
    d = datetime.date.fromisoformat(day).toordinal(); i = bisect.bisect_left(Dd, d - 60); j = bisect.bisect_left(Dd, d)
    v = [x for _, x in DL[i:j]]
    return statistics.median(v) if len(v) >= 30 else None
X = [x for x in X if x['year'] >= 2021]
for x in X: x['ml'] = medlen(x['day'])
X = [x for x in X if x['ml'] is not None]
MU0 = float(np.mean([x['ml'] for x in X if x['year'] < 2023]))  # centre on pre-test years only
base, b0 = roll(lambda x: x['z'], X)
test, b1 = roll(lambda x: x['z'] + [x['z'][5] * (x['ml'] - MU0)], X)
mls = np.array([x['ml'] for x in X]); q = np.quantile(mls, [1 / 3, 2 / 3]); terc = {}
for nm, lo, hi in (('short', 0, q[0]), ('mid', q[0], q[1]), ('long', q[1], 99)):
    S = [x for x in X if lo < x['ml'] <= hi]; b = fit(np.array([x['z'] for x in S]), np.array([x['y'] for x in S]))
    terc[nm] = dict(n=len(S), median_len=[round(float(lo), 1), round(float(min(hi, mls.max())), 1)], stomp_coef=round(float(b[6]), 3), score_coef=round(float(b[2]), 3))
out = dict(rows=len(X), median_len_by_year={y: round(float(np.mean([x['ml'] for x in X if x['year'] == y])), 2) for y in sorted({x['year'] for x in X})},
           stomp_coef_by_tercile=terc, last_fold_interaction=round(float(b1[-1]), 3), interaction_vs_base=cmp(base, test))
(HERE / 'out_meta_speed_stomp.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
