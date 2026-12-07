"""Round 118: network science. Teammate graph from roster cards in core events (MPL + MSC/M): edge between two players
for each tournament they shared a card (weight = shared tournaments). Before each domestic tournament starts, PageRank on
the graph built from strictly earlier tournaments. Team value = mean log PageRank of its card players (unknown players
get the minimum). Term (A-B, z-scored) next to the rolling ensemble logit: all series 2022-26 and teams' first 5 series
of each tournament, rolling by year, tournament bootstrap."""
import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, events
from live_calibration import fit
ev = events(); Rm = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
tstart = {}; cards = collections.defaultdict(lambda: collections.defaultdict(set))
for e in ev:
    tstart.setdefault(e['tournament'], e['day'])
    for t, ps in zip(e['teams'], e['players']): cards[e['tournament']][t] |= set(ps)
order = sorted(tstart, key=tstart.get)
W = collections.defaultdict(lambda: collections.defaultdict(float)); PR = {}; done = set()
def pagerank(W, d=0.85, it=60):
    nodes = list(W); ix = {n: i for i, n in enumerate(nodes)}; N = len(nodes)
    if not N: return {}
    src, dst, wt = [], [], []
    for a, nb in W.items():
        tot = sum(nb.values())
        for b, w in nb.items(): src.append(ix[a]); dst.append(ix[b]); wt.append(w / tot)
    src, dst, wt = np.array(src), np.array(dst), np.array(wt); r = np.full(N, 1 / N)
    for _ in range(it): r = (1 - d) / N + d * np.bincount(dst, weights=r[src] * wt, minlength=N)
    return {n: float(r[ix[n]]) for n in nodes}
for t in order:
    # add all tournaments that ended (started) strictly before this tournament's start
    for u in order:
        if u in done or tstart[u] >= tstart[t]: continue
        for ps in cards[u].values():
            for a, b in itertools.combinations(sorted(ps), 2):
                W[a][b] += 1; W[b][a] += 1
        done.add(u)
    PR[t] = pagerank(W)
cnt = collections.Counter(); X = []
for e in ev:
    r = Rm.get(e['sid'])
    if r:
        pr = PR[e['tournament']]; mn = min(pr.values()) if pr else 1e-6
        v = [np.mean([math.log(pr.get(p, mn)) for p in ps]) if ps else math.log(mn) for ps in e['players']]
        X.append(dict(t=r['tournament'], year=int(r['year']), y=int(r['y']), z=math.log(min(max(float(r['ensemble']), 1e-4), 1 - 1e-4) / (1 - min(max(float(r['ensemble']), 1e-4), 1 - 1e-4))),
                      c=v[0] - v[1], early=int(cnt[e['teams'][0]] < 5 or cnt[e['teams'][1]] < 5)))
    for t in e['teams']: cnt[t] += 1
sd = np.std([x['c'] for x in X if x['year'] < 2022]) or 1.
for x in X: x['c'] /= sd
ll = lambda p, y: -math.log(p if y else 1 - p)
def roll(Z):
    P = []
    for yr in range(2022, 2027):
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P, [round(float(v), 4) for v in fit(np.array([Z(x) for x in X]), np.array([x['y'] for x in X]))]
def cmp(A, B, sel=lambda x: True):
    by = collections.defaultdict(list)
    for (x, a), (_, b) in zip(A, B):
        if sel(x): by[x['t']].append(ll(b, x['y']) - ll(a, x['y']))
    T = list(by); rnd = random.Random(118); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
A, _ = roll(lambda x: [x['z']]); B, cb = roll(lambda x: [x['z'], x['c']])
out = dict(n=len(X), graph_nodes=len(W), coef=cb, all_2022_26=cmp(A, B), first5_2022_26=cmp(A, B, lambda x: x['early']))
(HERE / 'out_network_centrality.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
