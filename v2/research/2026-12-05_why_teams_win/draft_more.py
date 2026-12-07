"""Round 73: third draft layer (liquipedia_more, tiers S-D) in hero form / counter statistics.
Maps deduplicated against core+extra by (day, both teams' hero sets). Variants: core+extra (adopted) vs + more maps
filtered by tier (S/A, S/A/B, S/A/B/C, all) x shrinkage (hero/pair pseudo-games 5/3 adopted, 40/10 round 72).
Choice on 2021-22 test years, test 2023-26 on the live map model; series bootstrap."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg, rd
from live_calibration import fit
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
MORE = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'
core = load_maps(); extra = load_maps(EXTRA); more = load_maps(MORE)
tier = {s['series_id']: (s['tier'][:1] if s['tier'] else '?') for s in rd(MORE / 'series.csv')}
key = lambda m: (m['day'], tuple(sorted(m['a'])), tuple(sorted(m['b'])))
have = {key(m) for m in core + extra} | {(d, b, a) for d, a, b in (key(m) for m in core + extra)}
more = [m for m in more if key(m) not in have]
print('more maps after dedupe', len(more), collections.Counter(tier.get(m['sid'], '?') for m in more))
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
        P += [((x['sid'], x['year']), 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x['z'])))), x['y']) for x in te]
    return P
mll = lambda P: sum(ll(p, y) for _, p, y in P) / len(P)
TIERS = {'none': '', 'SA': 'SA', 'SAB': 'SAB', 'SABC': 'SABC', 'all': 'SABCD?'}
tune, test = {}, {}
for tn, ts in TIERS.items():
    maps = sorted(core + extra + [m for m in more if tier.get(m['sid'], '?') in ts], key=lambda m: (m['day'], m['sid'], m['g']))
    for sh in ((5, 3), (40, 10)):
        k = f'{tn}/{sh[0]}-{sh[1]}'; X = build(walk(maps, shrink=(sh[0], sh[1], 3))[0])
        tune[k] = round(mll(roll(X, (2021, 2022))), 5); test[k] = roll(X, range(2023, 2027)); print(k, tune[k], round(mll(test[k]), 5), flush=True)
best = min(tune, key=tune.get)
def cmp(a, b):
    A = {k: (p, y) for k, p, y in []}
    by = collections.defaultdict(list)
    assert len(test[a]) == len(test[b])
    for (s, pa, y), (_, pb, _) in zip(test[a], test[b]): by[s].append(ll(pb, y) - ll(pa, y))
    rng = random.Random(73); ids = list(by)
    bs = sorted(sum(sum(by[s]) for s in c) / sum(len(by[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    n = sum(len(v) for v in by.values()); d = sum(sum(v) for v in by.values()) / n
    yrs = collections.defaultdict(list)
    for (s, pa, y), (_, pb, _) in zip(test[a], test[b]): yrs[s[1]].append(ll(pb, y) - ll(pa, y))
    return dict(d_ll=round(d, 4), ci95=[round(bs[25], 4), round(bs[975], 4)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
out = dict(n_more_after_dedupe=len(more), tune_2021_22=tune, chosen=best, test_ll={k: round(mll(v), 5) for k, v in test.items()},
           chosen_vs_adopted=cmp('none/5-3', best), shrink_only=cmp('none/5-3', 'none/40-10'), all_40_vs_adopted=cmp('none/5-3', 'all/40-10'), SAB_40_vs_adopted=cmp('none/5-3', 'SAB/40-10'))
(HERE / 'out_draft_more.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k not in ('tune_2021_22',)}, indent=1))
