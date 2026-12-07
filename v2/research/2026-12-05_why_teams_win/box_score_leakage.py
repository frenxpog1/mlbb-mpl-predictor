"""Round 156: the MPL Malaysia S14 CatBoost thesis (UPN Jatim 2025; 96.5% with 5-fold CV on per-player GPM, tower damage,
KDA) uses end-of-game statistics of the game being predicted. Reproduce that setting on our MPL ID official box scores
(id-mpl.com, 1,877 maps): predict a map's winner from the same map's final team gold, kills, deaths, turret damage
(a) by a one-line rule (more gold wins), (b) logistic regression with random 5-fold CV as in the thesis, (c) trained on
earlier seasons and tested on later ones. Then the honest version: the same box-score features from the PREVIOUS
map(s) of each team, predicting the next map. Shows how much of 96% is the outcome itself."""
import collections, csv, json, random
import numpy as np
from common import HERE
from live_calibration import fit
D = HERE.parents[1] / 'data/multi_league/idmpl_2026-12-05'
rd = lambda f: list(csv.DictReader(open(D / f, encoding='utf-8')))
link = {r['match_id']: r for r in rd('links.csv')}
agg = collections.defaultdict(lambda: collections.Counter())
for r in rd('players.csv'):
    k = (r['match_id'], r['game'], r['side'])
    for f in ('kills', 'deaths', 'assists', 'turret', 'gold', 'damage'):
        try: agg[k][f] += float(r[f] or 0)
        except ValueError: pass
rows = []
for g in rd('games.csv'):
    l = link.get(g['match_id'])
    if not l or not l['tournament'] or g['winner_side'] not in ('left', 'right'): continue
    a, b = agg[(g['match_id'], g['game'], 'left')], agg[(g['match_id'], g['game'], 'right')]
    if not a['gold'] or not b['gold'] or not float(g['duration_s'] or 0): continue
    mins = float(g['duration_s']) / 60
    x = [(a['gold'] - b['gold']) / mins / 100, (a['kills'] - b['kills']) / 10, (a['deaths'] - b['deaths']) / 10, (a['turret'] - b['turret']) / 10000]
    rows.append(dict(day=l['day'], s=int(l['tournament'].rsplit(' ', 1)[1]), mid=g['match_id'], g=int(g['game']), L=g['team_left'], R=g['team_right'], x=x, y=int(g['winner_side'] == 'left')))
rows.sort(key=lambda r: (r['day'], int(r['mid']), r['g']))
out = {'n_maps': len(rows)}
out['rule_more_gold_wins_pct'] = round(100 * np.mean([(r['x'][0] > 0) == r['y'] for r in rows]), 1)
def lr_acc(tr, te, key='x'):
    b = fit(np.array([r[key] for r in tr]), np.array([r['y'] for r in tr]))
    return np.mean([((b[0] + b[1:] @ np.array(r[key])) > 0) == r['y'] for r in te])
rng = random.Random(156); idx = list(range(len(rows))); rng.shuffle(idx); folds = [idx[i::5] for i in range(5)]
out['same_game_box_score_random_5fold_pct'] = round(100 * np.mean([lr_acc([rows[i] for i in idx if i not in set(f)], [rows[i] for i in f]) for f in folds]), 1)
out['same_game_box_score_train_S9_14_test_S15_18_pct'] = round(100 * lr_acc([r for r in rows if r['s'] <= 14], [r for r in rows if r['s'] >= 15]), 1)
# honest: previous maps' box scores (team average of its last 5 maps, from earlier days only)
hist = collections.defaultdict(list); honest = []; byday = collections.defaultdict(list)
for r in rows: byday[r['day']].append(r)
for d in sorted(byday):
    for r in byday[d]:
        ha, hb = hist[r['L']][-5:], hist[r['R']][-5:]
        if len(ha) >= 3 and len(hb) >= 3:
            honest.append(dict(r, xp=list(np.mean(ha, axis=0) - np.mean(hb, axis=0))))
    for r in byday[d]:
        hist[r['L']].append(r['x']); hist[r['R']].append([-v for v in r['x']])
out['previous_maps_box_score_n'] = len(honest)
out['previous_maps_box_score_train_S9_14_test_S15_18_pct'] = round(100 * lr_acc([r for r in honest if r['s'] <= 14], [r for r in honest if r['s'] >= 15], 'xp'), 1)
(HERE / 'out_box_score_leakage.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
