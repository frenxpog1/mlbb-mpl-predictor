"""Round 26b: home crowd at international events (2026-12-05).
Does a team from the host country beat the model at MSC / M-series held in its country? Host list from Wikipedia
(MSC) and known M-series venues. M2/M3 (Singapore, COVID, no crowd) and MSC 2021 (online) are a no-crowd control.
Model: pooled Elo with league offsets as used for M8 (k32, regress 0.9, k_off 16), walk-forward. Residual = host
team's actual series result minus predicted. Leave-one-tournament-out fitted host bonus (Elo points) for log loss.
"""
import collections, json, math, random
from common import HERE, events, ll
import backtest as bt

HOST = {'MSC/2017': 'MPL ID', 'MSC/2018': 'MPL ID', 'MSC/2019': 'MPL PH', 'MSC/2022': 'MPL MY', 'MSC/2023': 'MPL KH',
        'M1 World Championship': 'MPL MY', 'M4 World Championship': 'MPL ID', 'M5 World Championship': 'MPL PH',
        'M6 World Championship': 'MPL MY', 'M7 World Championship': 'MPL ID'}
NOCROWD = {'M2 World Championship': 'MPL SG', 'M3 World Championship': 'MPL SG', 'MSC/2021': 'MPL SG'}
ev = events()
print(collections.Counter(h for e in ev if e['kind'] == 'international' for h in e['homes']))
eng = bt.Engine(k=32, regress=0.9, k_off=16, scope='pooled'); rows = []
import itertools
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['s1'] != e['s2']:
            for tab, kind in ((HOST, 'host'), (NOCROWD, 'nocrowd')):
                h = tab.get(e['tournament'])
                if h and (e['homes'][0] == h) != (e['homes'][1] == h):
                    i = 0 if e['homes'][0] == h else 1
                    m = eng.predict(e); m = m if i == 0 else 1 - m
                    y = int(e['s1'] > e['s2']) if i == 0 else int(e['s2'] > e['s1'])
                    rows.append(dict(kind=kind, t=e['tournament'], m=m, bo=e['bo'], y=y, p=bt.series_p(m, e['bo'])))
    for e in g: eng.update(e)
def mp(m, b): return 1 / (1 + 10 ** (-(400 * math.log10(m / (1 - m)) + b) / 400))
out = {}
for kind in ('host', 'nocrowd'):
    V = [r for r in rows if r['kind'] == kind]
    if not V: continue
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(r['y'] - r['p'])
    rng = random.Random(26); ts = list(by)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
    # leave-one-tournament-out bonus
    grid = range(-100, 101, 10); dl = []
    for t in ts:
        tr = [r for r in V if r['t'] != t]
        b = min(grid, key=lambda b: sum(ll(bt.series_p(mp(r['m'], b), r['bo']), r['y']) for r in tr))
        for r in V:
            if r['t'] == t: dl.append(ll(bt.series_p(mp(r['m'], b), r['bo']), r['y']) - ll(r['p'], r['y']))
    ball = min(grid, key=lambda b: sum(ll(bt.series_p(mp(r['m'], b), r['bo']), r['y']) for r in V))
    out[kind] = dict(n=len(V), won=round(sum(r['y'] for r in V) / len(V), 3), pred=round(sum(r['p'] for r in V) / len(V), 3),
                     resid_pts=round(100 * sum(sum(v) for v in by.values()) / len(V), 1), ci95_pts=[round(100 * bs[50], 1), round(100 * bs[1950], 1)],
                     per_tournament={t: [len(v), round(100 * sum(v) / len(v), 1)] for t, v in by.items()},
                     best_bonus_insample=ball, loto_d_ll=round(sum(dl) / len(dl), 4))
(HERE / 'out_host_advantage.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
