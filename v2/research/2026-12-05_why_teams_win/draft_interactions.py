"""Round 45: does the draft matter more in some situations? (live map model, 2026-12-06)
Base = round-17 live map model with draft (logit pre-series map p, score diff, team1 blue, form, counter), rolling
fit, test 2023-26. Pre-registered interaction variants (each added alone):
  even   : (form, counter) x (1 - |2p-1|)    draft matters more when teams are close
  late   : (form, counter) x [map 3+]         deciders / later maps (more prep, adjusted drafts)
  decide : (form, counter) x [either team on map point]
Map log loss vs base, series bootstrap.
"""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p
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
            fo, co = feat[k][:2]; base = [mp, sa - sb, side.get(k, 0), fo, co]
            ev_ = 1 - abs(2 * mpp - 1); late = float(i >= 2); dec = float(sa == need - 1 or sb == need - 1)
            X.append(dict(sid=r['sid'], year=int(r['year']), y=int(w == 1), base=base,
                          even=base + [fo * ev_, co * ev_], late=base + [fo * late, co * late], decide=base + [fo * dec, co * dec]))
        sa += w == 1; sb += w != 1
P = collections.defaultdict(dict)
for name in ('base', 'even', 'late', 'decide'):
    for yr in range(2023, 2027):
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        b = fit(np.array([x[name] for x in tr]), np.array([x['y'] for x in tr]))
        for j, x in enumerate(te): P[name][(x['sid'], j, yr)] = (1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x[name])))), x['y'], x['sid'])
out = {}
for name in ('even', 'late', 'decide'):
    by = collections.defaultdict(list)
    for k, (p, y, sid) in P[name].items(): by[sid].append(ll(p, y) - ll(P['base'][k][0], y))
    rng = random.Random(45); ids = list(by)
    bs = sorted(sum(sum(by[s]) for s in c) / sum(len(by[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    out[name] = dict(n=sum(len(v) for v in by.values()), d_ll=round(sum(sum(v) for v in by.values()) / sum(len(v) for v in by.values()), 4),
                     ci95=[round(bs[25], 4), round(bs[975], 4)],
                     coefs_all=[round(float(v), 3) for v in fit(np.array([x[name] for x in X]), np.array([x['y'] for x in X]))])
(HERE / 'out_draft_interactions.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
