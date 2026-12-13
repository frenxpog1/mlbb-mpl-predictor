"""Round 477 (audit P1): one internally consistent live distribution. picks/live_model.py printed the series chance
from independent later maps but exact scores from a Beta urn, so at 0-1 in a Bo3 'A wins series' (38.7%) and
'A wins 2-1' (37.3%) disagreed. Candidate fix: keep the urn's score SHAPE but rescale A-win and B-win scores so they
sum to the series chance (reconciled). Compared on the same states as round 127 (domestic 2023-26 rolling, internationals
2022-26), by exact-score log loss AND series log loss (all three versions give a series chance), tournament bootstrap.
Imports exact_score_live (re-runs round 127 on the current, audit-fixed pipeline)."""
import collections, json, math, random
import numpy as np
import exact_score_live as X0
from common import HERE
dist, test, I = X0.dist, X0.test, X0.I
def versions(x):
    ind = dist(x['p'], x['q'], x['sa'], x['sb'], x['need'], None, x['sa'], x['sb'])
    urn = dist(x['p'], x['q'], x['sa'], x['sb'], x['need'], 10, x['sa'], x['sb'])
    ps = sum(v for (a, b), v in ind.items() if a > b)
    ua = sum(v for (a, b), v in urn.items() if a > b); ub = 1 - ua
    rec = {s: (v * ps / ua if s[0] > s[1] else v * (1 - ps) / ub) if (ua > 0 and ub > 0) else v for s, v in urn.items()}
    return dict(independent=ind, urn=urn, reconciled=rec)
def score(S):
    res = {}; by = collections.defaultdict(lambda: collections.defaultdict(list))
    for x in S:
        V = versions(x); aw = x['fin'][0] > x['fin'][1]
        for k, d in V.items():
            pe = max(d.get(x['fin'], 0), 1e-9); pa = min(max(sum(v for s, v in d.items() if s[0] > s[1]), 1e-9), 1 - 1e-9)
            by[k]['exact'].append((x['t'], -math.log(pe))); by[k]['series'].append((x['t'], -math.log(pa if aw else 1 - pa)))
    for k in by:
        res[k] = {m: round(float(np.mean([v for _, v in by[k][m]])), 5) for m in ('exact', 'series')}
    def diff(a, b, m):
        T = collections.defaultdict(list)
        for (t, va), (_, vb) in zip(by[a][m], by[b][m]): T[t].append(vb - va)
        keys = list(T); rnd = random.Random(477); n = sum(map(len, T.values())); d = sum(map(sum, T.values())) / n
        bs = sorted(sum(sum(T[t]) for t in c) / sum(len(T[t]) for t in c) for c in ([rnd.choice(keys) for _ in keys] for _ in range(2000)))
        return dict(d=round(d, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
    res['reconciled_minus_urn'] = {m: diff('urn', 'reconciled', m) for m in ('exact', 'series')}
    res['reconciled_minus_independent'] = {m: diff('independent', 'reconciled', m) for m in ('exact', 'series')}
    res['n'] = len(S); return res
out = dict(domestic_2023_26_bo3=score([x for x in test if x['need'] == 2]), domestic_2023_26_all=score(test), intl_2022_26=score(I))
(HERE / 'out_exact_reconcile.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
