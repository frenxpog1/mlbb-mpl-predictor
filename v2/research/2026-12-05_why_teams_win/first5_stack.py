"""Round 364: stacked first-5 hints = R27 two-season player start blend (w) + R358 duration-weighted steps in a team's first n=6 maps of the tournament (m). Built from first5_margin.py (template chain: duration_elo.py)."""
import collections, csv, json, math, random
from common import HERE, LEAGUES, events, ll, END_YEAR
import backtest as bt

sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))


from draft_features import SNAP, rd
DUR = collections.defaultdict(dict)
for m in rd(SNAP / 'maps.csv'):
    if m['duration'] and ':' in m['duration'] and m['winner'] in ('1', '2'):
        try: DUR[m['series_id']][int(m['game_number'])] = float(m['duration'].split(':')[0]) + float(m['duration'].split(':')[1]) / 60
        except ValueError: pass


class StackElo(bt.Engine):
    """two_season.TwoElo start blend + first5_margin.FastElo early duration weighting (code copied)."""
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
        a, b = e['teams']; t = e['tournament']
        for g, w in enumerate(e['maps'], 1):
            res = (w == 1) - bt.expect(self.team(e, 0), self.team(e, 1))
            d = DUR.get(e['sid'], {}).get(g)
            f = min(2., max(.5, (16. / d) ** self.m)) if d else 1.
            fa = f if self.cnt[(t, a)] < self.n else 1.; fb = f if self.cnt[(t, b)] < self.n else 1.
            self.base[a] += self.k * fa * res; self.base[b] -= self.k * fb * res
            self.cnt[(t, a)] += 1; self.cnt[(t, b)] += 1
        for i in (0, 1):
            for p in e['players'][i]: self.carry[p] = (self.base[e['teams'][i]], self.home[e['teams'][i]])


ev = events(); tour = {e['sid']: e['tournament'] for e in ev}
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
grid = [dict(k=k, regress=g, m=m, n=6, w=w) for k in (16, 24, 32, 48) for g in (0.5, 0.7, 0.9) for w in (1., .75, .5) for m in (0., 1., 1.5)]
rows = {}
for L in LEAGUES:
    want = lambda e, L=L: e['league'] == L
    runs = [{r['sid']: r for r in bt.run(ev, StackElo(league=L, **c), want)} for c in grid]
    for year in range(2019, END_YEAR + 1):  # R476: was 2027
        tune = [str(year - 2), str(year - 1)]
        sc = []
        for i, rs in enumerate(runs):
            t = [r for r in rs.values() if r['day'][:4] in tune]
            if t: sc.append((sum(ll(r['p'], r['y']) for r in t) / len(t), i))
        if not sc: continue
        best = min(sc)[1]; plain = min(x for x in sc if grid[x[1]]['m'] == 0 and grid[x[1]]['w'] == 1)[1]
        for sid, r in runs[best].items():
            if r['day'][:4] == str(year) and sid in R:
                eb = float(R[sid]['eb_kalman'])
                rows[sid] = dict(sid=sid, t=tour[sid], y=r['y'], fast=r['p'], plain=runs[plain][sid]['p'], ens=float(R[sid]['ensemble']),
                                 ens_fast=sg((lg(r['p']) + lg(eb)) / 2), m=grid[best]['m'], w=grid[best]['w'], yr=str(year))
cnt = collections.Counter(); F5 = set()
for e in ev:
    if e['sid'] in rows and min(cnt[e['teams'][0]], cnt[e['teams'][1]]) < 5: F5.add(e['sid'])
    for t in e['teams']: cnt[t] += 1
V = list(rows.values())
def cmp(a, b):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(r[b], r['y']) - ll(r[a], r['y']))
    rng = random.Random(364); ts = list(by)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(d_ll=round(sum(sum(v) for v in by.values()) / len(V), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
acc = lambda k: round(sum((r[k] > .5) == r['y'] for r in V) / len(V), 4)
out = dict(n=len(V), m_chosen=dict(collections.Counter(r['m'] for r in V)), w_chosen=dict(collections.Counter(r['w'] for r in V)),
           acc={k: acc(k) for k in ('plain', 'fast', 'ens', 'ens_fast')}, fast_vs_plain=cmp('plain', 'fast'), ens_fast_vs_ens=cmp('ens', 'ens_fast'))
V = [r for r in V if r['sid'] in F5]; out['first5'] = dict(n=len(V), acc={k: acc(k) for k in ('plain', 'fast', 'ens', 'ens_fast')}, fast_vs_plain=cmp('plain', 'fast'), ens_fast_vs_ens=cmp('ens', 'ens_fast'))

VA = list(rows.values())
for nm, per in (('p2019_22', ('2019','2020','2021','2022')), ('p2023_26', ('2023','2024','2025','2026'))):
    V = [r for r in VA if r['yr'] in per]; d = dict(all=cmp('ens', 'ens_fast'))
    V = [r for r in V if r['sid'] in F5]; d['first5'] = cmp('ens', 'ens_fast'); d['first5_n'] = len(V); out[nm] = d

(HERE / 'out_first5_stack.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
