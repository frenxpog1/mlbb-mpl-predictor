"""R305: meta diversity as moderator of the favourite's edge (pre-match). Diversity at day d = effective number of heroes
(1 / Simpson sum p_i^2) over all picks in the 30 days before d, all three draft layers (core+extra+more, de-duplicated by
(sid,g)). Rolling predictions (out_rolling_predictions.csv, ensemble): (1) calibration slope of logit(p) by diversity
tercile (terciles from <= previous years); (2) walk-forward per year: y ~ a + b*x vs y ~ a + b*x + c*x*dz, train on
years < Y (2019 on), dz standardised on training rows; tournament bootstrap of dLL. Out: out_meta_diversity.json.
"""
import csv, json, math, random, collections, bisect, datetime
import numpy as np
from common import HERE, events
from draft_features import load_maps
from hero_alias import canon_maps
V = HERE.parents[1] / 'data/multi_league'
EXTRA = V / 'mac_update_2026-12-06/liquipedia_extra'; MORE = V / 'mac_update_2026-12-06b/liquipedia_more'
seen = set(); maps = []
for m in load_maps() + load_maps(EXTRA) + load_maps(MORE):
    k = (m['sid'], m['g'])
    if k in seen: continue
    seen.add(k); maps.append(m)
maps = canon_maps(maps)
byday = collections.defaultdict(collections.Counter)
for m in maps:
    for h in m['a'] + m['b']: byday[m['day']][h] += 1
days = sorted(byday)
def diversity(d):
    c = collections.Counter(); i = bisect.bisect_left(days, d - 30)
    while i < len(days) and days[i] < d: c.update(byday[days[i]]); i += 1
    n = sum(c.values())
    if n < 200: return None
    return 1 / sum((v / n) ** 2 for v in c.values())
E = {e['sid']: e for e in events()}
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv')):
    e = E.get(r['sid']);
    if not e: continue
    d = datetime.date.fromisoformat(e['day']).toordinal(); dv = diversity(d)
    if dv is None: continue
    p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
    R.append(dict(year=int(r['year']), y=int(r['y']), x=math.log(p / (1 - p)), dv=dv, t=r['tournament']))
def fitlr(X, y, it=30):
    w = np.zeros(X.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-X @ w)); g = X.T @ (y - p); H = (X * (p * (1 - p))[:, None]).T @ X + 1e-6 * np.eye(len(w))
        w += np.linalg.solve(H, g)
    return w
def llv(p, y): p = np.clip(p, 1e-6, 1 - 1e-6); return -(y * np.log(p) + (1 - y) * np.log(1 - p))
years = sorted({r['year'] for r in R}); out = dict(rows=len(R), years=years)
out['diversity_by_year'] = {y: round(float(np.mean([r['dv'] for r in R if r['year'] == y])), 1) for y in years}
# (1) slopes by tercile (pooled terciles, descriptive)
dvs = np.array([r['dv'] for r in R]); q1, q2 = np.quantile(dvs, [1 / 3, 2 / 3]); sl = {}
for nm, lo, hi in (('low', -1, q1), ('mid', q1, q2), ('high', q2, 1e9)):
    S = [r for r in R if lo < r['dv'] <= hi]; X = np.array([[1, r['x']] for r in S]); y = np.array([r['y'] for r in S], float)
    w = fitlr(X, y); acc = float(np.mean((np.array([r['x'] for r in S]) > 0) == (y == 1)))
    sl[nm] = dict(n=len(S), slope=round(float(w[1]), 3), intercept=round(float(w[0]), 3), acc=round(acc, 4), eff_heroes=[round(lo, 1), round(min(hi, dvs.max()), 1)])
out['tercile_slopes'] = sl
# (2) walk-forward interaction
L0 = []; L1 = []; T = []; Y = []; coefs = {}
for Yr in years:
    tr = [r for r in R if r['year'] < Yr]; te = [r for r in R if r['year'] == Yr]
    if len(tr) < 300 or not te: continue
    mu = np.mean([r['dv'] for r in tr]); sd = np.std([r['dv'] for r in tr])
    def M(S, inter): return np.array([[1, r['x']] + ([r['x'] * (r['dv'] - mu) / sd] if inter else []) for r in S])
    ytr = np.array([r['y'] for r in tr], float); yte = np.array([r['y'] for r in te], float)
    w0 = fitlr(M(tr, 0), ytr); w1 = fitlr(M(tr, 1), ytr); coefs[Yr] = round(float(w1[2]), 3)
    L0 += list(llv(1 / (1 + np.exp(-M(te, 0) @ w0)), yte)); L1 += list(llv(1 / (1 + np.exp(-M(te, 1) @ w1)), yte))
    T += [r['t'] for r in te]; Y += [Yr] * len(te)
L0 = np.array(L0); L1 = np.array(L1); D = L1 - L0; T = np.array(T); Y = np.array(Y)
tours = sorted(set(T)); idx = {t: np.where(T == t)[0] for t in tours}; rng = random.Random(305); bs = []
for _ in range(2000):
    ii = np.concatenate([idx[t] for t in rng.choices(tours, k=len(tours))]); bs.append(D[ii].mean())
out['interaction'] = dict(n=len(D), base_ll=round(float(L0.mean()), 4), dLL=round(float(D.mean()), 5),
    ci=[round(float(np.quantile(bs, .025)), 5), round(float(np.quantile(bs, .975)), 5)],
    by_year={int(y): round(float(D[Y == y].mean()), 5) for y in sorted(set(Y))}, coef_by_train_end=coefs)
json.dump(out, open(HERE / 'out_meta_diversity.json', 'w'), indent=1); print(json.dumps(out, indent=1))
