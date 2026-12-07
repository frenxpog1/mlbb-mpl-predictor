"""Round 10d: does knowing the side (blue/red) of the next map help live predictions? (2026-12-05)
Liquipedia maps.csv (r22 Mac snapshot) has team1's side for each map. Facts: blue side wins 52.0% of 14,636 MPL-wide
maps (53.4% of game 1s; varies by league-year 44-60%); team1 is on blue in 61% of game 1s (part of why team1 wins a
bit more than predicted); the loser of a map takes blue next map 57% of the time.
Test: map-level model before every map of PH/ID/MY/SG series in the round-3 rolling predictions:
  base : logit(map p implied by pre-series ensemble p) + map-score difference so far
  +side: + team1-on-blue indicator (+1/-1)
  +side by league-year: blue coefficient from the same league's previous year only (meta drift)
Coefficients refitted each test year on earlier years only (rolling). Tournament-bootstrap CI vs base.
"""
import csv, collections, json, math, random
import numpy as np
from common import HERE, ll
from live_states import map_p

SNAP = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-05/liquipedia_2026-12-05/maps.csv'
lg = lambda p: math.log(p / (1 - p))


def fit(Z, y, lam=1e-2):
    Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1])
    for _ in range(40):
        p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - lam * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
        b += np.linalg.solve(H, g)
    return b


def main():
    side = {}
    for m in csv.DictReader(open(SNAP)):
        s = m['team1_side'].lower()
        if s in ('blue', 'red'): side[(m['series_id'], int(m['game_number']))] = 1 if s == 'blue' else -1
    R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv')))
    from common import events
    ev = {e['sid']: e for e in events()}
    X = []
    for r in R:
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7): continue
        mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); d = 0
        for i, w in enumerate(e['maps']):
            sd = side.get((r['sid'], i + 1))
            if sd is not None:
                X.append(dict(year=int(r['year']), lg=r['league'], t=r['tournament'], y=int(w == 1), base=[mp, d], side=sd))
            d += 1 if w == 1 else -1
    blue_rate = collections.defaultdict(lambda: [0, 0])
    for x in X: blue_rate[(x['lg'], x['year'])][0] += 1; blue_rate[(x['lg'], x['year'])][1] += (x['y'] == 1) == (x['side'] == 1)
    res = collections.defaultdict(list)
    for yr in sorted({x['year'] for x in X}):
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        if len(tr) < 1000: continue
        b0 = fit(np.array([x['base'] for x in tr]), np.array([x['y'] for x in tr]))
        b1 = fit(np.array([x['base'] + [x['side']] for x in tr]), np.array([x['y'] for x in tr]))
        for x in te:
            p0 = 1 / (1 + math.exp(-(b0[0] + b0[1:] @ x['base'])))
            p1 = 1 / (1 + math.exp(-(b1[0] + b1[1:3] @ x['base'] + b1[3] * x['side'])))
            n, k = blue_rate[(x['lg'], yr - 1)]; rate = (k + 50) / (n + 100)  # shrunk previous-year blue rate, same league
            p2 = 1 / (1 + math.exp(-(b0[0] + b0[1:] @ x['base'] + lg(rate) * x['side'])))
            for name, p in (('base', p0), ('side', p1), ('side_prev_year_league', p2)):
                res[name].append(dict(t=x['t'], l=ll(p, x['y']), a=(p > .5) == x['y']))
    out = dict(maps_test=len(res['base']), models={})
    for name, rows in res.items():
        out['models'][name] = dict(ll=round(float(np.mean([r['l'] for r in rows])), 4), acc=round(float(np.mean([r['a'] for r in rows])), 4))
        if name != 'base':
            by = collections.defaultdict(list)
            for a, b in zip(res['base'], rows): by[a['t']].append(b['l'] - a['l'])
            rng = random.Random(4); ts = list(by)
            bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
            out['models'][name]['d_ll'] = round(float(np.mean([b['l'] - a['l'] for a, b in zip(res['base'], rows)])), 4)
            out['models'][name]['ci95'] = [round(bs[50], 4), round(bs[1950], 4)]
    (HERE / 'out_blue_side.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
