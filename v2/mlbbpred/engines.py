"""Canonical rating engines (re-exported; identical objects to the research modules)."""
from . import paths  # noqa: F401
import collections
import backtest as _bt
from kalman_ml import Kalman  # noqa: F401
from season_start import EBKalman  # noqa: F401
from draft_features import SNAP, rd
Engine, expect, series_p = _bt.Engine, _bt.expect, _bt.series_p

# Map durations by series/game (minutes), used by the duration-weighted first-5 engine.
DUR = collections.defaultdict(dict)
for m in rd(SNAP / 'maps.csv'):
    if m['duration'] and ':' in m['duration'] and m['winner'] in ('1', '2'):
        try: DUR[m['series_id']][int(m['game_number'])] = float(m['duration'].split(':')[0]) + float(m['duration'].split(':')[1]) / 60
        except ValueError: pass


class StackElo(Engine):
    """Round 364 stacked first-5 engine (two-season start blend w + duration-weighted steps m in a team's first n maps),
    moved here from first5_stack.py (round 479) so tools import it instead of exec-ing source. Audit fix: when the map
    order is unknown the steps use the frozen pre-series probability and no duration weights (order-independent)."""
    def __init__(self, m=0., n=6, w=1., **kw):
        super().__init__(scope='league', **kw); self.m = m; self.n = n; self.w = w
        self.cnt = collections.Counter(); self.prev, self.ptm = {}, {}

    def team(self, e, i):
        t = e['teams'][i]
        if t not in self.base:
            h = e['homes'][i]; vals = []
            for p in e['players'][i]:
                if p in self.carry:
                    last = self.carry[p][0] + self.off[self.carry[p][1]] - self.off[h]
                    prv = self.prev.get(p, last)
                    vals.append(self.w * last + (1 - self.w) * prv)
            start = sum(vals) / len(vals) if len(vals) >= 3 else 0.
            self.base[t], self.home[t] = self.regress * start, h
        return self.base[t] + self.off[self.home[t]]

    def update(self, e):
        if not self.uses(e): return
        for i in (0, 1):
            for p in e['players'][i]:
                if p in self.ptm and self.ptm[p] != e['teams'][i] and p in self.carry:
                    self.prev[p] = self.carry[p][0] + self.off[self.carry[p][1]]
                self.ptm[p] = e['teams'][i]
        a, b = e['teams']; t = e['tournament']; known = e.get('maps_known', True)
        p0 = expect(self.team(e, 0), self.team(e, 1))
        for g, w in enumerate(e['maps'], 1):
            res = (w == 1) - (expect(self.team(e, 0), self.team(e, 1)) if known else p0)
            d = DUR.get(e['sid'], {}).get(g) if known else None
            f = min(2., max(.5, (16. / d) ** self.m)) if d else 1.
            fa = f if self.cnt[(t, a)] < self.n else 1.; fb = f if self.cnt[(t, b)] < self.n else 1.
            self.base[a] += self.k * fa * res; self.base[b] -= self.k * fb * res
            self.cnt[(t, a)] += 1; self.cnt[(t, b)] += 1
        for i in (0, 1):
            for p in e['players'][i]: self.carry[p] = (self.base[e['teams'][i]], self.home[e['teams'][i]])
