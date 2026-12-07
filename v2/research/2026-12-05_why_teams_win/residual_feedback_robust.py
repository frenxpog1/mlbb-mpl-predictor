"""Round 386: robustness of R384 early residual feedback. c tuned on 2019-21 only (grid C), scored 2022-26 with a
tournament bootstrap. Variants: (i) EB-Kalman base, (ii) 2-series memory, (iii) all series with own c and with
c decaying 1/(1+n/5) by min series count, (iv) per league with pooled c, (v) joint with the R364 stack (watch_first5
machinery, pseudo-after 2022-01-01: k/regress tuned on 2020-21) - R364 alone, R384 alone, both."""
import collections, csv, json, math, random, sys, os, subprocess
from common import HERE, events, ll
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
C = [0, .05, .1, .2, .3, .5]
EV = events()

def build(base, mem):
    last = collections.defaultdict(list); cnt = collections.Counter(); rows = []
    for e in EV:
        s = e['sid']
        if s not in R: continue
        t0, t1 = [(e['tournament'], t) for t in e['teams']]
        n = min(cnt[t0], cnt[t1]); y = int(R[s]['y']); p = float(R[s][base]); pe = float(R[s]['ensemble'])
        m = lambda k: sum(last[k][-mem:]) / len(last[k][-mem:]) if last[k] else 0.
        rows.append(dict(sid=s, t=R[s]['tournament'], lg=R[s]['league'], yr=R[s]['year'], y=y, p=p, pe=pe, n=n, d=m(t0) - m(t1)))
        last[t0].append(y - p); last[t1].append(-(y - p)); cnt[t0] += 1; cnt[t1] += 1
    return rows

W = {'early': lambda r: 1. if r['n'] < 5 else 0., 'all': lambda r: 1., 'decay': lambda r: 1 / (1 + r['n'] / 5)}
def adj(r, c, w): return sg(lg(r['p']) + c * w(r) * r['d'])
def tune(rows, w): return min(C, key=lambda c: sum(ll(adj(r, c, w), r['y']) for r in rows if r['yr'] <= '2021'))
def boot(V, f, g, seed=386):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(f(r), r['y']) - ll(g(r), r['y']))
    if not V: return dict(n=0)
    T = list(by); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(n=len(V), d_ll=round(sum(map(sum, by.values())) / len(V), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
def variant(base, mem, wname):
    rows = build(base, mem); w = W[wname]; c = tune(rows, w); te = [r for r in rows if r['yr'] >= '2022']
    return dict(c=c, all=boot(te, lambda r: adj(r, c, w), lambda r: r['p']),
                early=boot([r for r in te if r['n'] < 5], lambda r: adj(r, c, w), lambda r: r['p'])), rows, c
out = {}
out['base_ensemble_early'], ens, c0 = variant('ensemble', 1, 'early')
out['i_ebkalman_early'] = variant('eb_kalman', 1, 'early')[0]
out['ii_mem2_early'] = variant('ensemble', 2, 'early')[0]
out['iii_all_series'] = variant('ensemble', 1, 'all')[0]
out['iii_decay'] = variant('ensemble', 1, 'decay')[0]
te = [r for r in ens if r['yr'] >= '2022']; w = W['early']
out['iv_per_league_c%.2f' % c0] = {L: boot([r for r in te if r['lg'] == L], lambda r: adj(r, c0, w), lambda r: r['p']) for L in sorted({r['lg'] for r in te})}
# (v) joint with R364 stack
g = {'__name__': 'wf'}; argv = sys.argv; sys.argv = ['watch_first5.py', '--pseudo-after', '2022-01-01']
tool = HERE.parents[1] / 'tools' / 'watch_first5.py'; g['__file__'] = str(tool)
try: exec(compile(tool.read_text(), str(tool), 'exec'), g)
finally: sys.argv = argv
S = g['rows']; E = {r['sid']: r for r in te}
J = [dict(E[s], new=S[s]['new'], old=S[s]['old']) for s in S if s in E]
both = lambda r: sg(lg(r['new']) + (c0 * r['d'] if r['n'] < 5 else 0.))
r384 = lambda r: sg(lg(r['old']) + (c0 * r['d'] if r['n'] < 5 else 0.))
out['v_joint_vs_plain_elo_ens'] = {k: dict(all=boot(J, f, lambda r: r['old']), early=boot([r for r in J if r['n'] < 5], f, lambda r: r['old']))
                                   for k, f in (('R364', lambda r: r['new']), ('R384', r384), ('both', both))}
out['v_both_vs_R364'] = boot([r for r in J if r['n'] < 5], both, lambda r: r['new'])
out['v_both_vs_R384'] = boot([r for r in J if r['n'] < 5], both, r384)
(HERE / 'out_residual_feedback_robust.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
