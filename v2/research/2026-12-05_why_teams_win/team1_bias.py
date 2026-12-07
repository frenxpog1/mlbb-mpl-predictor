"""Round 109: team1 (listed first) bias. Rolling ensemble 2019-26: actual team1 series win share vs predicted, by
league, phase, year, best-of. Correction: per-league logit intercept fitted on earlier years only (plus a pooled one),
applied to the ensemble 2022-26, tournament bootstrap. Internationals 2022-26 with the pooled NL engine."""
import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, events
import backtest as bt
from intl_name_link import NL
R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))); E = {e['sid']: e for e in events()}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x)); ll = lambda p, y: -math.log(p if y else 1 - p)
def tab(rows, key):
    g = collections.defaultdict(list)
    for r in rows: g[key(r)].append(r)
    return {str(k): dict(n=len(v), pred=round(sum(float(r['ensemble']) for r in v) / len(v), 3), won=round(sum(int(r['y']) for r in v) / len(v), 3)) for k, v in sorted(g.items())}
T = [r for r in R if r['year'] >= '2022']
out = dict(by_league=tab(T, lambda r: r['league']), by_phase=tab(T, lambda r: r['phase']), by_year=tab(R, lambda r: r['year']),
           by_bo=tab(T, lambda r: E[r['sid']]['bo']), playoffs=tab(T, lambda r: 'playoff' in r['tournament'].casefold() or E[r['sid']]['bo'] >= 5))
def icpt(rows):  # MLE intercept shift on logit
    z = np.array([lg(min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)) for r in rows]); y = np.array([int(r['y']) for r in rows]); a = 0.
    for _ in range(30):
        p = 1 / (1 + np.exp(-(z + a))); a += (y - p).sum() / max((p * (1 - p)).sum(), 1e-9)
    return float(a)
res = {}; icpt_cache = {}
for mode in ('pooled', 'by_league', 'by_league_last2y'):
    P = []
    for r in T:
        tr = [q for q in R if q['year'] < r['year'] and (mode == 'pooled' or q['league'] == r['league']) and (mode != 'by_league_last2y' or q['year'] >= str(int(r['year']) - 2))]
        P.append((r, sg(lg(min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)) + icpt_cache.setdefault((mode, r['year'], r['league'] if mode != 'pooled' else ''), icpt(tr)))))
    res[mode] = P
def cmp(P):
    by = collections.defaultdict(list)
    for r, p in P: by[r['tournament']].append(ll(p, int(r['y'])) - ll(float(r['ensemble']), int(r['y'])))
    Ts = list(by); rnd = random.Random(109); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(Ts) for _ in Ts] for _ in range(2000)))
    yrs = collections.defaultdict(list)
    for r, p in P: yrs[r['year']].append(ll(p, int(r['y'])) - ll(float(r['ensemble']), int(r['y'])))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())},
                acc=[round(sum((float(r['ensemble']) > .5) == int(r['y']) for r, _ in P) / n, 4), round(sum((p > .5) == int(r['y']) for r, p in P) / n, 4)])
out['corrections'] = {k: cmp(v) for k, v in res.items()}
out['intercepts'] = {f'{k[0]}/{k[1]}/{k[2]}': round(v, 3) for k, v in icpt_cache.items() if k[1] in ('2022', '2026')}
eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); I = []
for _, g in itertools.groupby(events(), key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2022' and e['s1'] != e['s2'] and e['maps']:
            I.append((bt.series_p(eng.predict(e), max(e['bo'], 1)), int(e['s1'] > e['s2']), e['tournament']))
    for e in g: eng.update(e)
out['intl_2022_26'] = dict(n=len(I), pred=round(sum(p for p, _, _ in I) / len(I), 3), won=round(sum(y for _, y, _ in I) / len(I), 3))
(HERE / 'out_team1_bias.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
