"""Round 217 (KenPom idea, R211): does a head-coach change cost strong teams more than weak ones?
Teams keeping their core (>=3 same players, same league) as in coach_change.py (R5b). prev = previous team-season
strength (portability.strengths, hindsight season strength), changed = head coach differs.
(a) Strength change: delta ~ prev + changed + changed x prev (bootstrap CI), 2019-26.
(b) Usable: residual (y - rolling ensemble p) over the team's first 5 / 10 series ~ changed, changed x prev_z
    (prev_z = prev strength z-scored within league; known before the season). Tournament-clustered z.
(c) Term logit p + b1*changed + b2*changed*prev_z (diff A-B) fitted <=2022, tested 2023-26 on first-10 series."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, events
from portability import strengths
from coaches import staff_map
ev = events(); S, start, league, roster = strengths(ev); st = staff_map()
def head(x):
    t, c = x.split('|', 1); s = st.get((t, c), [])
    h = [p for p, k in s if k == 'head'] or [p for p, k in s if k == 'assistant']
    return h[0] if h else None
order = sorted(S, key=lambda x: start[x.split('|')[0]]); last = {}; info = {}
for x in order:
    ps = [p for p in roster[x] if p]; prev = collections.Counter(last[p] for p in ps if p in last)
    if prev:
        y, n = prev.most_common(1)[0]
        if n >= 3 and league[y.split('|')[0]] == league[x.split('|')[0]] and head(x) and head(y):
            info[x] = dict(prev=S[y], delta=S[x] - S[y], changed=int(head(x) != head(y)), lg=league[x.split('|')[0]], yr=int(start[x.split('|')[0]][:4]))
    for p in ps: last[p] = x
# z-score prev within league
by = collections.defaultdict(list)
for v in info.values(): by[v['lg']].append(v['prev'])
for v in info.values(): v['pz'] = (v['prev'] - np.mean(by[v['lg']])) / (np.std(by[v['lg']]) + 1e-9)
R = [v for v in info.values() if v['yr'] >= 2019]
X = np.array([[v['prev'], v['changed'], v['changed'] * v['pz'], 1.] for v in R]); Y = np.array([v['delta'] for v in R])
b = np.linalg.lstsq(X, Y, rcond=None)[0]; rng = random.Random(217); bs = []
for _ in range(2000):
    idx = [rng.randrange(len(R)) for _ in R]; bs.append(np.linalg.lstsq(X[idx], Y[idx], rcond=None)[0][1:3])
bs = np.array(bs)
res = dict(a_strength_change=dict(n=len(R), n_changed=int(sum(v['changed'] for v in R)), changed=round(float(b[1]), 3),
            changed_ci=[round(float(np.quantile(bs[:, 0], .025)), 3), round(float(np.quantile(bs[:, 0], .975)), 3)],
            changed_x_prevz=round(float(b[2]), 3), changed_x_prevz_ci=[round(float(np.quantile(bs[:, 1], .025)), 3), round(float(np.quantile(bs[:, 1], .975)), 3)],
            strong_changed_mean_delta=round(float(np.mean([v['delta'] for v in R if v['changed'] and v['pz'] > .5])), 3),
            strong_kept_mean_delta=round(float(np.mean([v['delta'] for v in R if not v['changed'] and v['pz'] > .5])), 3),
            weak_changed_mean_delta=round(float(np.mean([v['delta'] for v in R if v['changed'] and v['pz'] < -.5])), 3),
            weak_kept_mean_delta=round(float(np.mean([v['delta'] for v in R if not v['changed'] and v['pz'] < -.5])), 3)))
# (b)/(c) residuals on the rolling ensemble
ens = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))}
rows = []; cnt = collections.Counter(); ser = []
for e in ev:
    p = ens.get(e['sid'])
    if p is None or e['s1'] == e['s2']: continue
    y = int(e['s1'] > e['s2']); f = []
    for i, (x, px, yx) in enumerate(((e['teams'][0], p, y), (e['teams'][1], 1 - p, 1 - y))):
        cnt[x] += 1; v = info.get(x)
        if v and cnt[x] <= 10: rows.append(dict(t=e['tournament'], yr=int(e['day'][:4]), r=yx - px, c=v['changed'], cz=v['changed'] * v['pz'], k=cnt[x]))
        f.append((v['changed'], v['changed'] * v['pz']) if v and cnt[x] <= 10 else (0, 0.))
    if any(cnt[x] <= 10 for x in e['teams']): ser.append((int(e['day'][:4]), p, y, f[0][0] - f[1][0], f[0][1] - f[1][1]))
def clus(Rr, key):
    x = np.array([r[key] for r in Rr], float); y = np.array([r['r'] for r in Rr]); x = x - x.mean()
    bb = (x * y).sum() / (x * x).sum(); g = collections.defaultdict(float)
    for xi, yi, r in zip(x, y, Rr): g[r['t']] += xi * (yi - bb * xi)
    se = math.sqrt(sum(v * v for v in g.values())) / (x * x).sum(); return dict(coef_pts=round(100 * bb, 2), z=round(bb / se, 2))
for lab, kmax in (('first5', 5), ('first10', 10)):
    Rr = [r for r in rows if r['k'] <= kmax]
    res[f'b_{lab}'] = dict(n=len(Rr), changed=clus(Rr, 'c'), changed_x_prevz=clus(Rr, 'cz'),
                           strong_changed_resid_pts=round(100 * np.mean([r['r'] for r in Rr if r['c'] and r['cz'] > .5]), 1),
                           weak_changed_resid_pts=round(100 * np.mean([r['r'] for r in Rr if r['c'] and r['cz'] < -.5]), 1))
L = lambda p: math.log(p / (1 - p))
def fit(T):
    b = np.zeros(2)
    for _ in range(30):
        g = np.zeros(2); H = np.eye(2)
        for _, p, y, d1, d2 in T:
            x = np.array([d1, d2]); q = 1 / (1 + math.exp(-(L(min(max(p, 1e-4), 1 - 1e-4)) + b @ x))); g += (y - q) * x; H += q * (1 - q) * np.outer(x, x)
        b = b + np.linalg.solve(H, g - b)
    return b
tr = [s for s in ser if s[0] <= 2022]; te = [s for s in ser if s[0] >= 2023]; bb = fit(tr); d = []
for _, p, y, d1, d2 in te:
    p = min(max(p, 1e-4), 1 - 1e-4); q = 1 / (1 + math.exp(-(L(p) + bb @ np.array([d1, d2])))); d.append(-math.log(q if y else 1 - q) + math.log(p if y else 1 - p))
d = np.array(d); rg = np.random.default_rng(217); bsd = [d[rg.integers(0, len(d), len(d))].mean() for _ in range(2000)]
res['c_term'] = dict(coef=[round(float(x), 3) for x in bb], n_train=len(tr), n_test=len(te), dLL=round(float(d.mean()), 5),
                     ci95=[round(float(np.quantile(bsd, .025)), 5), round(float(np.quantile(bsd, .975)), 5)])
(HERE / 'out_coach_strength.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
