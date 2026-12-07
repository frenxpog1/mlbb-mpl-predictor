"""Round 61: is international overconfidence concentrated where cross-region evidence is thin?
n_region = fewer prior cross-region series of the two home regions; n_team = fewer prior international series of the
two team ids. Calibration by n_region tercile; sd = a + b/sqrt(1+n_region) fitted (grid) on pre-2022, tested 2022-26
vs constant sd 75 and none; tournament bootstrap."""
import collections, json, math, random, sys
from pathlib import Path
import numpy as np
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
X, W = np.polynomial.hermite_e.hermegauss(16); W = W / W.sum()
def sp(d, bo, sd):
    if sd < 1: return bt.series_p(1 / (1 + 10 ** (-d / 400)), bo)
    return float(sum(w * bt.series_p(1 / (1 + 10 ** (-(d + sd * math.sqrt(2) * x) / 400)), bo) for x, w in zip(X, W)))
def main():
    ev = bt.load(); eng = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16); rows = []
    nreg = collections.Counter(); nteam = collections.Counter()
    for e in ev:
        if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
            d = eng.team(e, 0) - eng.team(e, 1); ha, hb = e['homes']
            rows.append(dict(year=e['day'][:4], t=e['tournament'], cross=ha != hb, y=int(e['s1'] > e['s2']), d=d, bo=max(e['bo'], 1),
                             nr=min(nreg[ha], nreg[hb]), nt=min(nteam[e['teams'][0]], nteam[e['teams'][1]])))
            if ha != hb: nreg[ha] += 1; nreg[hb] += 1
            for t in e['teams']: nteam[t] += 1
        eng.update(e)
    nll = lambda y, p: -(y * math.log(p) + (1 - y) * math.log(1 - p))
    cl = lambda p: min(max(p, 1e-6), 1 - 1e-6)
    tune = [r for r in rows if r['year'] < '2022']; test = [r for r in rows if r['year'] >= '2022']
    # calibration by tercile of n_region (test years)
    q = sorted(r['nr'] for r in test); cuts = [q[len(q) // 3], q[2 * len(q) // 3]]; calib = {}
    for name, f in (('low', lambda r: r['nr'] < cuts[0]), ('mid', lambda r: cuts[0] <= r['nr'] < cuts[1]), ('high', lambda r: r['nr'] >= cuts[1])):
        R = [r for r in test if f(r)]; P = [sp(r['d'], r['bo'], 0) for r in R]
        calib[name] = dict(n=len(R), fav_p=sum(max(p, 1 - p) for p in P) / len(R), fav_win=sum((p > .5) == r['y'] for p, r in zip(P, R)) / len(R))
    GRID = [(a, b) for a in (0, 25, 50, 75, 100) for b in (0, 100, 200, 400, 800)]
    sdf = lambda r, g: g[0] + g[1] / math.sqrt(1 + r['nr'])
    g = min(GRID, key=lambda g: sum(nll(r['y'], cl(sp(r['d'], r['bo'], sdf(r, g)))) for r in tune))
    for r in test:
        r['p0'] = cl(sp(r['d'], r['bo'], 0)); r['p75'] = cl(sp(r['d'], r['bo'], 75)); r['pg'] = cl(sp(r['d'], r['bo'], sdf(r, g)))
    def cmp(R, a, b):
        T = sorted({r['t'] for r in R}); by = collections.defaultdict(list)
        for r in R: by[r['t']].append(nll(r['y'], r[a]) - nll(r['y'], r[b]))
        obs = sum(sum(v) for v in by.values()) / len(R); rng = random.Random(4); bs = []
        for _ in range(2000):
            s = [x for t in (rng.choice(T) for _ in T) for x in by[t]]; bs.append(sum(s) / len(s))
        bs.sort(); return dict(n=len(R), d=obs, ci=[bs[50], bs[1949]])
    out = dict(cuts=cuts, calib_by_region_evidence=calib, fitted=g,
               ll={k: sum(nll(r['y'], r[k]) for r in test) / len(test) for k in ('p0', 'p75', 'pg')},
               g_vs_none=cmp(test, 'pg', 'p0'), g_vs_75=cmp(test, 'pg', 'p75'), s75_vs_none=cmp(test, 'p75', 'p0'))
    (H / 'out_region_evidence.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
