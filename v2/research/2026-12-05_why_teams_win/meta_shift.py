"""Round 6: data-driven meta-shift detector (2026-12-05).
Patch dates are mostly missing, so detect meta shifts from the drafts themselves: for each day, compare the hero
pick+ban distribution of the previous 7 days with the 28 days before that (Jensen-Shannon divergence, all leagues and
internationals pooled, only maps before that day). High turnover = the meta just moved.
Test 1 (descriptive): does the favourite's edge over the model's expectation shrink when turnover is high?
Test 2 (model): Kalman variance bump proportional to turnover, settings rolling-origin (Y-2..Y-1), vs plain Kalman.
"""
import collections, csv, datetime as dt, itertools, json, math, random
import numpy as np
from common import HERE, LEAGUES, events, ll
import backtest as bt, build
from prep_time import fit
from kalman_ml import Kalman

D = dt.date.fromisoformat


def turnover_by_day(ev):
    raw = {s['series_id']: s for s in build.load()}
    days = sorted({e['day'] for e in ev}); per_day = collections.defaultdict(collections.Counter)
    for e in ev:
        s = raw.get(e['sid'])
        for m in (s['maps'] if s else []):
            for col in ('team1_picks', 'team2_picks', 'team1_bans', 'team2_bans'):
                for h in m[col].split('|'):
                    if h: per_day[e['day']][h] += 1
    T = {}
    dd = [(D(d), per_day[d]) for d in sorted(per_day)]
    for d in days:
        d0 = D(d); a = collections.Counter(); b = collections.Counter()
        for x, c in dd:
            g = (d0 - x).days
            if 1 <= g <= 7: a.update(c)
            elif 8 <= g <= 35: b.update(c)
        na, nb = sum(a.values()), sum(b.values())
        if na < 200 or nb < 400: T[d] = None; continue
        keys = set(a) | set(b); js = 0.
        for k in keys:
            p, q = a[k] / na, b[k] / nb; m = (p + q) / 2
            if p: js += .5 * p * math.log(p / m)
            if q: js += .5 * q * math.log(q / m)
        T[d] = js
    return T


class MetaKalman(Kalman):
    def __init__(self, T=None, c=0., **kw):
        super().__init__(**kw); self.T, self.c, self.med = T, c, np.median([v for v in T.values() if v is not None])
        self.day_done = None

    def predict(self, e):
        if self.c and e['day'] != self.day_done:
            self.day_done = e['day']; s = self.T.get(e['day'])
            if s is not None and s > self.med:
                for t in self.v: self.v[t] += self.c * (s - self.med)
        return super().predict(e)


def main():
    ev = events(); T = turnover_by_day(ev)
    vals = sorted(v for v in T.values() if v is not None)
    P = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))); day = {e['sid']: e['day'] for e in ev}
    rows = []
    for r in P:
        s = T.get(day[r['sid']])
        if s is None: continue
        p = float(r['ensemble']); y = int(r['y']); fa = p >= .5; pf = p if fa else 1 - p
        rows.append(dict(t=r['tournament'], y=y if fa else 1 - y, pf=pf, lg=math.log(pf / (1 - pf)), s=s))
    zs = np.array([r['s'] for r in rows]); mu, sd = zs.mean(), zs.std()
    for r in rows: r['z'] = (r['s'] - mu) / sd
    b = fit(rows, 'z'); rng = random.Random(4); by_t = collections.defaultdict(list)
    for r in rows: by_t[r['t']].append(r)
    tours = sorted(by_t); bs = sorted(fit([r for t in (rng.choice(tours) for _ in tours) for r in by_t[t]], 'z')[1] for _ in range(1000))
    q = np.quantile(zs, [1 / 3, 2 / 3])
    bins = {}
    for name, lo, hi in (('low', -9, q[0]), ('mid', q[0], q[1]), ('high', q[1], 9e9)):
        S = [r for r in rows if lo <= r['s'] < hi]
        bins[name] = dict(n=len(S), expected=round(sum(r['pf'] for r in S) / len(S), 3), actual=round(sum(r['y'] for r in S) / len(S), 3))
    out = dict(turnover_quantiles=[round(float(x), 4) for x in np.quantile(vals, [.1, .5, .9, .99])],
               favourite_edge_interaction=dict(n=len(rows), coef=round(float(b[1]), 3), ci95=[round(bs[24], 3), round(bs[974], 3)]),
               favourite_by_turnover=bins)
    # model test: rolling origin over c with round-1 Kalman settings per league
    cfg = json.loads((HERE / 'out_kalman_ml.json').read_text())
    res = {}
    for lg in LEAGUES:
        base = cfg[lg]['kalman_all_leagues']['settings']; want = lambda e, lg=lg: e['league'] == lg
        runs = {c: {r['sid']: r for r in bt.run(ev, MetaKalman(T=T, c=c, **base), want)} for c in (0, 1, 3, 10, 30)}
        chosen = {}; test = []
        for Y in [str(y) for y in range(2019, 2027)]:
            tune = [str(int(Y) - 2), str(int(Y) - 1)]
            sc = {c: [ll(r['p'], r['y']) for r in rr.values() if r['day'][:4] in tune] for c, rr in runs.items()}
            if not sc[0]: continue
            cb = min(sc, key=lambda c: sum(sc[c]) / len(sc[c])); chosen[Y] = cb
            test += [(runs[0][s], runs[cb][s]) for s, r in runs[0].items() if r['day'][:4] == Y]
        res[lg] = dict(chosen_c=chosen, n=len(test), base_ll=round(sum(ll(a['p'], a['y']) for a, _ in test) / len(test), 4),
                       meta_ll=round(sum(ll(b_['p'], b_['y']) for _, b_ in test) / len(test), 4),
                       base_acc=round(sum((a['p'] > .5) == a['y'] for a, _ in test) / len(test), 4),
                       meta_acc=round(sum((b_['p'] > .5) == b_['y'] for _, b_ in test) / len(test), 4))
    out['kalman_with_meta_bump'] = res
    (HERE / 'out_meta_shift.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
