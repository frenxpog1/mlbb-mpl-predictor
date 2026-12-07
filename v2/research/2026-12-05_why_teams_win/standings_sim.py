"""Round 150: how well does the model predict whole regular seasons? MPL PH/ID/MY 2023-26 (SG skipped: group formats).
Ratings = own-league Elo (bt.Engine, scope league, k 32, regress 0.7) frozen at (a) season start, (b) halfway through
the regular season (first half played as it happened). The rest of the actual regular-season schedule is simulated
20,000 times (maps from Elo map chance, series to the real best-of). Standings = series wins, then map difference.
Compared with actual: Spearman of expected vs actual series wins, mean absolute rank error, Brier for making the
playoffs (teams that appear in the season's playoff series), against an equal-strength baseline. Misses are split by
whether the team had a rating carried from >=3 known players."""
import collections, json, math, random
import numpy as np
from common import HERE, events
import backtest as bt
SIMS = 20000; rng = np.random.default_rng(150)
ev = events()
GI = {e['sid']: i for i, e in enumerate(ev)}  # 'order' is per-tournament, use list position
def code(e): return e['sid'].split('-')[1]
seasons = collections.defaultdict(list)
for e in ev:
    if e['kind'] == 'domestic' and e['league'] in ('MPL PH', 'MPL ID', 'MPL MY') and e['day'] >= '2023' and e['maps']:
        seasons[e['tournament']].append(e)
def rankdata(v):
    o = np.argsort(np.argsort(-np.array(v), kind='stable')); return o + 1
def spearman(a, b):
    ra, rb = rankdata(a).astype(float), rankdata(b).astype(float); return float(np.corrcoef(ra, rb)[0, 1])
def sim(teams, fixed, todo, rating):
    idx = {t: i for i, t in enumerate(teams)}; W = np.zeros((SIMS, len(teams))); M = np.zeros((SIMS, len(teams)))
    for e in fixed:
        a, b = idx[e['teams'][0]], idx[e['teams'][1]]; w = e['s1'] > e['s2']
        W[:, a if w else b] += 1; M[:, a] += e['s1'] - e['s2']; M[:, b] += e['s2'] - e['s1']
    for e in todo:
        a, b = idx[e['teams'][0]], idx[e['teams'][1]]; p = bt.expect(rating[e['teams'][0]], rating[e['teams'][1]])
        need = max(e['bo'], 1) // 2 + 1; sa = np.zeros(SIMS); sb = np.zeros(SIMS)
        for _ in range(2 * need - 1):
            live = (sa < need) & (sb < need); x = rng.random(SIMS) < p
            sa += live & x; sb += live & ~x
        wa = sa >= need; W[:, a] += wa; W[:, b] += ~wa; M[:, a] += sa - sb; M[:, b] += sb - sa
    return W, M
out = {'seasons': {}}; agg = collections.defaultdict(list); miss = collections.defaultdict(list)
for tour, E in sorted(seasons.items()):
    reg = [e for e in E if not code(e).endswith('PL')]; po = [e for e in E if code(e).endswith('PL')]
    if not po or len(reg) < 20: continue
    teams = sorted({t for e in reg for t in e['teams']}); qual = {t for e in po for t in e['teams']}
    if not qual <= set(teams): continue
    L = E[0]['league']; eng = bt.Engine(scope='league', league=L, k=32, regress=0.7)
    first = min(GI[e['sid']] for e in reg); half = sorted(GI[e['sid']] for e in reg)[len(reg) // 2]
    act = collections.Counter(); amd = collections.Counter()
    for e in reg:
        w = e['s1'] > e['s2']; act[e['teams'][0 if w else 1]] += 1; amd[e['teams'][0]] += e['s1'] - e['s2']; amd[e['teams'][1]] += e['s2'] - e['s1']
    actual_rank = dict(zip(teams, rankdata([act[t] * 100 + amd[t] for t in teams])))
    res = {}
    for label, cut in (('start', first), ('half', half)):
        eng = bt.Engine(scope='league', league=L, k=32, regress=0.7); carried = {}
        for e in ev[:cut]: eng.update(e)
        rating = {}
        for e in sorted(reg, key=lambda e: GI[e['sid']]):
            for i in (0, 1):
                t = e['teams'][i]
                if t not in rating:
                    carried[t] = t in eng.base or sum(p in eng.carry for p in e['players'][i]) >= 3
                    rating[t] = eng.team(e, i)
        fixed = [e for e in reg if GI[e['sid']] < cut]; todo = [e for e in reg if GI[e['sid']] >= cut]
        W, M = sim(teams, fixed, todo, rating)
        key = W * 100 + M + rng.random(W.shape) * 1e-3
        ranks = (-key).argsort(axis=1).argsort(axis=1) + 1
        nq = len(qual); pq = (ranks <= nq).mean(axis=0); ew = W.mean(axis=0)
        W0, M0 = sim(teams, fixed, todo, {t: 0. for t in teams}); k0 = W0 * 100 + M0 + rng.random(W0.shape) * 1e-3
        pq0 = (((-k0).argsort(axis=1).argsort(axis=1) + 1) <= nq).mean(axis=0)
        y = np.array([t in qual for t in teams], float)
        exp_rank = ranks.mean(axis=0)
        r = dict(n_teams=len(teams), n_qualify=nq, spearman_wins=round(spearman(ew, [act[t] for t in teams]), 3),
                 rank_mae=round(float(np.mean([abs(exp_rank[i] - actual_rank[t]) for i, t in enumerate(teams)])), 2),
                 brier_qualify=round(float(np.mean((pq - y) ** 2)), 4), brier_qualify_equal=round(float(np.mean((pq0 - y) ** 2)), 4))
        res[label] = r
        for k2 in ('spearman_wins', 'rank_mae', 'brier_qualify', 'brier_qualify_equal'): agg[(label, k2)].append(r[k2])
        if label == 'start':
            for i, t in enumerate(teams): miss[carried[t]].append(abs(exp_rank[i] - actual_rank[t]))
    out['seasons'][tour] = res
out['mean'] = {f'{l}_{k}': round(float(np.mean(v)), 4) for (l, k), v in agg.items()}
out['n_seasons'] = len(out['seasons'])
out['start_rank_error_by_carried_rating'] = {('carried' if k else 'new/unrated'): dict(n=len(v), mae=round(float(np.mean(v)), 2)) for k, v in miss.items()}
(HERE / 'out_standings_sim.json').write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != 'seasons'}, indent=1))
for t, r in out['seasons'].items(): print(t, r['start']['spearman_wins'], r['half']['spearman_wins'], r['start']['brier_qualify'], r['start']['brier_qualify_equal'])
