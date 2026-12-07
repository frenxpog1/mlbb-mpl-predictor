"""Round 75: rolling side bias. Blue-side win rate over the previous W days from every dated map with a known side
(core, extra, more layers; strict past), shrunk toward 50% with 50 pseudo-maps. Live map model (core+extra hero stats,
adopted shrink 40/10): fixed team1_blue term vs side*logit(recent blue rate) added (W 30/60/120), choice on 2021-22
test years, test 2023-26, series bootstrap. Also: monthly blue win rate spread."""
import bisect, collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg
from live_calibration import fit
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
MORE = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'
core = load_maps(); extra = load_maps(EXTRA); more = load_maps(MORE)
allm = sorted(core + extra, key=lambda m: (m['day'], m['sid'], m['g']))
sided = sorted((m['day'], int((m['side'] == 'blue') == (m['y'] == 1))) for m in core + extra + more if m['side'] in ('blue', 'red'))
days = [d for d, _ in sided]; cum = np.cumsum([0] + [b for _, b in sided])
def rate(d, W):
    i, j = bisect.bisect_left(days, d - W), bisect.bisect_left(days, d); n = j - i
    return (cum[j] - cum[i] + 25) / (n + 50)
import datetime as dt
mon = collections.defaultdict(lambda: [0, 0])
for d, b in sided:
    k = dt.date.fromordinal(d).strftime('%Y-%m'); mon[k][0] += b; mon[k][1] += 1
monthly = {k: round(v[0] / v[1], 3) for k, v in sorted(mon.items()) if v[1] >= 100 and k >= '2021'}
feat = walk(allm, shrink=(40, 10, 3))[0]
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
day = {(m['sid'], m['g']): m['day'] for m in core}
ev = {e['sid']: e for e in events()}; R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')))
def build(W):
    X = []
    for r in R:
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7): continue
        mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
        for i, w in enumerate(e['maps']):
            k = (r['sid'], i + 1)
            if k in feat and sa < need and sb < need:
                s = side.get(k, 0); extra_ = [s * lg(rate(day[k], W))] if W else []
                X.append(dict(sid=(r['sid'], r['year']), year=int(r['year']), y=int(w == 1), z=[mp, sa - sb, s] + feat[k][:2] + extra_))
            sa += w == 1; sb += w != 1
    return X
def roll(X, years):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        b = fit(np.array([x['z'] for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x['sid'], 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x['z'])))), x['y']) for x in te]
    return P
mll = lambda P: sum(ll(p, y) for _, p, y in P) / len(P)
tune, test = {}, {}
for W in (0, 30, 60, 120):
    X = build(W); tune[W] = round(mll(roll(X, (2021, 2022))), 5); test[W] = roll(X, range(2023, 2027))
best = min(tune, key=tune.get)
def cmp(a, b):
    by = collections.defaultdict(list)
    for (s, pa, y), (_, pb, _) in zip(test[a], test[b]): by[s].append(ll(pb, y) - ll(pa, y))
    rng = random.Random(75); ids = list(by)
    bs = sorted(sum(sum(by[s]) for s in c) / sum(len(by[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    n = sum(len(v) for v in by.values()); return dict(d_ll=round(sum(sum(v) for v in by.values()) / n, 5), ci95=[round(bs[25], 5), round(bs[975], 5)])
out = dict(monthly_blue_rate=monthly, monthly_range=[min(monthly.values()), max(monthly.values())], tune_2021_22=tune, chosen=best,
           test_ll={k: round(mll(v), 5) for k, v in test.items()}, chosen_vs_fixed=cmp(0, best), w60_vs_fixed=cmp(0, 60))
(HERE / 'out_side_bias.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k != 'monthly_blue_rate'}, indent=1))
print('months', len(monthly), 'sd', round(float(np.std(list(monthly.values()))), 3))
