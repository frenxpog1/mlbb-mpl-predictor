"""Round 214: opening-schedule bias. Do teams that face strong opponents in their first 3 series of a domestic
tournament get under-rated afterwards (ratings fall after expected losses only if K/uncertainty over-reacts)?
Domestic, rolling ensemble (out_rolling_predictions.csv). Per team-season:
 (a) hindsight early difficulty = mean full-tournament BT strength of the first 3 opponents (descriptive, uses future);
 (b) usable early difficulty = 1 - mean ensemble win chance of the team in its first 3 series (known at series 4).
Outcome: residual y - p for the team's series 4-15. Tournament-clustered z of the slope of residual on difficulty
(z-scored within league-year). Usable term: logit p + b*(dA - dB) fitted 2019-22, tested 2023-26 (LL, series bootstrap)."""
import collections, csv, json, math
import numpy as np
from common import HERE, LEAGUES, events
from hindsight import bt_fit
ev = events(); ens = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))}
recs = []  # per team-series 4-15: tournament, year, league, residual, dh, du ; per series for term: (year, p, y, duA, duB)
ser = []
for lg in LEAGUES:
    by_t = collections.OrderedDict()
    for e in ev:
        if e['league'] == lg and e['kind'] == 'domestic': by_t.setdefault(e['tournament'], []).append(e)
    for t, ss in by_t.items():
        teams = sorted({x for e in ss for x in e['teams']})
        th = bt_fit([(o['teams'][0], o['teams'][1], int(w == 1)) for o in ss for w in o['maps']], teams)
        hist = collections.defaultdict(list)   # team -> list of (opp, p_team)
        for e in ss:
            a, b = e['teams']; p = ens.get(e['sid'])
            if p is None: continue
            y = int(e['s1'] > e['s2']); yr = int(e['day'][:4]); dec = e['s1'] != e['s2']
            du = {}
            for x, o, px, yx in ((a, b, p, y), (b, a, 1 - p, 1 - y)):
                h = hist[x]
                if len(h) >= 3:
                    du[x] = 1 - np.mean([q for _, q in h[:3]]); dh = np.mean([th[oo] for oo, _ in h[:3]])
                    if len(h) < 15 and dec: recs.append(dict(t=t, yr=yr, lg=lg, r=yx - px, dh=dh, du=du[x]))
            if dec and a in du and b in du: ser.append((yr, lg, p, y, du[a] - du[b], t))
            hist[a].append((b, p)); hist[b].append((a, 1 - p))
def zs(vals, keys):
    out = np.zeros(len(vals)); vals = np.array(vals)
    for k in set(keys):
        m = np.array([kk == k for kk in keys]); v = vals[m]; out[m] = (v - v.mean()) / (v.std() + 1e-9)
    return out
res = {}
for name in ['dh', 'du']:
    for period, sel in [('2019-22', lambda r: r['yr'] <= 2022), ('2023-26', lambda r: r['yr'] >= 2023)]:
        R = [r for r in recs if sel(r)]
        x = zs([r[name] for r in R], [(r['lg'], r['yr']) for r in R]); y = np.array([r['r'] for r in R])
        b = float((x * y).sum() / (x * x).sum())
        # tournament-clustered se
        g = collections.defaultdict(float)
        for xi, yi, r in zip(x, y, R): g[r['t']] += xi * (yi - b * xi)
        se = math.sqrt(sum(v * v for v in g.values())) / (x * x).sum()
        hi = y[x > .67].mean(); lo = y[x < -.67].mean()
        res[f'{name}_{period}'] = dict(n=len(R), slope_pts_per_sd=round(100 * b, 2), z=round(b / se, 2),
                                      resid_hard_start_pts=round(100 * hi, 1), resid_easy_start_pts=round(100 * lo, 1))
# usable term
lg_ = lambda p: math.log(p / (1 - p))
def fit(rows):
    b = 0.
    for _ in range(30):
        g = h = 0.
        for _, _, p, y, d, _ in rows:
            q = 1 / (1 + math.exp(-(lg_(min(max(p, 1e-4), 1 - 1e-4)) + b * d))); g += (y - q) * d; h += q * (1 - q) * d * d
        b += g / (h + 1.)   # ridge 1
    return b
tr = [s for s in ser if s[0] <= 2022]; te = [s for s in ser if s[0] >= 2023]
b = fit(tr)
def lls(rows, b):
    out = []
    for _, _, p, y, d, _ in rows:
        p = min(max(p, 1e-4), 1 - 1e-4); q = 1 / (1 + math.exp(-(lg_(p) + b * d)))
        out.append((-math.log(q if y else 1 - q)) - (-math.log(p if y else 1 - p)))
    return np.array(out)
d = lls(te, b); rng = np.random.default_rng(214)
bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
res['term'] = dict(coef_logit_per_unit=round(b, 3), n_train=len(tr), n_test=len(te), dLL=round(float(d.mean()), 5),
                   ci95=[round(float(np.quantile(bs, .025)), 5), round(float(np.quantile(bs, .975)), 5)])
(HERE / 'out_opening_schedule.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
