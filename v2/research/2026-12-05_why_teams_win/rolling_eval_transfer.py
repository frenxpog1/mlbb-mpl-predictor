"""Round 88: rerun rolling_eval.py (official rolling-origin setup, per-year tuning) with the own-league Elo engine
replaced by the transfer-filled TP engine (round 87). EB-Kalman and Kalman unchanged. Output to --out (default /tmp/r88),
compare with out_rolling_predictions.csv."""
import sys
from pathlib import Path
import rolling_eval as R, backtest as bt
from transfer_prior import TP, load_moves
out = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/r88'); out.mkdir(parents=True, exist_ok=True)
MV = load_moves(); Orig = bt.Engine
class Eng(TP):
    def __init__(self, **kw): super().__init__(MV, **kw)
R.HERE = out; import types; R.bt = types.SimpleNamespace(**{k: getattr(bt, k) for k in dir(bt) if not k.startswith('__')}); R.bt.Engine = Eng
R.main()
