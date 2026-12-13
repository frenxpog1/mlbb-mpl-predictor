"""Round 394: R384 early residual inside a simple live map model. Map rows from events() map winners; pre-series map
chance q = inverse of the ensemble series p under first-to-n (residual_margin.inv); live baseline logit(q) + b*score_diff
(b tuned 2019-21, grid); add c*d (d = last early series residual difference, either team < 5 series this tournament)
at G1 only or at all maps (c tuned 2019-21 with b fixed). Scored 2022-26 map log loss, tournament bootstrap.
Draft/stomp terms not included (they are orthogonal to pre-series strength per R143/R354)."""
import collections, csv, json, math, random, sys
from common import HERE, events, ll
src = open(HERE / 'residual_margin.py').read(); g = {'__name__': 'rm', '__file__': str(HERE / 'residual_margin.py')}
exec(src[:src.index('rows = []; last = {}')], g); inv = g['inv']
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
rows = []; last = {}; cnt = collections.Counter()
for e in events():
    s = e['sid']
    if s not in R: continue
    t0, t1 = [(e['tournament'], t) for t in e['teams']]
    y = int(R[s]['y']); p = float(R[s]['ensemble']); a, b = e['s1'], e['s2']
    early = min(cnt[t0], cnt[t1]) < 5; d = last.get(t0, 0.) - last.get(t1, 0.)
    if a != b and e['maps']:
        q = inv(round(p, 4), max(a, b)); sd = 0
        for i, w in enumerate(e['maps']):
            if w not in (1, 2): break
            rows.append(dict(t=R[s]['tournament'], yr=R[s]['year'], y=int(w == 1), q=q, sd=sd, g1=i == 0, early=early, d=d))
            sd += 1 if w == 1 else -1
    last[t0], last[t1] = y - p, -(y - p); cnt[t0] += 1; cnt[t1] += 1
tr = [r for r in rows if r['yr'] <= '2021']; te = [r for r in rows if r['yr'] >= '2022']
base = lambda r, b: lg(r['q']) + b * r['sd']
B = [0, .05, .1, .15, .2, .3]; b0 = min(B, key=lambda b: sum(ll(sg(base(r, b)), r['y']) for r in tr))
C = [0, .05, .1, .2, .3]
def model(where):
    return lambda r, c: sg(base(r, b0) + (c * r['d'] if r['early'] and (r['g1'] or where == 'all') else 0.))
def boot(V, f):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(f(r), r['y']) - ll(sg(base(r, b0)), r['y']))
    T = list(by); rnd = random.Random(394)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(n=len(V), d_ll=round(sum(map(sum, by.values())) / len(V), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
out = dict(b_score=b0, n_maps_train=len(tr), n_maps_test=len(te))
for where in ('g1', 'all'):
    m = model(where); c = min(C, key=lambda c: sum(ll(m(r, c), r['y']) for r in tr))
    out[where] = dict(c=c, all_maps=boot(te, lambda r: m(r, c)), early_maps=boot([r for r in te if r['early']], lambda r: m(r, c)),
                      frozen_c01_all=boot(te, lambda r: m(r, .1)))
(HERE / 'out_live_r384.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
