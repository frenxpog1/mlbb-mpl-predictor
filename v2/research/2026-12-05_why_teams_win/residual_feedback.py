"""Round 384b: exploit the early-season lag-1 residual autocorrelation found in residual_autocorr.py. For a series
where either team has played < 5 series of the tournament, add c * (last residual of A - last residual of B) to the
ensemble logit (residuals of each team's previous series this tournament, ensemble model, 0 if none). c tuned on
2019-21, scored on 2022-26 (tournament bootstrap); also c tuned expanding per year."""
import collections, csv, json, math, random
from common import HERE, events, ll

R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
last = {}; cnt = collections.Counter(); rows = []
for e in events():
    s = e['sid']
    if s not in R: continue
    t0, t1 = [(e['tournament'], t) for t in e['teams']]
    early = min(cnt[t0], cnt[t1]) < 5
    y = int(R[s]['y']); p = float(R[s]['ensemble'])
    rows.append(dict(t=R[s]['tournament'], yr=R[s]['year'], y=y, p=p, early=early, d=last.get(t0, 0.) - last.get(t1, 0.)))
    last[t0] = y - p; last[t1] = -(y - p); cnt[t0] += 1; cnt[t1] += 1
adj = lambda r, c: sg(lg(r['p']) + (c * r['d'] if r['early'] else 0.))
C = [0, .1, .2, .3, .5, .75, 1.]
score = lambda V, c: sum(ll(adj(r, c), r['y']) for r in V) / len(V)
tr = [r for r in rows if r['yr'] <= '2021']; te = [r for r in rows if r['yr'] >= '2022']
c = min(C, key=lambda c: score(tr, c))
def boot(V, c):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(adj(r, c), r['y']) - ll(r['p'], r['y']))
    T = list(by); rnd = random.Random(384)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(d_ll=round(sum(map(sum, by.values())) / len(V), 5), ci=[round(bs[50], 5), round(bs[1949], 5)], n=len(V))
exp = {}
for y in ('2022', '2023', '2024', '2025', '2026'):
    cy = min(C, key=lambda c: score([r for r in rows if r['yr'] < y], c)); exp[y] = cy
expV = [dict(r, cc=exp[r['yr']]) for r in te]
out = dict(c_tuned_2019_21=c, tune_curve={str(k): round(score(tr, k), 5) for k in C},
           test_all=boot(te, c), test_early=boot([r for r in te if r['early']], c), expanding_c=exp,
           test_expanding=dict(d_ll=round(sum(ll(adj(r, r['cc']), r['y']) - ll(r['p'], r['y']) for r in expV) / len(expV), 5)))
(HERE / 'out_residual_feedback.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
