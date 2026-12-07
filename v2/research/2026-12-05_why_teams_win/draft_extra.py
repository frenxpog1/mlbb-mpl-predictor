"""Round 46: more draft data for hero form / counters (2026-12-06).
Hero form and hero-vs-hero counter statistics are learned walk-forward from (a) the core layer (all MPL regions,
MSC/M: 14,908 maps; as in rounds 11-17) or (b) core + the extra layer (MDL, Snapdragon/ESL, MCT, SEA Games/SIBOL and
others: 6,977 maps, r78 snapshot). Same live map model as round 17 (logit pre-series map p, score diff, team1 blue,
form, counter), rolling fit, test 2023-26 on the same 4-league maps. Map log loss (b) vs (a), series bootstrap; also
both vs no draft.
"""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg
from live_calibration import fit
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
core = load_maps(); extra = load_maps(EXTRA)
allm = sorted(core + extra, key=lambda m: (m['day'], m['sid'], m['g']))
fa, _ = walk(core); fb, _ = walk(allm)
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
ev = {e['sid']: e for e in events()}; X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] not in (3, 5, 7): continue
    mpp = map_p(float(r['ensemble']), e['bo']); mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
    for i, w in enumerate(e['maps']):
        k = (r['sid'], i + 1)
        if k in fa and sa < need and sb < need:
            b0 = [mp, sa - sb, side.get(k, 0)]
            X.append(dict(sid=r['sid'], year=int(r['year']), y=int(w == 1), nod=b0, a=b0 + fa[k][:2], b=b0 + fb[k][:2]))
        sa += w == 1; sb += w != 1
P = collections.defaultdict(list)
for name in ('nod', 'a', 'b'):
    for yr in range(2023, 2027):
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        bb = fit(np.array([x[name] for x in tr]), np.array([x['y'] for x in tr]))
        P[name] += [(x['sid'], 1 / (1 + math.exp(-(bb[0] + bb[1:] @ np.array(x[name])))), x['y']) for x in te]
def cmp(a, b):
    by = collections.defaultdict(list)
    for (s, pa, y), (_, pb, _) in zip(P[a], P[b]): by[s].append(ll(pb, y) - ll(pa, y))
    rng = random.Random(46); ids = list(by)
    bs = sorted(sum(sum(by[s]) for s in c) / sum(len(by[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    n = sum(len(v) for v in by.values())
    return dict(d_ll=round(sum(sum(v) for v in by.values()) / n, 4), ci95=[round(bs[25], 4), round(bs[975], 4)])
acc = lambda k: round(sum((p > .5) == y for _, p, y in P[k]) / len(P[k]), 4)
out = dict(n_maps=len(P['a']), extra_maps=len(extra), acc={k: acc(k) for k in P}, core_vs_nodraft=cmp('nod', 'a'),
           extra_vs_core=cmp('a', 'b'), extra_vs_nodraft=cmp('nod', 'b'))
(HERE / 'out_draft_extra.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
yrs = {}
for k in ('a', 'b'):
    i = 0
    for yr in range(2023, 2027):
        n = sum(1 for x in X if x['year'] == yr); seg = P[k][i:i + n]; i += n
        yrs.setdefault(str(yr), {})[k] = round(sum(ll(p, y) for _, p, y in seg) / n, 4)
out['ll_by_year'] = yrs
(HERE / 'out_draft_extra.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out['ll_by_year']))
