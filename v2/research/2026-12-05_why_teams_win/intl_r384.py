"""Round 393: R384 early residual feedback at internationals (MSC / M-series). Walk-forward series probabilities from
the R93 NL engine (pooled, k32, regress .9, k_off 16, name-linked empty cards). Residuals per team within each event;
early = either team has < E series in the event (E = 3 and 5). c frozen .1 (from domestic) and c tuned on intl
2019-21; scored on 2022-26 intl events with a tournament bootstrap (few events)."""
import collections, itertools, json, math, random, sys
from pathlib import Path
H = Path(__file__).parent; sys.path.insert(0, str(H))
import intl_name_link as N
bt = N.bt
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
ll = lambda p, y: -math.log(p if y else 1 - p)
ev = bt.load(); eng = N.NL(**N.KW); rows = []; last = {}; cnt = collections.Counter()
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
            p = min(max(bt.series_p(eng.predict(e), max(e['bo'], 1)), 1e-6), 1 - 1e-6); y = int(e['s1'] > e['s2'])
            t0, t1 = e['teams']
            rows.append(dict(t=e['tournament'], yr=e['day'][:4], y=y, p=p, n=min(cnt[t0], cnt[t1]), d=last.get(t0, 0.) - last.get(t1, 0.)))
            last[t0], last[t1] = y - p, -(y - p); cnt[t0] += 1; cnt[t1] += 1
    for e in g: eng.update(e)
C = [0, .05, .1, .2, .3, .5]
f = lambda r, c, E: sg(lg(r['p']) + (c * r['d'] if r['n'] < E else 0.))
def boot(V, g):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(g(r), r['y']) - ll(r['p'], r['y']))
    T = list(by); rnd = random.Random(393)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rnd.choice(T) for _ in T] for _ in range(4000)))
    d = sum(map(sum, by.values())) / len(V)
    return dict(n=len(V), events=len(T), d_ll=round(d, 5), ci=[round(bs[100], 5), round(bs[3899], 5)], p_one_sided=round(sum(x >= 0 for x in bs) / len(bs), 3))
tr = [r for r in rows if r['yr'] <= '2021']; te = [r for r in rows if r['yr'] >= '2022']
out = dict(n_train=len(tr), n_test=len(te))
for E in (3, 5):
    ct = min(C, key=lambda c: sum(ll(f(r, c, E), r['y']) for r in tr))
    early = [r for r in te if r['n'] < E and r['n'] > 0]
    out[f'E{E}'] = dict(c_tuned_intl_2019_21=ct, frozen_c01_all=boot(te, lambda r: f(r, .1, E)), frozen_c01_early=boot(early, lambda r: f(r, .1, E)),
                        tuned_all=boot(te, lambda r: f(r, ct, E)))
pairs = []; prev = {}
(H / 'out_intl_r384.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
