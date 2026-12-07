"""Round 84: separate Elo speed inside an international event. Pooled engine as default (k=32, regress 0.9, k_off 16);
for international series, a team's update uses k_first on its first series of the tournament and k_in afterwards
(per-team, so not zero-sum). Grid tuned on 2019-21 intl series LL, tested 2022-26 with tournament bootstrap."""
import collections, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
class KE(bt.Engine):
    def __init__(self, k_first, k_in, **kw):
        super().__init__(**kw); self.k_first, self.k_in = k_first, k_in; self.seen = set()
    def update(self, e):
        if e['kind'] != 'international': return super().update(e)
        a, b = e['teams']
        ka = self.k_in if (e['tournament'], a) in self.seen else self.k_first
        kb = self.k_in if (e['tournament'], b) in self.seen else self.k_first
        for w in e['maps']:
            res = (w == 1) - bt.expect(self.team(e, 0), self.team(e, 1))
            self.base[a] += ka * res; self.base[b] -= kb * res
            ha, hb = self.home[a], self.home[b]
            if self.k_off and ha != hb: self.off[ha] += self.k_off * res; self.off[hb] -= self.k_off * res
        for i in (0, 1):
            for p in e['players'][i]: self.carry[p] = (self.base[e['teams'][i]], self.home[e['teams'][i]])
        self.seen.update({(e['tournament'], a), (e['tournament'], b)})
def rows(ev, eng):
    out = []
    for _, g in __import__('itertools').groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
                p = min(max(bt.series_p(eng.predict(e), max(e['bo'], 1)), 1e-6), 1 - 1e-6); y = int(e['s1'] > e['s2'])
                out.append(dict(year=int(e['day'][:4]), t=e['tournament'], l=-math.log(p if y else 1 - p), acc=int((p > .5) == y)))
        for e in g: eng.update(e)
    return out
def main():
    ev = bt.load(); base = rows(ev, bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16))
    grid = {}
    for kf in (24, 32, 48):
        for ki in (8, 16, 24, 32):
            R = rows(ev, KE(kf, ki, scope='pooled', k=32, regress=0.9, k_off=16))
            tr = [r['l'] for r in R if r['year'] < 2022]; te = [r for r in R if r['year'] >= 2022]
            grid[f'{kf}/{ki}'] = dict(tune_ll=round(sum(tr) / len(tr), 5), test_ll=round(sum(r['l'] for r in te) / len(te), 5),
                                      test_acc=round(sum(r['acc'] for r in te) / len(te), 4), R=R)
    best = min(grid, key=lambda c: grid[c]['tune_ll'])
    bte = [r for r in base if r['year'] >= 2022]; nte = [r for r in grid[best]['R'] if r['year'] >= 2022]
    d = [n['l'] - b['l'] for n, b in zip(nte, bte)]; idx = collections.defaultdict(list)
    for i, r in enumerate(bte): idx[r['t']].append(i)
    ts = sorted(idx); rnd = random.Random(1); bs = []
    for _ in range(2000):
        ii = [j for t in (rnd.choice(ts) for _ in ts) for j in idx[t]]; bs.append(sum(d[j] for j in ii) / len(ii))
    bs.sort()
    out = dict(base=dict(tune_ll=round(sum(r['l'] for r in base if r['year'] < 2022) / sum(r['year'] < 2022 for r in base), 5),
                         test_ll=round(sum(r['l'] for r in bte) / len(bte), 5), test_acc=round(sum(r['acc'] for r in bte) / len(bte), 4), n_test=len(bte)),
               grid={c: {k: v for k, v in g.items() if k != 'R'} for c, g in grid.items()}, best_on_tune=best,
               dLL_test=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
               by_year={y: round(sum(dd for dd, r in zip(d, bte) if r['year'] == y) / sum(r['year'] == y for r in bte), 5) for y in range(2022, 2027) if any(r['year'] == y for r in bte)})
    (H / 'out_intl_k_in_event.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
