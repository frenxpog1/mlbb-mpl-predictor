"""Round 9a: does last season's gold margin improve the season-start prior of the Kalman model? (MPL ID, 2026-12-05)
Round 8 found that an old team's gold margin per minute predicts next-season strength better than its win-based
strength (CV R2 0.18 vs 0.09, borderline). Here it is tested where it matters: walk-forward predictions.
Model: round-1 Kalman (team ratings reset each tournament, starting mean from players' carried ratings). Variant: the
starting mean of a new team gets + w * mean over its known players of their previous MPL ID team's gold margin
(gold per minute / 1000; official id-mpl.com data, only seasons that ended before the new one starts).
Settings: Kalman grid and w chosen on MPL ID series 2022-08..2024-06 (S10-S13), frozen, tested on S14-S18.
Scored on all series and on the first third of each season (where the prior matters). Series bootstrap (kalman_ml.paired).
"""
import collections, csv, datetime as dt, json, re
import numpy as np
from common import HERE, events, ll
from kalman_ml import Kalman, GRID, paired
import backtest as bt

D = HERE.parents[1] / 'data/multi_league/idmpl_2026-12-05'
sq = lambda s: re.sub(r'[^a-z0-9]', '', s.split(':', 1)[-1].casefold())


def rd(n):
    with open(D / n, newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def gold_by_player():
    """player -> list of (season_end_day, team gold margin per minute in that season)."""
    G, P, L = rd('games.csv'), rd('players.csv'), rd('links.csv')
    link = {l['match_id']: l for l in L if l['series_id']}
    pl = collections.defaultdict(list)
    for p in P: pl[(p['match_id'], p['game'])].append(p)
    marg = collections.defaultdict(list); end = collections.defaultdict(str); who = collections.defaultdict(collections.Counter)
    for g in G:
        mid = g['match_id']
        if mid not in link or not g['winner_side']: continue
        tour = link[mid]['tournament']; end[tour] = max(end[tour], link[mid]['day'])
        mins = max(int(g['duration_s'] or 0), 60) / 60
        side = {x: [p for p in pl[(mid, g['game'])] if p['side'] == x] for x in ('left', 'right')}
        if len(side['left']) != 5 or len(side['right']) != 5: continue
        gold = {x: sum(int(p['gold'] or 0) for p in side[x]) for x in side}
        for x, o in (('left', 'right'), ('right', 'left')):
            t = (tour, g['team_' + x]); marg[t].append((gold[x] - gold[o]) / mins)
            for p in side[x]: who[(tour, sq(p['player']))][t] += 1
    out = collections.defaultdict(list)
    for (tour, name), c in who.items():
        t = c.most_common(1)[0][0]
        out[name].append((end[tour], float(np.mean(marg[t])) / 1000))
    return {k: sorted(v) for k, v in out.items()}


class GoldKalman(Kalman):
    def __init__(self, gold, w=0., a=0., c=0., **kw):
        super().__init__(league='MPL ID', **kw); self.gold, self.w, self.a, self.c = gold, w, a, c

    def _init(self, e, i):
        t = e['teams'][i]; new = t not in self.m
        super()._init(e, i)
        if new and (self.w or self.a):
            vals = []
            for p in e['players'][i]:
                h = [m for d, m in self.gold.get(sq(p), []) if d < e['day']]
                if h: vals.append(h[-1])
            if len(vals) >= 3:
                g = float(np.mean(vals))
                self.m[t] = (1 - self.a) * self.m[t] + self.a * self.c * g + self.w * g


def main():
    ev = events(); gold = gold_by_player()
    want = lambda e: e['league'] == 'MPL ID'
    tour = {e['sid']: e['tournament'] for e in ev}
    order = collections.defaultdict(list)
    for e in ev:
        if want(e): order[e['tournament']].append(e['sid'])
    third = {s: 3 * i // len(v) for t, v in order.items() for i, s in enumerate(v)}
    season = lambda sid: int(tour[sid].rsplit(' ', 1)[1]) if 'Season' in tour[sid] else 0
    tune = lambda r: 10 <= season(r['sid']) <= 13
    test = lambda r: 14 <= season(r['sid']) <= 18
    score = lambda rows: sum(ll(r['p'], r['y']) for r in rows) / len(rows)
    # 1) Kalman grid on tune seasons
    best = min(GRID, key=lambda c: score([r for r in bt.run(ev, GoldKalman(gold, **c), want) if tune(r)]))
    # 2) gold weight on tune seasons
    res = {}
    # add-on (w) and replace (blend a toward c * gold) variants
    variants = [('w', w, 0, 0) for w in (0., 0.25, 0.5, 1., 2.)] + [('blend', 0, a, c) for a in (0.25, 0.5, 1.) for c in (1., 2., 3.)]
    for v in variants:
        res[v] = {r['sid']: r for r in bt.run(ev, GoldKalman(gold, w=v[1], a=v[2], c=v[3], **best), want)}
    tune_ll = {w: score([r for r in rows.values() if tune(r)]) for w, rows in res.items()}
    wbest = min(tune_ll, key=tune_ll.get)
    out = dict(kalman=best, tune_ll={str(k): round(v, 4) for k, v in tune_ll.items()}, chosen=str(wbest), test={},
               test_ll_all_variants={str(k): round(score([r for r in rows.values() if test(r)]), 4) for k, rows in res.items()})
    for name, sel in (('all', lambda r: test(r)), ('first_third', lambda r: test(r) and third[r['sid']] == 0)):
        a = [dict(r, t=tour[r['sid']]) for r in res[('w', 0., 0, 0)].values() if sel(r)]
        b = [dict(res[wbest][r['sid']], t=tour[r['sid']]) for r in a]
        acc = lambda R: round(sum((r['p'] > .5) == r['y'] for r in R) / len(R), 4)
        out['test'][name] = dict(n=len(a), base=dict(acc=acc(a), ll=round(score(a), 4)), gold=dict(acc=acc(b), ll=round(score(b), 4)),
                                 paired=paired({r['sid']: r for r in a}, {r['sid']: r for r in b}))
    (HERE / 'out_gold_prior.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


if __name__ == '__main__':
    main()
