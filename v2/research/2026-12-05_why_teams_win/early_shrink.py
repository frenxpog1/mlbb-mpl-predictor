"""Round 28: Glicko-style shrink for teams with little evidence (2026-12-05).
Ensemble series logit scaled by s = 1/sqrt(1 + c/(1 + n)), n = fewest series either team has played this tournament
(before the day). c in 0..4 chosen per league/year on the two previous years (rolling). Tournament bootstrap.
"""
import collections, csv, json, math, random
from common import HERE, LEAGUES, events, ll
sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))
ev = events(); R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
cnt = collections.Counter(); rows = []
import itertools
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['sid'] in R and e['s1'] != e['s2']:
            rows.append(dict(t=e['tournament'], L=e['league'], yr=int(e['day'][:4]), n=min(cnt[e['teams'][0]], cnt[e['teams'][1]]),
                             y=int(e['s1'] > e['s2']), p=float(R[e['sid']]['ensemble'])))
    for e in g:
        for t in e['teams']: cnt[t] += 1
C = [0, .25, .5, 1, 2, 4]
f = lambda r, c: sg(lg(r['p']) / math.sqrt(1 + c / (1 + r['n'])))
out_rows = []
for r in rows:
    tr = [x for x in rows if x['L'] == r['L'] and x['yr'] in (r['yr'] - 1, r['yr'] - 2)]
    c = min(C, key=lambda c: sum(ll(f(x, c), x['y']) for x in tr)) if tr else 0
    out_rows.append(dict(r, q=f(r, c), c=c))
V = [r for r in out_rows if r['yr'] >= 2019]
def cmp(V):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(r['q'], r['y']) - ll(r['p'], r['y']))
    rng = random.Random(28); ts = list(by)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(V), d_ll=round(sum(sum(v) for v in by.values()) / len(V), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)],
                acc=[round(sum((r[k] > .5) == r['y'] for r in V) / len(V), 4) for k in ('p', 'q')])
out = dict(all=cmp(V), first5=cmp([r for r in V if r['n'] < 5]), chosen=dict(collections.Counter(str(r['c']) for r in V)))
(HERE / 'out_early_shrink.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
# calibration slope (logistic regression of y on logit p, Newton) for early vs later series
def slope(V):
    b = 1.
    for _ in range(30):
        g = h = 0.
        for r in V:
            x = lg(r['p']); q = sg(b * x); g += (r['y'] - q) * x; h += q * (1 - q) * x * x
        b += g / h
    return round(b, 3)
out['slope'] = {'first5': slope([r for r in V if r['n'] < 5]), 'later': slope([r for r in V if r['n'] >= 5]),
                'by_league_first5': {L: slope([r for r in V if r['n'] < 5 and r['L'] == L]) for L in LEAGUES}}
(HERE / 'out_early_shrink.json').write_text(json.dumps(out, indent=1)); print(out['slope'])
