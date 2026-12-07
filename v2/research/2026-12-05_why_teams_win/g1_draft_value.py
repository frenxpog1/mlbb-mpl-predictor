"""Round 49: what is waiting for the game-1 draft worth? (2026-12-06)
Series chance (a) pre-match (ensemble) vs (b) right after the game-1 draft, before game 1 is played:
P = q*W(after win) + (1-q)*W(after loss), q = live map model with draft (round 17 features, rolling fit, test 2023-26),
W from the pre-series map chance with independent later maps. 4 MPLs. Also how often the G1 draft flips the favourite
and how often the flip is right.
"""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p, win_from
from draft_features import load_maps, walk, lg
from live_calibration import fit
maps = load_maps(); feat, _ = walk(maps)
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in maps}
ev = {e['sid']: e for e in events()}; X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] not in (3, 5, 7): continue
    mpp = map_p(float(r['ensemble']), e['bo']); mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
    for i, w in enumerate(e['maps']):
        k = (r['sid'], i + 1)
        if k in feat and sa < need and sb < need:
            X.append(dict(sid=r['sid'], g=i + 1, year=int(r['year']), y=int(w == 1), sy=int(r['y']), pre=float(r['ensemble']), pm=mpp, need=need,
                          z=[mp, sa - sb, side.get(k, 0)] + feat[k][:2]))
        sa += w == 1; sb += w != 1
rows = []
for yr in range(2023, 2027):
    tr = [x for x in X if x['year'] < yr]; b = fit(np.array([x['z'] for x in tr]), np.array([x['y'] for x in tr]))
    for x in X:
        if x['year'] == yr and x['g'] == 1:
            q = 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x['z']))))
            s = q * win_from(x['pm'], x['need'] - 1, x['need']) + (1 - q) * win_from(x['pm'], x['need'], x['need'] - 1)
            rows.append(dict(sid=x['sid'], y=x['sy'], pre=x['pre'], g1=s))
n = len(rows)
acc = lambda k: round(sum((r[k] > .5) == r['y'] for r in rows) / n, 4)
by = collections.defaultdict(list)
for r in rows: by[r['sid']].append(ll(r['g1'], r['y']) - ll(r['pre'], r['y']))
rng = random.Random(49); ids = list(by)
bs = sorted(sum(sum(by[s]) for s in c) / len(c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
flips = [r for r in rows if (r['pre'] > .5) != (r['g1'] > .5)]
conf = [r for r in rows if max(r['g1'], 1 - r['g1']) >= .65]
out = dict(n_series=n, acc_pre=acc('pre'), acc_after_g1_draft=acc('g1'),
           ll_pre=round(sum(ll(r['pre'], r['y']) for r in rows) / n, 4), ll_after=round(sum(ll(r['g1'], r['y']) for r in rows) / n, 4),
           d_ll=round(sum(sum(v) for v in by.values()) / n, 4), ci95=[round(bs[50], 4), round(bs[1950], 4)],
           flips=dict(n=len(flips), share=round(len(flips) / n, 3), flip_right=round(sum((r['g1'] > .5) == r['y'] for r in flips) / max(1, len(flips)), 3)),
           confident_after_draft=dict(n=len(conf), share=round(len(conf) / n, 3), acc=round(sum((r['g1'] > .5) == r['y'] for r in conf) / max(1, len(conf)), 3)))
(HERE / 'out_g1_draft_value.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
