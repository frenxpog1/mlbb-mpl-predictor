"""Round 184: Bo5/Bo7 hero-pool depth. Per org (rivalry.org), heroes it played on core maps in the 60 days before
the series day (earlier days only): distinct count and effective number exp(entropy). Terms on logit(ensemble):
pool = log(eff_a) - log(eff_b); pool x long (Bo5/Bo7); and pool x Bo3 for contrast. Does depth matter more when bans
and picks accumulate over a long series? Rolling 2023-26, series bootstrap, tuning 2021-22. R133 (pool depth under
targeted bans in the map model) was worse."""
import collections, csv, json, math, datetime as dt
import numpy as np
from common import HERE, events
from draft_features import load_maps
from hero_alias import canon_maps
from rivalry import org, fit1, cmp
EV = events(); E = {e['sid']: e for e in EV}
hist = collections.defaultdict(list)   # org -> [(day, hero)]
for m in canon_maps(load_maps()):
    e = E.get(m['sid'])
    if not e: continue
    for k, hs in ((e['teams'][0], m['a']), (e['teams'][1], m['b'])):
        for h in hs: hist[org(k)].append((m['day'], h))
for v in hist.values(): v.sort()
import bisect
def pool(o, d):
    v = hist.get(o, []); i = bisect.bisect_left(v, (d, '')); j = bisect.bisect_left(v, (d - 60, ''))
    c = collections.Counter(h for _, h in v[j:i]); n = sum(c.values())
    if n < 20: return None
    H = -sum(x / n * math.log(x / n) for x in c.values()); return math.exp(H), len(c)
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]; d = dt.date.fromisoformat(e['day']).toordinal(); pa, pb = pool(org(e['teams'][0]), d), pool(org(e['teams'][1]), d)
    p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
    R.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), p=p, o=math.log(p / (1 - p)), bo=e['bo'],
                  f=(math.log(pa[0]) - math.log(pb[0])) if pa and pb else 0., dn=(pa[1] - pb[1]) if pa and pb else 0))
def feat(v, x):
    if v == 'pool': return x['f']
    if v == 'pool_x_long': return x['f'] * (x['bo'] >= 5)
    if v == 'pool_x_bo3': return x['f'] * (x['bo'] == 3)
def roll(v, years):
    o = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], lambda x: feat(v, x))
        o += [(x, 1 / (1 + math.exp(-(x['o'] + b * feat(v, x))))) for x in R if x['year'] == yr]
    return o
def desc(rows):
    rows = [x for x in rows if x['f'] != 0]
    a = np.array([(x['y'] if x['f'] > 0 else 1 - x['y'], x['p'] if x['f'] > 0 else 1 - x['p']) for x in rows]); se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), deeper_won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3), excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
VARS = ('pool', 'pool_x_long', 'pool_x_bo3')
out = {'series_with_pools': sum(x['f'] != 0 for x in R), 
       'deeper_pool_side': {'bo3': desc([x for x in R if x['bo'] == 3]), 'bo5_7': desc([x for x in R if x['bo'] >= 5])},
       'tune_2021_22': {v: cmp(roll(v, range(2021, 2023)))['dLL'] for v in VARS}, 'rolling_2023_26': {v: cmp(roll(v, range(2023, 2027))) for v in VARS},
       'full_coef': {v: round(fit1(R, lambda x, v=v: feat(v, x)), 3) for v in VARS}}
(HERE / 'out_pool_depth.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
