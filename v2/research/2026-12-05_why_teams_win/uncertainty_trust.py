"""Round 157: does rating uncertainty tell which pre-match picks to trust? Uncertainty proxy per series = how many
series the less-experienced of the two teams has already played in this tournament (0-2 'new', 3-6 'some', 7+
'settled'). (1) Reliability of the rolling ensemble by group (2023-26): accuracy, calibration slope. (2) Group-specific
logit scaling p' = sigmoid(s_g * logit(p)) tuned on 2021-22 (and on all earlier years per test year), scored 2023-26
vs the plain ensemble, tournament bootstrap."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, events
ev = events(); played = collections.Counter(); seen = {}
for e in ev:
    seen[e['sid']] = min(played[(e['tournament'], e['teams'][0])], played[(e['tournament'], e['teams'][1])])
    played[(e['tournament'], e['teams'][0])] += 1; played[(e['tournament'], e['teams'][1])] += 1
grp = lambda n: 'new (0-2 prior series)' if n <= 2 else 'some (3-6)' if n <= 6 else 'settled (7+)'
R = [dict(r, g=grp(seen[r['sid']]), p=float(r['ensemble']), y=int(r['y']), yr=int(r['year'])) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))]
lg = lambda p: math.log(min(max(p, 1e-6), 1 - 1e-6) / (1 - min(max(p, 1e-6), 1 - 1e-6)))
sg = lambda z: 1 / (1 + math.exp(-z))
nll = lambda y, p: -math.log(p if y else 1 - p)
def best_s(rows):
    return min(np.arange(0.5, 1.51, 0.05), key=lambda s: sum(nll(r['y'], sg(s * lg(r['p']))) for r in rows)) if rows else 1.
def slope(rows):
    x = np.array([lg(r['p']) for r in rows]); y = np.array([r['y'] for r in rows]); b = np.zeros(2); Z = np.vstack([np.ones_like(x), x]).T
    for _ in range(30):
        q = 1 / (1 + np.exp(-Z @ b)); b += np.linalg.solve((Z * (q * (1 - q))[:, None]).T @ Z + 1e-6 * np.eye(2), Z.T @ (y - q))
    return round(float(b[1]), 3)
test = [r for r in R if r['yr'] >= 2023]; G = sorted({r['g'] for r in R})
out = {'reliability_2023_26': {g: dict(n=sum(r['g'] == g for r in test), acc=round(100 * np.mean([(r['p'] > .5) == r['y'] for r in test if r['g'] == g]), 1),
                                       ll=round(np.mean([nll(r['y'], r['p']) for r in test if r['g'] == g]), 4), slope=slope([r for r in test if r['g'] == g])) for g in G}}
fixed = {g: round(float(best_s([r for r in R if r['g'] == g and r['yr'] in (2021, 2022)])), 2) for g in G}
out['scale_tuned_2021_22'] = fixed
for lab in ('fixed_2021_22', 'expanding'):
    adj = []
    for r in test:
        s = fixed[r['g']] if lab == 'fixed_2021_22' else best_s([q for q in R if q['g'] == r['g'] and q['yr'] < r['yr'] and q['yr'] >= 2019])
        adj.append(sg(s * lg(r['p'])))
    if lab == 'expanding':
        cache = {}
        adj = []
        for r in test:
            k = (r['g'], r['yr'])
            if k not in cache: cache[k] = best_s([q for q in R if q['g'] == r['g'] and 2019 <= q['yr'] < r['yr']])
            adj.append(sg(cache[k] * lg(r['p'])))
        out['scale_expanding'] = {f'{g} {y}': round(float(v), 2) for (g, y), v in sorted(cache.items())}
    by = collections.defaultdict(list)
    for r, p in zip(test, adj): by[r['tournament']].append(nll(r['y'], p) - nll(r['y'], r['p']))
    T = list(by); rng = random.Random(157); n = len(test)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rng.choice(T) for _ in T] for _ in range(2000)))
    out[lab] = dict(dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                    acc_change=round(100 * (np.mean([(p > .5) == r['y'] for r, p in zip(test, adj)]) - np.mean([(r['p'] > .5) == r['y'] for r in test])), 2))
(HERE / 'out_uncertainty_trust.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
