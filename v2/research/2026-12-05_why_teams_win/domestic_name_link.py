"""Round 95: round-93 name-link bug in domestic data. A new team key in an MPL whose roster card is empty (mode 'empty')
or has < 3 carried players (mode 'lt3') inherits the base of the most recent team key in the same league (last 270
days) whose normalised name contains it or vice versa. Count per league, then rerun the official rolling setup with
the Elo engine swapped (Kalman halves unchanged). Usage: python domestic_name_link.py MODE OUTDIR"""
import collections, datetime as dt, re, sys, types
from pathlib import Path
import rolling_eval as R, backtest as bt
from intl_name_link import contains
MODE = sys.argv[1] if len(sys.argv) > 1 else 'empty'; out = Path(sys.argv[2] if len(sys.argv) > 2 else f'/tmp/r95{MODE}'); out.mkdir(parents=True, exist_ok=True)
STATS = collections.Counter(); EX = []
class DL(bt.Engine):
    def __init__(self, **kw): super().__init__(**kw); self.lastseen = {}
    def team(self, e, i):
        t = e['teams'][i]
        if t not in self.base and self.uses(e):
            ps = [p for p in e['players'][i] if p]; kc = sum(p in self.carry for p in ps)
            if (not ps) if MODE == 'empty' else (kc < 3):
                n = t.split('|', 1)[1]; d0 = dt.date.fromisoformat(e['day']); best = None
                for k, day in self.lastseen.items():
                    if k.split('|', 1)[0] == t.split('|', 1)[0] or (d0 - dt.date.fromisoformat(day)).days > 270: continue
                    if contains(k.split('|', 1)[1], n) and (best is None or day > best[1]): best = (k, day)
                if best:
                    self.base[t], self.home[t] = self.regress * self.base[best[0]], self.home[best[0]]
                    STATS[(e['league'], self.k, self.regress)] += 1
                    if self.k == 16 and self.regress == 0.5: EX.append((t, best[0], len(ps), kc))
        return super().team(e, i)
    def update(self, e):
        super().update(e)
        if self.uses(e):
            for t in e['teams']: self.lastseen[t] = e['day']
R.HERE = out; R.bt = types.SimpleNamespace(**{k: getattr(bt, k) for k in dir(bt) if not k.startswith('__')}); R.bt.Engine = DL
R.main()
lg = collections.Counter()
for (l, k, r), v in STATS.items():
    if k == 16 and r == 0.5: lg[l] += v
print('links per league (k16 r0.5 run):', dict(lg), file=sys.stderr)
for x in EX[:30]: print(x, file=sys.stderr)
