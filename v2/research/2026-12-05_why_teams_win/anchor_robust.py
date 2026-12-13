"""Round 442: robustness of the round-441 persistent prior anchor (w .1 from 10 series, frozen). Reuses
persistent_anchor.py's data step (exec of its top part; sid and stage added to each row in memory). On 2022-26: leave-
one-league/year-out, w x k surface, anchor on the plain ensemble, late-season slope rescale (round 9 found slope ~.79)
tuned 2019-21 alone and with the anchor, playoff vs regular, prior from the plain engine (no transfers), and one-year
power at the observed effect. Tournament bootstrap."""
import collections, json, math, random, statistics
from common import HERE, ll
src = (HERE / 'persistent_anchor.py').read_text().split('out = dict(')[0]
src = src.replace("V.append(dict(t=r['t'],", "V.append(dict(sid=s, ens=r['ens'], po=s.split('-')[1].endswith('PL') or e['bo'] >= 5, t=r['t'],")
g = {'__file__': str(HERE / 'persistent_anchor.py'), '__name__': 'ar442'}; exec(compile(src, 'persistent_anchor.py', 'exec'), g)
V, TUNE, TEST, sg, lg, bt, E = g['V'], g['TUNE'], g['TEST'], g['sg'], g['lg'], g['bt'], g['E']
W0, K0 = .1, 10
def anc(r, w=W0, k=K0, base='s4', pr='pr'): return (1 - w) * r[base] + w * r[pr] if r['n'] >= k else r[base]
def boot(W, f, base='s4', seed=442):
    if not W: return None
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(sg(f(r)), r['y']) - ll(sg(r[base]), r['y']))
    ts = list(by); d = sum(map(sum, by.values())) / len(W); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), d_ll=round(d, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
L = [r for r in TEST if r['n'] >= K0]; out = {}
lea = lambda r: r['t'].split('/')[1]
out['leave_one_league_out_late'] = {x: boot([r for r in L if lea(r) != x], anc) for x in sorted({lea(r) for r in L})}
out['leave_one_year_out_late'] = {y: boot([r for r in L if r['yr'] != y], anc) for y in sorted({r['yr'] for r in L})}
out['surface_all_test'] = {f'w{w}_k{k}': boot(TEST, lambda r, w=w, k=k: anc(r, w, k))['d_ll'] for w in (.05, .1, .15, .2, .3) for k in (0, 5, 10, 15)}
out['on_plain_ensemble'] = {'late': boot(L, lambda r: anc(r, base='ens'), base='ens'), 'all': boot(TEST, lambda r: anc(r, base='ens'), base='ens')}
TL = [r for r in TUNE if r['n'] >= K0]
def fit_b(W, f):
    return min((b / 100 for b in range(60, 121, 2)), key=lambda b: sum(ll(sg(b * f(r)), r['y']) for r in W))
b1 = fit_b(TL, lambda r: r['s4']); b2 = fit_b(TL, anc)
out['late_rescale'] = dict(b_alone=b1, rescale_alone=boot(L, lambda r: b1 * r['s4']), anchor=boot(L, anc), b_with_anchor=b2,
                           anchor_plus_rescale=boot(L, lambda r: b2 * anc(r)))
out['stage_late'] = {'regular': boot([r for r in L if not r['po']], anc), 'playoff': boot([r for r in L if r['po']], anc)}
# prior from the plain engine (no transfer fill)
class Rec(bt.Engine):
    def __init__(self, **k): super().__init__(**k); self.first = {}
    def team(self, e, i):
        v = super().team(e, i); t = e['teams'][i]; self.first.setdefault(t, v); return v
pe = Rec(scope='pooled', k=32, regress=0.9, k_off=16)
for e in bt.load():
    if e['maps']: pe.predict(e); pe.update(e)
for r in V:
    ta, tb = E[r['sid']]['teams']; ps = bt.series_p(bt.expect(pe.first[ta], pe.first[tb]), max(E[r['sid']]['bo'], 1))
    r['pr0'] = lg(min(max(ps, 1e-6), 1 - 1e-6))
out['prior_without_transfers'] = {'late': boot(L, lambda r: anc(r, pr='pr0')), 'all': boot(TEST, lambda r: anc(r, pr='pr0'))}
# one-year power at the observed late effect (per-series sd, ~n/5 late series a year, one-sided .05)
d = [ll(sg(anc(r)), r['y']) - ll(sg(r['s4']), r['y']) for r in L]; sd = statistics.pstdev(d); mu = sum(d) / len(d)
Phi = lambda z: .5 * (1 + math.erf(z / math.sqrt(2)))
out['power'] = {f'{yrs}y': round(Phi(-mu / (sd / math.sqrt(len(L) / 5 * yrs)) - 1.645), 2) for yrs in (1, 2, 3)}
out['power_note'] = f'late d mean {mu:.5f}, sd {sd:.4f}, ~{len(L)//5} late series a year; winner\'s curse: best of 15 configs on 2019-21, so the realised gain is likely smaller'
(HERE / 'out_anchor_robust.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
