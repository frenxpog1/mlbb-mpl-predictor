"""Round 120: does the experienced-core index (r116) survive an org control? Org effect = org's mean residual (series
won - ensemble expected) over all its earlier series in the rolling set (shrunk with 20 pseudo-series), strictly before
the series day. Coefficients 2019-23, test 2024-26: base, +org, +index, +org+index; tournament bootstrap."""
import collections, json, math, random
import numpy as np
import core_index as CI
from common import HERE
from live_calibration import fit
E = CI.VT.E; org = lambda t: t.split('|', 1)[1]
res = collections.defaultdict(lambda: [0., 0]); X = sorted(CI.X, key=lambda x: (E[x['sid']]['day'], E[x['sid']]['order']))
pend = []; cur = None
pmap = {x['sid']: x['p'] for x in CI.VT.X}
for x in X:
    e = E[x['sid']]
    if e['day'] != cur:
        for o, v in pend: res[o][0] += v; res[o][1] += 1
        pend = []; cur = e['day']
    oa, ob = org(e['teams'][0]), org(e['teams'][1]); sh = lambda o: res[o][0] / (res[o][1] + 20)
    x['org'] = (sh(oa) - sh(ob)) * 10
    p = pmap[x['sid']]; pend += [(oa, x['y'] - p), (ob, (1 - x['y']) - (1 - p))]
tr = [x for x in X if x['year'] <= 2023]; te = [x for x in X if x['year'] >= 2024]
sg = lambda v: 1 / (1 + math.exp(-v)); ll = lambda p, y: -math.log(p if y else 1 - p)
M = {'base': lambda x: [x['z']], 'org': lambda x: [x['z'], x['org']], 'index': lambda x: [x['z'], x['i']], 'org_index': lambda x: [x['z'], x['org'], x['i']]}
B = {k: fit(np.array([f(x) for x in tr]), np.array([x['y'] for x in tr])) for k, f in M.items()}
P = {k: [sg(B[k][0] + B[k][1:] @ np.array(M[k](x))) for x in te] for k in M}
def cmp(a, b):
    by = collections.defaultdict(list)
    for x, pa, pb in zip(te, P[a], P[b]): by[x['t']].append(ll(pb, x['y']) - ll(pa, x['y']))
    T = list(by); rnd = random.Random(120); n = len(te)
    bs = np.array([sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(3000))])
    return dict(dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(float(np.percentile(bs, 2.5)), 5), round(float(np.percentile(bs, 97.5)), 5)], p_one_sided=round(float((bs >= 0).mean()), 3))
out = dict(n_test=len(te), coefs={k: [round(float(v), 4) for v in b] for k, b in B.items()},
           corr_index_org=round(float(np.corrcoef([x['i'] for x in X], [x['org'] for x in X])[0, 1]), 3),
           org_vs_base=cmp('base', 'org'), index_vs_base=cmp('base', 'index'), index_given_org=cmp('org', 'org_index'))
(HERE / 'out_core_index_org.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
