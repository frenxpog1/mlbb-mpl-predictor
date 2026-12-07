"""Round 179: international Bo1 side. MSC/M maps 2022-26 incl. Bo1. Base = live map model fitted on all domestic rows
(as adopted). Extra intl terms fitted leave-one-tournament-out (offset on base logit, ridge 1): side x Bo1 and
side x counter x Bo1. Describe blue (team1-side) win rate by format and event. Built from draft_tiers.py.
--- template: Round 161: upset anatomy by draft. Pre-series favourite = rolling ensemble >= 65% (series). For each map they
played (Bo3/5/7, 2023-26 rolling live map model as adopted: pre-series map logit, score, side, form, counter, stomp),
the draft contribution = coef_form*form + coef_counter*counter (from the favourite's view, coefs fitted on earlier
years). Questions: how often did the locked draft point to the underdog on maps the favourite lost vs won; how often
did the live map model flip to the underdog after the draft; how much of the upset maps' log loss the draft recovers;
series-level: share of series upsets where the underdog's drafts were favourable on the maps they won. By league/year."""
import collections, csv, json, math
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, lg, SNAP, State
from live_calibration import fit
from hero_alias import canon_maps
import itertools
from intl_name_link import NL
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
ev = events(); E = {e['sid']: e for e in ev}
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
st = State(shrink=(40, 10, 3)); feat = {}; pend = []; cur = None
for m in allc:
    if m['day'] != cur:
        for p in pend: st.update(*p)
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day']); feat[(m['sid'], m['g'])] = (f[0], f[1]); pend.append((m['a'], m['b'], m['y'], m['day']))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try: mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
def rows(sid, e, sp, year, league):
    out = []; mp = lg(min(max(map_p(sp, e['bo']), 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0; lastw = None
    for i, w in enumerate(e['maps']):
        k = (sid, i + 1)
        if sa >= need or sb >= need: break
        if k in feat:
            d = dur.get((sid, i)) if i else None
            dm = (-1 if lastw == 1 else 1) * max(0., (16 - d) / 4) if d and lastw is not None else 0.
            out.append(dict(sid=sid, year=year, league=league, sp=sp, y=int(w == 1), z=[mp, sa - sb, side.get(k, 0), *feat[k], dm]))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []; S = {}
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7):
        sp = float(r['ensemble']); X += rows(r['sid'], e, sp, int(r['year']), r['league'])
        S[r['sid']] = (sp, int(r['y']), r['league'], int(r['year']))


bfull = fit(np.array([x['z'] for x in X]), np.array([x['y'] for x in X]))
eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); I = []
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2022' and e['bo'] in (1, 3, 5, 7) and e['s1'] != e['s2']:
            mp_ = eng.predict(e)
            for x in rows(e['sid'], e, 0.5, int(e['day'][:4]), 'INTL'):
                x['z'][0] = lg(min(max(mp_, 1e-4), 1 - 1e-4)); x['bo'] = e['bo']; x['t'] = e['tournament']; I.append(x)
    for e in g: eng.update(e)
for x in I:
    z = np.array(x['z']); x['off'] = float(bfull[0] + bfull[1:] @ z); x['p0'] = 1 / (1 + math.exp(-x['off']))
I = [x for x in I if x['z'][2] != 0]
def blue(rows):
    if not rows: return None
    w = [x['y'] if x['z'][2] == 1 else 1 - x['y'] for x in rows]; pe = [x['p0'] if x['z'][2] == 1 else 1 - x['p0'] for x in rows]
    return dict(n=len(rows), blue_won=round(float(np.mean(w)), 3), model_expected=round(float(np.mean(pe)), 3))
out = {'intl_maps_with_side': len(I), 'bo1': blue([x for x in I if x['bo'] == 1]), 'bo3plus': blue([x for x in I if x['bo'] > 1]),
       'bo1_by_event': {t: blue([x for x in I if x['bo'] == 1 and x['t'] == t]) for t in sorted({x['t'] for x in I if x['bo'] == 1})}}
def F(v, x):
    b1 = x['bo'] == 1; sd = x['z'][2]
    if v == 'side_x_bo1': return [sd * b1]
    if v == 'side_x_counter_x_bo1': return [sd * x['z'][4] * b1]
    if v == 'both': return [sd * b1, sd * x['z'][4] * b1]
def fitoff(rows, v):
    A = np.array([F(v, x) for x in rows], float); off = np.array([x['off'] for x in rows]); y = np.array([x['y'] for x in rows]); b = np.zeros(A.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-(off + A @ b))); g = A.T @ (y - p) - b; H = (A * (p * (1 - p))[:, None]).T @ A + np.eye(len(b)); b += np.linalg.solve(H, g)
    return b
import random
def loto(v):
    d = collections.defaultdict(list); bs = {}
    for t in {x['t'] for x in I}:
        tr = [x for x in I if x['t'] != t]; b = fitoff(tr, v); bs[t] = [round(float(c), 3) for c in b]
        for x in I:
            if x['t'] == t:
                p = 1 / (1 + math.exp(-(x['off'] + np.array(F(v, x)) @ b))); d[x['sid']].append(ll(p, x['y']) - ll(x['p0'], x['y']))
    ids = list(d); n = sum(map(len, d.values())); rng = random.Random(179)
    bt = sorted(sum(sum(d[i]) for i in c) / sum(len(d[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, d.values())) / n, 5), ci=[round(bt[50], 5), round(bt[1949], 5)], full=[round(float(c), 3) for c in fitoff(I, v)])
for v in ('side_x_bo1', 'side_x_counter_x_bo1', 'both'): out[v] = loto(v)
(HERE / 'out_bo1_side.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
