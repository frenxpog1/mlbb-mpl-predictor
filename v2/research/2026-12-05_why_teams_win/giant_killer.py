"""Round 188 (Frenx-style): giant-killer persistence. Domestic series from out_rolling_predictions.csv; org as in
rivalry.py. Per org and tournament: underdog residual U = sum over series where the org was the underdog (its
ensemble p < .5) of (won - p). Is it a trait? (1) correlation of U/n between an org's consecutive domestic
tournaments (n >= 3 underdog series both); (2) term: when an org is the underdog, its shrunken previous-tournament
underdog residual U/(n+5) (favourite side gets minus the underdog's), on logit(ensemble), ridge-1 fit; rolling
2023-26 (series bootstrap), tuning 2021-22. Also the same for favourite residuals (flat-track bullies)."""
import collections, csv, json, math, random, re
import numpy as np
from common import HERE, ll, events
ev = {e['sid']: e for e in events()}; order = {s: i for i, s in enumerate(ev)}
SUF = re.compile(r'\b(esports?|e-sports|gaming|team|club|ph|id|my|sg|mlbb)\b')
def org(k): return re.sub(r'\s+', ' ', SUF.sub('', k.split('|')[-1].lower())).strip()
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['kind'] == 'international': continue
    p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
    R.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), p=p, o=math.log(p / (1 - p)), a=org(e['teams'][0]), b=org(e['teams'][1]), t=r['tournament']))
R.sort(key=lambda x: order[x['sid']])
# per org per tournament accumulators, in time order
acc = collections.defaultdict(lambda: collections.defaultdict(lambda: [0., 0, 0., 0]))  # org -> t -> [U, nU, F, nF]
torder = collections.defaultdict(list)
for x in R:
    for o, won, p in ((x['a'], x['y'], x['p']), (x['b'], 1 - x['y'], 1 - x['p'])):
        if x['t'] not in torder[o]: torder[o].append(x['t'])
        a = acc[o][x['t']]
        if p < .5: a[0] += won - p; a[1] += 1
        else: a[2] += won - p; a[3] += 1
def prev(o, t):
    ts = torder[o]; i = ts.index(t); return acc[o][ts[i - 1]] if i > 0 else None
K = 5
for x in R:
    pa, pb = prev(x['a'], x['t']), prev(x['b'], x['t'])
    ua = pa[0] / (pa[1] + K) if pa else 0.; ub = pb[0] / (pb[1] + K) if pb else 0.
    fa = pa[2] / (pa[3] + K) if pa else 0.; fb = pb[2] / (pb[3] + K) if pb else 0.
    # underdog term: underdog's giant-killer score, signed toward team a
    x['gk'] = ua if x['p'] < .5 else -ub
    x['fb'] = fa if x['p'] >= .5 else -fb
pairs = {'underdog': [], 'favourite': []}
for o, ts in torder.items():
    for t0, t1 in zip(ts, ts[1:]):
        a0, a1 = acc[o][t0], acc[o][t1]
        if a0[1] >= 3 and a1[1] >= 3: pairs['underdog'].append((a0[0] / a0[1], a1[0] / a1[1]))
        if a0[3] >= 3 and a1[3] >= 3: pairs['favourite'].append((a0[2] / a0[3], a1[2] / a1[3]))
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
def roll(f, years):
    P = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], f)
        P += [(x, 1 / (1 + math.exp(-(x['o'] + b * f(x))))) for x in R if x['year'] == yr]
    return P
def cmp(P):
    d = [ll(p, x['y']) - ll(x['p'], x['y']) for x, p in P]; rng = random.Random(188)
    bs = sorted(np.mean([rng.choice(d) for _ in d]) for _ in range(2000))
    return dict(n=len(d), dLL=round(float(np.mean(d)), 5), ci=[round(float(bs[50]), 5), round(float(bs[1949]), 5)])
out = {'n_series': len(R)}
for k, v in pairs.items():
    a = np.array(v); out[k + '_persistence'] = dict(n_pairs=len(a), r=round(float(np.corrcoef(a.T)[0, 1]), 3), mean_resid=round(float(a[:, 0].mean()), 3))
# descriptive: underdogs whose previous giant-killer score was top tercile
U = [x for x in R if x['gk'] != 0]
gk_abs = [abs(x['gk']) for x in U]
def und(rows):
    if not rows: return None
    a = np.array([((x['y'] if x['p'] < .5 else 1 - x['y']), min(x['p'], 1 - x['p'])) for x in rows]); se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), underdog_won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3), excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
sgk = lambda x: x['gk'] if x['p'] < .5 else -x['gk']   # underdog's own score
out['underdogs_with_prior_giant_killing'] = und([x for x in R if sgk(x) > .05]); out['underdogs_with_prior_flop'] = und([x for x in R if sgk(x) < -.05])
for name, f in (('giant_killer', lambda x: x['gk']), ('flat_track_bully', lambda x: x['fb'])):
    out[name] = dict(tune_2021_22=cmp(roll(f, range(2021, 2023)))['dLL'], rolling_2023_26=cmp(roll(f, range(2023, 2027))), full_coef=round(fit1(R, f), 3))
(HERE / 'out_giant_killer.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
