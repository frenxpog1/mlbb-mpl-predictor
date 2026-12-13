"""Round 455: is the 5-9 series hole of the S4 + A441 combination noise? (a) anchor w .1 on the 5-9 slice, 2019-21 and
2022-26; (b) tournament bootstrap of the R447 per-bucket weights on 2019-21 (200 resamples): how often each bucket gets
w = 0; (c) on 5-9: S4 = s12 (R384 off by construction), and s12 / s1 / s2 vs the ensemble. Frozen items unchanged."""
import collections, json, random
from common import HERE, ll
src = (HERE / 'persistent_anchor.py').read_text().split('out = dict(')[0].replace("V.append(dict(t=r['t'],", "V.append(dict(sid=s, ens=r['ens'], s12=r['s12'], s1=r['s1'], s2=r['s2'], t=r['t'],")
g = {'__file__': str(HERE / 'persistent_anchor.py'), '__name__': 'g455'}; exec(compile(src, 'persistent_anchor.py', 'exec'), g)
V, sg = g['V'], g['sg']
def boot(W, f, b, seed=455):
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(sg(f(r)), r['y']) - ll(sg(b(r)), r['y']))
    ts = list(by); d = sum(map(sum, by.values())) / len(W); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), d_ll=round(d, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
anc = lambda r: .9 * r['s4'] + .1 * r['pr']; s4 = lambda r: r['s4']
mid = lambda r: 5 <= r['n'] < 10
out = {'a_anchor_on_5_9': {p: boot([r for r in V if mid(r) and f(r['yr'])], anc, s4) for p, f in (('2019_21', lambda y: y < '2022'), ('2022_26', lambda y: y >= '2022'))}}
bk = lambda n: 0 if n < 5 else 1 if n < 10 else 2 if n < 15 else 3
TUNE = [r for r in V if r['yr'] < '2022']; W5 = [x / 20 for x in range(9)]
byt = collections.defaultdict(list)
for r in TUNE: byt[r['t']].append(r)
ts = list(byt); rnd = random.Random(4551); zero = collections.Counter(); mean_w = collections.defaultdict(list)
for _ in range(200):
    S = [r for t in (rnd.choice(ts) for _ in ts) for r in byt[t]]
    for b in range(4):
        T = [r for r in S if bk(r['n']) == b]
        w = min(W5, key=lambda w: sum(ll(sg((1 - w) * r['s4'] + w * r['pr']), r['y']) for r in T)) if T else 0.
        zero[b] += w == 0; mean_w[b].append(w)
lab = ['0-4', '5-9', '10-14', '15+']
out['b_bucket_bootstrap_2019_21'] = {lab[b]: dict(share_w0=round(zero[b] / 200, 2), mean_w=round(sum(mean_w[b]) / 200, 3)) for b in range(4)}
M = [r for r in V if mid(r) and r['yr'] >= '2022']
out['c_5_9_2022_26'] = dict(s4_equals_s12=all(abs(r['s4'] - r['s12']) < 1e-12 for r in M),
                           s12_vs_ens=boot(M, lambda r: r['s12'], lambda r: r['ens']), s1_vs_ens=boot(M, lambda r: r['s1'], lambda r: r['ens']),
                           s2_vs_ens=boot(M, lambda r: r['s2'], lambda r: r['ens']))
(HERE / 'out_gap_5_9.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
