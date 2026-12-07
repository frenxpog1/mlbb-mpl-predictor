"""Round 82: international Bo1 (and all international maps) before vs after the draft, 2023-26. Pre-match map chance:
pooled international Elo (k32, regress 0.9, k_off 16), walk-forward by day. Live map model coefficients fitted on the
4 MPLs (all years, as rounds 46/52) with the adopted draft stats (core+extra, shrink 40/10) and applied unchanged to
internationals: (nod) Elo + side, (dr) + draft form/counter. Accuracy, log loss, confident-pick curve; series
bootstrap for the LL difference."""
import collections, csv, itertools, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg
from live_calibration import fit
import sys; sys.path.insert(0, str(HERE.parent / '2026-12-05_all_leagues')); import backtest as bt
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
core = load_maps(); fb, _ = walk(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])), shrink=(40, 10, 3))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
ev = {e['sid']: e for e in events()}; T = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] not in (3, 5, 7): continue
    mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
    for i, w in enumerate(e['maps']):
        k = (r['sid'], i + 1)
        if k in fb and sa < need and sb < need:
            b0 = [mp, sa - sb, side.get(k, 0)]; T.append(dict(y=int(w == 1), nod=b0, dr=b0 + fb[k][:2]))
        sa += w == 1; sb += w != 1
B = {k: fit(np.array([x[k] for x in T]), np.array([x['y'] for x in T])) for k in ('nod', 'dr')}
eng = bt.Engine(k=32, regress=0.9, k_off=16, scope='pooled'); X = []
for _, g in itertools.groupby(events(), key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2023' and e['s1'] != e['s2']:
            mp = lg(min(max(eng.predict(e), 1e-4), 1 - 1e-4)); bo = max(e['bo'], 1); need = bo // 2 + 1; sa = sb = 0
            for n, w in enumerate(e['maps'], 1):
                k = (e['sid'], n)
                if k in fb and sa < need and sb < need:
                    b0 = [mp, sa - sb, side.get(k, 0)]; X.append(dict(sid=e['sid'], bo1=bo == 1, g=n, y=int(w == 1), nod=b0, dr=b0 + fb[k][:2]))
                sa += w == 1; sb += w != 1
    for e in g: eng.update(e)
for x in X:
    for k in B: x['p_' + k] = 1 / (1 + math.exp(-(B[k][0] + B[k][1:] @ np.array(x[k]))))
def summ(R):
    o = {}
    for k in ('nod', 'dr'):
        P = [(x['p_' + k], x['y']) for x in R]
        o[k] = dict(n=len(P), acc=round(sum((p > .5) == y for p, y in P) / len(P), 4), ll=round(sum(ll(p, y) for p, y in P) / len(P), 4),
                    curve={t: dict(share=round(sum(max(p, 1 - p) >= t for p, _ in P) / len(P), 3),
                                   hit=round(sum((p > .5) == y for p, y in P if max(p, 1 - p) >= t) / max(1, sum(max(p, 1 - p) >= t for p, _ in P)), 3)) for t in (.6, .65, .7)})
    by = collections.defaultdict(list)
    for x in R: by[x['sid']].append(ll(x['p_dr'], x['y']) - ll(x['p_nod'], x['y']))
    rng = random.Random(82); ids = list(by)
    bs = sorted(sum(sum(by[s]) for s in c) / sum(len(by[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    o['d_ll'] = round(sum(sum(v) for v in by.values()) / len(R), 4); o['ci'] = [round(bs[50], 4), round(bs[1949], 4)]
    return o
out = dict(bo1=summ([x for x in X if x['bo1']]), all_intl=summ(X), game1_of_series=summ([x for x in X if x['g'] == 1 and not x['bo1']]))
(HERE / 'out_intl_bo1_draft.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
