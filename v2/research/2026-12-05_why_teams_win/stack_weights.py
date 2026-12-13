"""Round 426: part weights for the S4 stack. S4b = ens + w1*(s1-ens) + w2*(s2-ens) + w3*((ens+r384)-ens) in logits.
(a) weights fit on 2019-21 only (grid, all series; pre-selection years) and (b) weights from the R422 winner's-curse
ratios (corrected c1.0 / raw per part; these use 2022-26 outcomes - flagged, not eligible for pre-registration).
Scored on 2022-26 early and all series vs S4 (1,1,1), tournament bootstrap. Rows from the frozen season_start_stack.py
(executed in memory with the year filter widened to 2019, file untouched)."""
import collections, itertools, json, random
from common import HERE, ll

src = (HERE / 'season_start_stack.py').read_text(); src = src[:src.index('def boot(')]
src = src.replace("r['year'] < '2022'", "r['year'] < '2019'")
g = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'w426'}; exec(compile(src, 'season_start_stack.py', 'exec'), g)
rows, B, sg = g['rows'], g['B'], g['sg']
V = [dict(t=r['t'], y=r['y'], yr=B[s]['year'], early=r['early'], e=r['ens'], d1=r['s1'] - r['ens'], d2=r['s2'] - r['ens'],
          d3=r['ens+r384'] - r['ens']) for s, r in rows.items()]
p = lambda r, w: sg(r['e'] + w[0] * r['d1'] + w[1] * r['d2'] + w[2] * r['d3'])
tr = [r for r in V if r['yr'] <= '2021']; te = [r for r in V if r['yr'] >= '2022']
G = [0, .25, .5, .75, 1, 1.5]
w_tr = min(itertools.product(G, G, G), key=lambda w: sum(ll(p(r, w), r['y']) for r in tr))
wc = json.loads((HERE / 'out_winners_curse.json').read_text())['parts']
w_wc = tuple(round(max(0., wc[k]['mu_c1.0'] / wc[k]['d_ll']), 3) for k in ('s1', 's2', 'r384'))
def boot(W, w, base=(1, 1, 1), seed=426):
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(p(r, w), r['y']) - ll(p(r, base), r['y']))
    ts = list(by); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), d_ll_vs_S4=round(sum(map(sum, by.values())) / len(W), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
vs_ens = lambda W, w: round(sum(ll(p(r, w), r['y']) - ll(sg(r['e']), r['y']) for r in W) / len(W), 5)
TE = [r for r in te if r['early']]
out = dict(w_fit_2019_21=w_tr, w_winners_curse_flagged=w_wc,
           tune_ll_2019_21={str(w): round(sum(ll(p(r, w), r['y']) for r in tr) / len(tr), 5) for w in (w_tr, (1, 1, 1), (0, 0, 0))})
for name, w in (('S4', (1, 1, 1)), ('S4b_fit_2019_21', w_tr), ('S4b_winners_curse', w_wc)):
    out[name] = dict(weights=w, early_vs_ens=vs_ens(TE, w), all_vs_ens=vs_ens(te, w),
                     early_vs_S4=boot(TE, w), all_vs_S4=boot(te, w))
(HERE / 'out_stack_weights.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
