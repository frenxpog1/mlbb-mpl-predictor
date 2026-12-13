"""Round 447: one prior-weight curve over the season. Anchored logit = (1 - w(n)) S4 + w(n) prior logit, n = the smaller
series count of the two teams in the tournament. (a) bucket weights for n in 0-4, 5-9, 10-14, 15+ (grid 0..0.4 step .05,
each bucket tuned separately on 2019-21); (b) smooth w(n) = w_inf (1 - exp(-n / tau)) tuned 2019-21. Test 2022-26 vs S4
and vs the frozen A441 (w .1 from n >= 10). By league for the frozen A441. Tournament bootstrap."""
import collections, json, math, random
from common import HERE, ll
src = (HERE / 'persistent_anchor.py').read_text().split('out = dict(')[0]
g = {'__file__': str(HERE / 'persistent_anchor.py'), '__name__': 'ac447'}; exec(compile(src, 'persistent_anchor.py', 'exec'), g)
TUNE, TEST, sg = g['TUNE'], g['TEST'], g['sg']
bk = lambda n: 0 if n < 5 else 1 if n < 10 else 2 if n < 15 else 3
mix = lambda r, w: (1 - w) * r['s4'] + w * r['pr']
W5 = [x / 20 for x in range(9)]
wb = {}
for b in range(4):
    T = [r for r in TUNE if bk(r['n']) == b]
    wb[b] = min(W5, key=lambda w: sum(ll(sg(mix(r, w)), r['y']) for r in T)) if T else 0.
cands = [(wi, tau) for wi in (.05, .1, .15, .2, .25, .3) for tau in (1, 3, 5, 8, 12, 20)]
smooth = min(cands, key=lambda c: sum(ll(sg(mix(r, c[0] * (1 - math.exp(-r['n'] / c[1])))), r['y']) for r in TUNE))
F = {'buckets': lambda r: mix(r, wb[bk(r['n'])]), 'smooth': lambda r: mix(r, smooth[0] * (1 - math.exp(-r['n'] / smooth[1]))),
     'a441': lambda r: mix(r, .1) if r['n'] >= 10 else r['s4'], 's4': lambda r: r['s4']}
def boot(W, f, base, seed=447):
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(sg(F[f](r)), r['y']) - ll(sg(F[base](r)), r['y']))
    ts = list(by); n = len(W); d = sum(map(sum, by.values())) / n; rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=n, d_ll=round(d, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
out = dict(bucket_weights_2019_21={['0-4', '5-9', '10-14', '15+'][b]: w for b, w in wb.items()}, smooth_2019_21=dict(w_inf=smooth[0], tau=smooth[1]))
for f in ('buckets', 'smooth', 'a441'):
    out[f] = {'vs_s4_all': boot(TEST, f, 's4'), 'vs_s4_by_bucket': {['0-4', '5-9', '10-14', '15+'][b]: boot([r for r in TEST if bk(r['n']) == b], f, 's4') for b in range(4)}}
    if f != 'a441': out[f]['vs_a441_all'] = boot(TEST, f, 'a441')
out['a441_late_by_league'] = {lg_: boot([r for r in TEST if r['n'] >= 10 and r['t'].split('/')[1] == lg_], 'a441', 's4') for lg_ in sorted({r['t'].split('/')[1] for r in TEST})}
(HERE / 'out_anchor_curve.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
