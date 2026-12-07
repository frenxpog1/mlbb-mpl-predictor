"""Round 169 (Frenx-style): rivalries. Org = team name without the tournament prefix, lowercased, common suffixes
stripped (esports, gaming, team, ph/id/my/sg). For each domestic series: past meetings of the two orgs across all
earlier seasons (n) and the head-to-head residual H = sum(result - ensemble p) over those meetings, from team1's view.
Terms on logit(ensemble): fav-scaling x log(1+n) (do repeated pairs flatten favourites?), and H/(n+k) with k=5
(does H2H carry info beyond ratings?). Rolling 2023-26, series bootstrap; tuning 2021-22."""
import collections, csv, json, math, random, re
import numpy as np
from common import HERE, ll, events
ev = {e['sid']: e for e in events()}
SUF = re.compile(r'\b(esports?|e-sports|gaming|team|club|ph|id|my|sg|mlbb)\b')
def org(k): return re.sub(r'\s+', ' ', SUF.sub('', k.split('|')[-1].lower())).strip()
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4); e = ev[r['sid']]
    R.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), p=p, o=math.log(p / (1 - p)), a=org(e['teams'][0]), b=org(e['teams'][1]), day=e['day'], t=r['tournament']))
order = {e: i for i, e in enumerate(ev)}
R.sort(key=lambda x: order[x['sid']])
hist = collections.defaultdict(list)    # frozenset -> [(tournament, winner org, residual for org a sorted)]
for x in R:
    k = tuple(sorted((x['a'], x['b']))); past = [h for h in hist[k] if h[0] != x['t']]
    n = len(past); s = 1 if x['a'] == k[0] else -1
    H = s * sum(h[1] for h in past)
    x.update(n=n, H=H, same_season=len(hist[k]) - n)
    hist[k].append((x['t'], s * (x['y'] - x['p'])))
def feat(v, x):
    if v == 'fav_x_logn': return x['o'] * math.log1p(x['n'])
    if v == 'h2h': return x['H'] / (x['n'] + 5)
def fit1(xs, f):
    b = 0.
    for _ in range(30):
        g = h = 0.
        for x in xs:
            v = f(x)
            if not v: continue
            q = 1 / (1 + math.exp(-(x['o'] + b * v))); g += (x['y'] - q) * v; h += q * (1 - q) * v * v
        h += 1.0; b += (g - b) / h
    return b
def roll(v, years):
    out = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], lambda x: feat(v, x))
        out += [(x, 1 / (1 + math.exp(-(x['o'] + b * feat(v, x))))) for x in R if x['year'] == yr]
    return out
def cmp(P):
    d = [ll(p, x['y']) - ll(x['p'], x['y']) for x, p in P]; rng = random.Random(169)
    bs = sorted(np.mean([rng.choice(d) for _ in d]) for _ in range(2000))
    return dict(n=len(d), dLL=round(float(np.mean(d)), 5), ci=[round(float(bs[50]), 5), round(float(bs[1949]), 5)])
def desc(rows):
    if not rows: return None
    a = np.array([(x['y'] if x['p'] >= .5 else 1 - x['y'], max(x['p'], 1 - x['p'])) for x in rows]); se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), fav_won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3), excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
out = {'n': len(R), 'orgs': len({x['a'] for x in R} | {x['b'] for x in R}),
       'favourites_by_past_meetings': {lab: desc([x for x in R if lo <= x['n'] < hi]) for lab, lo, hi in (('0', 0, 1), ('1-4', 1, 5), ('5-9', 5, 10), ('10-19', 10, 20), ('20+', 20, 999))}}
# does H2H agree with the result? split by sign of H when n>=5
hh = [x for x in R if x['n'] >= 5 and x['H'] != 0]
a = np.array([(x['y'] if x['H'] > 0 else 1 - x['y'], x['p'] if x['H'] > 0 else 1 - x['p']) for x in hh])
out['h2h_favoured_side_n5plus'] = dict(n=len(a), won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3))
top = collections.Counter(tuple(sorted((x['a'], x['b']))) for x in R).most_common(8)
out['most_played_pairs'] = [[' vs '.join(k), c] for k, c in top]
VARS = ('fav_x_logn', 'h2h')
out['tune_2021_22'] = {v: cmp(roll(v, range(2021, 2023)))['dLL'] for v in VARS}
out['rolling_2023_26'] = {v: cmp(roll(v, range(2023, 2027))) for v in VARS}
out['full_coef'] = {v: round(fit1(R, lambda x, v=v: feat(v, x)), 3) for v in VARS}
(HERE / 'out_rivalry.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
