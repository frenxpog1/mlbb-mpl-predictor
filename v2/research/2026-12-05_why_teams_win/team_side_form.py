"""Round 140: team-specific same-side form (idea from the round-139 literature dive, arXiv 2609.08060). For each team
(name part of the team key, carried across seasons) keep a time-decayed (half-life 90 days), shrunk (k=8 pseudo-maps)
average of its map residuals (result minus the pre-series map probability from the rolling ensemble) overall and
separately on blue and on red. Only earlier days are used. Terms: 'side_form' = (A's residual on its current side minus
A's overall) minus (B's on its side minus B's overall); 'res_form' = A overall minus B overall (recent form beyond the
rating); 'both'. Live map model as adopted (pre-series map logit, score, side, form, counter, stomp); rolling 2023-26
(tuning view 2021-22), series bootstrap; internationals 2022-26 (features from all earlier maps)."""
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
HL, K = 90., 8.
name = lambda t: t.split('|', 1)[1]
def mpp_of(r, e): return map_p(float(r), e['bo'])
pre = {}
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): pre[r['sid']] = mpp_of(r['ensemble'], e)
import datetime
dnum = lambda d: datetime.date.fromisoformat(d).toordinal()
TS = collections.defaultdict(lambda: [0., 0., -1e9])  # (team, side) -> [sum w*r, sum w, last day]
def add(key, r, day):
    a = TS[key]; f = 0.5 ** ((day - a[2]) / HL) if a[2] > -1e8 else 0.
    a[0] = a[0] * f + r; a[1] = a[1] * f + 1; a[2] = day
def val(key, day):
    a = TS[key]
    if a[2] < -1e8: return 0.
    f = 0.5 ** ((day - a[2]) / HL); return a[0] * f / (a[1] * f + K)
SF = {}; byday = collections.defaultdict(list)
for m in core:
    if (m['sid'] in pre or E.get(m['sid'], {}).get('kind') == 'international') and m['side'] in ('blue', 'red'): byday[m['day']].append(m)
for day in sorted(byday):
    for m in byday[day]:
        e = E[m['sid']]; A, B = name(e['teams'][0]), name(e['teams'][1]); sa = m['side']; sb = 'red' if sa == 'blue' else 'blue'
        SF[(m['sid'], m['g'])] = (val((A, sa), day) - val((A, 'all'), day) - val((B, sb), day) + val((B, 'all'), day),
                                  val((A, 'all'), day) - val((B, 'all'), day))
    for m in byday[day]:
        if m['sid'] not in pre: continue
        e = E[m['sid']]; A, B = name(e['teams'][0]), name(e['teams'][1]); sa = m['side']; sb = 'red' if sa == 'blue' else 'blue'
        r = m['y'] - pre[m['sid']]
        add((A, sa), r, day); add((A, 'all'), r, day); add((B, sb), -r, day); add((B, 'all'), -r, day)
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
            sf, rf = SF.get(k, (0., 0.))
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, sd, fo, co, dm], sf=sf, rf=rf, has=k in SF))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
VARS = {'side_form': 1, 'res_form': 2, 'both': 3}
def Zf(var, mu=None):
    if var == 'base': return lambda x: x['z']
    def Z(x):
        t = []
        if VARS[var] & 1: t.append(x['sf'])
        if VARS[var] & 2: t.append(x['rf'])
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
    ids = list(by); rng = random.Random(140); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
out = {'n_maps': len(X), 'n_with_side_form': sum(x['has'] for x in X), 'sd_side_form': round(float(np.std([x['sf'] for x in X if x['has']])), 4)}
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
(HERE / 'out_team_side_form.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
