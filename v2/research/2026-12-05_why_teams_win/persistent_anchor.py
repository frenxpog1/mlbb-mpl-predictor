"""Round 441: persistent prior anchor (lit dive 27, KenPom: the preseason rating keeps value all season). Pre-season
prior per team-season = the round-87 transfer-filled engine's (TP: pooled, k 32, regress 0.9, k_off 16) rating at the
team's first series of the tournament (player carries + dated transfers, before any result of that tournament), plus
league offset. Prior series logit for a match = logit(series_p(expect(prior_a, prior_b), bo)). Anchored prediction =
(1 - w) * S4 logit + w * prior logit, w constant (all series) or only once both teams have played >= k series. w tuned
on 2019-21 rows (frozen season_start_stack.py in memory with the 2022 cut moved to 2019), tested 2022-26 vs S4
('s12+r384'): all, early (stack's flag), late (both teams >= 10 series in the tournament); tournament bootstrap."""
import collections, json, math, random
from common import HERE, ll
src = (HERE / 'season_start_stack.py').read_text(); src = src[:src.index('def boot(')].replace("r['year'] < '2022'", "r['year'] < '2019'")
g = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'pa441'}; exec(compile(src, 'season_start_stack.py', 'exec'), g)
rows, sg, lg, B, ev = g['rows'], g['sg'], g['lg'], g['B'], g['ev']
import backtest as bt
from transfer_prior import TP, load_moves
class Rec(TP):
    def __init__(self, *a, **k): super().__init__(*a, **k); self.first = {}
    def team(self, e, i):
        v = super().team(e, i); t = e['teams'][i]
        if t not in self.first: self.first[t] = v
        return v
eng = Rec(load_moves(), scope='pooled', k=32, regress=0.9, k_off=16); E = {}
for e in bt.load():
    if e['maps']: eng.predict(e); eng.update(e)
    E[e['sid']] = e
cnt = collections.Counter(); V = []
for e in ev:
    s = e['sid']
    if s not in B: continue
    k0, k1 = [(e['tournament'], t) for t in e['teams']]; n = min(cnt[k0], cnt[k1]); cnt[k0] += 1; cnt[k1] += 1
    if s not in rows or s not in E: continue
    ta, tb = E[s]['teams']
    if ta not in eng.first or tb not in eng.first: continue
    pm = bt.expect(eng.first[ta], eng.first[tb]); ps = min(max(bt.series_p(pm, max(e['bo'], 1)), 1e-6), 1 - 1e-6)
    r = rows[s]; V.append(dict(t=r['t'], y=r['y'], yr=B[s]['year'], early=r['early'], late=n >= 10, n=n, s4=r['s12+r384'], pr=lg(ps)))
def score(W, w, kmin):
    return sum(ll(sg((1 - w) * r['s4'] + w * r['pr'] if r['n'] >= kmin else r['s4']), r['y']) for r in W) / len(W)
TUNE = [r for r in V if r['yr'] < '2022']; TEST = [r for r in V if r['yr'] >= '2022']
grid = [(w, k) for w in (0., .05, .1, .2, .3) for k in (0, 5, 10)]
tune = {f'w{w}_k{k}': round(score(TUNE, w, k), 5) for w, k in grid}
best = min(grid, key=lambda g_: score(TUNE, *g_))
def boot(W, w, k, seed=441):
    by = collections.defaultdict(list)
    for r in W:
        a = (1 - w) * r['s4'] + w * r['pr'] if r['n'] >= k else r['s4']; by[r['t']].append(ll(sg(a), r['y']) - ll(sg(r['s4']), r['y']))
    ts = list(by); d = sum(map(sum, by.values())) / len(W); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), d_ll=round(d, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
out = dict(n_tune=len(TUNE), n_test=len(TEST), tune_ll=tune, best=dict(w=best[0], k=best[1]),
           prior_only_ll_test=round(sum(ll(sg(r['pr']), r['y']) for r in TEST) / len(TEST), 4), s4_ll_test=round(score(TEST, 0, 0), 4))
w, k = best
if w > 0:
    out['test_best'] = {lab: boot([r for r in TEST if f(r)], w, k) for lab, f in (('all', lambda r: True), ('early', lambda r: r['early']), ('late', lambda r: r['late']))}
out['test_fixed_w0.1_k0'] = {lab: boot([r for r in TEST if f(r)], .1, 0) for lab, f in (('all', lambda r: True), ('early', lambda r: r['early']), ('late', lambda r: r['late']))}
(HERE / 'out_persistent_anchor.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
