"""Round 171: slot-weighted draft. From 2023 Liquipedia lists picks in role order (~90%). Per slot i: form_i =
logit hero rate of team1's slot-i hero minus team2's slot-i hero; ctr_i = mean logit(pair rate) of team1's slot-i hero
vs all 5 enemy heroes minus the same for team2's slot-i hero vs team1 (/2 to keep the scale). Variants replace the
single form / counter terms by 5 slot terms (ridge lam 1, 10). All variants incl. base trained on 2023+ maps only;
test 2024-26 rolling by year; series bootstrap. Built from side_meta.py.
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
    d = m['day']; L = lambda h: lg(st.hero_rate(h, d)[0]); PR = lambda x, z: lg(st.pair_rate(x, z, d)[0])
    sf = [L(x) - L(z) for x, z in zip(m['a'], m['b'])]
    sc = [(sum(PR(x, z) for z in m['b']) - sum(PR(zz, w) for w in m['a'])) / 10 for x, zz in zip(m['a'], m['b'])]
    feat[(m['sid'], m['g'])] = (f[0], f[1], (sf, sc))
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
VARS = {'slot_form': 1, 'slot_counter': 2, 'slot_both': 3}
LAM = 1.0
def Zf(var, mu=None):
    if var == 'base': return lambda x: x['z']
    def Z(x):
        z = list(x['z']); sf, sc = x['cc']
        fo = sf if VARS[var] & 1 else [z[3]]; co = sc if VARS[var] & 2 else [z[4]]
        return z[:3] + fo + co + z[5:]
    return Z
def roll(var, years=range(2024, 2027), data=None):
    P = []
    for yr in years:
        tr = [x for x in X if 2023 <= x['year'] < yr]; Z = Zf(var)
        b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]), lam=LAM)
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P
def cmp(A, B):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = ll(pb, x['y']) - ll(pa, x['y']); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rng = random.Random(171); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
out = {'n_maps_2023_26': sum(x['year'] >= 2023 for x in X)}
for lam in (1.0, 10.0):
    LAM = lam; base = roll('base')
    for v in VARS: out[f'{v}_lam{int(lam)}'] = cmp(base, roll(v))
LAM = 1.0
tr = [x for x in X if x['year'] >= 2023]
out['coefs_slot_both_2023_26'] = [round(float(c), 3) for c in fit(np.array([Zf('slot_both')(x) for x in tr]), np.array([x['y'] for x in tr]), lam=1.0)]
out['coefs_base_2023_26'] = [round(float(c), 3) for c in fit(np.array([x['z'] for x in tr]), np.array([x['y'] for x in tr]), lam=1.0)]
(HERE / 'out_slot_draft.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
