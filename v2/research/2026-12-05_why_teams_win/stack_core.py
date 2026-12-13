"""Round 419: frozen experienced-core index (pre-registered item 1) as a fourth part of the S4 season-start stack.
Item 1 term computed by score_preregistered.py's own pre-match loop (executed in memory up to its output section, with
--pseudo-after 2022-01-01 and sid added to each row; file untouched). Delta = logit(item-1 p) - logit(item-1 baseline).
Item 1 coefficients were fit on 2019-23, so 2022-23 is in-sample for this part; 2024-26 reported separately.
Stack rows from season_start_stack.py (frozen, executed up to 'def boot(')."""
import collections, json, math, random, sys
from common import HERE, ll

src = (HERE / 'score_preregistered.py').read_text(); src = src[:src.index("out = dict(after=AFTER")]
old = "pre_rows.append(dict(t=e['tournament'], y=y, base=p,"; assert src.count(old) == 1
src = src.replace(old, "pre_rows.append(dict(sid=e['sid'], t=e['tournament'], y=y, base=p,")
argv = sys.argv; sys.argv = ['score_preregistered.py', '--pseudo-after', '2022-01-01']
g1 = {'__file__': str(HERE / 'score_preregistered.py'), '__name__': 'core419'}; exec(compile(src, 'score_preregistered.py', 'exec'), g1)
sys.argv = argv
lg = lambda p: math.log(p / (1 - p))
C1 = {r['sid']: lg(r['c1'][1]) - lg(r['c1'][0]) for r in g1['pre_rows']}
src2 = (HERE / 'season_start_stack.py').read_text(); src2 = src2[:src2.index('def boot(')]
g = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'stk419'}; exec(compile(src2, 'season_start_stack.py', 'exec'), g)
rows, B, sg = g['rows'], g['B'], g['sg']
V = []
for s, r in rows.items():
    if s not in C1: continue
    V.append(dict(r, yr=B[s]['year'], core=r['ens'] + C1[s], **{'s12+r384+core': r['s12+r384'] + C1[s]}))
def boot(W, m, seed=419):
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(sg(r[m]), r['y']) - ll(sg(r['ens']), r['y']))
    ts = list(by); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), d_ll=round(sum(map(sum, by.values())) / len(W), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                acc=round(sum((sg(r[m]) > .5) == r['y'] for r in W) / len(W), 4))
def corr(W, a, b):
    x = [r[a] - r['ens'] for r in W]; y = [r[b] - r['ens'] for r in W]; mx, my = sum(x) / len(x), sum(y) / len(y)
    return round(sum((i - mx) * (j - my) for i, j in zip(x, y)) / math.sqrt(sum((i - mx) ** 2 for i in x) * sum((j - my) ** 2 for j in y)), 3)
out = dict(n_matched=len(V), n_stack_rows=len(rows))
for name, f in (('all_2022_26', lambda r: True), ('early_2022_26', lambda r: r['early']),
                ('all_2024_26_oos', lambda r: r['yr'] >= '2024'), ('early_2024_26_oos', lambda r: r['early'] and r['yr'] >= '2024')):
    W = [r for r in V if f(r)]
    o = {m: boot(W, m) for m in ('core', 's12+r384', 's12+r384+core')}
    o['additivity'] = dict(sum=round(o['core']['d_ll'] + o['s12+r384']['d_ll'], 5), joint=o['s12+r384+core']['d_ll'])
    o['delta_corr_core_vs_stack'] = corr(W, 'core', 's12+r384'); out[name] = o
(HERE / 'out_stack_core.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
