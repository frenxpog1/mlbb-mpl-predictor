"""Round 91: prior for unrated teams at internationals. Pooled engine (k32 r0.9 off16); a new team key at an
international event with < 3 carried players normally starts at base 0 (+ its home-league offset). Variant: base = c for
those teams. c chosen on 2019-23 international series LL, tested 2024-26, tournament bootstrap. Also descriptive: how
unrated teams did vs expectation."""
import collections, itertools, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
KW = dict(scope='pooled', k=32, regress=0.9, k_off=16)
class DP(bt.Engine):
    def __init__(self, c, **kw): super().__init__(**kw); self.c = c; self.unrated = set()
    def team(self, e, i):
        t = e['teams'][i]
        if t not in self.base and e['kind'] == 'international':
            if sum(p in self.carry for p in e['players'][i]) < 3:
                self.unrated.add(t); self.base[t], self.home[t] = self.c, e['homes'][i]
        return super().team(e, i)
def run(ev, c):
    eng = DP(c, **KW); rows = []
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
                p = min(max(bt.series_p(eng.predict(e), max(e['bo'], 1)), 1e-6), 1 - 1e-6); y = int(e['s1'] > e['s2'])
                u = [t in eng.unrated for t in e['teams']]
                rows.append(dict(t=e['tournament'], year=e['day'][:4], y=y, p=p, l=-math.log(p if y else 1 - p), u=any(u), u0=u[0], u1=u[1]))
        for e in g: eng.update(e)
    return rows
def main():
    ev = bt.load(); C = list(range(-300, 101, 25)); R = {c: run(ev, c) for c in C}
    tr = lambda c: [r['l'] for r in R[c] if r['year'] < '2024']
    tune = {c: round(sum(tr(c)) / len(tr(c)), 5) for c in C}; best = min(C, key=lambda c: tune[c])
    te0 = [r for r in R[0] if r['year'] >= '2024']; te1 = [r for r in R[best] if r['year'] >= '2024']
    d = [a['l'] - b['l'] for a, b in zip(te1, te0)]; by = collections.defaultdict(list)
    for i, r in enumerate(te0): by[r['t']].append(i)
    T = sorted(by); rnd = random.Random(91); bs = sorted(sum(d[j] for t in ts for j in by[t]) / sum(len(by[t]) for t in ts) for ts in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    # descriptive: unrated team's win rate vs model expectation at c=0 (one side unrated only)
    desc = {}
    for per, sel in (('pre2024', lambda r: r['year'] < '2024'), ('2024_26', lambda r: r['year'] >= '2024')):
        X = [r for r in R[0] if sel(r) and r['u0'] != r['u1']]
        exp = sum(r['p'] if r['u0'] else 1 - r['p'] for r in X); won = sum(r['y'] if r['u0'] else 1 - r['y'] for r in X)
        desc[per] = dict(n=len(X), unrated_expected=round(exp / max(1, len(X)), 3), unrated_won=round(won / max(1, len(X)), 3))
    U = [i for i, r in enumerate(te0) if r['u']]
    out = dict(tune_ll=tune, chosen_c=best, test_n=len(te0), test_ll_c0=round(sum(r['l'] for r in te0) / len(te0), 5),
               test_ll_best=round(sum(r['l'] for r in te1) / len(te1), 5), dLL=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
               test_unrated_series=len(U), dLL_unrated_series=round(sum(d[i] for i in U) / max(1, len(U)), 4),
               test_ll_by_c={c: round(sum(r['l'] for r in R[c] if r['year'] >= '2024') / len(te0), 5) for c in C}, descriptive=desc)
    (H / 'out_debut_prior.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
