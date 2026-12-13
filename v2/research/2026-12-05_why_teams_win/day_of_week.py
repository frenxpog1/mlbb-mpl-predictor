"""Round 404: day of week. Domestic series 2019-26 (out_rolling_predictions.csv ensemble) by weekday of the series date.
Descriptive: favourite win rate vs predicted, LL and calibration slope by weekday and weekend (Fri-Sun) vs Mon-Thu.
Test: logit(p) * (1 + b*weekend), b tuned 2019-21 (grid), scored 2022-26 (tournament bootstrap), pooled and per league."""
import collections, csv, datetime as dt, json, math, random
from common import HERE, events, ll
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
rows = []
for e in events():
    s = e['sid']
    if s not in R or not e['day']: continue
    wd = dt.date.fromisoformat(e['day']).weekday()
    rows.append(dict(t=R[s]['tournament'], lg=R[s]['league'], yr=R[s]['year'], y=int(R[s]['y']), p=float(R[s]['ensemble']), wd=wd, we=wd >= 4))
def slope(V):  # calibration slope by 1-d Newton on logit scale
    b = 1.
    for _ in range(25):
        g = h = 0.
        for r in V:
            x = lg(r['p']); q = sg(b * x); g += (r['y'] - q) * x; h += q * (1 - q) * x * x
        b += g / h
    return round(b, 3)
def desc(V):
    fav = [(r['p'] if r['p'] >= .5 else 1 - r['p'], (r['y'] == 1) == (r['p'] >= .5)) for r in V]
    return dict(n=len(V), fav_pred=round(sum(a for a, _ in fav) / len(fav), 4), fav_won=round(sum(b for _, b in fav) / len(fav), 4),
                ll=round(sum(ll(r['p'], r['y']) for r in V) / len(V), 5), slope=slope(V))
names = 'Mon Tue Wed Thu Fri Sat Sun'.split()
out = dict(by_weekday={names[d]: desc([r for r in rows if r['wd'] == d]) for d in range(7) if any(r['wd'] == d for r in rows)},
           weekend=desc([r for r in rows if r['we']]), weekday=desc([r for r in rows if not r['we']]))
f = lambda r, b: sg(lg(r['p']) * (1 + b * r['we']))
B = [-.2, -.1, -.05, 0, .05, .1, .2]
tr = [r for r in rows if r['yr'] <= '2021']; te = [r for r in rows if r['yr'] >= '2022']
def boot(V, b):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(f(r, b), r['y']) - ll(r['p'], r['y']))
    T = list(by); rnd = random.Random(404)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(n=len(V), d_ll=round(sum(map(sum, by.values())) / len(V), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
b0 = min(B, key=lambda b: sum(ll(f(r, b), r['y']) for r in tr))
out['test'] = dict(b_tuned_2019_21=b0, pooled=boot(te, b0),
                   per_league={L: boot([r for r in te if r['lg'] == L], b0) for L in sorted({r['lg'] for r in te})})
(HERE / 'out_day_of_week.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
