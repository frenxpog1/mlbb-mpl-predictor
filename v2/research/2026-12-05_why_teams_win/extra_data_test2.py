"""Round 7b: gentler use of the new data. Off-season events blend into the carried value (carry = (1-w)*old + w*new,
w in {0.25, 0.5}) instead of overwriting it, and MDL sets a carried value only for players who have none yet (true
rookies), shifted by -delta. Same rolling protocol and test set as extra_data_test.py; compared with A_core."""
import collections, json, math, random
from common import HERE, LEAGUES, ll
import backtest as bt
from kalman_ml import GRID
from extra_data_test import CarryKalman
from load_all import load


class Gentle(CarryKalman):
    def __init__(self, w=0.5, delta=0.6, **kw):
        super().__init__(carry_kinds=('domestic',), **kw); self.w, self.d = w, delta

    def update(self, e):
        k = e['kind']; e2 = dict(e, kind='x') if k != 'domestic' else e
        super().update(e2)
        for i in (0, 1):
            m = self.m[e['teams'][i]]
            for p in e['players'][i]:
                if k in ('third_party', 'circuit', 'national'):
                    self.carry[p] = (1 - self.w) * self.carry[p] + self.w * m if p in self.carry else m
                elif k == 'development' and p not in self.carry:
                    self.carry[p] = m - self.d


def main():
    ev = load(); want = lambda e: e['league'] in LEAGUES; years = [str(y) for y in range(2019, 2027)]
    def rolling(make, grid):
        runs = [{r['sid']: r for r in bt.run(ev if make is not None else [x for x in ev if x['kind'] in ('domestic', 'international') and x['league'] in set(LEAGUES) | {'International'}], (make or CarryKalman)(**c), want)} for c in grid]
        out = {}
        for lg in LEAGUES:
            for Y in years:
                tune = [str(int(Y) - 2), str(int(Y) - 1)]; best = None
                for rr in runs:
                    t = [r for r in rr.values() if r['league'] == lg and r['day'][:4] in tune]
                    if not t: continue
                    s = sum(ll(r['p'], r['y']) for r in t) / len(t)
                    if best is None or s < best[0]: best = (s, rr)
                if best: out.update({s: r for s, r in best[1].items() if r['league'] == lg and r['day'][:4] == Y})
        return out
    A = rolling(None, GRID)
    E = rolling(Gentle, [dict(c, w=w, delta=d) for c in GRID for w in (0.25, 0.5) for d in (0.3, 0.6, 1.0)])
    ids = sorted(set(A) & set(E)); tour = {e['sid']: e['tournament'] for e in ev}
    by_t = collections.defaultdict(list)
    for s in ids: by_t[tour[s]].append(ll(E[s]['p'], E[s]['y']) - ll(A[s]['p'], A[s]['y']))
    tours = sorted(by_t); rng = random.Random(2)
    bs = sorted(sum(sum(by_t[t]) for t in k) / sum(len(by_t[t]) for t in k) for k in ([rng.choice(tours) for _ in tours] for _ in range(2000)))
    acc = lambda P: round(sum((P[s]['p'] > .5) == P[s]['y'] for s in ids) / len(ids), 4)
    out = dict(n=len(ids), A_acc=acc(A), E_acc=acc(E), A_ll=round(sum(ll(A[s]['p'], A[s]['y']) for s in ids) / len(ids), 4),
               E_ll=round(sum(ll(E[s]['p'], E[s]['y']) for s in ids) / len(ids), 4), d_ll=round(sum(map(sum, by_t.values())) / len(ids), 4),
               ci95=[round(bs[49], 4), round(bs[1949], 4)],
               ph=dict(A=round(sum((A[s]['p'] > .5) == A[s]['y'] for s in ids if A[s]['league'] == 'MPL PH') / sum(A[s]['league'] == 'MPL PH' for s in ids), 4),
                       E=round(sum((E[s]['p'] > .5) == E[s]['y'] for s in ids if E[s]['league'] == 'MPL PH') / sum(E[s]['league'] == 'MPL PH' for s in ids), 4)))
    (HERE / 'out_extra_data_test2.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
