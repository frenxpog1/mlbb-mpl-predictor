"""Round 435: S4 decision value and format scope, 2022-26. (a) Early series where S4 ('s12+r384') and the ensemble
disagree on the favourite: count, accuracy of each on those series (Wilson CI), by league. (b) S4 dLL vs ensemble by
best-of and regular vs playoff (playoff = 'playoff' in tournament name or bo >= 5, as score_preregistered.py), early and
all, tournament bootstrap. Rows from frozen season_start_stack.py (in memory)."""
import collections, json, math, random
from common import HERE, ll
src = (HERE / 'season_start_stack.py').read_text(); src = src[:src.index('def boot(')]
g = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'dec435'}; exec(compile(src, 'season_start_stack.py', 'exec'), g)
rows, B, sg, ev = g['rows'], g['B'], g['sg'], g['ev']; E = {e['sid']: e for e in ev}
V = []
for s, r in rows.items():
    e = E[s]; po = 'playoff' in e['tournament'].casefold() or e['bo'] >= 5
    V.append(dict(t=r['t'], y=r['y'], early=r['early'], lgu=B[s]['league'], bo=e['bo'], stage='playoff' if po else 'regular', e=r['ens'], s=r['s12+r384']))
def wilson(k, n):
    if not n: return None
    p = k / n; z = 1.96; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]
def flips(W):
    F = [r for r in W if (r['e'] > 0) != (r['s'] > 0)]
    k = sum((r['s'] > 0) == bool(r['y']) for r in F)
    return dict(n_series=len(W), flips=len(F), share=round(len(F) / len(W), 3) if W else None,
                s4_right=k, s4_acc=round(k / len(F), 3) if F else None, ci=wilson(k, len(F)))
def boot(W, seed=435):
    if not W: return None
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(sg(r['s']), r['y']) - ll(sg(r['e']), r['y']))
    ts = list(by); d = round(sum(map(sum, by.values())) / len(W), 5)
    if len(ts) < 3: return dict(n=len(W), d_ll=d)
    rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), d_ll=d, ci=[round(bs[50], 5), round(bs[1949], 5)])
VE = [r for r in V if r['early']]
out = dict(flips_early=flips(VE), flips_all=flips(V), flips_early_by_league={L: flips([r for r in VE if r['lgu'] == L]) for L in sorted({r['lgu'] for r in V})},
           by_format={})
for sub, W in (('early', VE), ('all', V)):
    out['by_format'][sub] = {f'bo{b}': boot([r for r in W if r['bo'] == b]) for b in sorted({r['bo'] for r in W})}
    out['by_format'][sub].update({st: boot([r for r in W if r['stage'] == st]) for st in ('regular', 'playoff')})
(HERE / 'out_stack_decisions.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
