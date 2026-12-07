"""Round 16: does a player's own record on the hero he plays matter, beyond the draft? (MPL ID, 2026-12-05)
Data: official per-game player rows (data/multi_league/idmpl_2026-12-05, S9-S18, linked to Liquipedia series;
map winner order agrees 687/688). Walk-forward by day (only earlier days), per player x hero, decay half-life 365 d:
  prof   : sum over the 5 players of logit(shrunk win rate on this hero; 2 pseudo-wins/2 pseudo-losses), team1 - team2
  depth  : mean log(1 + decayed games on this hero), team1 - team2
  first  : number of players on a hero they never played in MPL ID before, team1 - team2
Base = logit(map p from pre-series ensemble) + score difference + team1 blue + draft form + counter (rounds 11-13).
S9-S10 (2022) only warm up the history. Rolling logistic: train on maps from 2023 up to the year before, test
2024-26. Tournament bootstrap. Plus a direct check: maps where a team has 1+ first-time hero vs the base prediction.
"""
import collections, csv, json, math, random
import datetime as dt
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg, Dec

D = HERE.parents[1] / 'data/multi_league/idmpl_2026-12-05'


def rd(p):
    with open(p, newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def fit(Z, y, lam=1e-2):
    Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1])
    for _ in range(40):
        p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - lam * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
        b += np.linalg.solve(H, g)
    return b


def main():
    G, P, L = rd(D / 'games.csv'), rd(D / 'players.csv'), rd(D / 'links.csv')
    link = {l['match_id']: l for l in L if l['series_id']}
    pl = collections.defaultdict(list)
    for p in P: pl[(p['match_id'], p['game'])].append(p)
    games = []
    for g in G:
        l = link.get(g['match_id'])
        if not l or not g['winner_side']: continue
        t1_left = l['left_is_team1'] == '1'
        sides = {x: [(p['player'].casefold().replace(' ', ''), p['hero'].casefold()) for p in pl[(g['match_id'], g['game'])] if p['side'] == x] for x in ('left', 'right')}
        if len(sides['left']) != 5 or len(sides['right']) != 5: continue
        a, b = (sides['left'], sides['right']) if t1_left else (sides['right'], sides['left'])
        y = int((g['winner_side'] == 'left') == t1_left)
        games.append(dict(sid=l['series_id'], g=int(g['game']), day=dt.date.fromisoformat(l['day']).toordinal(), a=a, b=b, y=y))
    games.sort(key=lambda x: (x['day'], x['sid'], x['g']))
    ph = Dec(365); seen = set(); feat = {}; pending = []; cur = None
    for m in games:
        if m['day'] != cur:
            for a, b, y, d in pending:
                for team, w in ((a, y), (b, 1 - y)):
                    for k in team: ph.add(k, d, w); seen.add(k)
            pending = []; cur = m['day']
        def f(team):
            prof = sum(lg((w + 2) / (g + 4)) for w, g in (ph.get(k, m['day']) for k in team))
            depth = sum(math.log1p(ph.get(k, m['day'])[1]) for k in team) / 5
            first = sum(k not in seen for k in team)
            return prof, depth, first
        fa, fb = f(m['a']), f(m['b'])
        feat[(m['sid'], m['g'])] = [fa[i] - fb[i] for i in range(3)] + [fa[2], fb[2]]
        pending.append((m['a'], m['b'], m['y'], m['day']))
    dfeat, _ = walk(load_maps())
    ev = {e['sid']: e for e in events()}; X = []
    side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in load_maps()}
    for r in rd(HERE / 'out_rolling_predictions.csv'):
        if r['league'] != 'MPL ID': continue
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7): continue
        mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); diff = 0
        for i, w in enumerate(e['maps']):
            k = (r['sid'], i + 1)
            if k in feat and k in dfeat and int(r['year']) >= 2023:
                X.append(dict(year=int(r['year']), t=r['tournament'], y=int(w == 1), base=[mp, diff, side.get(k, 0)] + dfeat[k][:2], ph=feat[k]))
            diff += 1 if w == 1 else -1
    sets = {'base+draft': lambda x: x['base'], '+player-hero win rate': lambda x: x['base'] + x['ph'][:1],
            '+hero depth': lambda x: x['base'] + x['ph'][1:2], '+first-time heroes': lambda x: x['base'] + x['ph'][2:3],
            '+all three': lambda x: x['base'] + x['ph'][:3]}
    res = collections.defaultdict(list); base_p = {}
    for yr in (2024, 2025, 2026):
        tr = [x for x in X if 2023 <= x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        for name, fn in sets.items():
            b = fit(np.array([fn(x) for x in tr]), np.array([x['y'] for x in tr]))
            for x in te:
                p = 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(fn(x)))))
                res[name].append(dict(t=x['t'], l=ll(p, x['y']), a=(p > .5) == x['y']))
                if name == 'base+draft': base_p[id(x)] = p
    out = dict(id_maps_with_player_rows=len(games), eval_maps=len(X), test_maps=len(res['base+draft']), models={})
    ref = 'base+draft'
    for name, rows in res.items():
        o = dict(ll=round(float(np.mean([r['l'] for r in rows])), 4), acc=round(float(np.mean([r['a'] for r in rows])), 4))
        if name != ref:
            by = collections.defaultdict(list)
            for a_, b_ in zip(res[ref], rows): by[a_['t']].append(b_['l'] - a_['l'])
            rng = random.Random(16); ts = list(by)
            bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
            o['d_ll'] = round(float(np.mean([b_['l'] - a_['l'] for a_, b_ in zip(res[ref], rows)])), 4); o['ci95'] = [round(bs[50], 4), round(bs[1950], 4)]
        out['models'][name] = o
    # first-time heroes vs base prediction (team view): actual minus predicted win rate
    c = collections.defaultdict(lambda: [0, 0., 0., 0.])
    for x in X:
        if id(x) not in base_p: continue
        p = base_p[id(x)]
        for n_first, won, pr in ((x['ph'][3], x['y'], p), (x['ph'][4], 1 - x['y'], 1 - p)):
            k = '0 first-time' if n_first == 0 else '1 first-time' if n_first == 1 else '2+ first-time'
            c[k][0] += 1; c[k][1] += won; c[k][2] += pr; c[k][3] += pr * (1 - pr)
    out['first_time_check'] = {k: dict(n=v[0], won=round(v[1] / v[0], 3), predicted=round(v[2] / v[0], 3),
                                       excess_pts=round(100 * (v[1] - v[2]) / v[0], 1), z=round((v[1] - v[2]) / math.sqrt(v[3]), 2)) for k, v in sorted(c.items())}
    (HERE / 'out_player_hero.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
