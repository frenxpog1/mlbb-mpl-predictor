"""Round 52 (from draft_other_regions.py): draft signal at MSC/M-series 2023-26 with the frozen international
Elo as pre-series map chance; plus series accuracy after the G1 draft. Original docstring: Round 48: out-of-region test of the draft signal and the round-46 candidate (2026-12-06).
Regions never used to fit anything: MPL Cambodia, MENA, LATAM, Brazil (2023-26; Myanmar has no maps after 2022).
Pre-series map chance: simple own-league Elo by team name (k 24, regress 0.7 at a team's first series of a new
tournament), walk-forward by day. Live map model coefficients are fitted on the 4 main MPLs (all years, from
out_rolling_predictions.csv as in round 46) and applied unchanged to the other regions:
(a) no draft, (b) draft statistics from core maps, (c) from core + extra maps. Series bootstrap.
"""
import collections, csv, json, math, random, itertools, datetime as dt
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg, SNAP, rd
from live_calibration import fit
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
OTHER = ('MPL Cambodia', 'MPL MENA', 'MPL LATAM', 'MPL Brazil')
core = load_maps(); extra = load_maps(EXTRA)
fa, _ = walk(core); fb, _ = walk(sorted(core + extra, key=lambda m: (m['day'], m['sid'], m['g'])))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
# fit on 4 MPLs (all years) as in round 46
ev = {e['sid']: e for e in events()}; T = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] not in (3, 5, 7): continue
    mpp = map_p(float(r['ensemble']), e['bo']); mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
    for i, w in enumerate(e['maps']):
        k = (r['sid'], i + 1)
        if k in fa and sa < need and sb < need:
            b0 = [mp, sa - sb, side.get(k, 0)]; T.append(dict(y=int(w == 1), nod=b0, a=b0 + fa[k][:2], b=b0 + fb[k][:2]))
        sa += w == 1; sb += w != 1
B = {k: fit(np.array([x[k] for x in T]), np.array([x['y'] for x in T])) for k in ('nod', 'a', 'b')}
# internationals with the frozen international model
import backtest as bt
from live_states import win_from
eng = bt.Engine(k=32, regress=0.9, k_off=16, scope='pooled'); X = []; G1 = []
for _, g in itertools.groupby(events(), key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2023' and e['bo'] in (3, 5, 7) and e['s1'] != e['s2']:
            mpp = eng.predict(e); mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
            for n, w in enumerate(e['maps'], 1):
                k = (e['sid'], n)
                if k in fa and sa < need and sb < need:
                    b0 = [mp, sa - sb, side.get(k, 0)]
                    X.append(dict(sid=e['sid'], L='intl', g=n, y=int(w == 1), sy=int(e['s1'] > e['s2']), pm=mpp, need=need,
                                  nod=b0, a=b0 + fa[k][:2], b=b0 + fb[k][:2]))
                sa += w == 1; sb += w != 1
    for e in g: eng.update(e)
P = {k: [1 / (1 + math.exp(-(B[k][0] + B[k][1:] @ np.array(x[k])))) for x in X] for k in B}
def cmp(a, b, idx):
    by = collections.defaultdict(list)
    for i in idx: by[X[i]['sid']].append(ll(P[b][i], X[i]['y']) - ll(P[a][i], X[i]['y']))
    rng = random.Random(52); ids = list(by)
    bs = sorted(sum(sum(by[s]) for s in c) / sum(len(by[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    n = sum(len(v) for v in by.values())
    return dict(d_ll=round(sum(sum(v) for v in by.values()) / n, 4), ci95=[round(bs[25], 4), round(bs[975], 4)])
out = {}
for L in ('intl',):
    idx = [i for i, x in enumerate(X) if L == 'all' or x['L'] == L]
    if not idx: continue
    out[L] = dict(n_maps=len(idx), acc={k: round(sum((P[k][i] > .5) == X[i]['y'] for i in idx) / len(idx), 4) for k in P},
                  core_draft_vs_none=cmp('nod', 'a', idx), extra_vs_core=cmp('a', 'b', idx))
g1 = [i for i, x in enumerate(X) if x['g'] == 1]
for k in ('nod', 'a', 'b'):
    ser = [P[k][i] * win_from(X[i]['pm'], X[i]['need'] - 1, X[i]['need']) + (1 - P[k][i]) * win_from(X[i]['pm'], X[i]['need'], X[i]['need'] - 1) for i in g1]
    out['intl']['series_after_g1_' + k] = round(sum((p > .5) == X[i]['sy'] for p, i in zip(ser, g1)) / len(g1), 4)
out['intl']['series_pre'] = round(sum((win_from(X[i]['pm'], X[i]['need'], X[i]['need']) > .5) == X[i]['sy'] for i in g1) / len(g1), 4)
(HERE / 'out_draft_intl.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
