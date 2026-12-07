"""Round 372: learning curve (2026-12-07). Would more history help? Variants of rolling_eval (outputs in OUTDIR):
  prior N   - EB prior fitted only on team-seasons starting in the last N years before the test year
  tune N    - per-league settings chosen on the last N years (official = 2)
  sub F S   - drop a random share F of earlier team-seasons from the prior fit (seed S)
usage: learning_curve.py OUTDIR MODE ARG [SEED]. Compare with compare_rolling.py (score 2022-26 only)."""
import random, sys
from pathlib import Path
import numpy as np
import rolling_eval as R

out, mode, arg = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
out.mkdir(parents=True, exist_ok=True); R.HERE = out
_fit, _pick = R.fit_prior_before, R.pick


def fit_window(rows, year, n):
    tr = [r for r in rows.values() if str(int(year) - n) <= r['start'][:4] < year]
    X = np.array([[r['core'], r['mover'], r['imp'], 1.] for r in tr]); Y = np.array([r['y'] for r in tr])
    b, *_ = np.linalg.lstsq(X, Y, rcond=None); res = Y - X @ b; hi = np.array([r['known'] >= .6 for r in tr])
    vh = float(np.var(res[hi])) if hi.any() else float(np.var(res)); vl = float(np.var(res[~hi])) if (~hi).any() else vh
    return b, vh, vl


if mode == 'prior':
    R.fit_prior_before = lambda rows, year: fit_window(rows, year, int(arg))
elif mode == 'tune':
    n = int(arg)
    def pick(rowsets, lg, year):
        tune = [str(int(year) - i) for i in range(1, n + 1)]; best = None
        for i, rs in enumerate(rowsets):
            t = [r for r in rs.values() if r['league'] == lg and r['day'][:4] in tune]
            if not t: continue
            s = sum(R.ll(r['p'], r['y']) for r in t) / len(t)
            if best is None or s < best[0]: best = (s, i)
        return None if best is None else best[1]
    R.pick = pick
elif mode == 'sub':
    frac, seed = float(arg), int(sys.argv[4])
    def fit_sub(rows, year):
        keep = {k: v for k, v in rows.items() if random.Random(f'{seed}|{k}').random() >= frac}
        return _fit(keep, year)
    R.fit_prior_before = fit_sub
R.main()
