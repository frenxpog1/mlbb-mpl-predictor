"""Round 62: are MLBB regions converging? (1) year-by-year international calibration (cross-region);
(2) league offsets decayed by factor d at the start of each new international event, or clipped at +-c; d / c tuned on
pre-2022 internationals, tested 2022-26 vs current (d=1) and vs constant rating noise sd75 (round 59)."""
import collections, json, math, random, sys
from pathlib import Path
import numpy as np
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
X, W = np.polynomial.hermite_e.hermegauss(16); W = W / W.sum()
def sp(d, bo, sd=0):
    if sd < 1: return bt.series_p(1 / (1 + 10 ** (-d / 400)), bo)
    return float(sum(w * bt.series_p(1 / (1 + 10 ** (-(d + sd * math.sqrt(2) * x) / 400)), bo) for x, w in zip(X, W)))
class Dec(bt.Engine):
    def __init__(self, d=1., cap=None, **kw):
        super().__init__(**kw); self.d, self.cap, self.seen = d, cap, set()
    def update(self, e):
        super().update(e)
        if self.cap is not None:
            for k in self.off: self.off[k] = max(-self.cap, min(self.cap, self.off[k]))
    def start(self, e):
        if e['kind'] == 'international' and e['tournament'] not in self.seen:
            self.seen.add(e['tournament'])
            for k in self.off: self.off[k] *= self.d
def run(d=1., cap=None):
    ev = bt.load(); eng = Dec(d=d, cap=cap, scope='pooled', k=32, regress=0.9, k_off=16); rows = []
    for e in ev:
        eng.start(e)
        if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
            rows.append(dict(year=e['day'][:4], t=e['tournament'], cross=e['homes'][0] != e['homes'][1], y=int(e['s1'] > e['s2']),
                             d=eng.team(e, 0) - eng.team(e, 1), bo=max(e['bo'], 1)))
        eng.update(e)
    return rows, dict(eng.off)
nll = lambda y, p: -(y * math.log(p) + (1 - y) * math.log(1 - p))
cl = lambda p: min(max(p, 1e-6), 1 - 1e-6)
def ll(R, sd=0): return sum(nll(r['y'], cl(sp(r['d'], r['bo'], sd))) for r in R) / len(R)
def main():
    base, off_now = run(); out = dict(offsets_now={k: round(v, 1) for k, v in off_now.items()})
    cal = {}
    for yr in sorted({r['year'] for r in base}):
        R = [r for r in base if r['year'] == yr and r['cross']]
        if len(R) < 10: continue
        P = [sp(r['d'], r['bo']) for r in R]
        cal[yr] = dict(n=len(R), fav_p=round(sum(max(p, 1 - p) for p in P) / len(R), 3), fav_win=round(sum((p > .5) == r['y'] for p, r in zip(P, R)) / len(R), 3))
    out['calibration_cross_by_year'] = cal
    variants = {('d', d): run(d=d)[0] for d in (1., .9, .8, .7, .6, .5, .3)}
    variants.update({('cap', c): run(cap=c)[0] for c in (25, 50, 100, 150)})
    tune = {k: ll([r for r in R if r['year'] < '2022']) for k, R in variants.items()}
    test = {k: ll([r for r in R if r['year'] >= '2022']) for k, R in variants.items()}
    out['tune_ll'] = {str(k): round(v, 4) for k, v in tune.items()}; out['test_ll'] = {str(k): round(v, 4) for k, v in test.items()}
    bd = min([k for k in variants if k[0] == 'd'], key=tune.get); bc = min([k for k in variants if k[0] == 'cap'], key=tune.get)
    out['chosen'] = [str(bd), str(bc)]
    T0 = [r for r in base if r['year'] >= '2022']
    def cmp(Ra, sda, Rb, sdb):
        by = collections.defaultdict(list)
        for a, b in zip(Ra, Rb):
            assert a['t'] == b['t']; by[a['t']].append(nll(a['y'], cl(sp(a['d'], a['bo'], sda))) - nll(b['y'], cl(sp(b['d'], b['bo'], sdb))))
        T = sorted(by); obs = sum(sum(v) for v in by.values()) / len(Ra); rng = random.Random(6); bs = []
        for _ in range(2000):
            s = [x for t in (rng.choice(T) for _ in T) for x in by[t]]; bs.append(sum(s) / len(s))
        bs.sort(); return dict(d=round(obs, 4), ci=[round(bs[50], 4), round(bs[1949], 4)])
    for k in (bd, bc):
        Rk = [r for r in variants[k] if r['year'] >= '2022']
        out[f'{k}_vs_current'] = cmp(Rk, 0, T0, 0); out[f'{k}_vs_sd75'] = cmp(Rk, 0, T0, 75); out[f'{k}+sd75_vs_current'] = cmp(Rk, 75, T0, 0)
        out[f'{k}_acc'] = round(sum((sp(r['d'], r['bo']) > .5) == r['y'] for r in Rk) / len(Rk), 4)
    out['current_acc'] = round(sum((sp(r['d'], r['bo']) > .5) == r['y'] for r in T0) / len(T0), 4)
    (H / 'out_region_convergence.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
