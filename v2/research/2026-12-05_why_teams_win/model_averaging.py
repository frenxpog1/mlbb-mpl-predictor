"""Round 218: average the Elo (k, regress) grid instead of picking one config per league-year (R216: picks jump
between grid edges). Variants, each in logit space, per league:
 BMA(T): weights exp(-T * summed LL on the two tuning years) (T=0 is the equal-weight average); T chosen on test
         years 2019-22, applied 2023-26.
 Hedge(eta, decay): online weights exp(-eta * discounted cumulative LL), updated after every series; tuned 2019-22.
Compared with the current pick (rolling_eval.pick) Elo-only, and inside the ensemble (logit mean with the rolling
EB-Kalman p from out_rolling_predictions.csv) vs the shipped ensemble. Tournament bootstrap, 2023-26."""
import collections, csv, json, math
import numpy as np
from common import HERE, LEAGUES, events, ll
import backtest as bt
from rolling_eval import EGRID, YEARS, runs, pick
ev = events(); tour = {e['sid']: e['tournament'] for e in ev}
ROLL = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))}
L = lambda p: math.log(p / (1 - p)); S = lambda x: 1 / (1 + math.exp(-x))
clip = lambda p: min(max(p, 1e-4), 1 - 1e-4)
TS = [0, 0.03, 0.1, 0.3, 1, 3]; HE = [(eta, dec) for eta in (0.03, 0.1, 0.3, 1.0) for dec in (1.0, 0.99, 0.97)]
pred = collections.defaultdict(dict)   # variant -> sid -> p
for lg in LEAGUES:
    rs = runs(ev, lambda c, lg=lg: bt.Engine(scope='league', league=lg, **c), EGRID, lambda e, lg=lg: e['league'] == lg)
    sids = [s for s in rs[0] if rs[0][s]['league'] == lg]
    sids.sort(key=lambda s: (rs[0][s]['day'], s))
    for y in YEARS:
        tune = [str(int(y) - 2), str(int(y) - 1)]
        tot = np.array([sum(ll(r['p'], r['y']) for r in R.values() if r['league'] == lg and r['day'][:4] in tune) for R in rs])
        i = pick(rs, lg, y)
        if i is None: continue
        for s in sids:
            if rs[0][s]['day'][:4] != y: continue
            pred['pick'][s] = rs[i][s]['p']
            z = np.array([L(clip(R[s]['p'])) for R in rs])
            for T in TS:
                w = np.exp(-T * (tot - tot.min())); w /= w.sum(); pred[f'bma_{T}'][s] = S(float(w @ z))
    for eta, dec in HE:
        cum = np.zeros(len(rs))
        for s in sids:
            z = np.array([L(clip(R[s]['p'])) for R in rs]); w = np.exp(-eta * (cum - cum.min())); w /= w.sum()
            pred[f'hedge_{eta}_{dec}'][s] = S(float(w @ z))
            yv = rs[0][s]['y']; cum = dec * cum + np.array([ll(R[s]['p'], yv) for R in rs])
Y = {s: int(r['y']) for s, r in ROLL.items()}; YR = {s: r['year'] for s, r in ROLL.items()}
base = set(pred['pick']) & set(ROLL)
def mean_ll(v, years): S_ = [s for s in base if YR[s] in years]; return np.mean([ll(pred[v][s], Y[s]) for s in S_])
tuneY = [str(y) for y in range(2019, 2023)]; testY = [str(y) for y in range(2023, 2027)]
bmaT = min(TS, key=lambda T: mean_ll(f'bma_{T}', tuneY)); hed = min(HE, key=lambda h: mean_ll(f'hedge_{h[0]}_{h[1]}', tuneY))
chosen = {'bma_tuned': f'bma_{bmaT}', 'equal_avg': 'bma_0', 'hedge_tuned': f'hedge_{hed[0]}_{hed[1]}'}
def boot(diff_by_t, seed=218):
    ts = list(diff_by_t); allv = [x for v in diff_by_t.values() for x in v]; rng = np.random.default_rng(seed); bs = []
    for _ in range(2000):
        pk = rng.integers(0, len(ts), len(ts)); xs = [x for i in pk for x in diff_by_t[ts[i]]]; bs.append(np.mean(xs))
    return round(float(np.mean(allv)), 5), [round(float(np.quantile(bs, .025)), 5), round(float(np.quantile(bs, .975)), 5)]
res = dict(bma_T_chosen=bmaT, hedge_chosen=hed, tune_ll={k: round(float(mean_ll(v, tuneY)), 5) for k, v in chosen.items()} | {'pick': round(float(mean_ll('pick', tuneY)), 5)})
St = [s for s in base if YR[s] in testY]
for name, v in chosen.items():
    d = collections.defaultdict(list); de = collections.defaultdict(list)
    for s in St:
        d[tour[s]].append(ll(pred[v][s], Y[s]) - ll(pred['pick'][s], Y[s]))
        eb = clip(float(ROLL[s]['eb_kalman'])); ens_new = S((L(clip(pred[v][s])) + L(eb)) / 2)
        de[tour[s]].append(ll(ens_new, Y[s]) - ll(clip(float(ROLL[s]['ensemble'])), Y[s]))
    acc = np.mean([(pred[v][s] > .5) == Y[s] for s in St]) - np.mean([(pred['pick'][s] > .5) == Y[s] for s in St])
    a, ci = boot(d); b, ci2 = boot(de)
    res[name] = dict(n=len(St), elo_dLL_vs_pick=a, ci95=ci, d_acc_pts=round(100 * acc, 2), ensemble_dLL_vs_shipped=b, ens_ci95=ci2)
# sanity: shipped ensemble reproduced from pick + eb?
rep = np.mean([abs(S((L(clip(pred['pick'][s])) + L(clip(float(ROLL[s]['eb_kalman'])))) / 2) - float(ROLL[s]['ensemble'])) for s in St])
res['sanity_mean_abs_diff_rebuilt_vs_shipped_ensemble'] = round(float(rep), 6)
(HERE / 'out_model_averaging.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
