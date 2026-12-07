"""Round 226 (exploratory): hero strength from box scores (MLBBHub per-game players, PH/ID/MY S17-18; data used with
permission, credit "Data: MLBBHub (mpl.mlbbhub.com)"). Per hero, walk-forward over earlier dates only: shrunk win
rate (form) and shrunk mean damage share within its own team (box-score strength; gold is missing for MY).
Players are assigned to the game's team A/B by team name, not by the 'side' field. Map model (logistic):
base = season-to-date map-rate gap + hero win-rate form gap (team sum, A - B); extra = hero damage-share gap.
Leave-one-season-out LL difference, map bootstrap."""
import collections, csv, json, math
import numpy as np
from common import HERE
D = '/mnt/project-files/mlbbhub/2026-12-07/'
G = [g for g in csv.DictReader(open(D + 'games.csv', encoding='utf-8')) if g['winner_side'] in ('a', 'b') and g['region'] in ('ph', 'id', 'my')]
P = collections.defaultdict(list)
for p in csv.DictReader(open(D + 'players.csv', encoding='utf-8')): P[(p['match_id'], p['game'])].append(p)
G.sort(key=lambda g: (g['date'], g['match_id'], int(g['game'])))
f = lambda x: float(x) if x not in ('', None) else None
hw = collections.defaultdict(lambda: [0., 0.]); hd = collections.defaultdict(lambda: [0., 0.])   # hero -> [sum, n]
rate = collections.defaultdict(lambda: [0, 0])
rows = []; day_buf = []; cur = None
def flush():
    for upd in day_buf: upd()
    day_buf.clear()
for g in G:
    if g['date'] != cur: flush(); cur = g['date']
    ps = P[(g['match_id'], g['game'])]
    teams = {'a': g['team_a'], 'b': g['team_b']}
    sides = {'a': [p for p in ps if p['team'] == g['team_a']], 'b': [p for p in ps if p['team'] == g['team_b']]}
    if len(sides['a']) != 5 or len(sides['b']) != 5 or any(not p['hero'] for p in ps): continue
    yA = int(g['winner_side'] == 'a')
    form = lambda h: (hw[h][0] + 5) / (hw[h][1] + 10) - .5
    dmg = lambda h: (hd[h][0] + 10 * .2) / (hd[h][1] + 10) - .2
    r = lambda t: (rate[(g['season'], t)][0] + 2) / (rate[(g['season'], t)][1] + 4)
    rows.append(dict(season=g['season'], y=yA, strength=r(g['team_a']) - r(g['team_b']),
                     form=sum(form(p['hero']) for p in sides['a']) - sum(form(p['hero']) for p in sides['b']),
                     dmg=sum(dmg(p['hero']) for p in sides['a']) - sum(dmg(p['hero']) for p in sides['b'])))
    def upd(g=g, sides=sides, yA=yA):
        for s, won in (('a', yA), ('b', 1 - yA)):
            tot = sum(f(p['hero_damage']) or 0 for p in sides[s])
            for p in sides[s]:
                hw[p['hero']][0] += won; hw[p['hero']][1] += 1
                if tot > 0 and f(p['hero_damage']) is not None: hd[p['hero']][0] += f(p['hero_damage']) / tot; hd[p['hero']][1] += 1
        for t, won in ((g['team_a'], yA), (g['team_b'], 1 - yA)):
            rate[(g['season'], t)][0] += won; rate[(g['season'], t)][1] += 1
    day_buf.append(upd)
def fit(R, keys, lam=1.):
    X = np.array([[1.] + [r[k] for k in keys] for r in R]); y = np.array([r['y'] for r in R]); b = np.zeros(X.shape[1])
    for _ in range(50):
        q = 1 / (1 + np.exp(-X @ b)); H = X.T @ (X * (q * (1 - q))[:, None]) + lam * np.eye(len(b)); H[0, 0] -= lam
        b += np.linalg.solve(H, X.T @ (y - q) - lam * np.r_[0, b[1:]])
    return b
def ll(R, keys, b):
    X = np.array([[1.] + [r[k] for k in keys] for r in R]); y = np.array([r['y'] for r in R]); q = np.clip(1 / (1 + np.exp(-X @ b)), 1e-6, 1 - 1e-6)
    return -(y * np.log(q) + (1 - y) * np.log(1 - q))
res = dict(n_maps=len(rows), by_season=dict(collections.Counter(r['season'] for r in rows)),
           corr_form_dmg=round(float(np.corrcoef([r['form'] for r in rows], [r['dmg'] for r in rows])[0, 1]), 3))
rng = np.random.default_rng(226)
for base, extra in ((['strength'], ['form']), (['strength', 'form'], ['dmg']), (['strength'], ['dmg'])):
    d = []
    for test in ('17', '18'):
        tr = [r for r in rows if r['season'] != test]; te = [r for r in rows if r['season'] == test]
        d += list(ll(te, base + extra, fit(tr, base + extra)) - ll(te, base, fit(tr, base)))
    d = np.array(d); bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    res[f"{'+'.join(base)} + {'+'.join(extra)}"] = dict(dLL=round(float(d.mean()), 4), ci95=[round(float(np.quantile(bs, .025)), 4), round(float(np.quantile(bs, .975)), 4)],
                                                         coef_full=[round(float(x), 3) for x in fit(rows, base + extra)[1:]])
(HERE / 'out_hero_boxscore.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
