"""Round 446: is the A441 anchor just a too-high late learning rate? (a) own-league Elo whose k is multiplied by m
(1, .75, .5) once both teams have >= 10 series in the tournament; (k, regress, m) picked per league-year on the two
previous years exactly as rolling_eval.py picks; Elo half of the ensemble swapped (logit mean with the csv's
eb_kalman). Scored on late series 2022-26 vs the csv ensemble. (b) the frozen A441 anchor (w .1, k 10, transfer-engine
prior from persistent_anchor.py) on top of that late-k ensemble. (c) late lag-1 autocorrelation of ensemble residuals
within a team-tournament (positive = real form, which a lower k would miss)."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, LEAGUES, events, ll
import backtest as bt
from rolling_eval import EGRID, pick
sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))
ev = events(); R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
class LateK(bt.Engine):
    def __init__(self, m=1., **kw): super().__init__(**kw); self.m = m; self.cnt = collections.Counter(); self.k0 = self.k
    def update(self, e):
        a, b = e['teams']; self.k = self.k0 * (self.m if min(self.cnt[a], self.cnt[b]) >= 10 else 1.)
        super().update(e); self.k = self.k0
        if self.uses(e): self.cnt[a] += 1; self.cnt[b] += 1
GRID = [dict(m=m, **c) for m in (1., .75, .5) for c in EGRID]
cnt = collections.Counter(); LATE = {}
for e in ev:
    a, b = e['teams']; LATE[e['sid']] = min(cnt[a], cnt[b]) >= 10; cnt[a] += 1; cnt[b] += 1
new = {}; chosen = collections.Counter(); same_as_csv = []
for L in LEAGUES:
    rs = [{r['sid']: r for r in bt.run(ev, LateK(scope='league', league=L, **c), lambda e, L=L: e['league'] == L)} for c in GRID]
    base = rs[:len(EGRID)]
    for y in [str(x) for x in range(2019, 2027)]:
        i = pick(rs, L, y); i0 = pick(base, L, y)
        if i is None: continue
        chosen[(L, y, GRID[i]['m'])] += 1
        for s, r in rs[i].items():
            if r['day'][:4] == y and s in R:
                eb = lg(float(R[s]['eb_kalman'])); new[s] = sg((lg(r['p']) + eb) / 2)
                same_as_csv.append(abs(base[i0][s]['p'] - float(R[s]['elo'])) < 1e-4)
def boot(S, f, g_, seed=446):
    by = collections.defaultdict(list)
    for s in S: by[R[s]['tournament']].append(ll(f(s), int(R[s]['y'])) - ll(g_(s), int(R[s]['y'])))
    ts = list(by); n = sum(map(len, by.values())); d = sum(map(sum, by.values())) / n; rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=n, d_ll=round(d, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
TEST = [s for s in new if R[s]['year'] >= '2022']; TL = [s for s in TEST if LATE[s]]
ens = lambda s: float(R[s]['ensemble']); nk = lambda s: new[s]
out = dict(elo_reproduces_csv=round(sum(same_as_csv) / len(same_as_csv), 4), m_chosen={f'{L} {y}': m for (L, y, m) in chosen},
           latek_vs_ens=dict(late=boot(TL, nk, ens), all=boot(TEST, nk, ens)))
# (b) anchor on top
src = (HERE / 'persistent_anchor.py').read_text().split('out = dict(')[0].replace("V.append(dict(t=r['t'],", "V.append(dict(sid=s, t=r['t'],")
gpa = {'__file__': str(HERE / 'persistent_anchor.py'), '__name__': 'lk446'}; exec(compile(src, 'persistent_anchor.py', 'exec'), gpa)
PR = {r['sid']: r['pr'] for r in gpa['V']}
TLa = [s for s in TL if s in PR]
anc = lambda base: (lambda s: sg(.9 * lg(base(s)) + .1 * PR[s]))
out['anchor_on_ens_late'] = boot(TLa, anc(ens), ens)
out['anchor_on_latek_late'] = boot(TLa, anc(nk), nk)
out['anchor_on_latek_vs_ens_late'] = boot(TLa, anc(nk), ens)
# (c) late residual lag-1 autocorrelation (ensemble), within team-tournament
res = collections.defaultdict(list)
for e in ev:
    s = e['sid']
    if s not in R or R[s]['year'] < '2022': continue
    r_ = int(R[s]['y']) - float(R[s]['ensemble'])
    for i, t in enumerate(e['teams']): res[t].append((LATE[s], r_ if i == 0 else -r_))
pairs = [(v[j - 1][1], v[j][1]) for v in res.values() for j in range(1, len(v)) if v[j][0] and v[j - 1][0]]
x, y_ = np.array(pairs).T; rho = float(np.corrcoef(x, y_)[0, 1])
out['late_resid_lag1'] = dict(n_pairs=len(pairs), rho=round(rho, 4), se=round(1 / math.sqrt(len(pairs)), 4))
(HERE / 'out_late_k_vs_anchor.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
