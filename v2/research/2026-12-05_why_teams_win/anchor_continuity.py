"""Round 466: anchor strength by roster continuity (lit dive 28: the pull toward the prior should be stronger when the
prior is more certain). Continuity of a team in a tournament = share of its first-series roster card that already had a
carried rating in the TP engine. A441 late gain (w .1) split by terciles of the lower continuity of the two teams;
then w = w_hi for the top tercile-of-2019-21 cut and w_lo below it, both tuned on 2019-21, tested 2022-26 vs frozen
A441. Research only; A441 stays frozen."""
import collections, json, random
from common import HERE, ll
src = (HERE / 'persistent_anchor.py').read_text().split('out = dict(')[0]
src = src.replace("V.append(dict(t=r['t'],", "V.append(dict(sid=s, t=r['t'],")
src = src.replace("self.first = {}", "self.first = {}; self.cont = {}")
src = src.replace("if t not in self.first: self.first[t] = v", "if t not in self.first:\n            self.first[t] = v; cd = e['players'][i]; self.cont[t] = sum(p in self.carry for p in cd) / max(1, len(cd))")
g = {'__file__': str(HERE / 'persistent_anchor.py'), '__name__': 'g466'}; exec(compile(src, 'persistent_anchor.py', 'exec'), g)
V, sg, E, eng = g['V'], g['sg'], g['E'], g['eng']
assert eng.cont, 'continuity not captured'
L = [r for r in V if r['n'] >= 10]
for r in L:
    a, b = E[r['sid']]['teams']; r['c'] = min(eng.cont.get(a, 0), eng.cont.get(b, 0))
TU = [r for r in L if r['yr'] < '2022']; TE = [r for r in L if r['yr'] >= '2022']
cs = sorted(r['c'] for r in TU); q1, q2 = cs[len(cs) // 3], cs[2 * len(cs) // 3]
terc = lambda c: 'low' if c < q1 else 'mid' if c < q2 else 'high'
def boot(W, f, seed=466):
    if len(W) < 20: return dict(n=len(W))
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(sg(f(r)), r['y']) - ll(sg(r['s4']), r['y']))
    ts = list(by); d = sum(map(sum, by.values())) / len(W); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), d_ll=round(d, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
a441 = lambda r: .9 * r['s4'] + .1 * r['pr']
out = dict(cuts_2019_21=[round(q1, 3), round(q2, 3)], mean_continuity_test=round(sum(r['c'] for r in TE) / len(TE), 3),
           a441_by_tercile_test={k: boot([r for r in TE if terc(r['c']) == k], a441) for k in ('low', 'mid', 'high')},
           a441_by_tercile_tune={k: boot([r for r in TU if terc(r['c']) == k], a441) for k in ('low', 'mid', 'high')})
G = [x / 20 for x in range(9)]
def sc(W, wl, wh): return sum(ll(sg((1 - (wh if r['c'] >= q2 else wl)) * r['s4'] + (wh if r['c'] >= q2 else wl) * r['pr']), r['y']) for r in W)
wl, wh = min(((a, b) for a in G for b in G), key=lambda x: sc(TU, *x))
f = lambda r: (1 - (wh if r['c'] >= q2 else wl)) * r['s4'] + (wh if r['c'] >= q2 else wl) * r['pr']
out['tuned'] = dict(w_low_mid=wl, w_high=wh, test_vs_s4=boot(TE, f), a441_vs_s4=boot(TE, a441))
by = collections.defaultdict(list)
for r in TE: by[r['t']].append(ll(sg(f(r)), r['y']) - ll(sg(a441(r)), r['y']))
out['tuned']['test_vs_a441'] = round(sum(map(sum, by.values())) / len(TE), 5)
(HERE / 'out_anchor_continuity.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
# control: is it continuity, or just a bigger w on test? uniform w .25, and the tuned split vs uniform .25
u = lambda r: .75 * r['s4'] + .25 * r['pr']
out['control'] = dict(uniform_w25_vs_s4=boot(TE, u))
by = collections.defaultdict(list)
for r in TE: by[r['t']].append(ll(sg(f(r)), r['y']) - ll(sg(u(r)), r['y']))
ts = list(by); rnd = random.Random(4661); bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
out['control']['split_vs_uniform_w25'] = dict(d_ll=round(sum(map(sum, by.values())) / len(TE), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
by = collections.defaultdict(list)
for r in TE: by[r['t']].append(ll(sg(f(r)), r['y']) - ll(sg(a441(r)), r['y']))
ts = list(by); bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
out['control']['split_vs_a441_ci'] = [round(bs[50], 5), round(bs[1949], 5)]
(HERE / 'out_anchor_continuity.json').write_text(json.dumps(out, indent=1)); print('CONTROL', json.dumps(out['control']))
