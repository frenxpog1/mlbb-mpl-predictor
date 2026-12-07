"""R322 biggest live-model misses 2025-26, descriptive (built from R308/R304 meta_predator_prey.py; pressure disabled). R304: hero meta as predator-prey. Counter-pressure of a hero at day d = sum over currently rising heroes j (14-day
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
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], pr=pr, day=e['day'], g=i + 1, lg=e['league'], t=e['tournament']))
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
P, _ = roll(lambda x: x['z'], X)
P = [(x, p) for x, p in P if x['year'] >= 2025]
nm = lambda k: k.split('|')[-1]
conf = [(x, p) for x, p in P if max(p, 1 - p) >= 0.8]
lost = [(x, p) for x, p in conf if (p > .5) != (x['y'] == 1)]
exp_lost = sum(1 - max(p, 1 - p) for _, p in conf)
bins = {}
for lo, hi in ((.5, .6), (.6, .7), (.7, .8), (.8, 1.01)):
    S = [(x, p) for x, p in P if lo <= max(p, 1 - p) < hi]
    if S: bins[f'{lo:.1f}-{min(hi,1):.1f}'] = dict(n=len(S), predicted=round(float(np.mean([max(p, 1 - p) for _, p in S])), 3), actual=round(float(np.mean([(p > .5) == (x['y'] == 1) for x, p in S])), 3))
top = sorted(lost, key=lambda t: -max(t[1], 1 - t[1]))[:20]
def pat(L):
    c = collections.Counter(); 
    for x, p in L:
        c['league:' + x['lg']] += 1; c['game:' + str(x['g'])] += 1; c['score_before:' + str(x['z'][1])] += 1
        c['side_fav:' + ('blue' if (x['z'][2] == 1) == (p > .5) and x['z'][2] != 0 else 'red' if x['z'][2] != 0 else '?')] += 1
        c['draft_agrees:' + str((x['z'][3] + x['z'][4] > 0) == (p > .5))] += 1
        c['after_stomp:' + str(abs(x['z'][5]) > 0)] += 1
    return dict(c.most_common())
SER = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    if int(r['year']) >= 2025:
        p = float(r['ensemble']); e = E[r['sid']]
        if (p > .5) != (r['y'] == '1'): SER.append((max(p, 1 - p), e, p))
SER.sort(key=lambda t: -t[0])
L = ['# Biggest live-model misses, 2025-26 (round 322)', '',
     'Out-of-sample: the live map model is refitted each year on earlier years only (2021+), as in the official rolling test. Maps with a known draft only.', '',
     f'Maps 2025-26: {len(P)}. Calls of 80%+: {len(conf)}, lost {len(lost)} ({100*len(lost)/max(len(conf),1):.1f}%); a calibrated model expects {exp_lost:.1f} ({100*exp_lost/max(len(conf),1):.1f}%).', '',
     '| Confidence band | Maps | Predicted | Actual |', '|---|---|---|---|'] + [f'| {k} | {v["n"]} | {100*v["predicted"]:.1f}% | {100*v["actual"]:.1f}% |' for k, v in bins.items()] + ['',
     '## 20 most confident wrong map calls', '', '| Date | League | Teams (favourite first) | Game | Score before | Fav chance | Draft agreed with fav? | After a stomp? |', '|---|---|---|---|---|---|---|---|']
for x, p in top:
    e = E[x['sid']]; a, b = nm(e['teams'][0]), nm(e['teams'][1]); fav, dog = (a, b) if p > .5 else (b, a)
    sc = x['z'][1] if p > .5 else -x['z'][1]
    L.append(f"| {e['day']} | {x['lg']} | {fav} vs {dog} | {x['g']} | {'+' if sc > 0 else ''}{int(sc)} | {100*max(p,1-p):.0f}% | {'yes' if (x['z'][3] + x['z'][4] > 0) == (p > .5) else 'no'} | {'yes' if abs(x['z'][5]) > 0 else 'no'} |")
L += ['', '## 10 most confident wrong pre-match series calls (ensemble)', '', '| Date | Tournament | Favourite | Underdog | Fav chance | Result |', '|---|---|---|---|---|---|']
for c, e, p in SER[:10]:
    a, b = nm(e['teams'][0]), nm(e['teams'][1]); fav, dog = (a, b) if p > .5 else (b, a); s1, s2 = (e['s1'], e['s2']) if p > .5 else (e['s2'], e['s1'])
    L.append(f"| {e['day']} | {e['tournament']} | {fav} | {dog} | {100*c:.0f}% | {s1}-{s2} |")
pt = pat(lost); pa = pat(conf)
L += ['', '## Patterns in the 80%+ misses vs all 80%+ calls', '', '| Feature | Misses | All 80%+ calls |', '|---|---|---|'] + [f'| {k} | {v} ({100*v/len(lost):.0f}%) | {pa.get(k,0)} ({100*pa.get(k,0)/len(conf):.0f}%) |' for k, v in sorted(pt.items()) if not k.startswith('score_before')]
md = '\n'.join(L) + '\n'
(HERE.parents[1] / 'notes' / 'BIGGEST_MISSES_2025_26.md').write_text(md)
out = dict(maps=len(P), conf80=len(conf), lost80=len(lost), expected_lost80=round(exp_lost, 1), bins=bins, patterns_lost=pt, patterns_conf=pa)
(HERE / 'out_biggest_misses.json').write_text(json.dumps(out, indent=1)); print(md)
