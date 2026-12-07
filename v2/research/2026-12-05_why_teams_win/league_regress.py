"""Round 216 (duplicate check + descriptive): per-league season-start carry. rolling_eval.py already tunes Elo k and
between-season regress separately for each league and year (EGRID, pick()), and round 22 (fast_start.py) already
tuned a first-maps K multiplier per league and year (worse). This script only reports which regress/k the rolling
pipeline picks per league-year, to compare with round 1's persistence (PH/ID .97, MY .83, SG .64), and whether picks
sit on the grid edge (0.5 or 0.9), which would justify a wider grid."""
import collections, json
from common import HERE, LEAGUES, events
import backtest as bt
from rolling_eval import EGRID, YEARS, runs, pick
ev = events()
out = {}
for lg in LEAGUES:
    rs = runs(ev, lambda c, lg=lg: bt.Engine(scope='league', league=lg, **c), EGRID, lambda e, lg=lg: e['league'] == lg)
    out[lg] = {y: EGRID[i] for y in YEARS if (i := pick(rs, lg, y)) is not None}
summ = {lg: dict(regress=collections.Counter(v['regress'] for v in d.values()), k=collections.Counter(v['k'] for v in d.values())) for lg, d in out.items()}
res = dict(picks=out, summary={lg: {kk: dict(vv) for kk, vv in s.items()} for lg, s in summ.items()})
(HERE / 'out_league_regress.json').write_text(json.dumps(res, indent=1, default=str)); print(json.dumps(res['summary'], indent=1, default=str))
for lg, d in out.items(): print(lg, [(y, c['k'], c['regress']) for y, c in d.items()])

# Part 2: picks hit the grid edges (regress 0.5/0.9) and jump between years. Elo-only rolling test of
# (A) current grid + 2-year tuning, (B) wider grid (k 8-64, regress 0.3-1.0), (C) current grid + all-previous-years
# tuning (smoother picks). Test 2023-26 domestic, tournament bootstrap of the LL difference vs A.
import math, numpy as np
from common import ll
WGRID = [dict(k=k, regress=g) for k in (8, 16, 24, 32, 48, 64) for g in (0.3, 0.5, 0.7, 0.9, 1.0)]
def pick_window(rowsets, lg, year, allprev):
    tune = [str(y) for y in range(2016, int(year))] if allprev else [str(int(year) - 2), str(int(year) - 1)]
    best = None
    for i, rs in enumerate(rowsets):
        t = [r for r in rs.values() if r['league'] == lg and r['day'][:4] in tune]
        if not t: continue
        s = sum(ll(r['p'], r['y']) for r in t) / len(t)
        if best is None or s < best[0]: best = (s, i)
    return None if best is None else best[1]
preds = collections.defaultdict(dict)
tour = {e['sid']: e['tournament'] for e in ev}
for lg in LEAGUES:
    want = lambda e, lg=lg: e['league'] == lg
    rsA = runs(ev, lambda c, lg=lg: bt.Engine(scope='league', league=lg, **c), EGRID, want)
    rsW = runs(ev, lambda c, lg=lg: bt.Engine(scope='league', league=lg, **c), WGRID, want)
    for y in YEARS:
        for name, rs, allp in (('A', rsA, False), ('B_wide', rsW, False), ('C_allprev', rsA, True), ('D_wide_allprev', rsW, True)):
            i = pick_window(rs, lg, y, allp)
            if i is None: continue
            for sid, r in rs[i].items():
                if r['league'] == lg and r['day'][:4] == y: preds[name][sid] = (r['p'], r['y'], lg, y)
common_ = set.intersection(*[set(v) for v in preds.values()])
part2 = {}
for per, sel in (('2019-26', lambda y: True), ('2023-26', lambda y: y >= '2023')):
    S = [s for s in common_ if sel(preds['A'][s][3])]
    base = {s: ll(preds['A'][s][0], preds['A'][s][1]) for s in S}
    for name in ('B_wide', 'C_allprev', 'D_wide_allprev'):
        d = collections.defaultdict(list)
        for s in S: d[tour[s]].append(ll(preds[name][s][0], preds[name][s][1]) - base[s])
        ts = list(d); tot = np.mean([x for v in d.values() for x in v]); rng = np.random.default_rng(216); bs = []
        for _ in range(2000):
            pk = rng.integers(0, len(ts), len(ts)); xs = [x for i in pk for x in d[ts[i]]]; bs.append(np.mean(xs))
        acc = np.mean([(preds[name][s][0] > .5) == preds[name][s][1] for s in S]) - np.mean([(preds['A'][s][0] > .5) == preds['A'][s][1] for s in S])
        part2[f'{name}_{per}'] = dict(n=len(S), dLL=round(float(tot), 5), ci95=[round(float(np.quantile(bs, .025)), 5), round(float(np.quantile(bs, .975)), 5)], d_acc_pts=round(100 * acc, 2))
res['part2_elo_only_vs_current'] = part2
(HERE / 'out_league_regress.json').write_text(json.dumps(res, indent=1, default=str)); print(json.dumps(part2, indent=1))
