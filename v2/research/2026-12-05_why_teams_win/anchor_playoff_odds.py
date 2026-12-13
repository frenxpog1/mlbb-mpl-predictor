"""Round 457: A441 anchor in late-season playoff odds. MPL PH/ID/MY regular seasons 2022-26 (round-150 rules). Cut =
first regular-season series where both teams have >= 10 series; series before it are fixed at their real results, the
rest simulated 20,000x with each series' own rolling S4 probability vs the A441-anchored one (rolling, so later
predictions know results after the cut: same for both, only the difference is read). Score: playoff-qualification
Brier and Spearman of expected vs actual series wins; paired season bootstrap."""
import collections, json, random
import numpy as np
from common import HERE
src = (HERE / 'persistent_anchor.py').read_text().split('out = dict(')[0].replace("V.append(dict(t=r['t'],", "V.append(dict(sid=s, t=r['t'],")
g = {'__file__': str(HERE / 'persistent_anchor.py'), '__name__': 'g457'}; exec(compile(src, 'persistent_anchor.py', 'exec'), g)
V, sg, ev = g['V'], g['sg'], g['ev']
VS = {r['sid']: r for r in V if r['yr'] >= '2022'}
rng = np.random.default_rng(457); SIMS = 20000
code = lambda e: e['sid'].split('-')[1]
seasons = collections.defaultdict(list)
for e in ev:
    if e['kind'] == 'domestic' and e['league'] in ('MPL PH', 'MPL ID', 'MPL MY') and e['day'] >= '2022' and e['maps']: seasons[e['tournament']].append(e)
rk = lambda v: np.argsort(np.argsort(-np.asarray(v, float), kind='stable')).astype(float)
res = {}; agg = collections.defaultdict(list)
for tour, E in sorted(seasons.items()):
    reg = [e for e in E if not code(e).endswith('PL')]; po = [e for e in E if code(e).endswith('PL')]
    if not po or len(reg) < 20 or any(e['sid'] not in VS for e in reg): continue
    teams = sorted({t for e in reg for t in e['teams']}); qual = {t for e in po for t in e['teams']}
    if not qual <= set(teams): continue
    cut = next((i for i, e in enumerate(reg) if VS[e['sid']]['n'] >= 10), None)
    if cut is None or cut >= len(reg) - 3: continue
    idx = {t: i for i, t in enumerate(teams)}; y = np.array([t in qual for t in teams], float); nq = len(qual)
    act = collections.Counter(e['teams'][0 if e['s1'] > e['s2'] else 1] for e in reg)
    r = dict(n_teams=len(teams), cut=cut, n_left=len(reg) - cut)
    for name, f in (('s4', lambda v: v['s4']), ('a441', lambda v: .9 * v['s4'] + .1 * v['pr'] if v['n'] >= 10 else v['s4'])):
        W = np.zeros((SIMS, len(teams)))
        for i, e in enumerate(reg):
            a, b = idx[e['teams'][0]], idx[e['teams'][1]]
            if i < cut: w = e['s1'] > e['s2']; W[:, a if w else b] += 1; continue
            x = rng.random(SIMS) < sg(f(VS[e['sid']])); W[:, a] += x; W[:, b] += ~x
        ranks = (-(W + rng.random(W.shape) * 1e-3)).argsort(axis=1).argsort(axis=1) + 1; pq = (ranks <= nq).mean(axis=0)
        r[name] = dict(brier_q=round(float(np.mean((pq - y) ** 2)), 4), spearman=round(float(np.corrcoef(rk(W.mean(0)), rk([act[t] for t in teams]))[0, 1]), 3))
    res[tour] = r
    for m in ('brier_q', 'spearman'): agg[m].append(r['a441'][m] - r['s4'][m])
def summ(d, seed=4571):
    rnd = random.Random(seed); n = len(d); bs = sorted(sum(d[rnd.randrange(n)] for _ in range(n)) / n for _ in range(4000))
    return dict(n_seasons=n, diff=round(sum(d) / n, 4), ci=[round(bs[100], 4), round(bs[3899], 4)], better=sum(x < 0 for x in d), worse=sum(x > 0 for x in d))
out = {'brier_q_a441_minus_s4': summ(agg['brier_q']), 'spearman_a441_minus_s4': summ(agg['spearman']), 'seasons': res}
(HERE / 'out_anchor_playoff_odds.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k != 'seasons'}, indent=1))
