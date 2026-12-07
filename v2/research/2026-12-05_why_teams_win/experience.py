"""Round 29: roster experience at season start (2026-12-05).
Experience = number of earlier tournaments (any league, incl. internationals and extra events in the loader) each
player has appeared in, before the series day. Feature x = mean log(1+exp) of team1 minus team2, and the difference in
rookies (0 earlier tournaments). Logistic with the ensemble logit as offset: y ~ offset + b*x, b fitted on all earlier
years (rolling, 2019-26 test), first 5 series of a tournament and all series. Tournament bootstrap.
"""
import collections, csv, json, math, random, itertools
from common import HERE, events, ll
sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))
ev = events(); R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
seen = collections.defaultdict(set); cnt = collections.Counter(); rows = []
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['sid'] in R and e['s1'] != e['s2'] and all(len(p) == 5 for p in e['players']):
            ex = [[len(seen[p] - {e['tournament']}) for p in ps] for ps in e['players']]
            rows.append(dict(t=e['tournament'], yr=int(e['day'][:4]), n=min(cnt[e['teams'][0]], cnt[e['teams'][1]]), y=int(e['s1'] > e['s2']),
                             o=lg(float(R[e['sid']]['ensemble'])),
                             x=[sum(math.log1p(v) for v in ex[0]) / 5 - sum(math.log1p(v) for v in ex[1]) / 5,
                                sum(v == 0 for v in ex[0]) - sum(v == 0 for v in ex[1])]))
    for e in g:
        for i in (0, 1):
            cnt[e['teams'][i]] += 1
            for p in e['players'][i]: seen[p].add(e['tournament'])
def fit(V, j):
    b = 0.
    for _ in range(25):
        gr = h = 0.
        for r in V:
            q = sg(r['o'] + b * r['x'][j]); gr += (r['y'] - q) * r['x'][j]; h += q * (1 - q) * r['x'][j] ** 2
        b += gr / (h + 1e-9)
    return b
out = {}
for sub, keep in (('first5', lambda r: r['n'] < 5), ('all', lambda r: True)):
    S = [r for r in rows if keep(r)]
    for j, nm in enumerate(('log_exp', 'rookies')):
        res = []
        for yr in range(2019, 2027):
            b = fit([r for r in S if r['yr'] < yr], j)
            res += [dict(t=r['t'], d=ll(sg(r['o'] + b * r['x'][j]), r['y']) - ll(sg(r['o']), r['y'])) for r in S if r['yr'] == yr]
        by = collections.defaultdict(list)
        for r in res: by[r['t']].append(r['d'])
        rng = random.Random(29); ts = list(by)
        bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
        out[f'{sub}_{nm}'] = dict(n=len(res), b_all=round(fit(S, j), 3), d_ll=round(sum(r['d'] for r in res) / len(res), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
(HERE / 'out_experience.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
