"""Round 114: team familiarity (team science: Berman, Down & Hill 2002 NBA shared experience; Huckman & Pisano surgical
team familiarity). Core events, roster cards (registered players; no per-map lineups). For each series and team:
average over player pairs on the card of maps previously played together on the same card (any team), and the share of
pairs with < 10 shared maps ('new pairs'). Pre-series terms log1p(avg shared) diff and new-pair share diff next to the
rolling ensemble, test 2022-26, tournament bootstrap. Residual (won - expected) by familiarity bucket."""
import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, events
from live_calibration import fit
ev = events(); Rm = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
shared = collections.Counter(); F = {}
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        fs = []
        for ps in e['players']:
            pr = list(itertools.combinations(sorted(set(ps)), 2))
            if len(pr) < 6: fs.append(None); continue
            v = [shared[p] for p in pr]; fs.append((sum(v) / len(v), sum(x < 10 for x in v) / len(v)))
        F[e['sid']] = fs
    for e in g:
        n = len(e['maps'])
        for ps in e['players']:
            for p in itertools.combinations(sorted(set(ps)), 2): shared[p] += n
lg = lambda p: math.log(min(max(p, 1e-4), 1 - 1e-4) / (1 - min(max(p, 1e-4), 1 - 1e-4)))
X = []
for sid, r in Rm.items():
    f = F.get(sid)
    if not f or None in f: continue
    X.append(dict(t=r['tournament'], year=int(r['year']), y=int(r['y']), p=float(r['ensemble']), z=lg(float(r['ensemble'])),
                  a=math.log1p(f[0][0]) - math.log1p(f[1][0]), b=f[0][1] - f[1][1], fa=f[0], fb=f[1]))
ll = lambda p, y: -math.log(p if y else 1 - p)
def roll(Z):
    P = []
    for yr in range(2022, 2027):
        tr = [x for x in X if x['year'] < yr]; bb = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(bb[0] + bb[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P, [round(float(v), 4) for v in fit(np.array([Z(x) for x in X]), np.array([x['y'] for x in X]))]
def cmp(A, B):
    by = collections.defaultdict(list)
    for (x, a), (_, b) in zip(A, B): by[x['t']].append(ll(b, x['y']) - ll(a, x['y']))
    T = list(by); rnd = random.Random(114); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
base, _ = roll(lambda x: [x['z']]); out = dict(n=len(X))
for k, Z in (('log_shared', lambda x: [x['z'], x['a']]), ('new_pair_share', lambda x: [x['z'], x['b']]), ('both', lambda x: [x['z'], x['a'], x['b']])):
    P, c = roll(Z); out[k] = dict(coef=c, **cmp(base, P))
bk = collections.defaultdict(list)
for x in X:
    if x['year'] < 2022: continue
    for f, w, pe in ((x['fa'], x['y'], x['p']), (x['fb'], 1 - x['y'], 1 - x['p'])):
        b = 'new(<0.5 pairs familiar)' if f[1] > .5 else ('mid' if f[0] < 60 else 'veteran core(60+ maps avg)')
        bk[b].append(w - pe)
out['resid_by_bucket_pts'] = {k: dict(n=len(v), resid=round(float(np.mean(v)) * 100, 1), se=round(float(np.std(v) / math.sqrt(len(v))) * 100, 1)) for k, v in bk.items()}
(HERE / 'out_familiarity.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
