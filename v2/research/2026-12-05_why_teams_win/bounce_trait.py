"""Round 36: are bouncing back and closing out team traits? (2026-12-05)
Map-level, 4 MPL leagues. Map p = own-league Elo pre-series map probability (common.walk_map_probs, frozen settings).
Situations: 'bounce' = maps a team plays right after losing the previous map of the series; 'close' = maps where the
team needs one more win. Trait = the team's (name across seasons) past residual in that situation, decayed
(365-day half-life), shrunk: sum(won - p) / (n + 10), walk-forward by day. Model per situation:
y ~ offset(logit p) + c0 + c1*score_diff + b*trait, fitted on earlier years, tested 2021-26 by year. Tournament bootstrap.
"""
import collections, json, math, random, itertools, datetime as dt
from common import HERE, LEAGUES, events, walk_map_probs, ll
sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))
ev = events(); P = {}
for L in LEAGUES:
    for e, p in walk_map_probs(ev, L): P[e['sid']] = p
K = math.log(2) / 365; trait = {}
def get(key, d):
    if key not in trait: return 0.
    s, n, d0 = trait[key]; f = math.exp(-K * (d - d0)); return s * f / (n * f + 10)
def add(key, d, r):
    if key in trait:
        s, n, d0 = trait[key]; f = math.exp(-K * (d - d0)); trait[key] = (s * f + r, n * f + 1, d)
    else: trait[key] = (r, 1, d)
rows = []
for _, g in itertools.groupby([e for e in ev if e['sid'] in P], key=lambda e: e['day']):
    g = list(g); d = dt.date.fromisoformat(g[0]['day']).toordinal(); upd = []
    for e in g:
        p = P[e['sid']]; need = e['bo'] // 2 + 1; w = [0, 0]; prev = None
        names = [t.split('|', 1)[1] for t in e['teams']]
        for x in e['maps']:
            for i in (0, 1):
                pi = p if i == 0 else 1 - p; y = int(x == i + 1)
                for sit, on in (('bounce', prev is not None and prev != i + 1), ('close', w[i] == need - 1)):
                    if on:
                        rows.append(dict(sit=sit, t=e['tournament'], yr=int(e['day'][:4]), o=lg(pi), sd=w[i] - w[1 - i], tr=get((sit, names[i]), d), y=y))
                        upd.append(((sit, names[i]), y - pi))
            w[x - 1] += 1; prev = x
    for k, r in upd: add(k, d, r)
def fit(V, use_tr):
    b = [0., 0., 0.]
    for _ in range(30):
        X = [[1., r['sd'], r['tr'] if use_tr else 0.] for r in V]
        g = [0.] * 3; H = [[0.] * 3 for _ in range(3)]
        for r, x in zip(V, X):
            q = sg(r['o'] + sum(a * c for a, c in zip(b, x)))
            for i in range(3):
                g[i] += (r['y'] - q) * x[i]
                for j in range(3): H[i][j] += q * (1 - q) * x[i] * x[j]
        for i in range(3): H[i][i] += 1e-6
        # solve 3x3
        import copy; A = copy.deepcopy(H); v = g[:]
        for i in range(3):
            for j in range(i + 1, 3):
                f = A[j][i] / A[i][i]; v[j] -= f * v[i]; A[j] = [a - f * c for a, c in zip(A[j], A[i])]
        s = [0.] * 3
        for i in (2, 1, 0): s[i] = (v[i] - sum(A[i][j] * s[j] for j in range(i + 1, 3))) / A[i][i]
        b = [a + c for a, c in zip(b, s)]
    return b
pr = lambda r, b, u: sg(r['o'] + b[0] + b[1] * r['sd'] + (b[2] * r['tr'] if u else 0))
out = {}
for sit in ('bounce', 'close'):
    S = [r for r in rows if r['sit'] == sit]; res = []
    for yr in range(2021, 2027):
        tr = [r for r in S if r['yr'] < yr]; b0, b1 = fit(tr, False), fit(tr, True)
        res += [dict(t=r['t'], d=ll(pr(r, b1, True), r['y']) - ll(pr(r, b0, False), r['y'])) for r in S if r['yr'] == yr]
    by = collections.defaultdict(list)
    for r in res: by[r['t']].append(r['d'])
    rng = random.Random(36); ts = list(by)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
    out[sit] = dict(n=len(res), b_trait_all=round(fit(S, True)[2], 3), d_ll=round(sum(r['d'] for r in res) / len(res), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
(HERE / 'out_bounce_trait.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
