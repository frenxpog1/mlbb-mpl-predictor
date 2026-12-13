"""Round 403: asymmetric / magnitude-dependent R384 feedback. Frame of residual_feedback.py. Each team's own last
residual r (this tournament, ensemble) enters through f(r); adjustment = f(r_A) - f(r_B), early series only.
(a) f = c_pos*r if r>0 else c_neg*r; (b) f = c*sign(r)*|r|^k, k in .5,1,2; (c) f = c_big*r if |r|>.5 else c_small*r.
Parameters tuned on 2019-21, scored 2022-26 vs base and vs R384 (c .1), tournament bootstrap."""
import collections, csv, json, math, random, itertools
from common import HERE, events, ll
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
rows = []; last = {}; cnt = collections.Counter()
for e in events():
    s = e['sid']
    if s not in R: continue
    t0, t1 = [(e['tournament'], t) for t in e['teams']]
    y = int(R[s]['y']); p = float(R[s]['ensemble'])
    rows.append(dict(t=R[s]['tournament'], yr=R[s]['year'], y=y, p=p, early=min(cnt[t0], cnt[t1]) < 5, ra=last.get(t0), rb=last.get(t1)))
    last[t0], last[t1] = y - p, -(y - p); cnt[t0] += 1; cnt[t1] += 1
def adj(r, f):
    if not r['early']: return r['p']
    g = lambda x: 0. if x is None else f(x)
    return sg(lg(r['p']) + g(r['ra']) - g(r['rb']))
G = [0, .05, .1, .2, .3]
fams = {'a_sign': [(lambda cp, cn: (lambda x: (cp if x > 0 else cn) * x))(cp, cn) for cp, cn in itertools.product(G, G)],
        'b_power': [(lambda c, k: (lambda x: c * math.copysign(abs(x) ** k, x)))(c, k) for c in G + [.4, .5] for k in (.5, 1, 2)],
        'c_big_small': [(lambda cb, cs: (lambda x: (cb if abs(x) > .5 else cs) * x))(cb, cs) for cb, cs in itertools.product(G, G)]}
labels = {'a_sign': [f'pos{cp}_neg{cn}' for cp, cn in itertools.product(G, G)], 'b_power': [f'c{c}_k{k}' for c in G + [.4, .5] for k in (.5, 1, 2)],
          'c_big_small': [f'big{cb}_small{cs}' for cb, cs in itertools.product(G, G)]}
tr = [r for r in rows if r['yr'] <= '2021']; te = [r for r in rows if r['yr'] >= '2022']; E = [r for r in te if r['early']]
sc = lambda V, f: sum(ll(adj(r, f), r['y']) for r in V) / len(V)
r384 = lambda x: .1 * x
def boot(V, f, h):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(f(r), r['y']) - ll(h(r), r['y']))
    T = list(by); rnd = random.Random(403)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(n=len(V), d_ll=round(sum(map(sum, by.values())) / len(V), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
out = {}
for fam, fs in fams.items():
    i = min(range(len(fs)), key=lambda i: sc(tr, fs[i])); f = fs[i]
    out[fam] = dict(chosen=labels[fam][i], vs_base=boot(E, lambda r: adj(r, f), lambda r: r['p']), vs_R384=boot(E, lambda r: adj(r, f), lambda r: adj(r, r384)))
# descriptive: test-period best of family a
fa = fams['a_sign']; j = min(range(len(fa)), key=lambda j: sc(E, fa[j])); out['a_sign_best_on_test_descriptive'] = labels['a_sign'][j]
(HERE / 'out_residual_asym.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
