"""Round 103: official rolling setup (rolling_eval.py, per-year tuning) with the own-league Elo replaced by the
hierarchical-Bayes start (kappa 2, rho1 0, nmin 1; tuned on 2019-21 in hier_bayes.py). Output dir argv[1]."""
import sys, types
from pathlib import Path
import rolling_eval as R, backtest as bt
from hier_bayes import HB
out = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/r103'); out.mkdir(parents=True, exist_ok=True)
class Eng(HB):
    def __init__(self, **kw): super().__init__(kappa=2., rho1=0., nmin=1, **kw)
R.HERE = out; R.bt = types.SimpleNamespace(**{k: getattr(bt, k) for k in dir(bt) if not k.startswith('__')}); R.bt.Engine = Eng
R.main()
