"""Round 81: effect of merging hero aliases on the live map model (core+extra stats, half-lives 90/365). Shrink 5/3
and 40/10, raw names vs canonical names, live map model refit rolling, test 2023-26, series bootstrap."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg
from live_calibration import fit
from hero_alias import canon_maps
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
core = load_maps(); allm = sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])); allc = canon_maps(allm)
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
            if k in feat and sa < need and sb < need: X.append(dict(sid=(r['sid'], r['year']), year=int(r['year']), y=int(w == 1), z=[mp, sa - sb, side.get(k, 0)] + feat[k][:2]))
            sa += w == 1; sb += w != 1
    return X
def roll(X, years):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        b = fit(np.array([x['z'] for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x['sid'], 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x['z'])))), x['y']) for x in te]
    return P
mll = lambda P: sum(ll(p, y) for _, p, y in P) / len(P); acc = lambda P: round(sum((p > .5) == y for _, p, y in P) / len(P), 4)
test, tune = {}, {}
for nm, M in (('raw', allm), ('canon', allc)):
    for sh in ((5, 3), (40, 10), (20, 10), (80, 30)):
        k = f'{nm}/{sh[0]}-{sh[1]}'; X = build(walk(M, shrink=(sh[0], sh[1], 3))[0]); tune[k] = round(mll(roll(X, (2021, 2022))), 5); test[k] = roll(X, range(2023, 2027)); print(k, tune[k], round(mll(test[k]), 5), acc(test[k]), flush=True)
def cmp(a, b):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (s, pa, y), (_, pb, _) in zip(test[a], test[b]): by[s].append(ll(pb, y) - ll(pa, y)); yrs[s[1]].append(ll(pb, y) - ll(pa, y))
    rng = random.Random(81); ids = list(by)
    bs = sorted(sum(sum(by[s]) for s in c) / sum(len(by[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    n = sum(len(v) for v in by.values()); return dict(d_ll=round(sum(sum(v) for v in by.values()) / n, 5), ci95=[round(bs[25], 5), round(bs[975], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
bc = min((k for k in tune if k.startswith('canon')), key=tune.get)
out = dict(tune_2021_22=tune, test_ll={k: round(mll(v), 5) for k, v in test.items()}, test_acc={k: acc(v) for k, v in test.items()},
           canon_chosen=bc, canon40_vs_raw40=cmp('raw/40-10', 'canon/40-10'), canon_chosen_vs_raw40=cmp('raw/40-10', bc), canon5_vs_raw5=cmp('raw/5-3', 'canon/5-3'))
(HERE / 'out_alias_test.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k.startswith('canon')}, indent=1))
