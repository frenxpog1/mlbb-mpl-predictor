"""Round 127: exact final series score from any live state (for picks/live_model.py --exact).
Next map: live map chance p (rolling live model, score + side, no draft so every state counts). Later maps: either
(i) independent at the pre-series map chance q (current tool), or (ii) Polya urn - the true map chance is Beta(kappa q,
kappa (1-q)) (kappa 10, round 111), updated by the maps already played and each simulated map. Exact-score log loss
over states before each map (domestic Bo3/5/7 2023-26 rolling; internationals 2022-26 with domestic-fit coefficients),
tournament bootstrap. Kappa also re-tuned on 2019-22 states (grid) to check 10."""
import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, events
from live_states import map_p
from live_calibration import fit
from draft_features import load_maps
from intl_name_link import NL
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in load_maps()}
def dist(p, q, sa, sb, need, kappa, seen_a, seen_b):
    """final-score distribution: next map chance p, then urn (kappa) or independent q (kappa None)."""
    out = collections.defaultdict(float)
    def nxt(wa, wb):
        return q if kappa is None else (kappa * q + wa) / (kappa + wa + wb)
    def go(a, b, wa, wb, pr, first):
        if a == need or b == need: out[(a, b)] += pr; return
        r = p if first else nxt(wa, wb)
        go(a + 1, b, wa + 1, wb, pr * r, False); go(a, b + 1, wa, wb + 1, pr * (1 - r), False)
    go(sa, sb, seen_a, seen_b, 1., True); return out
def rows(sid, e, q, year, t):
    out = []; need = e['bo'] // 2 + 1; sa = sb = 0; fin = None; a = b = 0
    for w in e['maps']:
        if a == need or b == need: break
        a += w == 1; b += w != 1
    if a != need and b != need: return []
    fin = (a, b)
    for i, w in enumerate(e['maps']):
        if sa == need or sb == need: break
        out.append(dict(year=year, t=t, q=q, sa=sa, sb=sb, need=need, z=[lg(min(max(q, 1e-4), 1 - 1e-4)), sa - sb, side.get((sid, i + 1), 0)], y=int(w == 1), fin=fin))
        sa += w == 1; sb += w != 1
    return out
ev = {e['sid']: e for e in events()}; X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']), r['tournament'])
def live_p(train, test):
    b = fit(np.array([x['z'] for x in train]), np.array([x['y'] for x in train]))
    for x in test: x['p'] = sg(b[0] + b[1:] @ np.array(x['z']))
    return b
for yr in range(2020, 2027): live_p([x for x in X if x['year'] < yr], [x for x in X if x['year'] == yr])
LL = lambda x, k: -math.log(max(dist(x['p'], x['q'], x['sa'], x['sb'], x['need'], k, x['sa'], x['sb']).get(x['fin'], 0), 1e-9))
tune = [x for x in X if 2020 <= x['year'] <= 2022]
tk = {k: round(float(np.mean([LL(x, k) for x in tune])), 4) for k in (None, 5, 10, 20, 40, 80)}
def cmp(S, k):
    by = collections.defaultdict(float); n = collections.Counter()
    for x in S: by[x['t']] += LL(x, k) - LL(x, None); n[x['t']] += 1
    T = list(by); rnd = random.Random(127)
    bs = sorted(sum(by[t] for t in c) / sum(n[t] for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(n=len(S), base=round(float(np.mean([LL(x, None) for x in S])), 4), d=round(sum(by.values()) / len(S), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
test = [x for x in X if x['year'] >= 2023]
out = dict(tune_2020_22=tk, domestic_2023_26={'all': cmp(test, 10)})
for bo, nd in ((3, 2), (5, 3), (7, 4)): out['domestic_2023_26']['bo%d' % bo] = cmp([x for x in test if x['need'] == nd], 10)
out['domestic_2023_26']['mid_series_only'] = cmp([x for x in test if x['sa'] + x['sb'] > 0], 10)
bfull = live_p(X, [])
eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); I = []
for _, g in itertools.groupby(events(), key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2022' and e['bo'] in (3, 5, 7) and e['s1'] != e['s2']:
            I += rows(e['sid'], e, map_p(eng.predict(e), e['bo']), int(e['day'][:4]), e['tournament'])
    for e in g: eng.update(e)
for x in I: x['p'] = sg(bfull[0] + bfull[1:] @ np.array(x['z']))
out['intl_2022_26'] = cmp(I, 10)
# calibration of the Bo3 sweep at 0-0
b3 = [x for x in test if x['need'] == 2 and x['sa'] + x['sb'] == 0]
for k in (None, 10):
    out['bo3_sweep_pred_k%s' % k] = round(float(np.mean([sum(v for s, v in dist(x['p'], x['q'], 0, 0, 2, k, 0, 0).items() if s in ((2, 0), (0, 2))) for x in b3])), 3)
out['bo3_sweep_actual'] = round(float(np.mean([abs(x['fin'][0] - x['fin'][1]) == 2 for x in b3])), 3)
(HERE / 'out_exact_score_live.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
