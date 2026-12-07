"""Round 153: MPL playoffs - are favourites overrated when the title is on the line? MPL PH/ID/MY 2023-26 playoffs
(sid code PL). Bracket formats are not in the data, so a full title simulation is not possible; instead:
(1) champion (winner of the last playoff series) rank among playoff teams by own-league Elo frozen at playoff start;
(2) per-series playoff predictions from the frozen ratings, scored with rating noise sd 0/75/150 integrated (as m8_sim),
vs the same with ratings updated through the playoffs; (3) a 'favourite path' proxy: the probability the top-rated
team wins every series it actually played (its realised path), vs its outcome."""
import collections, json, math
import numpy as np
from common import HERE, events
import backtest as bt
X, W = np.polynomial.hermite_e.hermegauss(16); W = W / W.sum()
def sp(d, bo, sd):
    if sd < 1: return bt.series_p(bt.expect(d, 0), bo)
    return float(sum(w * bt.series_p(bt.expect(d + sd * math.sqrt(2) * x, 0), bo) for x, w in zip(X, W)))
ev = events(); GI = {e['sid']: i for i, e in enumerate(ev)}
po = collections.defaultdict(list)
for e in ev:
    if e['kind'] == 'domestic' and e['league'] in ('MPL PH', 'MPL ID', 'MPL MY') and e['day'] >= '2023' and e['sid'].split('-')[1].endswith('PL') and e['maps'] and e['s1'] != e['s2']:
        po[e['tournament']].append(e)
nll = lambda y, p: -math.log(max(1e-9, p if y else 1 - p))
out = {'seasons': {}}; agg = collections.defaultdict(list); ranks = []; fav_path = []
for tour, P in sorted(po.items()):
    P.sort(key=lambda e: GI[e['sid']]); L = P[0]['league']; cut = GI[P[0]['sid']]
    eng = bt.Engine(scope='league', league=L, k=32, regress=0.7)
    for e in ev[:cut]: eng.update(e)
    frozen = {}
    for e in P:
        for i in (0, 1):
            if e['teams'][i] not in frozen: frozen[e['teams'][i]] = eng.team(e, i)
    last = P[-1]; champ = last['teams'][0 if last['s1'] > last['s2'] else 1]
    order = sorted(frozen, key=lambda t: -frozen[t]); rk = order.index(champ) + 1; ranks.append(rk)
    for sd in (0, 75, 150):
        for e in P: agg[f'frozen_sd{sd}'].append(nll(e['s1'] > e['s2'], sp(frozen[e['teams'][0]] - frozen[e['teams'][1]], e['bo'], sd)))
    live = bt.Engine(scope='league', league=L, k=32, regress=0.7)
    for e in ev[:cut]: live.update(e)
    for e in P:
        agg['updated_sd0'].append(nll(e['s1'] > e['s2'], bt.series_p(live.predict(e), e['bo']))); live.update(e)
    top = order[0]; path = [e for e in P if top in e['teams']]; pp = 1.
    for e in path:
        i = e['teams'].index(top); d = frozen[e['teams'][i]] - frozen[e['teams'][1 - i]]; pp *= bt.series_p(bt.expect(d, 0), e['bo'])
    fav_path.append((pp, top == champ))
    out['seasons'][tour] = dict(n_series=len(P), n_teams=len(frozen), champion=champ.split('|')[1], champion_rating_rank=rk,
                                top_rated=top.split('|')[1], top_rated_path_prob=round(pp, 3), top_won=top == champ)
out['n_playoffs'] = len(po); out['champion_rank_counts'] = dict(collections.Counter(ranks)); out['champion_mean_rank'] = round(float(np.mean(ranks)), 2)
out['series_logloss'] = {k: round(float(np.mean(v)), 4) for k, v in agg.items()}; out['n_series'] = len(agg['frozen_sd0'])
out['top_rated_title'] = dict(mean_path_prob=round(float(np.mean([p for p, _ in fav_path])), 3), won=sum(w for _, w in fav_path), of=len(fav_path))
(HERE / 'out_playoff_title_odds.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k != 'seasons'}, indent=1))
for t, r in out['seasons'].items(): print(t, r)
