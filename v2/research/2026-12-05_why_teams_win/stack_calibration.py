"""Round 434: calibration of the S4 stack vs the ensemble on 2022-26 early series (either team < 5 series in the
tournament). Logistic recalibration y ~ a + b*logit(p) (Newton), tournament-bootstrap CI for b; ECE (10 bins);
reliability by favourite probability band; by league. Rows from frozen season_start_stack.py (in memory)."""
import collections, json, math, random
from common import HERE, ll
src = (HERE / 'season_start_stack.py').read_text(); src = src[:src.index('def boot(')]
g = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'cal434'}; exec(compile(src, 'season_start_stack.py', 'exec'), g)
rows, B, sg = g['rows'], g['B'], g['sg']
V = [dict(t=r['t'], y=r['y'], lg_=B[s]['league'], ens=r['ens'], s4=r['s12+r384']) for s, r in rows.items() if r['early']]
def recal(W, k):
    a, b = 0., 1.
    for _ in range(50):
        ga = gb = haa = hab = hbb = 0.
        for r in W:
            x = r[k]; p = sg(a + b * x); e = r['y'] - p; w = p * (1 - p)
            ga += e; gb += e * x; haa += w; hab += w * x; hbb += w * x * x
        det = haa * hbb - hab * hab
        if abs(det) < 1e-12: break
        a += (hbb * ga - hab * gb) / det; b += (haa * gb - hab * ga) / det
    return a, b
def ece(W, k):
    bins = collections.defaultdict(list)
    for r in W: p = sg(r[k]); bins[min(9, int(p * 10))].append((p, r['y']))
    return round(sum(abs(sum(p for p, _ in v) / len(v) - sum(y for _, y in v) / len(v)) * len(v) for v in bins.values()) / len(W), 4)
def rel(W, k):
    out = {}
    for lo, hi in ((.5, .6), (.6, .7), (.7, .8), (.8, 1.01)):
        S = [(max(sg(r[k]), 1 - sg(r[k])), (sg(r[k]) > .5) == r['y']) for r in W if lo <= max(sg(r[k]), 1 - sg(r[k])) < hi]
        if S: out[f'{int(lo*100)}-{int(min(hi,1)*100)}'] = dict(n=len(S), pred=round(sum(p for p, _ in S) / len(S), 3), actual=round(sum(c for _, c in S) / len(S), 3))
    return out
def slope_ci(W, k, seed=434):
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(r)
    ts = list(by); rnd = random.Random(seed); bs = []
    for _ in range(300):
        S = [r for t in (rnd.choice(ts) for _ in ts) for r in by[t]]; bs.append(recal(S, k)[1])
    bs.sort(); return [round(bs[7], 3), round(bs[292], 3)]
out = {}
for name, W in [('all_leagues', V)] + [(L, [r for r in V if r['lg_'] == L]) for L in sorted({r['lg_'] for r in V})]:
    o = {}
    for k in ('ens', 's4'):
        a, b = recal(W, k)
        o[k] = dict(n=len(W), intercept=round(a, 3), slope=round(b, 3), ece=ece(W, k), ll=round(sum(ll(sg(r[k]), r['y']) for r in W) / len(W), 4))
        if name == 'all_leagues': o[k]['slope_ci'] = slope_ci(W, k); o[k]['reliability'] = rel(W, k)
    out[name] = o
(HERE / 'out_stack_calibration.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
