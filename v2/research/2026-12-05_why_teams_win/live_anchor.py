"""Round 448: A441 anchor as the prior of the simple live map model (same form as live_stack.py R420 and
watch_first5.py s4_live: map chance = inv(series p, n) + 0.15 x current score difference, frozen). Prior S4 vs prior
A441-anchored S4 (0.9 S4 + 0.1 prior logit once both teams have >= 10 series). Maps of 2022-26 series; late-series maps
and all maps; tournament bootstrap."""
import collections, json, math, random
from common import HERE, ll
src = (HERE / 'persistent_anchor.py').read_text().split('out = dict(')[0].replace("V.append(dict(t=r['t'],", "V.append(dict(sid=s, t=r['t'],")
g = {'__file__': str(HERE / 'persistent_anchor.py'), '__name__': 'la448'}; exec(compile(src, 'persistent_anchor.py', 'exec'), g)
V, sg, lg, E = g['V'], g['sg'], g['lg'], g['E']
srm = (HERE / 'residual_margin.py').read_text(); gm = {'__name__': 'rm', '__file__': str(HERE / 'residual_margin.py')}
exec(srm[:srm.index('rows = []; last = {}')], gm); inv = gm['inv']
M = []
for r in V:
    if r['yr'] < '2022': continue
    e = E[r['sid']]
    if e['s1'] == e['s2'] or not e['maps']: continue
    n = max(e['s1'], e['s2']); a = .9 * r['s4'] + .1 * r['pr'] if r['n'] >= 10 else r['s4']
    qs = inv(round(sg(r['s4']), 4), n); qa = inv(round(sg(a), 4), n); sd = 0
    for w in e['maps']:
        if w not in (1, 2): break
        M.append(dict(t=r['t'], y=int(w == 1), late=r['n'] >= 10, old=sg(lg(qs) + .15 * sd), new=sg(lg(qa) + .15 * sd))); sd += 1 if w == 1 else -1
def boot(W, seed=448):
    by = collections.defaultdict(list)
    for m in W: by[m['t']].append(ll(m['new'], m['y']) - ll(m['old'], m['y']))
    ts = list(by); d = sum(map(sum, by.values())) / len(W); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), d_ll=round(d, 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                acc_old=round(sum((m['old'] > .5) == m['y'] for m in W) / len(W), 4), acc_new=round(sum((m['new'] > .5) == m['y'] for m in W) / len(W), 4))
out = dict(late_maps=boot([m for m in M if m['late']]), all_maps=boot(M))
(HERE / 'out_live_anchor.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
