"""Round 67: end-of-season form vs whole-season strength at carry-over. Own-league Elo per MPL (settings from
all_leagues/results.json). Variant: k multiplied by m for series in the last L days of each domestic tournament
(schedule end known in advance), so the carried player values lean on late form. Scored on each team's first 5 series
of every season; m/L chosen per test year (2023-26) on earlier years; tournament bootstrap."""
import collections, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
SET = {'MPL PH': dict(k=16, regress=0.5), 'MPL ID': dict(k=16, regress=0.9), 'MPL MY': dict(k=24, regress=0.5), 'MPL SG': dict(k=48, regress=0.9)}
class Late(bt.Engine):
    def __init__(self, m, L, end, **kw): super().__init__(**kw); self.m, self.L, self.end = m, L, end
    def update(self, e):
        k0 = self.k
        if self.m != 1 and e['tournament'] in self.end:
            from datetime import date
            dd = (date.fromisoformat(self.end[e['tournament']]) - date.fromisoformat(e['day'])).days
            if dd < self.L: self.k = k0 * self.m
        super().update(e); self.k = k0
def main():
    ev = bt.load(); end = {}
    for e in ev:
        if e['kind'] == 'domestic': end[e['tournament']] = max(end.get(e['tournament'], ''), e['day'])
    GRID = [(1, 0)] + [(m, L) for m in (0.25, 0.5, 0.75, 1.5, 2, 3) for L in (28, 42, 63)]
    res = {}
    for g in GRID:
        rows = []
        for lg, s in SET.items():
            eng = Late(g[0], g[1], end, scope='league', league=lg, **s); seen = collections.Counter()
            for e in ev:
                if e['league'] == lg and e['kind'] == 'domestic' and e['s1'] != e['s2'] and e['maps']:
                    n = min(seen[e['teams'][0]], seen[e['teams'][1]])
                    if n < 5:
                        p = min(max(bt.series_p(eng.predict(e), max(e['bo'], 1)), 1e-6), 1 - 1e-6); y = int(e['s1'] > e['s2'])
                        rows.append(dict(sid=e['sid'], t=e['tournament'], year=e['day'][:4], y=y, nll=-(y * math.log(p) + (1 - y) * math.log(1 - p)), hit=(p > .5) == y))
                    for t in e['teams']: seen[t] += 1
                eng.update(e)
        res[g] = {r['sid']: r for r in rows}
    base = res[(1, 0)]; test = []; chosen = {}
    for yr in ('2023', '2024', '2025', '2026'):
        g = min(GRID, key=lambda g: sum(r['nll'] for r in res[g].values() if '2019' <= r['year'] < yr)); chosen[yr] = list(g)
        test += [(res[g][s], base[s]) for s in base if base[s]['year'] == yr]
    by = collections.defaultdict(list)
    for a, b in test: by[a['t']].append(a['nll'] - b['nll'])
    T = sorted(by); obs = sum(sum(v) for v in by.values()) / len(test); rng = random.Random(10); bs = []
    for _ in range(2000):
        x = [v for t in (rng.choice(T) for _ in T) for v in by[t]]; bs.append(sum(x) / len(x))
    bs.sort()
    out = dict(chosen=chosen, n=len(test), d_ll=round(obs, 4), ci=[round(bs[50], 4), round(bs[1949], 4)],
               acc_base=round(sum(b['hit'] for _, b in test) / len(test), 4), acc_var=round(sum(a['hit'] for a, _ in test) / len(test), 4),
               grid_ll_2023_26={str(g): round(sum(r['nll'] for r in res[g].values() if r['year'] >= '2023') / sum(1 for r in res[g].values() if r['year'] >= '2023'), 4) for g in GRID})
    (H / 'out_late_form_carry.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
