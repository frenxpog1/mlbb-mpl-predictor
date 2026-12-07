"""Round 370: simplicity ladder (2026-12-07). Rolling 2019-26 domestic MPL series (the 3,492 of out_rolling_predictions.csv).
Rungs: (a) coin flip; (b) pre-season prior only (EB prior mean refit on seasons before each year, no in-season learning);
(c) in-season map win% only (shrunk 2-2, no carry); (d) plain own-league Elo k=32, no carry; (e) tuned Elo with player
carry ('elo'); (f) EB-Kalman; (g) ensemble (official). LL/accuracy, tournament bootstrap vs ensemble."""
import collections, csv, json, math, random
from common import HERE, LEAGUES, events, ll
import backtest as bt
import rolling_eval as RE

sg = lambda x: 1 / (1 + math.exp(-x))
ev = events(); tour = {e['sid']: e['tournament'] for e in ev}
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
want = lambda e: e['league'] in LEAGUES


class WinPct:
    def __init__(self): self.w = collections.Counter(); self.n = collections.Counter()
    def s(self, e, i):
        t = (e['tournament'], e['teams'][i]); return math.log((self.w[t] + 2) / (self.n[t] - self.w[t] + 2))
    def predict(self, e): return sg(self.s(e, 0) - self.s(e, 1))
    def update(self, e):
        if not want(e): return
        for w in e['maps']:
            for i in (0, 1):
                t = (e['tournament'], e['teams'][i]); self.n[t] += 1; self.w[t] += (w == i + 1)


P = collections.defaultdict(dict)
for r in bt.run(ev, WinPct(), want): P['winpct'][r['sid']] = r['p']
for L in LEAGUES:
    for r in bt.run(ev, bt.Engine(k=32, regress=0., scope='league', league=L), lambda e, L=L: e['league'] == L): P['elo_plain'][r['sid']] = r['p']
prow = RE.rows_with_end(ev)
for year in RE.YEARS:
    b, vh, vl = RE.fit_prior_before(prow, year)
    for r in bt.run(ev, RE.EBKalman(prow, b, vh, vl, scale=1e-6, q=0.), want):
        if r['day'][:4] == year: P['prior_only'][r['sid']] = r['p']
S = [s for s in R if all(s in P[k] for k in ('winpct', 'elo_plain', 'prior_only'))]
rows = {s: dict(t=R[s]['tournament'], y=int(R[s]['y']), coin=.5, prior_only=P['prior_only'][s], winpct=P['winpct'][s],
                elo_plain=P['elo_plain'][s], elo=float(R[s]['elo']), eb_kalman=float(R[s]['eb_kalman']),
                ensemble=float(R[s]['ensemble'])) for s in S}
cnt = collections.Counter(); F5 = set()
for e in ev:
    if min(cnt[(e['tournament'], e['teams'][0])], cnt[(e['tournament'], e['teams'][1])]) < 5: F5.add(e['sid'])
    for t in e['teams']: cnt[(e['tournament'], t)] += 1
rungs = ['coin', 'prior_only', 'winpct', 'elo_plain', 'elo', 'eb_kalman', 'ensemble']


def summ(V):
    out = {}
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(r)
    T = sorted(by); rng = random.Random(370)
    samples = [[rng.choice(T) for _ in T] for _ in range(1000)]
    for k in rungs:
        d = {t: sum(ll(r[k], r['y']) - ll(r['ensemble'], r['y']) for r in by[t]) for t in T}
        bs = sorted(sum(d[t] for t in s) / sum(len(by[t]) for t in s) for s in samples)
        out[k] = dict(ll=round(sum(ll(r[k], r['y']) for r in V) / len(V), 4),
                      acc=round(sum((r[k] > .5) == r['y'] for r in V if r[k] != .5) / max(1, sum(r[k] != .5 for r in V)), 4),
                      d_vs_ens=round(sum(d.values()) / len(V), 4), ci=[round(bs[25], 4), round(bs[974], 4)])
    return out


V = list(rows.values())
out = dict(n=len(V), all=summ(V), first5=summ([rows[s] for s in S if s in F5]),
           later=summ([rows[s] for s in S if s not in F5]))
(HERE / 'out_simplicity_ladder.json').write_text(json.dumps(out, indent=1))
for part in ('all', 'first5', 'later'):
    print(part, {k: (v['ll'], v['acc'], v['d_vs_ens']) for k, v in out[part].items()})
