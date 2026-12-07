"""Round 358 first-5 margin speed: duration weighting only in a team's first n maps of the tournament (n 6, 12; m 0, 0.5, 1, 1.5). Template: Round 43 duration-weighted Elo (template: volatility.py). Round 35 (from fast_start.py template): Glicko-2-style per-team volatility. Each team keeps an EWMA (span n maps) of
|result - expected|, divided by the league running mean |result - expected| -> v; step = k * v**a (a in 0, 0.5, 1).
Round 22b: faster learning at season start (2026-12-05).
learning_speed.py: the model's gap to the hindsight limit is 4-7 pts in a team's first 5 series of a tournament and
1.4 pts after. Variant own-league Elo: k is multiplied by m for a team's first n maps of the tournament
(m in 1, 1.5, 2, 3; n in 6, 12). Rolling origin (settings per league and year chosen on the two previous years),
2019-26 test, vs plain Elo; ensemble with EB-Kalman vs current ensemble. Tournament bootstrap.
"""
import collections, csv, json, math, random
from common import HERE, LEAGUES, events, ll
import backtest as bt

sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))


from draft_features import SNAP, rd
DUR = collections.defaultdict(dict)
for m in rd(SNAP / 'maps.csv'):
    if m['duration'] and ':' in m['duration'] and m['winner'] in ('1', '2'):
        try: DUR[m['series_id']][int(m['game_number'])] = float(m['duration'].split(':')[0]) + float(m['duration'].split(':')[1]) / 60
        except ValueError: pass


class FastElo(bt.Engine):
    """Round 358: map step = k * (16 / minutes) ** m, clipped [0.5, 2], applied per team only while that team has
    played fewer than n maps in the current tournament; afterwards plain k."""
    def __init__(self, m=0., n=6, **kw):
        super().__init__(scope='league', **kw); self.m = m; self.n = n; self.cnt = collections.Counter()

    def update(self, e):
        if not self.uses(e): return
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
grid = [dict(k=k, regress=g, m=m, n=n) for k in (16, 24, 32, 48) for g in (0.5, 0.7, 0.9) for m in (0., .5, 1., 1.5) for n in (6, 12)]
rows = {}
for L in LEAGUES:
    want = lambda e, L=L: e['league'] == L
    runs = [{r['sid']: r for r in bt.run(ev, FastElo(league=L, **c), want)} for c in grid]
    for year in range(2019, 2027):
        tune = [str(year - 2), str(year - 1)]
        sc = []
        for i, rs in enumerate(runs):
            t = [r for r in rs.values() if r['day'][:4] in tune]
            if t: sc.append((sum(ll(r['p'], r['y']) for r in t) / len(t), i))
        if not sc: continue
        best = min(sc)[1]; plain = min(x for x in sc if grid[x[1]]['m'] == 0)[1]
        for sid, r in runs[best].items():
            if r['day'][:4] == str(year) and sid in R:
                eb = float(R[sid]['eb_kalman'])
                rows[sid] = dict(sid=sid, t=tour[sid], y=r['y'], fast=r['p'], plain=runs[plain][sid]['p'], ens=float(R[sid]['ensemble']),
                                 ens_fast=sg((lg(r['p']) + lg(eb)) / 2), m=grid[best]['m'], n=grid[best]['n'])
cnt = collections.Counter(); F5 = set()
for e in ev:
    if e['sid'] in rows and min(cnt[e['teams'][0]], cnt[e['teams'][1]]) < 5: F5.add(e['sid'])
    for t in e['teams']: cnt[t] += 1
V = list(rows.values())
def cmp(a, b):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(r[b], r['y']) - ll(r[a], r['y']))
    rng = random.Random(358); ts = list(by)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(d_ll=round(sum(sum(v) for v in by.values()) / len(V), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
acc = lambda k: round(sum((r[k] > .5) == r['y'] for r in V) / len(V), 4)
out = dict(n=len(V), m_chosen=dict(collections.Counter(r['m'] for r in V)), n_chosen=dict(collections.Counter(r['n'] for r in V)),
           acc={k: acc(k) for k in ('plain', 'fast', 'ens', 'ens_fast')}, fast_vs_plain=cmp('plain', 'fast'), ens_fast_vs_ens=cmp('ens', 'ens_fast'))
V = [r for r in V if r['sid'] in F5]; out['first5'] = dict(n=len(V), acc={k: acc(k) for k in ('plain', 'fast', 'ens', 'ens_fast')}, fast_vs_plain=cmp('plain', 'fast'), ens_fast_vs_ens=cmp('ens', 'ens_fast'))

(HERE / 'out_first5_margin.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
