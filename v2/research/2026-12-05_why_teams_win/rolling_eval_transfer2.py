"""Round 89: transfer fill in both halves of the ensemble. Elo: TP engine (round 87). EB-Kalman: season_start's roster
for each team-season is augmented, when fewer than 3 card players have an earlier team, with players whose latest
dated transfer before the season start moved them to that team name. Rerun rolling_eval into --out."""
import bisect, collections, sys, types
from pathlib import Path
import rolling_eval as R, backtest as bt, season_start as SS
from transfer_prior import TP, load_moves, pkey, norm
out = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/r89'); out.mkdir(parents=True, exist_ok=True)
mode = sys.argv[2] if len(sys.argv) > 2 else 'both'
MV = load_moves(); orig = SS.strengths; STATS = collections.Counter()
def strengths(ev):
    S, start, league, roster = orig(ev)
    tt = lambda x: x.split('|')[0]; order = sorted(S, key=lambda x: start[tt(x)]); seen = set(); allp = set()
    for x in order:
        ps = [p for p in roster[x] if p]
        if sum(p in seen for p in ps) < 3:
            name = norm(x.split('|', 1)[1]); day = start[tt(x)]; add = []
            for p in allp:
                if p in ps: continue
                m = MV.get(pkey(p))
                if not m: continue
                k = bisect.bisect_left(m, (day,)) - 1
                if k >= 0 and m[k][1] == name and name: add.append(p)
            if add: roster[x] = list(roster[x]) + add; STATS['teams'] += 1; STATS['players'] += len(add)
        for p in ps: seen.add(p); allp.add(p)
    return S, start, league, roster
if mode in ('both', 'eb'): SS.strengths = strengths
R.HERE = out
if mode in ('both', 'elo'):
    class Eng(TP):
        def __init__(self, **kw): super().__init__(MV, **kw)
    R.bt = types.SimpleNamespace(**{k: getattr(bt, k) for k in dir(bt) if not k.startswith('__')}); R.bt.Engine = Eng
R.main(); print('EB fill', dict(STATS), file=sys.stderr)
