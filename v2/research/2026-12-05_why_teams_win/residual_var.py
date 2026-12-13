"""Round 408: uncertainty-weighted surprise feedback. R384 adds c * (last residual of A - last residual of B) to the
ensemble logit early in a tournament. Here each stored residual is weighted by how uncertain the EB-Kalman was about
that team when the surprise happened, w = (var_team/mean_var)^g, and by how certain it was about that opponent,
* (mean_var/var_opp)^h (variances from rolling_eval_var.py, at prediction time of the earlier series).
g = h = 0 is R384. Grid tuned on 2019-21, scored on 2022-26 vs R384 (c frozen .1) with a tournament bootstrap."""
import collections, csv, json, math, random
from common import HERE, events, ll

R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
V = {r['sid']: (float(r['var_a']), float(r['var_b'])) for r in csv.DictReader(open(HERE / 'out_rolling_var.csv'))}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
mv = sum(a + b for s, (a, b) in V.items() if R[s]['year'] <= '2021') / (2 * sum(R[s]['year'] <= '2021' for s in V))
last = {}; cnt = collections.Counter(); rows = []
for e in events():
    s = e['sid']
    if s not in R: continue
    t0, t1 = [(e['tournament'], t) for t in e['teams']]
    early = min(cnt[t0], cnt[t1]) < 5
    y = int(R[s]['y']); p = float(R[s]['ensemble']); va, vb = V[s]
    rows.append(dict(t=R[s]['tournament'], yr=R[s]['year'], lgu=R[s]['league'], y=y, p=p, early=early,
                     A=last.get(t0), B=last.get(t1)))
    last[t0] = (y - p, va / mv, vb / mv); last[t1] = (-(y - p), vb / mv, va / mv)
    cnt[t0] += 1; cnt[t1] += 1
def f(x, g, h): return 0. if x is None else x[0] * x[1] ** g * x[2] ** (-h)
def adj(r, c, g, h): return sg(lg(r['p']) + (c * (f(r['A'], g, h) - f(r['B'], g, h)) if r['early'] else 0.))
score = lambda W, *k: sum(ll(adj(r, *k), r['y']) for r in W) / len(W)
tr = [r for r in rows if r['yr'] <= '2021']; te = [r for r in rows if r['yr'] >= '2022']; tee = [r for r in te if r['early']]
C = [0, .05, .1, .15, .2, .3, .5]; G = [0, .5, 1]; H = [0, .5, 1]
grid = {(c, g, h): score(tr, c, g, h) for c in C for g in G for h in H}
best = min(grid, key=grid.get)
bestg = {g: min(((c, g, 0) for c in C), key=grid.get) for g in G}
besth = {h: min(((c, 0, h) for c in C), key=grid.get) for h in H}
def boot(W, k, base=(.1, 0, 0)):
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(adj(r, *k), r['y']) - ll(adj(r, *base), r['y']))
    T = list(by); rnd = random.Random(408)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(k=list(k), d_ll_vs_r384=round(sum(map(sum, by.values())) / len(W), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                p_one_sided=round(sum(x >= 0 for x in bs) / len(bs), 3), n=len(W))
# variance spread sanity
q = sorted(x for s in V for x in V[s]); spread = dict(mean_var_2019_21=round(mv, 4), p10=round(q[len(q) // 10], 4), p50=round(q[len(q) // 2], 4), p90=round(q[9 * len(q) // 10], 4))
out = dict(variance=spread, tune_best=dict(k=list(best), ll=round(grid[best], 5), r384_ll=round(grid[(.1, 0, 0)], 5), none_ll=round(grid[(0, 0, 0)], 5)),
           tune_by_g={str(g): dict(k=list(k), ll=round(grid[k], 5)) for g, k in bestg.items()},
           tune_by_h={str(h): dict(k=list(k), ll=round(grid[k], 5)) for h, k in besth.items()},
           test_early_best=boot(tee, best), test_early_g1=boot(tee, bestg[1]), test_early_h1=boot(tee, besth[1]),
           test_early_r384_vs_none=boot(tee, (.1, 0, 0), base=(0, 0, 0)),
           test_by_league={L: boot([r for r in tee if r['lgu'] == L], best) for L in sorted({r['lgu'] for r in tee})})
(HERE / 'out_residual_var.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
