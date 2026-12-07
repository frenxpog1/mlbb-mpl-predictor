"""Round 189 (literature dive 2, cheapest untested idea): temporalized Massey (Cattelan-style recurrence, arXiv
1702.00585) on map margins. Per org (rivalry.py org(), all leagues + internationals, chronological):
r_a <- (1-w) r_a + w (r_b + spread), spread = (maps won - maps lost)/maps played, w = 1/min(m, M) (m = org's
series so far; M caps memory = exponential forgetting). Ratings before each series. Test: logit(ensemble) +
beta * (r_a - r_b), ridge-1 logistic offset fit; M tuned on 2021-22 from {10, 20, 40, 80}; rolling 2023-26, series
bootstrap; also Massey alone vs ensemble (accuracy, LL)."""
import collections, csv, json, math, random, re
import numpy as np
from common import HERE, ll, events
EV = events(); ev = {e['sid']: e for e in EV}
SUF = re.compile(r'\b(esports?|e-sports|gaming|team|club|ph|id|my|sg|mlbb)\b')
def org(k): return re.sub(r'\s+', ' ', SUF.sub('', k.split('|')[-1].lower())).strip()
def massey(M):
    r = collections.defaultdict(float); m = collections.Counter(); D = {}
    for e in EV:
        a, b = org(e['teams'][0]), org(e['teams'][1]); D[e['sid']] = r[a] - r[b]
        n = (e['s1'] or 0) + (e['s2'] or 0)
        if not n: continue
        sp = (e['s1'] - e['s2']) / n; ra, rb = r[a], r[b]
        m[a] += 1; m[b] += 1
        wa, wb = 1 / min(m[a], M), 1 / min(m[b], M)
        r[a] = (1 - wa) * ra + wa * (rb + sp); r[b] = (1 - wb) * rb + wb * (ra - sp)
    return D
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
    R.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), p=p, o=math.log(p / (1 - p))))
def fit1(xs, f, off=True):
    b = 0.; c = 0.
    for _ in range(40):
        g = h = 0.
        for x in xs:
            v = f(x); q = 1 / (1 + math.exp(-((x['o'] if off else 0) + b * v))); g += (x['y'] - q) * v; h += q * (1 - q) * v * v
        h += 1.0; b += (g - b) / h
    return b
def roll(f, years, off=True):
    P = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], f, off)
        P += [(x, 1 / (1 + math.exp(-((x['o'] if off else 0) + b * f(x))))) for x in R if x['year'] == yr]
    return P
def cmp(P):
    d = [ll(p, x['y']) - ll(x['p'], x['y']) for x, p in P]; rng = random.Random(189)
    bs = sorted(np.mean([rng.choice(d) for _ in d]) for _ in range(2000))
    acc = np.mean([(p >= .5) == x['y'] for x, p in P]); acc0 = np.mean([(x['p'] >= .5) == x['y'] for x, p in P])
    return dict(n=len(d), dLL=round(float(np.mean(d)), 5), ci=[round(float(bs[50]), 5), round(float(bs[1949]), 5)], acc=round(float(acc), 4), acc_ens=round(float(acc0), 4))
out = {'tune_2021_22': {}}
DS = {}
for M in (10, 20, 40, 80):
    DS[M] = massey(M)
    for x in R: x['m%d' % M] = DS[M][x['sid']]
    out['tune_2021_22'][M] = cmp(roll(lambda x, M=M: x['m%d' % M], range(2021, 2023)))['dLL']
best = min(out['tune_2021_22'], key=out['tune_2021_22'].get); out['M'] = best
f = lambda x: x['m%d' % best]
out['blend_rolling_2023_26'] = cmp(roll(f, range(2023, 2027)))
out['massey_alone_rolling_2023_26'] = cmp(roll(f, range(2023, 2027), off=False))
out['blend_coef_full'] = round(fit1(R, f), 3)
(HERE / 'out_massey_temporal.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
