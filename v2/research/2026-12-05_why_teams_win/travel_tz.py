"""Round 34: travel / time-zone shift at international events (2026-12-05).
Feature x = |tz shift of team2's home vs host| - |tz shift of team1's home vs host| (hours; positive = team2 travelled
further in time zones). Hosts: MSC 2017/18 Jakarta (+7), 2019 Manila (+8), 2022 KL (+8), 2023 Phnom Penh (+7),
2024/25 Riyadh (+3), 2026 Paris (+2); M1/M6 KL (+8), M2/M3 Singapore (+8), M4/M7 Jakarta (+7), M5 Manila (+8). MSC 2021
online: skipped. Teams with unknown home: skipped. Model: pooled Elo with league offsets (k32, regress 0.9, k_off 16),
walk-forward. Logistic offset b*x on the map logit, leave-one-event-out log loss; series accuracy.
"""
import collections, json, math, itertools
from common import HERE, events, ll
import backtest as bt
HOST = {'MSC/2017': 7, 'MSC/2018': 7, 'MSC/2019': 8, 'MSC/2022': 8, 'MSC/2023': 7, 'MSC/2024': 3, 'MSC/2025': 3, 'MSC/2026': 2,
        'M1 World Championship': 8, 'M2 World Championship': 8, 'M3 World Championship': 8, 'M4 World Championship': 7,
        'M5 World Championship': 8, 'M6 World Championship': 8, 'M7 World Championship': 7}
TZ = {'MPL PH': 8, 'MPL MY': 8, 'MPL SG': 8, 'MPL ID': 7, 'other:kh': 7, 'other:mm': 6.5, 'other:vn': 7, 'other:th': 7, 'other:br': -3,
      'other:jp': 9, 'other:cn': 8, 'other:us': -5, 'other:tr': 3, 'other:mn': 8, 'other:la': 7, 'other:laos': 7, 'other:ru': 3,
      'other:peru': -5, 'other:saudi arabia': 3}
def shift(a, b):
    d = abs(a - b); return min(d, 24 - d)
ev = events(); eng = bt.Engine(k=32, regress=0.9, k_off=16, scope='pooled'); rows = []
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        h = HOST.get(e['tournament'])
        if e['kind'] == 'international' and h is not None and e['s1'] != e['s2'] and all(x in TZ for x in e['homes']):
            x = shift(TZ[e['homes'][1]], h) - shift(TZ[e['homes'][0]], h)
            rows.append(dict(t=e['tournament'], m=eng.predict(e), bo=e['bo'], y=int(e['s1'] > e['s2']), x=x))
    for e in g: eng.update(e)
lg = lambda p: math.log(p / (1 - p)); sg = lambda z: 1 / (1 + math.exp(-z))
P = lambda r, b: bt.series_p(sg(lg(r['m']) + b * r['x']), r['bo'])
grid = [i / 100 for i in range(-20, 21, 2)]
best = lambda V: min(grid, key=lambda b: sum(ll(P(r, b), r['y']) for r in V))
d = []
for t in {r['t'] for r in rows}:
    b = best([r for r in rows if r['t'] != t])
    d += [ll(P(r, b), r['y']) - ll(P(r, 0), r['y']) for r in rows if r['t'] == t]
V = [r for r in rows if r['x'] != 0]
out = dict(n=len(rows), n_with_shift_gap=len(V), b_insample=best(rows), loto_d_ll=round(sum(d) / len(d), 4),
           gap3plus=dict(n=sum(abs(r['x']) >= 3 for r in rows),
                         less_travelled_won=round(sum((r['y'] if r['x'] > 0 else 1 - r['y']) for r in rows if abs(r['x']) >= 3) / max(1, sum(abs(r['x']) >= 3 for r in rows)), 3),
                         predicted=round(sum((bt.series_p(r['m'], r['bo']) if r['x'] > 0 else 1 - bt.series_p(r['m'], r['bo'])) for r in rows if abs(r['x']) >= 3) / max(1, sum(abs(r['x']) >= 3 for r in rows)), 3)))
(HERE / 'out_travel_tz.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
