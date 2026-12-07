"""Round 59: does rating uncertainty make single international series odds too sharp?
Rolling pooled international Elo (k32, r0.9, k_off16). Series p = E over rating-diff noise N(0, sd*sqrt2) of
series_p(map p, bo) (Gauss-Hermite, 20 nodes). sd chosen on internationals before 2022; tested on 2022-26 (all
internationals and cross-region only), tournament-block bootstrap of LL difference vs sd=0."""
import json, math, random, sys
from pathlib import Path
import numpy as np
V = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
X, W = np.polynomial.hermite_e.hermegauss(20); W = W / W.sum()
SDS = (0, 25, 50, 75, 100, 125, 150, 200)
def sp(diff, bo, sd):
    return float(sum(w * bt.series_p(1 / (1 + 10 ** (-(diff + sd * math.sqrt(2) * x) / 400)), bo) for x, w in zip(X, W))) if sd else bt.series_p(1 / (1 + 10 ** (-diff / 400)), bo)
def main():
    ev = bt.load(); eng = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16); rows = []
    for e in ev:
        if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
            d = eng.team(e, 0) - eng.team(e, 1); bo = max(e['bo'], 1)
            rows.append(dict(year=e['day'][:4], t=e['tournament'], cross=e['homes'][0] != e['homes'][1], y=int(e['s1'] > e['s2']),
                             p={sd: min(max(sp(d, bo, sd), 1e-6), 1 - 1e-6) for sd in SDS}))
        eng.update(e)
    ll = lambda R, sd: sum(-(r['y'] * math.log(r['p'][sd]) + (1 - r['y']) * math.log(1 - r['p'][sd])) for r in R) / len(R)
    tune = [r for r in rows if r['year'] < '2022']; test = [r for r in rows if r['year'] >= '2022']
    best = min(SDS, key=lambda sd: ll(tune, sd)); out = dict(n_tune=len(tune), n_test=len(test), sd_chosen=best,
        tune_ll={sd: ll(tune, sd) for sd in SDS}, test_ll={sd: ll(test, sd) for sd in SDS})
    for name, R in (('all', test), ('cross', [r for r in test if r['cross']])):
        T = sorted({r['t'] for r in R}); by = {t: [r for r in R if r['t'] == t] for t in T}
        dl = lambda rr: sum(-(r['y'] * math.log(r['p'][best]) + (1 - r['y']) * math.log(1 - r['p'][best])) + (r['y'] * math.log(r['p'][0]) + (1 - r['y']) * math.log(1 - r['p'][0])) for r in rr)
        obs = dl(R) / len(R); rng = random.Random(5); bs = []
        for _ in range(2000):
            s = [r for t in (rng.choice(T) for _ in T) for r in by[t]]; bs.append(dl(s) / len(s))
        bs.sort(); acc = sum((r['p'][best] > .5) == r['y'] for r in R) / len(R)
        # calibration: mean p of favourite vs win rate of favourite
        fav = [(max(r['p'][0], 1 - r['p'][0]), (r['p'][0] > .5) == r['y']) for r in R]
        out[name] = dict(n=len(R), d_ll=obs, ci=[bs[50], bs[1949]], acc=acc, fav_mean_p=sum(f for f, _ in fav) / len(fav), fav_win=sum(w for _, w in fav) / len(fav))
    (Path(__file__).parent / 'out_series_uncertainty.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
