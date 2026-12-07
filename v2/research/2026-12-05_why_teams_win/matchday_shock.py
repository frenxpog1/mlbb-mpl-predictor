"""Round 201: matchday common shock. Domestic rolling ensemble series; residual from the favourite's side
r = y_fav - p_fav. (1) Intra-day correlation: mean pairwise product of residuals for different series on the same
league-day vs a null that shuffles residuals across days within league-year (1,000 shuffles). (2) Live use: for
each series, m = mean residual of earlier same-league-day series (events() order); term o + b*m*sign(o) on
logit(ensemble), ridge-1; rolling 2023-26, tuning 2021-22, series bootstrap."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
EV = events(); ev = {e['sid']: e for e in EV}; pos = {e['sid']: i for i, e in enumerate(EV)}
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]; p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4); y = int(r['y'])
    f = p >= .5; R.append(dict(sid=r['sid'], y=y, p=p, o=math.log(p / (1 - p)), year=int(r['year']), lg=r['league'], day=e['day'][:10],
                               res=(y if f else 1 - y) - (p if f else 1 - p), pos=pos[r['sid']]))
R = [x for x in R if x['year'] >= 2021]; R.sort(key=lambda x: x['pos'])
grp = collections.defaultdict(list)
for x in R: grp[(x['lg'], x['day'])].append(x)
def stat(groups):
    s = n = 0
    for g in groups:
        v = [x['res'] for x in g]
        for i in range(len(v)):
            for j in range(i + 1, len(v)): s += v[i] * v[j]; n += 1
    return s / n, n
obs, npairs = stat(grp.values())
rng = random.Random(201); null = []
byly = collections.defaultdict(list)
for k, g in grp.items(): byly[(k[0], k[1][:4])].append(k)
for _ in range(1000):
    G = []
    for ly, keys in byly.items():
        vals = [x['res'] for k in keys for x in grp[k]]; rng.shuffle(vals); it = iter(vals)
        G += [[{'res': next(it)} for _ in grp[k]] for k in keys]
    null.append(stat(G)[0])
null = np.array(null); var = np.mean([x['res'] ** 2 for x in R])
out = dict(n_series=len(R), league_days=len(grp), pairs=npairs, mean_pair_product=round(obs, 5), icc_approx=round(obs / var, 4),
           null_mean=round(float(null.mean()), 5), p_one_sided=round(float((null >= obs).mean()), 3))
for x in R:
    prev = [y['res'] for y in grp[(x['lg'], x['day'])] if y['pos'] < x['pos']]
    x['m'] = float(np.mean(prev)) if prev else 0.; x['np'] = len(prev)
f = lambda x: x['m'] * (1 if x['o'] >= 0 else -1)
def fit1(xs):
    b = 0.
    for _ in range(30):
        g = h = 0.
        for x in xs:
            v = f(x); q = 1 / (1 + math.exp(-(x['o'] + b * v))); g += (x['y'] - q) * v; h += q * (1 - q) * v * v
        h += 1.; b += (g - b) / h
    return b
def roll(years):
    P = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr] or R[:1]); P += [(x, 1 / (1 + math.exp(-(x['o'] + b * f(x))))) for x in R if x['year'] == yr]
    return P
def cmp(P):
    d = [ll(p, x['y']) - ll(x['p'], x['y']) for x, p in P]; bs = sorted(np.mean([rng.choice(d) for _ in d]) for _ in range(2000))
    return dict(n=len(d), dLL=round(float(np.mean(d)), 5), ci=[round(float(bs[50]), 5), round(float(bs[1949]), 5)])
out['share_with_earlier_same_day'] = round(float(np.mean([x['np'] > 0 for x in R])), 3)
out['tune_2022'] = cmp(roll([2022]))['dLL']; out['rolling_2023_26'] = cmp(roll(range(2023, 2027))); out['coef_full'] = round(fit1(R), 3)
(HERE / 'out_matchday_shock.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
