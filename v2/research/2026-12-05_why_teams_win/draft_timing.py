"""Round 144: draft timing / information value. How much of the draft edge (hero form + counters) is there when only
some heroes are known? Variants replace the full-draft form/counter terms by the same terms computed on (a) k random
heroes per team, k = 1..4 (seeded per map; same k on both sides), (b) role slots dropped one at a time (Liquipedia lists
picks in role order from 2023, ~90%), keeping the other four. Each variant refitted in the adopted live map model,
rolling 2023-26, series bootstrap vs the no-draft model and vs the full draft. Bans are not in this map table (round 12:
bans add nothing). Pick order itself is not available (round 124), so (a) is the proxy for 'how far into the draft'."""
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
VAR_SUB = {}
def subsets(m):
    r = random.Random(hash((m['sid'], m['g'])) & 0xffffffff); a, b = m['a'], m['b']; o = {}
    for k in (1, 2, 3, 4):
        o['rand%d' % k] = (r.sample(a, min(k, len(a))), r.sample(b, min(k, len(b))))
    if len(a) == 5 and len(b) == 5:
        for j in range(5): o['drop_slot%d' % (j + 1)] = (a[:j] + a[j + 1:], b[:j] + b[j + 1:])
    return o
for m in allc:
    if m['day'] != cur:
        for p in pend: st.update(*p)
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day'])
    sub = {}
    if m['day'] >= 738521:  # 2023-01-01 ordinal; earlier rows are training only
        for kk, (aa, bb) in subsets(m).items(): ff = st.features(aa, bb, m['day']); sub[kk] = (ff[0], ff[1])
    feat[(m['sid'], m['g'])] = (f[0], f[1], sub)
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
            fo, co, sub = feat[k]; sd = side.get(k, 0)
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], sub=sub))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
import datetime
assert datetime.date(2023, 1, 1).toordinal() == 738521
VARS = ['rand1', 'rand2', 'rand3', 'rand4'] + ['drop_slot%d' % j for j in range(1, 6)]
def Zf(var):
    if var == 'full': return lambda x: x['z']
    if var == 'none': return lambda x: x['z'][:3] + x['z'][5:]
    return lambda x: x['z'][:3] + list(x['sub'][var]) + x['z'][5:] if var in x['sub'] else x['z']
def roll(var, rows):
    P = []
    for yr in range(2023, 2027):
        Z = Zf(var); tr = [x for x in rows if x['year'] < yr]
        if var not in ('full', 'none'):  # train subset-variant on 2023+ earlier folds only where subsets exist; 2023 uses 2021-22 fit of full draft scaled
            tr2 = [x for x in tr if var in x['sub']]
            tr = tr2 if len(tr2) > 1500 else tr
        b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in rows if x['year'] == yr]
    return P
def cmp(A, B):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = ll(pb, x['y']) - ll(pa, x['y']); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rng = random.Random(144); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
# rows where every variant exists (5 heroes each side, 2023+)
R = [x for x in X if x['year'] < 2023 or len(x['sub']) == 9]
out = {'n_maps_2023_26': sum(1 for x in R if x['year'] >= 2023)}
full = roll('full', R); none = roll('none', R)
out['full_vs_none'] = cmp(none, full)
tot = out['full_vs_none']['dLL']
for v in VARS:
    c = cmp(none, roll(v, R)); c['share_of_full_draft_gain'] = round(c['dLL'] / tot, 3) if tot else None; out[v] = c
(HERE / 'out_draft_timing.json').write_text(json.dumps(out, indent=1))
for k2, v in out.items(): print(k2, v)
