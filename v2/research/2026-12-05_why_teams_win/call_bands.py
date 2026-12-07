"""Round 197: how sure is a quoted chance? (a) Practical table: for each quoted favourite band, the actual win rate
2023-26 (rolling ensemble, domestic) with a 90% series-bootstrap interval. (b) New uncertainty proxy (R157 used
games played): disagreement between ensemble members (sd of logit elo/kalman/eb_kalman). Calibration slope by
disagreement tercile, and a shrink term logit*(1+b*disagreement_z) tuned rolling (fit on years before)."""
import csv, json, math, random
import numpy as np
from common import HERE, ll
lg = lambda p: math.log(p / (1 - p))
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    ps = [min(max(float(r[k]), 1e-4), 1 - 1e-4) for k in ('elo', 'kalman', 'eb_kalman', 'ensemble')]
    R.append(dict(y=int(r['y']), year=int(r['year']), p=ps[3], o=lg(ps[3]), dis=float(np.std([lg(q) for q in ps[:3]]))))
T = [x for x in R if x['year'] >= 2023]; rng = random.Random(197)
BANDS = [(.5, .55), (.55, .6), (.6, .65), (.65, .7), (.7, .75), (.75, .8), (.8, .85), (.85, 1.01)]
tab = []
for lo, hi in BANDS:
    rs = [((x['y'] if x['p'] >= .5 else 1 - x['y']), max(x['p'], 1 - x['p'])) for x in T if lo <= max(x['p'], 1 - x['p']) < hi]
    w = [a for a, _ in rs]; bs = sorted(np.mean([rng.choice(w) for _ in w]) for _ in range(2000))
    tab.append(dict(band=f'{int(lo*100)}-{min(int(hi*100),100)}%', n=len(rs), quoted=round(float(np.mean([b for _, b in rs])), 3), actual=round(float(np.mean(w)), 3), ci90=[round(float(bs[100]), 3), round(float(bs[1899]), 3)]))
def slope(rs):
    b = 1.
    for _ in range(30):
        g = h = 0.
        for x in rs:
            q = 1 / (1 + math.exp(-b * x['o'])); g += (x['y'] - q) * x['o']; h += q * (1 - q) * x['o'] ** 2
        b += g / h
    return round(b, 3)
qs = np.quantile([x['dis'] for x in T], [1 / 3, 2 / 3])
terc = {lab: [x for x in T if lo <= x['dis'] < hi] for lab, lo, hi in (('low', -1, qs[0]), ('mid', qs[0], qs[1]), ('high', qs[1], 99))}
out = dict(table=tab, disagreement_terciles={k: dict(n=len(v), slope=slope(v), acc=round(float(np.mean([(x['p'] >= .5) == x['y'] for x in v])), 3)) for k, v in terc.items()})
mu, sd = np.mean([x['dis'] for x in R if x['year'] < 2023]), np.std([x['dis'] for x in R if x['year'] < 2023])
for x in R: x['dz'] = (x['dis'] - mu) / sd
def fitb(rs):
    b = 0.
    for _ in range(30):
        g = h = 0.
        for x in rs:
            v = x['o'] * x['dz']; q = 1 / (1 + math.exp(-(x['o'] + b * v))); g += (x['y'] - q) * v; h += q * (1 - q) * v * v
        h += 1.; b += (g - b) / h
    return b
P = []
for yr in range(2023, 2027):
    b = fitb([x for x in R if x['year'] < yr]); P += [(x, 1 / (1 + math.exp(-(x['o'] + b * x['o'] * x['dz'])))) for x in R if x['year'] == yr]
d = [ll(p, x['y']) - ll(x['p'], x['y']) for x, p in P]; bs = sorted(np.mean([rng.choice(d) for _ in d]) for _ in range(2000))
out['disagreement_term'] = dict(n=len(d), dLL=round(float(np.mean(d)), 5), ci=[round(float(bs[50]), 5), round(float(bs[1949]), 5)], coef_full=round(fitb(R), 3))
(HERE / 'out_call_bands.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
