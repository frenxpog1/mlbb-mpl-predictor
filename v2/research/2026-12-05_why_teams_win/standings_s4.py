"""Round 436: does S4 give better season-level standings forecasts than the ensemble? MPL PH/ID/MY regular seasons
2022-26 (as round 150: SG skipped, seasons need playoffs whose teams all played the regular season). For each model
(ensemble 'ens' vs S4 's12+r384', rows from frozen season_start_stack.py in memory) fit one frozen strength per team by
ridge least squares (lambda 0.1) on the model's logits for the season's early regular-season series (each team's first
5) - an 'opening read' of the table. Then simulate the whole regular season 20,000x (series p = logistic of strength
gap), standings = series wins (random tiebreak). Score: Spearman expected vs actual wins, playoff-qualification Brier,
and log loss of the frozen strengths on the later (non-early) regular-season series. Paired season bootstrap.
DIAGNOSTIC: early logits are rolling (results of the first few series feed later early predictions) for both models
alike, so only the difference is interpreted."""
import collections, json, math, random
import numpy as np
from common import HERE, ll
src = (HERE / 'season_start_stack.py').read_text(); src = src[:src.index('def boot(')]
g = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'st436'}; exec(compile(src, 'season_start_stack.py', 'exec'), g)
rows, sg, ev = g['rows'], g['sg'], g['ev']
SIMS = 20000; rng = np.random.default_rng(436)
def code(e): return e['sid'].split('-')[1]
seasons = collections.defaultdict(list)
for e in ev:
    if e['kind'] == 'domestic' and e['league'] in ('MPL PH', 'MPL ID', 'MPL MY') and e['day'] >= '2022' and e['maps']:
        seasons[e['tournament']].append(e)
chk = [(rows[e['sid']]['y'], int(e['s1'] > e['s2'])) for E in seasons.values() for e in E if e['sid'] in rows]
assert all(a == b for a, b in chk), 'y orientation'
def rk(v): return np.argsort(np.argsort(-np.asarray(v, float), kind='stable')).astype(float)
def spear(a, b): return float(np.corrcoef(rk(a), rk(b))[0, 1])
def fit(teams, E, key):
    idx = {t: i for i, t in enumerate(teams)}; X = []; z = []
    for e in E:
        x = np.zeros(len(teams)); x[idx[e['teams'][0]]] = 1; x[idx[e['teams'][1]]] = -1; X.append(x); z.append(rows[e['sid']][key])
    X = np.array(X); z = np.array(z); A = X.T @ X + 0.1 * np.eye(len(teams))
    return np.linalg.solve(A, X.T @ z)
res = {}; agg = collections.defaultdict(list)
for tour, E in sorted(seasons.items()):
    reg = [e for e in E if not code(e).endswith('PL') and e['sid'] in rows]; po = [e for e in E if code(e).endswith('PL')]
    if not po or len(reg) < 20: continue
    teams = sorted({t for e in reg for t in e['teams']}); qual = {t for e in po for t in e['teams']}
    if not qual <= set(teams): continue
    early = [e for e in reg if rows[e['sid']]['early']]; late = [e for e in reg if not rows[e['sid']]['early']]
    if len(early) < len(teams) or not late: continue
    act = collections.Counter(e['teams'][0 if e['s1'] > e['s2'] else 1] for e in reg)
    y = np.array([t in qual for t in teams], float); nq = len(qual); idx = {t: i for i, t in enumerate(teams)}
    r = dict(n_teams=len(teams), n_early=len(early), n_late=len(late))
    for name, key in (('ens', 'ens'), ('s4', 's12+r384')):
        s = fit(teams, early, key); W = np.zeros((SIMS, len(teams)))
        for e in reg:
            a, b = idx[e['teams'][0]], idx[e['teams'][1]]; x = rng.random(SIMS) < sg(s[a] - s[b]); W[:, a] += x; W[:, b] += ~x
        ranks = (-(W + rng.random(W.shape) * 1e-3)).argsort(axis=1).argsort(axis=1) + 1; pq = (ranks <= nq).mean(axis=0)
        lls = [ll(sg(s[idx[e['teams'][0]]] - s[idx[e['teams'][1]]]), int(e['s1'] > e['s2'])) for e in late]
        r[name] = dict(spearman=round(spear(W.mean(0), [act[t] for t in teams]), 3), brier_q=round(float(np.mean((pq - y) ** 2)), 4),
                       late_ll=round(float(np.mean(lls)), 4))
    res[tour] = r
    for m in ('spearman', 'brier_q', 'late_ll'): agg[m].append((r['ens'][m], r['s4'][m], len(late) if m == 'late_ll' else 1))
def summ(v, seed=436):
    d = [b - a for a, b, _ in v]; w = [n for *_, n in v]; mean = lambda I: sum(d[i] * w[i] for i in I) / sum(w[i] for i in I)
    rnd = random.Random(seed); n = len(d); bs = sorted(mean([rnd.randrange(n) for _ in range(n)]) for _ in range(4000))
    return dict(n_seasons=n, ens=round(sum(a * x for a, _, x in v) / sum(w), 4), s4=round(sum(b * x for _, b, x in v) / sum(w), 4),
                diff=round(mean(range(n)), 4), ci=[round(bs[100], 4), round(bs[3899], 4)], s4_better=sum((x < 0) if 1 else 0 for x in d))
out = {m: summ(v) for m, v in agg.items()}
out['spearman']['s4_better'] = sum(b > a for a, b, _ in agg['spearman'])
out['seasons'] = res
(HERE / 'out_standings_s4.json').write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != 'seasons'}, indent=1))
for t, r in res.items(): print(t, r['n_teams'], r['ens'], r['s4'])
