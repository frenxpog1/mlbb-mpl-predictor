"""Round 60: domestic rating uncertainty at season starts. Rolling ensemble series p (out_rolling_predictions.csv) is
mapped back to a map-level Elo gap (inverse of series_p), then integrated over noise N(0, sd) with
sd = sd0*exp(-n/tau), n = fewer of the two teams' series already played in this tournament. sd0/tau picked on all
earlier years for each test year 2023-26 (rolling); tournament-block bootstrap of LL change vs no noise."""
import collections, csv, itertools, json, math, random, sys
from pathlib import Path
import numpy as np
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
X, W = np.polynomial.hermite_e.hermegauss(16); W = W / W.sum()
def inv(p, bo):
    lo, hi = 1e-4, 1 - 1e-4
    for _ in range(40):
        m = (lo + hi) / 2
        if bt.series_p(m, bo) < p: lo = m
        else: hi = m
    return 400 * math.log10(m / (1 - m))
def noisy(d, bo, sd):
    if sd < 1: return bt.series_p(1 / (1 + 10 ** (-d / 400)), bo)
    return float(sum(w * bt.series_p(1 / (1 + 10 ** (-(d + sd * x) / 400)), bo) for x, w in zip(X, W)))
def main():
    ev = {e['sid']: e for e in bt.load()}; seen = collections.Counter(); nprev = {}
    for e in sorted(ev.values(), key=lambda e: (e['day'], e['order'])):
        nprev[e['sid']] = min(seen[e['teams'][0]], seen[e['teams'][1]])
        for t in e['teams']: seen[t] += 1
    rows = []
    for r in csv.DictReader(open(H / 'out_rolling_predictions.csv')):
        e = ev.get(r['sid'])
        if not e: continue
        bo = max(e['bo'], 1); p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
        rows.append(dict(year=r['year'], t=r['tournament'], y=int(r['y']), bo=bo, d=inv(p, bo), n=nprev[r['sid']], p0=p))
    GRID = [(s, t) for s in (0, 50, 100, 150, 200, 300) for t in (2, 4, 8, 16)]
    cache = {}
    def p_of(r, g):
        k = (id(r), g)
        if k not in cache: cache[k] = min(max(noisy(r['d'], r['bo'], g[0] * math.exp(-r['n'] / g[1])), 1e-6), 1 - 1e-6)
        return cache[k]
    nll = lambda r, p: -(r['y'] * math.log(p) + (1 - r['y']) * math.log(1 - p))
    test = []; chosen = {}
    for yr in ('2023', '2024', '2025', '2026'):
        tr = [r for r in rows if r['year'] < yr]
        g = min(GRID, key=lambda g: sum(nll(r, p_of(r, g)) for r in tr)); chosen[yr] = g
        for r in rows:
            if r['year'] == yr: test.append(dict(r, p1=p_of(r, g)))
    def stats(R):
        d = [nll(r, r['p1']) - nll(r, r['p0']) for r in R]; T = sorted({r['t'] for r in R})
        by = collections.defaultdict(list)
        for r, x in zip(R, d): by[r['t']].append(x)
        rng = random.Random(3); bs = []
        for _ in range(2000):
            s = [x for t in (rng.choice(T) for _ in T) for x in by[t]]; bs.append(sum(s) / len(s))
        bs.sort(); return dict(n=len(R), d_ll=sum(d) / len(d), ci=[bs[50], bs[1949]])
    out = dict(chosen={k: list(v) for k, v in chosen.items()}, all=stats(test),
               early=stats([r for r in test if r['n'] < 5]), late=stats([r for r in test if r['n'] >= 5]))
    for lg in sorted({r['t'].split('/')[1] for r in test}):
        out['lg_' + lg] = stats([r for r in test if r['t'].split('/')[1] == lg])
    (H / 'out_season_start_noise.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
