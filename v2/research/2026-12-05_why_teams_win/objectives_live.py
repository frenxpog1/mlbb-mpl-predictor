"""Round 225: does previous-map objective control (PH S17-18, MLBBHub per-game lord/turtle/tower/gold; data used with
permission, credit "Data: MLBBHub (mpl.mlbbhub.com)") predict the next map beyond the score?
Units: every map after map 1 in a PH series. Orientation: next map's team A (by name). Base logistic: walk-forward
season-to-date map win-rate difference (shrunk, known before the series) + series score difference + previous-map
winner. Extras: previous map's lord / turtle / tower / gold share of team A (0..1, 0.5 if both 0).
Leave-one-season-out (fit S17 test S18 and vice versa), LL difference with a map bootstrap."""
import collections, csv, json, math
import numpy as np
from common import HERE
G = [g for g in csv.DictReader(open('/mnt/project-files/mlbbhub/2026-12-07/games.csv', encoding='utf-8')) if g['region'] == 'ph' and g['winner_side'] in ('a', 'b')]
G.sort(key=lambda g: (g['date'], g['match_id'], int(g['game'])))
f = lambda x: float(x) if x not in ('', None) else 0.
def share(a, b): a, b = f(a), f(b); return 0.5 if a + b == 0 else a / (a + b)
rec = collections.defaultdict(lambda: [0, 0])   # (season, team) -> [map wins, maps] season to date, before the match
rows = []; by_match = collections.OrderedDict()
for g in G: by_match.setdefault(g['match_id'], []).append(g)
for mid, gs in by_match.items():
    sea = gs[0]['season']; pre = {}
    for t in {gs[0]['team_a'], gs[0]['team_b']}:
        w, n = rec[(sea, t)]; pre[t] = (w + 2) / (n + 4)
    wins = collections.Counter()
    for i, g in enumerate(gs):
        A, B = g['team_a'], g['team_b']; yA = int(g['winner_side'] == 'a')
        if i > 0:
            p = gs[i - 1]; same = p['team_a'] == A   # orient previous map to this map's team A
            pick = (lambda xa, xb: (xa, xb)) if same else (lambda xa, xb: (xb, xa))
            prevA_won = int((p['winner_side'] == 'a') == same)
            feats = dict(strength=pre[A] - pre[B], score=wins[A] - wins[B], prev_win=2 * prevA_won - 1,
                         lord=share(*pick(p['lord_kill_a'], p['lord_kill_b'])) - .5, turtle=share(*pick(p['tortoise_kill_a'], p['tortoise_kill_b'])) - .5,
                         tower=share(*pick(p['tower_destroy_a'], p['tower_destroy_b'])) - .5, gold=share(*pick(p['total_gold_a'], p['total_gold_b'])) - .5)
            rows.append(dict(season=sea, y=yA, **feats))
        wins[A if yA else B] += 1
    for g in gs:
        for t, won in ((g['team_a'], g['winner_side'] == 'a'), (g['team_b'], g['winner_side'] == 'b')):
            rec[(sea, t)][0] += int(won); rec[(sea, t)][1] += 1
def fit(R, keys, lam=1.):
    X = np.array([[1.] + [r[k] for k in keys] for r in R]); y = np.array([r['y'] for r in R]); b = np.zeros(X.shape[1])
    for _ in range(50):
        q = 1 / (1 + np.exp(-X @ b)); H = X.T @ (X * (q * (1 - q))[:, None]) + lam * np.eye(len(b)); H[0, 0] -= lam
        b += np.linalg.solve(H, X.T @ (y - q) - lam * np.r_[0, b[1:]])
    return b
def ll(R, keys, b):
    X = np.array([[1.] + [r[k] for k in keys] for r in R]); y = np.array([r['y'] for r in R]); q = np.clip(1 / (1 + np.exp(-X @ b)), 1e-6, 1 - 1e-6)
    return -(y * np.log(q) + (1 - y) * np.log(1 - q))
BASE = ['strength', 'score', 'prev_win']
res = dict(n_maps=len(rows), by_season=dict(collections.Counter(r['season'] for r in rows)),
           corr_with_prev_win={k: round(float(np.corrcoef([r[k] for r in rows], [r['prev_win'] for r in rows])[0, 1]), 2) for k in ('lord', 'turtle', 'tower', 'gold')})
rng = np.random.default_rng(225)
for extra in (['lord'], ['turtle'], ['tower'], ['gold'], ['lord', 'turtle', 'tower', 'gold']):
    d = []
    for test in ('17', '18'):
        tr = [r for r in rows if r['season'] != test]; te = [r for r in rows if r['season'] == test]
        d += list(ll(te, BASE + extra, fit(tr, BASE + extra)) - ll(te, BASE, fit(tr, BASE)))
    d = np.array(d); bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    res['+' + '+'.join(extra)] = dict(dLL=round(float(d.mean()), 4), ci95=[round(float(np.quantile(bs, .025)), 4), round(float(np.quantile(bs, .975)), 4)],
                                       coef_full=[round(float(x), 3) for x in fit(rows, BASE + extra)[len(BASE) + 1:]])
res['base_coef_full'] = [round(float(x), 3) for x in fit(rows, BASE)]
(HERE / 'out_objectives_live.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
