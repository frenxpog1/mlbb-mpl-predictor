"""Round 309: rating velocity. Local-linear-trend version of EB-Kalman: each team has state (strength m, slope s per
day) with 2x2 covariance; between appearances m += s*gap and P = F P F' + diag(q*gap, 0); slope prior mean 0, variance
S0 (reset per team-tournament, like the level). Map update observes m only (same EKF step as Kalman). S0 = 0 reduces
exactly to EB-Kalman. Run through the official rolling_eval.py with EBGRID x S0 (tuned per league-year on the two prior
years like every other setting); compare with compare_rolling.py.
Usage: python3 trend_kalman.py OUTDIR S0[,S0,...]"""
import sys, types, math, datetime as dt
from pathlib import Path
import rolling_eval as R
from season_start import EBKalman
from kalman_ml import sig
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); S0S = [float(x) for x in sys.argv[2].split(',')]
class Trend(EBKalman):
    def __init__(self, *a, s0=0., **kw):
        super().__init__(*a, **kw); self.s0 = s0; self.s = {}; self.c = {}; self.w = {}
    def _init(self, e, i):
        t = e['teams'][i]
        if t in self.m:
            gap = max((dt.date.fromisoformat(e['day']) - self.last[t]).days, 0)
            if gap and self.s0:
                # F = [[1,gap],[0,1]]
                self.m[t] += self.s[t] * gap
                v, c, w = self.v[t], self.c[t], self.w[t]
                self.v[t] = v + 2 * gap * c + gap * gap * w; self.c[t] = c + gap * w
            self.v[t] += self.q * gap; self.last[t] = dt.date.fromisoformat(e['day'])
            return
        super()._init(e, i); self.s[t] = 0.; self.c[t] = 0.; self.w[t] = self.s0
    def update(self, e):
        if not self.uses(e): return
        for i in (0, 1): self._init(e, i)
        a, b = e['teams']
        for w_ in e['maps']:
            p = sig(self.m[a] - self.m[b]); h = p * (1 - p)
            S = h * h * (self.v[a] + self.v[b]) + h; r = (w_ == 1) - p
            for t, sg in ((a, 1), (b, -1)):
                v, c, w = self.v[t], self.c[t], self.w[t]
                km, ks = v * h / S, c * h / S
                self.m[t] += sg * km * r; self.s[t] += sg * ks * r
                f = h * h / S
                self.v[t] = v - v * v * f; self.c[t] = c - v * c * f; self.w[t] = w - c * c * f
        if e['kind'] == 'domestic':
            for i in (0, 1):
                for p in e['players'][i]: self.carry[p] = self.m[e['teams'][i]]
R.HERE = out; R.EBKalman = Trend
R.EBGRID = [dict(g, s0=s) for g in R.EBGRID for s in S0S]
R.main()
