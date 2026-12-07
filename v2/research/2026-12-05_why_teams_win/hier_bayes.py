"""Round 103: hierarchical (normal-normal) season-start prior. A new team key's start = shrink * n/(n+kappa) * mean of
carried player ratings, where n = carried players on the card (from 1 up; base needs >= 3, else 0), kappa = noise/
signal variance ratio (partial pooling to the league mean 0), and shrink = clip(regress + rho1*(c - 0.6)) with c =
roster continuity (share of the card from the modal previous team) as a group-level predictor. kappa, rho1, nmin tuned
on 2019-21 domestic first-5 series (pooled engine k32 r0.9 off16); tested 2022-26 first 5 series (team bootstrap) and
in the official rolling setup (rolling_eval with the HB engine swapped in; compare_rolling.py)."""
import collections, itertools, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
class HB(bt.Engine):
    def __init__(self, kappa=0., rho1=0., nmin=3, **kw):
        super().__init__(**kw); self.kappa, self.rho1, self.nmin, self.prev = kappa, rho1, nmin, {}
    def team(self, e, i):
        t = e['teams'][i]
        if t not in self.base:
            h, ps = e['homes'][i], list(e['players'][i])
            vals = [self.carry[p][0] + self.off[self.carry[p][1]] - self.off[h] for p in ps if p in self.carry]; n = len(vals)
            if n >= self.nmin and n:
                same = collections.Counter(self.prev[p] for p in ps if p in self.prev).most_common(1)
                c = same[0][1] / len(ps) if same else 0.
                r = min(max(self.regress + self.rho1 * (c - 0.6), 0.), 1.)
                start = r * n / (n + self.kappa) * sum(vals) / n
            else: start = 0.
            self.base[t], self.home[t] = start, h
        return self.base[t] + self.off[self.home[t]]
    def update(self, e):
        if not self.uses(e): return
        super().update(e)
        for i in (0, 1):
            for p in e['players'][i]: self.prev[p] = e['teams'][i]
def run(ev, eng):
    out = {}; cnt = collections.Counter()
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['kind'] != 'international' and e['maps'] and e['s1'] != e['s2']:
                p = min(max(bt.series_p(eng.predict(e), max(e['bo'], 1)), 1e-6), 1 - 1e-6); y = int(e['s1'] > e['s2'])
                for t in e['teams']:
                    cnt[t] += 1
                    if cnt[t] <= 5: out[(e['sid'], t)] = (-math.log(p if y else 1 - p), int((p > .5) == y), e['day'][:4])
        for e in g: eng.update(e)
    return out
KW = dict(scope='pooled', k=32, regress=0.9, k_off=16)
def main():
    ev = bt.load(); base = run(ev, bt.Engine(**KW)); tune = {}
    m = lambda R, f: sum(v[0] for k, v in R.items() if f(v)) / max(1, sum(1 for v in R.values() if f(v)))
    tr = lambda v: '2019' <= v[2] <= '2021'; te = lambda v: v[2] >= '2022'
    res = {}
    for kappa, rho1, nmin in itertools.product((0., 0.5, 1., 2., 4.), (0., 0.2, 0.4), (1, 3)):
        R = run(ev, HB(kappa=kappa, rho1=rho1, nmin=nmin, **KW)); key = f'{kappa}/{rho1}/{nmin}'
        tune[key] = round(m(R, tr), 5); res[key] = R; print(key, tune[key], round(m(R, te), 5), flush=True)
    best = min(tune, key=tune.get); R = res[best]
    keys = [k for k in R if te(R[k])]; d = [R[k][0] - base[k][0] for k in keys]; teams = sorted({k[1] for k in keys}); idx = collections.defaultdict(list)
    for i, k in enumerate(keys): idx[k[1]].append(i)
    rnd = random.Random(103); bs = sorted(sum(d[j] for j in ii) / len(ii) for ii in ([j for t in (rnd.choice(teams) for _ in teams) for j in idx[t]] for _ in range(2000)))
    out = dict(base_tune=round(m(base, tr), 5), base_test=round(m(base, te), 5), tune=tune, best=best,
               test_dLL=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)], n=len(d),
               acc=[round(sum(base[k][1] for k in keys) / len(keys), 4), round(sum(R[k][1] for k in keys) / len(keys), 4)],
               test_ll_all={k: round(m(v, te), 5) for k, v in res.items()})
    (H / 'out_hier_bayes.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k not in ('tune', 'test_ll_all')}, indent=1))
if __name__ == '__main__': main()
