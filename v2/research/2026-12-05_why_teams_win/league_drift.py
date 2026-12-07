"""Round 145: are league strength offsets drifting? Engine = NL (pooled, k 32, regress 0.9) as used for internationals.
(1) Trajectory: each league's offset at the end of every international event 2019-26; linear trend of the PH lead over
the mean of ID/MY/SG per year. (2) Does a faster offset (k_off 8/16/24/32) or offset momentum (at the start of each new
international, add m x the change the league's offset made over the previous event, m = 0/0.25/0.5/1) predict
international series better? Settings tuned on 2019-21 internationals, scored on 2022-26 (series log loss, event
bootstrap) against the current k_off 16, m 0."""
import collections, json, math, random, itertools
from common import HERE, events
from intl_name_link import NL
import backtest as bt
nll = lambda y, p: -(y * math.log(p) + (1 - y) * math.log(1 - p))
cl = lambda p: min(max(p, 1e-6), 1 - 1e-6)
MAIN = ['MPL PH', 'MPL ID', 'MPL MY', 'MPL SG']
class D(NL):
    def __init__(self, m=0., **kw):
        super().__init__(**kw); self.m = m; self.cur = None; self.start_off = {}; self.last_delta = {}; self.traj = []
    def begin(self, e):
        if e['kind'] != 'international' or e['tournament'] == self.cur: return
        if self.cur is not None:
            self.last_delta = {k: self.off[k] - self.start_off.get(k, 0.) for k in list(self.off)}
            self.traj.append(dict(event=self.cur, day=self.cur_day, **{k: round(self.off[k], 1) for k in MAIN}))
            for k, d in self.last_delta.items(): self.off[k] += self.m * d
        self.cur = e['tournament']; self.cur_day = e['day']; self.start_off = dict(self.off)
def run(k_off=16, m=0.):
    eng = D(m=m, scope='pooled', k=32, regress=0.9, k_off=k_off); rows = []
    for e in events():
        eng.begin(e)
        if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2'] and e['bo'] >= 1:
            p = bt.series_p(eng.predict(e), max(e['bo'], 1))
            rows.append(dict(year=int(e['day'][:4]), t=e['tournament'], y=int(e['s1'] > e['s2']), p=cl(p),
                             cross=e['homes'][0] != e['homes'][1]))
        eng.update(e)
    return rows, eng.traj
def ll(R): return sum(nll(r['y'], r['p']) for r in R) / len(R)
def cmp(A, B):
    by = collections.defaultdict(list)
    for a, b in zip(A, B): by[a['t']].append(nll(b['y'], b['p']) - nll(a['y'], a['p']))
    ids = list(by); rng = random.Random(145); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
out = {}
base, traj = run()
out['trajectory_end_of_event'] = traj
yrs = collections.defaultdict(list)
for t in traj:
    if t['day'] >= '2019': yrs[int(t['day'][:4])].append(t['MPL PH'] - (t['MPL ID'] + t['MPL MY'] + t['MPL SG']) / 3)
lead = {y: round(sum(v) / len(v), 1) for y, v in sorted(yrs.items())}
xs = list(lead); ys = [lead[x] for x in xs]; mx = sum(xs) / len(xs); my = sum(ys) / len(ys)
slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
out['ph_lead_by_year'] = lead; out['ph_lead_slope_per_year'] = round(slope, 1)
grid = {}
for k_off, m in itertools.product((8, 16, 24, 32), (0., .25, .5, 1.)):
    R, _ = run(k_off, m); grid[(k_off, m)] = R
tune = {f'k{k}_m{m}': round(ll([r for r in R if r['year'] <= 2021]), 5) for (k, m), R in grid.items()}
test = {f'k{k}_m{m}': round(ll([r for r in R if r['year'] >= 2022]), 5) for (k, m), R in grid.items()}
best = min(tune, key=tune.get); out['tune_ll_2019_21'] = tune; out['test_ll_2022_26'] = test; out['chosen_on_tune'] = best
kb, mb = [(k, m) for (k, m) in grid if f'k{k}_m{m}' == best][0]
T = lambda R: [r for r in R if r['year'] >= 2022]
out['chosen_vs_current'] = cmp(T(grid[(16, 0.)]), T(grid[(kb, mb)]))
out['best_in_hindsight'] = min(test, key=test.get)
(HERE / 'out_league_drift.json').write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != 'trajectory_end_of_event'}, indent=1)); print(traj[-6:])
