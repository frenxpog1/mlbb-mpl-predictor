"""Round 27: two-season memory at season start (2026-12-05).
Base Elo starts a team from its players' ratings at the end of their last tournament only. Variant TwoElo blends in
the rating at the end of the tournament before that: start = regress * mean(w*last + (1-w)*prev) (prev = last when a
player has only one), w in 1, 0.75, 0.6, 0.5. Rolling origin per league/year, 2019-26, vs plain Elo; ensemble with
EB-Kalman vs current ensemble; first-5-series subset. Tournament bootstrap.
"""
import collections, csv, json, math, random
from common import HERE, LEAGUES, events, ll, END_YEAR
import backtest as bt

sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))


class TwoElo(bt.Engine):
    def __init__(self, w=1., **kw):
        super().__init__(scope='league', **kw); self.w, self.prev, self.ptm = w, {}, {}

    def team(self, e, i):
        t = e['teams'][i]
        if t not in self.base:
            h = e['homes'][i]
            vals = []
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
        super().update(e)


ev = events(); tour = {e['sid']: e['tournament'] for e in ev}
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
grid = [dict(k=k, regress=g, w=w) for k in (16, 24, 32, 48) for g in (0.5, 0.7, 0.9, 1.0) for w in (1., .75, .6, .5)]
rows = {}
for L in LEAGUES:
    want = lambda e, L=L: e['league'] == L
    runs = [{r['sid']: r for r in bt.run(ev, TwoElo(league=L, **c), want)} for c in grid]
    for year in range(2019, END_YEAR + 1):  # R476: was 2027
        tune = [str(year - 2), str(year - 1)]
        sc = []
        for i, rs in enumerate(runs):
            t = [r for r in rs.values() if r['day'][:4] in tune]
            if t: sc.append((sum(ll(r['p'], r['y']) for r in t) / len(t), i))
        if not sc: continue
        best = min(sc)[1]; plain = min(x for x in sc if grid[x[1]]['w'] == 1 and grid[x[1]]['regress'] < 1)[1]
        for sid, r in runs[best].items():
            if r['day'][:4] == str(year) and sid in R:
                eb = float(R[sid]['eb_kalman'])
                rows[sid] = dict(t=tour[sid], y=r['y'], two=r['p'], plain=runs[plain][sid]['p'], ens=float(R[sid]['ensemble']),
                                 ens_two=sg((lg(r['p']) + lg(eb)) / 2), cfg=(grid[best]['w'], grid[best]['regress']))
cnt = collections.Counter(); first5 = set()
for e in ev:
    if e['sid'] in rows and min(cnt[e['teams'][0]], cnt[e['teams'][1]]) < 5: first5.add(e['sid'])
    for t in e['teams']: cnt[t] += 1
def cmp(a, b, V):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(r[b], r['y']) - ll(r[a], r['y']))
    rng = random.Random(27); ts = list(by)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(d_ll=round(sum(sum(v) for v in by.values()) / len(V), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
out = {}
for name, V in (('all', list(rows.values())), ('first5', [r for s, r in rows.items() if s in first5])):
    acc = lambda k: round(sum((r[k] > .5) == r['y'] for r in V) / len(V), 4)
    out[name] = dict(n=len(V), acc={k: acc(k) for k in ('plain', 'two', 'ens', 'ens_two')},
                     two_vs_plain=cmp('plain', 'two', V), ens_two_vs_ens=cmp('ens', 'ens_two', V))
out['chosen'] = {str(k): v for k, v in collections.Counter(r['cfg'] for r in rows.values()).items()}
(HERE / 'out_two_season.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
