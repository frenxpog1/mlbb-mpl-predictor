"""In-series (live) model backtest: after each map, predict the next map and the series winner.
A: pre-series ratings only (score-conditioned).  B: ratings updated after each map in the series.
C: B + momentum term (team that won the last map gets +delta on the next map's log-odds; delta fitted on earlier seasons only)."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
from scipy.optimize import minimize_scalar
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parents[1]))
from kalman_candidate import walk_forward, series_p, sig, logit, CONFIG
ser = pd.read_csv(HERE / 'data/series.csv'); maps = pd.read_csv(HERE / 'data/maps.csv')
G = {k: g.sort_values('game') for k, g in maps.groupby('canonical_key')}
rows = []
def on_series(st, r):
    a, b, n = r['a'], r['b'], r['best_of']; p0 = r['map_p']; s = st.copy(); wa = wb = 0; last = 0
    for m in G[r['key']].itertuples():
        if wa or wb:  # a live state exists (at least one map played, series undecided)
            pB = s.map_p(a, b)
            rows.append(dict(key=r['key'], season=r['season'], game=m.game, y_series=r['y'], y_next=int(m.winner == a), best_of=n, wa=wa, wb=wb,
                             p0=p0, pB=pB, last=last))
        y = int(m.winner == a); s.update([(a, b, y)]); wa += y; wb += 1 - y; last = 1 if y else -1
walk_forward(ser, maps, on_series=on_series)
D = pd.DataFrame(rows)
def ll(y, p): p = np.clip(p, 1e-9, 1 - 1e-9); return -(y * np.log(p) + (1 - y) * np.log(1 - p))
def fit_delta(d):
    x = np.array([logit(p) for p in d.pB]); m = d['last'].values; y = d.y_next.values
    return minimize_scalar(lambda dl: ll(y, sig(x + dl * m)).sum(), bounds=(-2, 2), method='bounded').x
def series_from(pn, pm, r):  # next map prob pn, later maps pm
    return pn * series_p(pm, r.best_of, r.wa + 1, r.wb) + (1 - pn) * series_p(pm, r.best_of, r.wa, r.wb + 1)
out = []; deltas = {}
for s in range(9, 19):
    te = D[D.season == s].copy(); dl = fit_delta(D[(D.season >= 8) & (D.season < s)]); deltas[s] = round(float(dl), 4)
    te['A_series'] = [series_p(r.p0, r.best_of, r.wa, r.wb) for r in te.itertuples()]
    te['B_series'] = [series_p(r.pB, r.best_of, r.wa, r.wb) for r in te.itertuples()]
    te['pC'] = [float(sig(logit(r.pB) + dl * r.last)) for r in te.itertuples()]
    te['C_series'] = [series_from(r.pC, r.pB, r) for r in te.itertuples()]
    te['pA_next'] = te.p0; out.append(te)
O = pd.concat(out)
res = []
for w, mk in [('S12-17', O.season.between(12, 17)), ('S15-18 (config chosen before S15)', O.season.between(15, 18)), ('S18', O.season == 18)]:
    o = O[mk]
    for name, ps, pn in [('A pre-series ratings only', 'A_series', 'pA_next'), ('B ratings updated each map', 'B_series', 'pB'), ('C updated + momentum', 'C_series', 'pC')]:
        res.append(dict(window=w, model=name, live_states=len(o), series_accuracy=round(((o[ps] > .5) == o.y_series).mean(), 4),
                        series_logloss=round(ll(o.y_series, o[ps]).mean(), 4), next_map_accuracy=round(((o[pn] > .5) == o.y_next).mean(), 4),
                        next_map_logloss=round(ll(o.y_next, o[pn]).mean(), 4)))
R = pd.DataFrame(res); print(R.to_string()); R.to_csv(HERE / 'out_live_backtest.csv', index=False)
# paired test C vs B on next-map log loss, S12-17
o = O[O.season.between(12, 17)]; d = ll(o.y_next, o.pC).values - ll(o.y_next, o.pB).values
rng = np.random.default_rng(1); bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(5000)])
summary = dict(rolling_deltas=deltas, C_vs_B_next_map_dlogloss_S12_17=round(float(d.mean()), 5), ci95=[round(float(x), 5) for x in np.quantile(bs, [.025, .975])],
               p_one_sided=float((bs >= 0).mean()), states=len(d))
final = dict(momentum_logit=float(fit_delta(D[D.season >= 8])), fitted_on='S8-S18 live states', states=int((D.season >= 8).sum()))
print(json.dumps(summary, indent=1), json.dumps(final))
json.dump(summary, open(HERE / 'out_live_summary.json', 'w'), indent=1); json.dump(final, open(HERE / 'out_live_momentum_final.json', 'w'), indent=1)
