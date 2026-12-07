"""Round 359: team-specific EB-Kalman start variance (2026-12-07).
EB-Kalman's start variance already splits on known share (>= .6 vs below). Here it is further scaled per team by
(1 + bt * turnover) * parity ** cp, where turnover = 1 - share of the roster whose previous team is the modal previous
team (0 = whole roster kept; new/unknown teams = 1), and parity = sd of the league's previous MPL season's hindsight
strengths / mean of that sd over all earlier seasons of the league (past only; 1 when unknown).
bt in 0, .5, 1, 2; cp in -1, 0, 1, crossed with the usual EBGRID (scale, q). rolling_eval picks per league and year on
the two previous years, so bt = cp = 0 is the baseline inside the same grid. Output dir r359/ (compare_rolling.py).
"""
import collections, math, statistics, sys
from pathlib import Path
import rolling_eval as R
from season_start import EBKalman, rows_with_end
from portability import strengths

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else R.HERE / 'r359'
OUT.mkdir(exist_ok=True)
MODE = sys.argv[2] if len(sys.argv) > 2 else 'full'


def rows_plus(ev):
    rows = rows_with_end(ev)
    S, start, league, roster = strengths(ev)
    end = collections.defaultdict(str)
    for e in ev:
        if e['kind'] == 'domestic': end[e['tournament']] = max(end[e['tournament']], e['day'])
    tt = lambda x: x.split('|')[0]
    order = sorted(S, key=lambda x: start[tt(x)]); hist = collections.defaultdict(list)
    for x in order:
        t = tt(x); ps = [p for p in roster[x] if p]; prev = {}
        for p in ps:
            ok = [y for y in hist[p] if end[tt(y)] < start[t]]
            if ok: prev[p] = ok[-1]
        grp = collections.Counter(prev.values()); n = max(len(ps), 5)
        rows[x]['turn'] = 1 - (max(grp.values()) / n if grp else 0.)
        for p in ps: hist[p].append(x)
    # parity: previous season's sd of strengths in the league vs mean of earlier seasons' sd
    by_t = collections.defaultdict(list)
    for x in S: by_t[tt(x)].append(S[x])
    tl = collections.defaultdict(list)
    for t in sorted(by_t, key=lambda t: start[t]): tl[league[t]].append(t)
    par = {}
    for lg, ts in tl.items():
        sds = [statistics.pstdev(by_t[t]) if len(by_t[t]) > 2 else None for t in ts]
        for i, t in enumerate(ts):
            past = [s for s in sds[:i] if s]
            par[t] = (sds[i - 1] / statistics.mean(past)) if i >= 1 and sds[i - 1] and len(past) >= 2 else 1.
    for x, r in rows.items(): r['par'] = par.get(tt(x), 1.)
    return rows


class EBVar(EBKalman):
    def __init__(self, prior, b, v_hi, v_lo, scale=1., q=0., bt=0., cp=0., **kw):
        super().__init__(prior, b, v_hi, v_lo, scale=scale, q=q, **kw); self.bt, self.cp = bt, cp

    def _init(self, e, i):
        t = e['teams'][i]; new = t not in self.m
        super()._init(e, i)
        if new:
            r = self.prior.get(t)
            turn, par = (1., 1.) if r is None else (r['turn'], r['par'])
            self.v[t] *= (1 + self.bt * turn) * par ** self.cp


R.HERE = OUT
R.rows_with_end = rows_plus
R.EBKalman = EBVar
if MODE == 'full':
    R.EBGRID = [dict(scale=s, q=q, bt=b, cp=c) for s in (0.5, 1, 1.5, 2) for q in (0, 0.001, 0.003)
                for b in (0, .5, 1, 2) for c in (-1, 0, 1)]
R.main()
