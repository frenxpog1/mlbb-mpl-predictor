"""Round 26: roster retention at season start (2026-12-05).
The base Elo starts a team at regress * mean(carried ratings of its players with history, if >= 3 known), so a team
with 3 returning players and 2 rookies starts like a team of 5 returning players, and a reunited core is treated the
same as 5 players from 5 different teams. Variant RetElo: unknown players count as a 'rookie' value v (v in 0, -30,
-60 Elo), and when fewer than 60% of the players come from the same previous team the regression is stronger
(regress - dr, dr in 0, 0.2). Rolling origin per league/year (settings chosen on the two previous years), 2019-26,
vs plain Elo; ensemble with EB-Kalman vs current ensemble. Tournament bootstrap.
"""
import collections, csv, json, math, random
from common import HERE, LEAGUES, events, ll
import backtest as bt

sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))


class RetElo(bt.Engine):
    def __init__(self, rookie=0., dr=0., **kw):
        super().__init__(scope='league', **kw); self.rookie, self.dr, self.prev = rookie, dr, {}

    def team(self, e, i):
        t = e['teams'][i]
        if t not in self.base:
            h, ps = e['homes'][i], e['players'][i]
            vals = [self.carry[p][0] + self.off[self.carry[p][1]] - self.off[h] for p in ps if p in self.carry]
            if not ps or not vals: start, r = 0., self.regress
            else:
                start = (sum(vals) + self.rookie * (len(ps) - len(vals))) / len(ps)
                same = collections.Counter(self.prev[p] for p in ps if p in self.prev).most_common(1)
                r = self.regress - (self.dr if (same[0][1] if same else 0) < 0.6 * len(ps) else 0.)
            self.base[t], self.home[t] = max(r, 0.) * start, h
        return self.base[t] + self.off[self.home[t]]

    def update(self, e):
        if not self.uses(e): return
        super().update(e)
        for i in (0, 1):
            for p in e['players'][i]: self.prev[p] = e['teams'][i]


ev = events(); tour = {e['sid']: e['tournament'] for e in ev}
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
grid = [dict(k=k, regress=g, rookie=v, dr=d) for k in (16, 24, 32, 48) for g in (0.5, 0.7, 0.9) for v in (0., -30., -60.) for d in (0., .2)]
rows, first5 = {}, set()
for L in LEAGUES:
    want = lambda e, L=L: e['league'] == L
    runs = [{r['sid']: r for r in bt.run(ev, RetElo(league=L, **c), want)} for c in grid]
    for year in range(2019, 2027):
        tune = [str(year - 2), str(year - 1)]
        sc = []
        for i, rs in enumerate(runs):
            t = [r for r in rs.values() if r['day'][:4] in tune]
            if t: sc.append((sum(ll(r['p'], r['y']) for r in t) / len(t), i))
        if not sc: continue
        best = min(sc)[1]; plain = min(x for x in sc if grid[x[1]]['rookie'] == 0 and grid[x[1]]['dr'] == 0)[1]
        for sid, r in runs[best].items():
            if r['day'][:4] == str(year) and sid in R:
                eb = float(R[sid]['eb_kalman'])
                rows[sid] = dict(t=tour[sid], y=r['y'], ret=r['p'], plain=runs[plain][sid]['p'], ens=float(R[sid]['ensemble']),
                                 ens_ret=sg((lg(r['p']) + lg(eb)) / 2), cfg=(grid[best]['rookie'], grid[best]['dr']))
# early-season subset: each team's first 5 series of the tournament
cnt = collections.Counter()
for e in ev:
    if e['sid'] in rows and min(cnt[e['teams'][0]], cnt[e['teams'][1]]) < 5: first5.add(e['sid'])
    for t in e['teams']: cnt[t] += 1
def cmp(a, b, V):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(r[b], r['y']) - ll(r[a], r['y']))
    rng = random.Random(26); ts = list(by)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(d_ll=round(sum(sum(v) for v in by.values()) / len(V), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
out = {}
for name, V in (('all', list(rows.values())), ('first5', [r for s, r in rows.items() if s in first5])):
    acc = lambda k: round(sum((r[k] > .5) == r['y'] for r in V) / len(V), 4)
    out[name] = dict(n=len(V), acc={k: acc(k) for k in ('plain', 'ret', 'ens', 'ens_ret')},
                     ret_vs_plain=cmp('plain', 'ret', V), ens_ret_vs_ens=cmp('ens', 'ens_ret', V))
out['chosen'] = {str(k): v for k, v in collections.Counter(r['cfg'] for r in rows.values()).items()}
(HERE / 'out_retention.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
