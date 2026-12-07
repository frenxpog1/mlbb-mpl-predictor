"""Round 55: memory lengths for core+extra hero statistics (2026-12-06).
Hero half-life (45/90/180 days) x counter-pair half-life (180/365/730) chosen on 2021-22 test years (live map model
fitted on earlier years), then tested 2023-26 vs the adopted 90/365. Series bootstrap.
"""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg
from live_calibration import fit
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
core = load_maps(); allm = sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g']))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
ev = {e['sid']: e for e in events()}; R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')))
def build(feat):
    X = []
    for r in R:
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7): continue
        mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
        for i, w in enumerate(e['maps']):
            k = (r['sid'], i + 1)
            if k in feat and sa < need and sb < need: X.append(dict(sid=r['sid'], year=int(r['year']), y=int(w == 1), z=[mp, sa - sb, side.get(k, 0)] + feat[k][:2]))
            sa += w == 1; sb += w != 1
    return X
def roll(X, years):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        if not tr or not te: continue
        b = fit(np.array([x['z'] for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x['sid'], 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x['z'])))), x['y']) for x in te]
    return P
mll = lambda P: sum(ll(p, y) for _, p, y in P) / len(P)
tune, test = {}, {}
for hh in (45, 90, 180):
    for ph in (180, 365, 730):
        X = build(walk(allm, hero_half=hh, pair_half=ph)[0]); tune[f'{hh}/{ph}'] = round(mll(roll(X, (2021, 2022))), 5); test[f'{hh}/{ph}'] = roll(X, range(2023, 2027))
best = min(tune, key=tune.get)
def cmp(a, b):
    by = collections.defaultdict(list)
    for (s, pa, y), (_, pb, _) in zip(test[a], test[b]): by[s].append(ll(pb, y) - ll(pa, y))
    rng = random.Random(55); ids = list(by)
    bs = sorted(sum(sum(by[s]) for s in c) / sum(len(by[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    n = sum(len(v) for v in by.values()); return dict(d_ll=round(sum(sum(v) for v in by.values()) / n, 4), ci95=[round(bs[25], 4), round(bs[975], 4)])
out = dict(tune_2021_22=tune, chosen=best, test_ll={k: round(mll(v), 5) for k, v in test.items()}, chosen_vs_90_365=cmp('90/365', best))
(HERE / 'out_draft_extra_tune.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
