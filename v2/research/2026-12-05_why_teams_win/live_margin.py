"""Round 10a: live model - does HOW the last map was won predict the next map? (MPL ID S9-S18, 2026-12-05)
Data: official per-game stats (data/multi_league/idmpl_2026-12-05) linked to Liquipedia series, and the round-3
rolling-origin pre-series probability (ensemble of Elo + EB-Kalman, out_rolling_predictions.csv; made with no
knowledge of the series). One row per map from map 2 on, from team1's side:
  base   : logit(pre-series p), map-score difference so far, won-last-map
  +margin: last map's gold lead per minute (signed, /1000), kill difference (/10), last map length in minutes x sign
  +all   : margins accumulated over all earlier maps of the series
Logistic regression fitted on S9-S13, scored on S14-S18 (map log loss), series-bootstrap CI for the difference.
Then the series view: chance to win the series after each map, rebuilt from the map model with independent maps.
"""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll

D = HERE.parents[1] / 'data/multi_league/idmpl_2026-12-05'
lg = lambda p: math.log(p / (1 - p))


def rd(p):
    with open(p, newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def build():
    G, P, L = rd(D / 'games.csv'), rd(D / 'players.csv'), rd(D / 'links.csv')
    pre = {r['sid']: float(r['ensemble']) for r in rd(HERE / 'out_rolling_predictions.csv')}
    link = {l['match_id']: l for l in L if l['series_id']}
    gold = collections.defaultdict(int)
    for p in P: gold[(p['match_id'], p['game'], p['team'])] += int(p['gold'] or 0)
    by = collections.defaultdict(list)
    for g in G:
        if g['match_id'] in link and g['winner_side']: by[g['match_id']].append(g)
    S = []
    for mid, gs in by.items():
        l = link[mid]
        if l['series_id'] not in pre: continue
        gs.sort(key=lambda g: int(g['game']))
        t1 = gs[0]['team_left'] if l['left_is_team1'] == '1' else gs[0]['team_right']
        maps = []
        for g in gs:
            left_is_1 = g['team_left'] == t1; o = g['team_right'] if left_is_1 else g['team_left']
            mins = max(int(g['duration_s'] or 0), 60) / 60
            k1 = int(g['kills_left' if left_is_1 else 'kills_right'] or 0); k2 = int(g['kills_right' if left_is_1 else 'kills_left'] or 0)
            y = int((g['winner_side'] == 'left') == left_is_1)
            maps.append(dict(y=y, gpm=(gold[(mid, g['game'], t1)] - gold[(mid, g['game'], o)]) / mins / 1000, kd=(k1 - k2) / 10,
                             mins=mins))
        season = int(l['tournament'].rsplit(' ', 1)[1])
        S.append(dict(sid=l['series_id'], season=season, p=pre[l['series_id']], maps=maps))
    return S


def rows(S):
    X = []
    for s in S:
        for i in range(1, len(s['maps'])):
            prev = s['maps'][:i]; last = prev[-1]; sign = 1 if last['y'] else -1
            diff = sum(1 if m['y'] else -1 for m in prev)
            X.append(dict(sid=s['sid'], season=s['season'], y=s['maps'][i]['y'],
                          base=[lg(s['p']), diff, sign],
                          margin=[last['gpm'], last['kd'], sign * last['mins'] / 20],
                          cum=[sum(m['gpm'] for m in prev), sum(m['kd'] for m in prev)]))
    return X


def fit(Z, y, lam=1e-3):
    Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - lam * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
        b += np.linalg.solve(H, g)
    return b


def main():
    S = build(); X = rows(S)
    tr = [r for r in X if r['season'] <= 13]; te = [r for r in X if r['season'] >= 14]
    sets = {'base': lambda r: r['base'], '+last-map margin': lambda r: r['base'] + r['margin'],
            '+cumulative margin': lambda r: r['base'] + r['cum'], 'all': lambda r: r['base'] + r['margin'] + r['cum']}
    out = dict(series=len(S), maps_train=len(tr), maps_test=len(te), models={})
    P = {}
    for name, f in sets.items():
        b = fit(np.array([f(r) for r in tr]), np.array([r['y'] for r in tr]))
        Zt = np.hstack([np.ones((len(te), 1)), np.array([f(r) for r in te])]); p = 1 / (1 + np.exp(-Zt @ b)); P[name] = p
        out['models'][name] = dict(coefs=[round(float(x), 3) for x in b], test_ll=round(float(np.mean([ll(q, r['y']) for q, r in zip(p, te)])), 4),
                                   test_acc=round(float(np.mean([(q > .5) == r['y'] for q, r in zip(p, te)])), 4))
    # series bootstrap of the difference vs base
    rng = random.Random(11); sids = sorted({r['sid'] for r in te}); idx = collections.defaultdict(list)
    for i, r in enumerate(te): idx[r['sid']].append(i)
    for name in list(sets)[1:]:
        d = np.array([ll(P[name][i], te[i]['y']) - ll(P['base'][i], te[i]['y']) for i in range(len(te))])
        bs = sorted(float(np.mean(np.concatenate([d[idx[s]] for s in (rng.choice(sids) for _ in sids)]))) for _ in range(2000))
        out['models'][name]['d_ll_vs_base'] = round(float(d.mean()), 4); out['models'][name]['ci95'] = [round(bs[50], 4), round(bs[1950], 4)]
    # does a stomp say more than a close win? next-map win rate of the last-map winner by its gold lead
    buck = collections.defaultdict(lambda: [0, 0])
    for r in X:
        g = abs(r['margin'][0]); k = '<0.1k/min' if g < .1 else '0.1-0.2k/min' if g < .2 else '0.2-0.35k/min' if g < .35 else '>0.35k/min'
        won_next = r['y'] == (r['base'][2] > 0); buck[k][0] += 1; buck[k][1] += won_next
    out['last_map_winner_wins_next_by_gold_lead'] = {k: dict(n=v[0], rate=round(v[1] / v[0], 3)) for k, v in sorted(buck.items())}
    (HERE / 'out_live_margin.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
