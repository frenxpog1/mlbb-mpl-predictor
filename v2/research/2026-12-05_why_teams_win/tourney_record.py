"""Round 83: in-tournament record at internationals. Group stems are too fragmented for Swiss standings (round 66), so
use the whole tournament: before each series, each team's tournament series W-L and its cumulative residual (wins minus
Elo-expected wins). Test as offset-logistic terms on the pooled intl Elo series logit: rec_diff = (W-L)_a - (W-L)_b,
res_diff = residual_a - residual_b, and elimination state (both teams with 0 wins after 2+ series) as a calibration slice.
Fit 2019-21, test 2022-26 and rolling by year; tournament bootstrap."""
import collections, json, math, random, sys
from pathlib import Path
import numpy as np
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
def fit(X, y, off, l2=1.0):
    w = np.zeros(X.shape[1])
    for _ in range(50):
        z = off + X @ w; p = 1 / (1 + np.exp(-z)); g = X.T @ (p - y) + l2 * w
        Hm = (X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(w)); w -= np.linalg.solve(Hm, g)
    return w
def ll(p, y): p = np.clip(p, 1e-6, 1 - 1e-6); return -(y * np.log(p) + (1 - y) * np.log(1 - p))
def main():
    ev = bt.load(); eng = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16)
    rec = collections.defaultdict(lambda: [0, 0, 0.0]); rows = []
    for e in ev:
        if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
            p = min(max(bt.series_p(eng.predict(e), max(e['bo'], 1)), 1e-4), 1 - 1e-4)
            a, b = (rec[(e['tournament'], t)] for t in e['teams'])
            y = int(e['s1'] > e['s2'])
            rows.append(dict(year=int(e['day'][:4]), t=e['tournament'], p=p, y=y, rec=(a[0] - a[1]) - (b[0] - b[1]),
                             res=a[2] - b[2], n=min(a[0] + a[1], b[0] + b[1]),
                             elim=(a[0] == 0 and a[1] >= 2) or (b[0] == 0 and b[1] >= 2)))
            for i, t in enumerate(e['teams']):
                r = rec[(e['tournament'], t)]; won = (y == 1) == (i == 0); pe = p if i == 0 else 1 - p
                r[0 if won else 1] += 1; r[2] += won - pe
        eng.update(e)
    out = {}
    for feat in ('rec', 'res', 'both'):
        cols = ['rec', 'res'] if feat == 'both' else [feat]
        res = {}
        for test_from in (2022,):
            tr = [r for r in rows if r['year'] < test_from]; te = [r for r in rows if r['year'] >= test_from]
            X = lambda R: np.array([[r[c] for c in cols] for r in R], float)
            off = lambda R: np.array([math.log(r['p'] / (1 - r['p'])) for r in R]); Y = lambda R: np.array([r['y'] for r in R], float)
            w = fit(X(tr), Y(tr), off(tr))
            pb = 1 / (1 + np.exp(-off(te))); pn = 1 / (1 + np.exp(-(off(te) + X(te) @ w)))
            d = ll(pn, Y(te)) - ll(pb, Y(te)); ts = sorted({r['t'] for r in te}); idx = collections.defaultdict(list)
            for i, r in enumerate(te): idx[r['t']].append(i)
            rnd = random.Random(1); bs = []
            for _ in range(2000):
                ii = [j for t in (rnd.choice(ts) for _ in ts) for j in idx[t]]; bs.append(d[ii].mean())
            bs.sort()
            # in-sample full-data fit for coefficient sign stability
            wall = fit(X(rows), Y(rows), off(rows))
            res = dict(coef_pre2022=[round(x, 4) for x in w], coef_all=[round(x, 4) for x in wall], n_test=len(te),
                       dLL=round(d.mean(), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                       acc_base=round(((pb > .5) == Y(te)).mean(), 4), acc_new=round(((pn > .5) == Y(te)).mean(), 4))
        out[feat] = res
    def cal(R):
        if not R: return None
        fp = [max(r['p'], 1 - r['p']) for r in R]; fw = [int((r['p'] >= .5) == (r['y'] == 1)) for r in R]
        return dict(n=len(R), fav_p=round(sum(fp) / len(R), 3), fav_win=round(sum(fw) / len(R), 3))
    R22 = [r for r in rows if r['year'] >= 2022]
    out['slices_2022_26'] = dict(elim=cal([r for r in R22 if r['elim']]),
        fav_better_record=cal([r for r in R22 if r['rec'] != 0 and (r['rec'] > 0) == (r['p'] >= .5)]),
        fav_worse_record=cal([r for r in R22 if r['rec'] != 0 and (r['rec'] > 0) != (r['p'] >= .5)]),
        fav_overperformed=cal([r for r in R22 if r['n'] >= 1 and (r['res'] > 0) == (r['p'] >= .5)]),
        fav_underperformed=cal([r for r in R22 if r['n'] >= 1 and (r['res'] > 0) != (r['p'] >= .5)]))
    out['slices_pre2022'] = dict(fav_better_record=cal([r for r in rows if r['year'] < 2022 and r['rec'] != 0 and (r['rec'] > 0) == (r['p'] >= .5)]),
        fav_worse_record=cal([r for r in rows if r['year'] < 2022 and r['rec'] != 0 and (r['rec'] > 0) != (r['p'] >= .5)]))
    (H / 'out_tourney_record.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
