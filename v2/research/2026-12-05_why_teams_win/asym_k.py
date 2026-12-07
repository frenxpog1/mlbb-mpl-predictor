"""Round 148: asymmetric K - do upsets carry more information than expected wins? Own-league Elo engine variant: per
map, K x (1+a) when the result is an upset of a clear favourite (expected >0.6 or <0.4 and the other side won),
K x (1-a) when the clear favourite won, K unchanged for close maps. Run through the official rolling_eval.py (per-year
k/regress tuning, EB-Kalman and Kalman unchanged) for a in -0.2, -0.1, 0.1, 0.2, 0.3; a chosen on 2021-22 Elo log
loss, tested 2023-26 with compare_rolling.py (tournament bootstrap).
Usage: python3 asym_k.py A OUTDIR"""
import sys, types
from pathlib import Path
import rolling_eval as R, backtest as bt
A = float(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
class Asym(bt.Engine):
    def update(self, e):
        if not self.uses(e): return
        a, b = e['teams']
        for w in e['maps']:
            p = bt.expect(self.team(e, 0), self.team(e, 1)); res = (w == 1) - p
            f = 1.
            if p > .6 or p < .4: f = (1 - A) if ((p > .5) == (w == 1)) else (1 + A)
            self.base[a] += self.k * f * res; self.base[b] -= self.k * f * res
            ha, hb = self.home[a], self.home[b]
            if e['kind'] == 'international' and self.k_off and ha != hb:
                self.off[ha] += self.k_off * res; self.off[hb] -= self.k_off * res
        for i in (0, 1):
            for p in e['players'][i]: self.carry[p] = (self.base[e['teams'][i]], self.home[e['teams'][i]])
R.HERE = out; R.bt = types.SimpleNamespace(**{k: getattr(bt, k) for k in dir(bt) if not k.startswith('__')}); R.bt.Engine = Asym
R.main()
